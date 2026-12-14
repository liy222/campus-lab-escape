"""Playability invariant checks, sequence zero-leak verification, randomized cohort invariants, and human playtest CLI."""
from __future__ import annotations

import copy
import json
import logging
from pathlib import Path
import random
import sqlite3
import subprocess
import sys

import httpx
import pytest

from backend.app.ai import v5 as ai_v5
from backend.app.ai.budget import BudgetLedger
from backend.app.ai.provider import (
    DeepSeekConfig,
    DeepSeekProvider,
    OpenAICompatibleConfig,
    OpenAICompatibleProvider,
    ProviderError,
)
from backend.app.domain import generated
from backend.app.domain import generation_content_v2 as content
from backend.app.domain.difficulty_calibration import (
    CALIBRATION_ALGORITHM_VERSION,
    aggregate_cohorts,
    calibrate_level,
)
from backend.app.domain.generated import audit_playability_invariants, explore_playability_paths
from tests.v5.conftest import Actor, CANARY, FixtureGenerator, rid
from tests.v5.test_blueprint_generation import synthetic_model_content

REPO_ROOT = Path(__file__).resolve().parents[2]
CELLS = [(rooms, diff, seed) for rooms in (1, 2, 3) for diff in ("easy", "normal", "hard") for seed in range(4)]


def _compiled_for(rooms: int, difficulty: str, seed: int):
    bp = content.select_blueprint(rooms, difficulty, seed=seed)
    draft = content.assemble_draft(bp, synthetic_model_content(bp))
    return generated.compile_level(draft, rooms, difficulty)


def test_sequence_puzzle_never_leaks_undiscovered_clue_vocabulary():
    compiled = _compiled_for(2, "normal", seed=0)
    seq_puzzles = [p for p in compiled.draft.puzzles if p.mechanism == "sequence"]
    if not seq_puzzles:
        compiled = _compiled_for(3, "hard", seed=0)
        seq_puzzles = [p for p in compiled.draft.puzzles if p.mechanism == "sequence"]
    assert seq_puzzles, "Expected a sequence puzzle"
    seq_puzzle = seq_puzzles[0]

    seq_obj = next(
        obj for r in compiled.draft.rooms for obj in r.objects if obj.puzzle_id == seq_puzzle.puzzle_id
    )
    earlier_clue_ids = {
        cid
        for p in compiled.draft.puzzles
        if p.puzzle_id != seq_puzzle.puzzle_id
        for cid in p.clue_ids
    }
    exclusive_seq_clue_objs = {
        obj.object_id
        for r in compiled.draft.rooms
        for obj in r.objects
        if obj.kind == "clue" and obj.clue_id in set(seq_puzzle.clue_ids) - earlier_clue_ids
    }

    rules = generated.GeneratedRules(compiled)
    state = rules.initial_state()
    for step in compiled.witness:
        if step["tool"] == "inspect" and step["arguments"].get("object_id") in exclusive_seq_clue_objs:
            continue
        if step["tool"] == "inspect" and step["arguments"].get("object_id") == seq_obj.object_id:
            state, _ = rules.apply_action(state, "inspect", {"object_id": seq_obj.object_id})
            break
        state, _ = rules.apply_action(state, step["tool"], step["arguments"])

    assert seq_obj.object_id in set(state.observed_object_ids)
    undiscovered = set(seq_puzzle.clue_ids) - set(state.discovered_clue_ids)
    assert undiscovered, "Test precondition: expected at least one undiscovered clue for sequence puzzle"
    discovered_terms = {
        term
        for clue in compiled.draft.clues
        if clue.clue_id in set(state.discovered_clue_ids)
        for term in (*clue.tokens, *clue.symbol_map.values())
        if term
    }
    undiscovered_terms = {
        term
        for clue in compiled.draft.clues
        if clue.clue_id in undiscovered
        for term in (*clue.tokens, *clue.symbol_map.values())
        if term
    } - discovered_terms
    visible_before = rules.visible_state("leak-check", state)
    assert visible_before["minigames"]["sequences"] == []
    seq_visible = next(o for o in visible_before["objects"] if o["object_id"] == seq_obj.object_id)
    assert "submit_sequence" not in [a["tool"] for a in seq_visible["actions"]]
    serialized_before = json.dumps(visible_before, ensure_ascii=False)
    for term in undiscovered_terms:
        assert term not in serialized_before

    # Replay witness from start and confirm full audit passes cleanly once clues are discovered.
    audit = audit_playability_invariants(compiled)
    assert audit["passed"] is True
    assert audit["violations"] == []


@pytest.mark.parametrize("rooms,difficulty,seed", CELLS)
def test_all_36_real_blueprints_pass_playability_invariants(rooms, difficulty, seed):
    compiled = _compiled_for(rooms, difficulty, seed)
    audit = audit_playability_invariants(compiled)
    assert audit["passed"] is True, f"{(rooms, difficulty, seed)}: {audit['violations']}"
    assert audit["violations"] == []
    assert audit["steps_checked"] == len(compiled.witness)


def test_randomized_cohort_invariants_and_rating_independence():
    rng = random.Random(20261214)
    ratings = ("S", "A", "B", "C")
    for _trial in range(25):
        n_unaided = rng.randint(5, 25)
        n_assisted = rng.randint(0, 30)
        n_author = rng.randint(0, 8)
        n_repeat = rng.randint(0, 12)
        n_walkthrough = rng.randint(0, 6)

        records = []
        for _ in range(n_unaided):
            completed = rng.random() < 0.75
            records.append({
                "is_author": False,
                "repeat_attempt": False,
                "hint_count": 0,
                "companion_count": 0,
                "completed": completed,
                "abandoned": not completed,
                "elapsed_seconds": float(rng.randint(250, 900)) if completed else None,
                "post_full_hint_completed": True,
                "settlement_rating": rng.choice(ratings),
            })
        for _ in range(n_assisted):
            completed = rng.random() < 0.85
            records.append({
                "is_author": False,
                "repeat_attempt": False,
                "hint_count": rng.randint(1, 3),
                "companion_count": rng.randint(0, 2),
                "completed": completed,
                "abandoned": not completed,
                "elapsed_seconds": float(rng.randint(40, 120)) if completed else None,
                "post_full_hint_completed": True,
                "settlement_rating": "S",
            })
        for _ in range(n_author):
            records.append({
                "is_author": True,
                "repeat_attempt": False,
                "hint_count": 0,
                "completed": True,
                "elapsed_seconds": 35.0,
                "settlement_rating": "S",
            })
        for _ in range(n_repeat):
            records.append({
                "is_author": False,
                "repeat_attempt": True,
                "hint_count": 0,
                "completed": True,
                "elapsed_seconds": 55.0,
                "settlement_rating": "S",
            })
        for _ in range(n_walkthrough):
            records.append({
                "used_external_walkthrough": True,
                "completed": True,
                "elapsed_seconds": 45.0,
                "settlement_rating": "S",
            })

        flipped = copy.deepcopy(records)
        for rec in flipped:
            rec["settlement_rating"] = "C"

        rng.shuffle(records)
        res_a = calibrate_level(requested_difficulty="normal", telemetry={"records": records})
        res_b = calibrate_level(requested_difficulty="normal", telemetry={"records": flipped})
        assert res_a == res_b

        summary = res_a["cohort_summary"]["unaided_first_clear_summary"]
        assert summary["sample_size"] == n_unaided + n_assisted
        assert summary["unaided_sample_size"] == n_unaided
        assert 0.0 <= summary["unaided_first_clear_rate"] <= 1.0
        assert 0.0 <= summary["any_hint_rate"] <= 1.0
        assert summary["unaided_first_clear_rate"] + summary["any_hint_rate"] <= 1.0001
        if res_a["metrics"]["median_first_clear_seconds"] is not None:
            # Must reflect only unaided runs (>= 250s), never polluted by 35-120s author/repeat/assisted runs.
            assert res_a["metrics"]["median_first_clear_seconds"] >= 250.0


def test_import_human_playtest_cli_end_to_end(tmp_path):
    script = REPO_ROOT / "scripts/import_human_playtest.py"
    records = []
    # L1: <10 first-time non-author samples -> must remain insufficient_human_samples
    for i in range(6):
        records.append({
            "player_id": f"p_{i}", "level_id": "lvl_small", "room_count": 1, "requested_difficulty": "easy",
            "completed": True, "hint_count": 0, "elapsed_seconds": 180 + i * 10, "started_at": f"2026-12-10T01:0{i}:00Z",
        })
    # Repeated attempts by p_0 must be excluded cleanly
    for i in range(5):
        records.append({
            "player_id": "p_0", "level_id": "lvl_small", "room_count": 1, "requested_difficulty": "easy",
            "completed": True, "hint_count": 0, "elapsed_seconds": 50, "started_at": f"2026-12-10T02:0{i}:00Z",
        })

    # L2: 12 first-time non-author (10 hinted + 2 unaided) + 2 author -> 16.67% unaided -> hard calibrated
    for i in range(10):
        records.append({
            "player_id": f"h_{i}", "level_id": "lvl_hard", "room_count": 2, "requested_difficulty": "hard",
            "completed": True, "hint_count": 2, "elapsed_seconds": 400 + i, "post_full_hint_completed": True,
        })
    for i in range(2):
        records.append({
            "player_id": f"u_{i}", "level_id": "lvl_hard", "room_count": 2, "requested_difficulty": "hard",
            "completed": True, "hint_count": 0, "elapsed_seconds": 720 + i * 20, "post_full_hint_completed": True,
        })
    records.append({
        "player_id": "author_1", "level_id": "lvl_hard", "room_count": 2, "requested_difficulty": "hard",
        "is_author": True, "completed": True, "hint_count": 0, "elapsed_seconds": 80,
    })

    in_path = tmp_path / "playtest.jsonl"
    in_path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n", encoding="utf-8")
    out_path = tmp_path / "playtest_report.json"

    proc = subprocess.run(
        [sys.executable, "-X", "utf8", "-B", str(script), "--input", str(in_path), "--output", str(out_path)],
        capture_output=True, text=True, encoding="utf-8", check=False,
    )
    assert proc.returncode == 0, proc.stderr
    report = json.loads(out_path.read_text(encoding="utf-8"))
    by_id = {row["level_id"]: row for row in report["levels"]}
    assert by_id["lvl_small"]["sample_size"] == 6
    assert by_id["lvl_small"]["evidence_status"] == "insufficient_human_samples"
    assert by_id["lvl_small"]["calibrated_difficulty_eligible"] is False
    assert by_id["lvl_small"]["cohorts"]["repeat"]["records"] == 5

    assert by_id["lvl_hard"]["sample_size"] == 12
    assert by_id["lvl_hard"]["unaided_sample_size"] == 2
    assert by_id["lvl_hard"]["calibrated_difficulty"] == "hard"
    assert by_id["lvl_hard"]["evidence_status"] == "calibrated"
    assert by_id["lvl_hard"]["cohorts"]["author"]["records"] == 1

    # Fail-closed check on invalid record
    bad_path = tmp_path / "bad.json"
    bad_path.write_text('[{"player_id": "x"}]', encoding="utf-8")
    bad = subprocess.run(
        [sys.executable, "-X", "utf8", "-B", str(script), "--input", str(bad_path)],
        capture_output=True, text=True, encoding="utf-8", check=False,
    )
    assert bad.returncode != 0


def test_code_puzzle_hides_submit_action_until_observed_and_clues_ready():
    compiled = _compiled_for(1, "easy", seed=0)
    code_puzzle = next(p for p in compiled.draft.puzzles if p.mechanism == "code")
    code_obj = next(obj for r in compiled.draft.rooms for obj in r.objects if obj.puzzle_id == code_puzzle.puzzle_id)
    rules = generated.GeneratedRules(compiled)
    state = rules.initial_state()

    initial_visible = rules.visible_state("action-gate-0", state)
    obj_initial = next(o for o in initial_visible["objects"] if o["object_id"] == code_obj.object_id)
    assert "submit_code" not in [a["tool"] for a in obj_initial["actions"]]

    # Observe puzzle object without discovering its clue: submit_code must still remain hidden.
    state, _ = rules.apply_action(state, "inspect", {"object_id": code_obj.object_id})
    after_inspect = rules.visible_state("action-gate-1", state)
    obj_inspected = next(o for o in after_inspect["objects"] if o["object_id"] == code_obj.object_id)
    assert "submit_code" not in [a["tool"] for a in obj_inspected["actions"]]

    # Discover all required clues for this puzzle: submit_code becomes exposed.
    clue_objs = {
        obj.clue_id: obj.object_id
        for r in compiled.draft.rooms
        for obj in r.objects
        if obj.kind == "clue" and obj.clue_id in set(code_puzzle.clue_ids)
    }
    for cid in code_puzzle.clue_ids:
        state, _ = rules.apply_action(state, "inspect", {"object_id": clue_objs[cid]})
    after_clues = rules.visible_state("action-gate-2", state)
    obj_ready = next(o for o in after_clues["objects"] if o["object_id"] == code_obj.object_id)
    assert "submit_code" in [a["tool"] for a in obj_ready["actions"]]


def test_compile_level_invokes_playability_audit(monkeypatch):
    bp = content.select_blueprint(1, "easy", seed=0)
    draft = content.assemble_draft(bp, synthetic_model_content(bp))
    monkeypatch.setattr(
        generated,
        "audit_playability_invariants",
        lambda compiled: {"passed": False, "steps_checked": 0, "violations": [{"code": "synthetic"}], "definition_hash": compiled.definition_hash},
    )
    with pytest.raises(ValueError, match="PLAYABILITY_INVARIANT_FAILED"):
        generated.compile_level(draft, 1, "easy")


def test_api_unhandled_500_logs_without_leaking_headers(tmp_path, monkeypatch, caplog):
    from backend.app.main import create_v5_app

    compiled = _compiled_for(1, "easy", seed=0)
    generator = FixtureGenerator()
    generator.output = compiled.draft.model_dump()
    app = create_v5_app(tmp_path / "game-v5.sqlite", generation_service=generator)
    actor = Actor(app).authenticate("err_probe_user")
    try:
        def boom(*args, **kwargs):
            raise RuntimeError("simulated-unexpected-failure")

        monkeypatch.setattr(app.state.v5_database, "sessions", boom)
        with caplog.at_level(logging.ERROR, logger="backend.app.api.v5"):
            res = actor.client.get(
                "/api/v2/sessions",
                headers={**actor.headers, "X-AI-Api-Key": CANARY},
            )
        assert res.status_code == 500
        assert res.json()["error"]["code"] == "INTERNAL_ERROR"
        assert "Unhandled V5 API error on GET /api/v2/sessions" in caplog.text
        assert CANARY not in caplog.text
    finally:
        actor.client.close()


def test_live_refresh_ignores_unrelated_table_writes_and_reuses_cached_profile(tmp_path, monkeypatch):
    from backend.app.main import create_v5_app
    from backend.app.storage import calibration
    from tests.v5.test_sharing import finish, join, publication

    compiled = _compiled_for(1, "easy", seed=0)
    generator = FixtureGenerator()
    generator.output = compiled.draft.model_dump()
    app = create_v5_app(tmp_path / "game-v5.sqlite", generation_service=generator)
    db = app.state.v5_database
    author = Actor(app, client=("192.0.2.10", 50000)).authenticate("def07_author")
    p1 = Actor(app, client=("192.0.2.11", 50000)).authenticate("def07_p1")
    p2 = Actor(app, client=("192.0.2.12", 50000)).authenticate("def07_p2")
    bystander = Actor(app, client=("192.0.2.13", 50000))
    try:
        lid = author.generate(1, "easy")["level_id"]
        share = publication(author, lid)["share_id"]
        finish(p1, join(p1, share), compiled)
        finish(p2, join(p2, share), compiled)

        # Simulate unrelated write (new account registration in users table) during the compute window
        # between snapshot read and BEGIN IMMEDIATE, and verify compiled=None reuses cached profile.
        original_calibrate = calibration.calibrate_level
        triggered = False

        def write_unrelated_user_during_compute(*args, **kwargs):
            nonlocal triggered
            if not triggered:
                triggered = True
                bystander.authenticate("def07_unrelated")
            return original_calibrate(*args, **kwargs)

        def fail_compile(*args, **kwargs):
            pytest.fail("compile_level must not run when cached structural_profile is available")

        monkeypatch.setattr(calibration, "compile_level", fail_compile)
        with db.transaction() as c:
            c.execute("DELETE FROM level_calibrations WHERE level_id=?", (lid,))

        # Populate live-1 with compiled=None via _STRUCTURAL_PROFILE_CACHE (warmed from p1/p2 finishes)
        cal1 = calibration.refresh_live_calibration_post_commit(db, share, compiled=None)
        assert cal1 is not None and cal1["sample_size"] == 2

        # Delete calibration row again and verify unrelated users write does not derail optimistic append
        with db.transaction() as c:
            c.execute("DELETE FROM level_calibrations WHERE level_id=?", (lid,))
        monkeypatch.setattr(calibration, "calibrate_level", write_unrelated_user_during_compute)
        cal2 = calibration.refresh_live_calibration_post_commit(db, share, compiled=None)
        assert cal2 is not None and cal2["sample_size"] == 2
    finally:
        for actor in (author, p1, p2, bystander):
            actor.client.close()


def test_openai_compatible_provider_custom_endpoint_and_env_selection(tmp_path, monkeypatch):
    seen_payloads = []

    def handler(request):
        seen_payloads.append(json.loads(request.content.decode("utf-8")))
        return httpx.Response(
            200,
            json={
                "model": "Qwen/Qwen2.5-72B-Instruct",
                "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": "ok"}}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 2, "total_tokens": 12},
            },
        )

    ledger = BudgetLedger(tmp_path / "budget.sqlite")
    custom = OpenAICompatibleProvider(
        OpenAICompatibleConfig(
            api_key=CANARY,
            model="Qwen/Qwen2.5-72B-Instruct",
            base_url="https://example.invalid/v1",
        ),
        ledger,
        transport=httpx.MockTransport(handler),
    )
    import asyncio
    res = asyncio.run(custom.complete([{"role": "user", "content": "hi"}], []))
    assert res.provider == "openai_compatible"
    assert res.reported_model == "Qwen/Qwen2.5-72B-Instruct"
    assert "thinking" not in seen_payloads[0]

    # Non-loopback http:// must be refused; loopback http:// and DeepSeek strict allowlist stay intact.
    with pytest.raises(ProviderError, match="UNAPPROVED_PROVIDER_CONFIG"):
        OpenAICompatibleProvider(
            OpenAICompatibleConfig(api_key=CANARY, model="custom-model", base_url="http://example.invalid/v1"),
            ledger,
            transport=httpx.MockTransport(handler),
        )
    local_ok = OpenAICompatibleProvider(
        OpenAICompatibleConfig(api_key=CANARY, model="local-model", base_url="http://127.0.0.1:8080/v1"),
        ledger,
        transport=httpx.MockTransport(handler),
    )
    assert local_ok.provider_name == "openai_compatible"
    with pytest.raises(ProviderError, match="UNAPPROVED_PROVIDER_CONFIG"):
        DeepSeekProvider(DeepSeekConfig(CANARY, model="gpt-4o"), ledger, transport=httpx.MockTransport(handler))

    monkeypatch.setenv("CAMPUS_AI_BASE_URL", "https://example.invalid/v1")
    monkeypatch.setenv("CAMPUS_AI_MODEL", "custom-model")
    selected = ai_v5._provider(CANARY)
    assert isinstance(selected, OpenAICompatibleProvider)
    assert not isinstance(selected, DeepSeekProvider)

    monkeypatch.delenv("CAMPUS_AI_MODEL")
    with pytest.raises(ai_v5.ServiceError, match="MODEL_UNAVAILABLE"):
        ai_v5._provider(CANARY)


def test_import_human_playtest_write_db_atomic_and_fail_closed(tmp_path):
    from backend.app.main import create_v5_app

    compiled = _compiled_for(1, "easy", seed=0)
    generator = FixtureGenerator()
    generator.output = compiled.draft.model_dump()
    db_path = tmp_path / "game-v5.sqlite"
    app = create_v5_app(db_path, generation_service=generator)
    author = Actor(app).authenticate("cli_write_author")
    try:
        lvl = author.generate(1, "easy")
        lid = lvl["level_id"]
        def_hash = author.get(f"/levels/{lid}").json()["data"]["level"]["definition_hash"]
    finally:
        author.client.close()

    records = [
        {
            "player_id": f"human_{i}",
            "level_id": lid,
            "definition_hash": def_hash,
            "room_count": 1,
            "requested_difficulty": "easy",
            "completed": True,
            "hint_count": 0,
            "elapsed_seconds": 150 + i * 5,
            "post_full_hint_completed": True,
        }
        for i in range(10)
    ]
    in_path = tmp_path / "write_ok.json"
    out_path = tmp_path / "write_ok_report.json"
    in_path.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")

    script = REPO_ROOT / "scripts/import_human_playtest.py"
    # Require --batch-id when --write-db is set, and fail-closed on missing definition_hash
    missing_batch = subprocess.run(
        [sys.executable, "-X", "utf8", "-B", str(script), "--input", str(in_path), "--write-db", str(db_path)],
        capture_output=True, text=True, encoding="utf-8", check=False,
    )
    assert missing_batch.returncode != 0
    assert "MISSING_OR_INVALID_BATCH_ID" in missing_batch.stderr

    proc = subprocess.run(
        [sys.executable, "-X", "utf8", "-B", str(script), "--input", str(in_path), "--output", str(out_path), "--write-db", str(db_path), "--batch-id", "batch-20261214-01"],
        capture_output=True, text=True, encoding="utf-8", check=False,
    )
    assert proc.returncode == 0, proc.stderr
    report = json.loads(out_path.read_text(encoding="utf-8"))
    assert report["verification_status"] == "imported_unverified"
    assert report["evidence_source_tier"] == "human_playtest_imported_unverified"
    assert report["db_write_summary"]["written_count"] == 1
    assert report["db_write_summary"]["batch_id"] == "batch-20261214-01"
    assert report["db_write_summary"]["definition_hash_unchanged"] is True

    with sqlite3.connect(str(db_path)) as conn:
        rows = conn.execute(
            "SELECT definition_hash, calibrated_difficulty, evidence_status, display_label FROM level_calibrations WHERE level_id=?",
            (lid,),
        ).fetchall()
        assert len(rows) == 1
        assert rows[0][0] == def_hash
        assert rows[0][1] == "easy"
        assert rows[0][2] == "calibrated"
        assert conn.execute("SELECT COUNT(*) FROM playtest_import_players WHERE level_id=?", (lid,)).fetchone()[0] == 10

    # Mixed batch with mismatched definition_hash must fail closed and roll back completely
    bad_records = records + [{
        "player_id": "human_bad",
        "level_id": lid,
        "definition_hash": "0" * 64,
        "room_count": 1,
        "requested_difficulty": "easy",
        "completed": True,
        "hint_count": 0,
        "elapsed_seconds": 200,
    }]
    bad_in = tmp_path / "write_bad.json"
    bad_in.write_text(json.dumps(bad_records, ensure_ascii=False), encoding="utf-8")
    bad_proc = subprocess.run(
        [sys.executable, "-X", "utf8", "-B", str(script), "--input", str(bad_in), "--write-db", str(db_path), "--batch-id", "batch-bad-01"],
        capture_output=True, text=True, encoding="utf-8", check=False,
    )
    assert bad_proc.returncode != 0
    with sqlite3.connect(str(db_path)) as conn:
        assert conn.execute("SELECT COUNT(*) FROM level_calibrations WHERE level_id=?", (lid,)).fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM playtest_import_batches WHERE batch_id='batch-bad-01'").fetchone()[0] == 0


def test_cohorts_and_records_paths_are_equivalent_v2():
    assert CALIBRATION_ALGORITHM_VERSION == "2.0.0"
    records_payload = {
        "records": [
            {"is_author": False, "repeat_attempt": False, "hint_count": 0, "completed": True, "elapsed_seconds": 500, "post_full_hint_completed": True},
            {"is_author": False, "repeat_attempt": False, "hint_count": 0, "completed": True, "elapsed_seconds": 700, "post_full_hint_completed": True},
        ] + [
            {"is_author": False, "repeat_attempt": False, "hint_count": 2, "completed": True, "elapsed_seconds": 400, "post_full_hint_completed": True}
            for _ in range(8)
        ] + [
            {"is_author": True, "repeat_attempt": False, "hint_count": 0, "completed": True, "elapsed_seconds": 60},
        ]
    }
    cohorts_payload = {
        "cohorts": {
            "first_time_non_author_unaided": {
                "records": 2,
                "completed_records": 2,
                "completion_rate": 1.0,
                "median_first_clear_seconds": 600.0,
                "p75_first_clear_seconds": 650.0,
                "any_hint_rate": 0.0,
                "post_full_hint_completion_rate": 1.0,
                "repeat_attempt": False,
                "author": False,
            },
            "assisted_first_time_non_author": {
                "records": 8,
                "completion_rate": 1.0,
                "median_first_clear_seconds": 400.0,
                "any_hint_rate": 1.0,
                "post_full_hint_completion_rate": 1.0,
                "repeat_attempt": False,
                "author": False,
            },
            "first_time_author": {
                "records": 1,
                "completion_rate": 1.0,
                "median_first_clear_seconds": 60.0,
                "any_hint_rate": 0.0,
                "repeat_attempt": False,
                "author": True,
            },
        }
    }
    s_rec = aggregate_cohorts(records_payload)["unaided_first_clear_summary"]
    s_coh = aggregate_cohorts(cohorts_payload)["unaided_first_clear_summary"]
    for key in ("sample_size", "unaided_sample_size", "unaided_first_clear_rate", "any_hint_rate", "median_first_clear_seconds"):
        assert s_rec[key] == s_coh[key]
    assert s_coh["sample_size"] == 10
    assert s_coh["unaided_sample_size"] == 2
    assert s_coh["unaided_first_clear_rate"] == 0.2
    assert s_coh["any_hint_rate"] == 0.8


def test_wilson_ci_and_room_baseline_confidence_gates():
    # Borderline 24-sample normal case (0.48) crosses 0.45 boundary in Wilson CI -> capped at medium
    borderline = calibrate_level(
        requested_difficulty="normal",
        room_baseline={"easy": 250.0},
        telemetry={"sample_size": 24, "unaided_first_clear_rate": 0.48, "median_first_clear_seconds": 500, "any_hint_rate": 0.52, "post_full_hint_completion_rate": 0.96},
    )
    assert borderline["evidence_status"] == "calibrated"
    assert borderline["calibration_confidence"] == "medium"
    assert borderline["unaided_rate_ci_95"]["low"] < 0.45

    # Missing room_baseline for normal/hard caps high confidence at medium even with clear CI
    no_baseline = calibrate_level(
        requested_difficulty="normal",
        telemetry={"sample_size": 80, "unaided_first_clear_rate": 0.58, "median_first_clear_seconds": 500, "any_hint_rate": 0.42, "post_full_hint_completion_rate": 0.96},
    )
    assert no_baseline["calibration_confidence"] == "medium"
    assert no_baseline["room_baseline_checked"] is False

    # Clear Wilson CI + room_baseline satisfied -> high confidence
    clear_high = calibrate_level(
        requested_difficulty="normal",
        room_baseline={"easy": 250.0},
        telemetry={"sample_size": 80, "unaided_first_clear_rate": 0.58, "median_first_clear_seconds": 500, "any_hint_rate": 0.42, "post_full_hint_completion_rate": 0.96},
    )
    assert clear_high["calibration_confidence"] == "high"
    assert clear_high["room_baseline_checked"] is True


def test_import_playtest_strict_validation_dedup_and_verified_manifest(tmp_path):
    import hashlib
    from backend.app.main import create_v5_app

    compiled = _compiled_for(1, "easy", seed=0)
    generator = FixtureGenerator()
    generator.output = compiled.draft.model_dump()
    db_path = tmp_path / "game-v5.sqlite"
    app = create_v5_app(db_path, generation_service=generator)
    author = Actor(app).authenticate("p03_author")
    try:
        lvl = author.generate(1, "easy")
        lid = lvl["level_id"]
        def_hash = author.get(f"/levels/{lid}").json()["data"]["level"]["definition_hash"]
    finally:
        author.client.close()

    script = REPO_ROOT / "scripts/import_human_playtest.py"

    # 1. Strict boolean & finite float validation (must reject "false" string and NaN)
    bad_bool = tmp_path / "bad_bool.json"
    bad_bool.write_text(json.dumps([{
        "player_id": "p1", "level_id": lid, "definition_hash": def_hash,
        "room_count": 1, "requested_difficulty": "easy",
        "completed": True, "elapsed_seconds": 120, "is_author": "false",
    }]), encoding="utf-8")
    r_bad = subprocess.run([sys.executable, "-X", "utf8", "-B", str(script), "--input", str(bad_bool)], capture_output=True, text=True)
    assert r_bad.returncode != 0 and "INVALID_BOOL:is_author" in r_bad.stderr

    # 2. Missing definition_hash must fail --write-db
    no_hash = tmp_path / "no_hash.json"
    no_hash.write_text(json.dumps([{
        "player_id": f"p_{i}", "level_id": lid, "room_count": 1,
        "requested_difficulty": "easy", "completed": True, "elapsed_seconds": 180,
    } for i in range(10)]), encoding="utf-8")
    r_nohash = subprocess.run([sys.executable, "-X", "utf8", "-B", str(script), "--input", str(no_hash), "--write-db", str(db_path), "--batch-id", "b-nohash"], capture_output=True, text=True)
    assert r_nohash.returncode != 0 and "MISSING_DEFINITION_HASH" in r_nohash.stderr

    # 3. Verified import via --verified-manifest
    batch1 = tmp_path / "batch1.json"
    batch1_rows = [{
        "player_id": f"anon_{i}", "level_id": lid, "definition_hash": def_hash,
        "room_count": 1, "requested_difficulty": "easy", "completed": True,
        "hint_count": 0, "elapsed_seconds": 160 + i, "post_full_hint_completed": True,
    } for i in range(10)]
    batch1.write_text(json.dumps(batch1_rows, ensure_ascii=False), encoding="utf-8")
    b1_sha = hashlib.sha256(batch1.read_bytes()).hexdigest()
    manifest = tmp_path / "manifest1.json"
    manifest.write_text(json.dumps({
        "batch_id": "verified-b1",
        "source_sha256": b1_sha,
        "reviewer": "independent_ta",
        "collected_at": "2026-12-14T08:00:00Z",
    }), encoding="utf-8")
    out1 = tmp_path / "out1.json"
    r1 = subprocess.run([
        sys.executable, "-X", "utf8", "-B", str(script),
        "--input", str(batch1), "--output", str(out1),
        "--write-db", str(db_path), "--batch-id", "verified-b1", "--verified-manifest", str(manifest),
    ], capture_output=True, text=True, check=False)
    assert r1.returncode == 0, r1.stderr
    assert json.loads(out1.read_text(encoding="utf-8"))["evidence_source_tier"] == "human_playtest_verified"

    # 4. Duplicate file re-import (even with different batch-id) must be rejected by source_sha256
    r_dup = subprocess.run([
        sys.executable, "-X", "utf8", "-B", str(script),
        "--input", str(batch1), "--write-db", str(db_path), "--batch-id", "verified-b1-dup",
    ], capture_output=True, text=True, check=False)
    assert r_dup.returncode != 0 and "DUPLICATE_PLAYTEST_IMPORT" in r_dup.stderr

    # 5. Second batch containing 2 prior players + 1 new player -> cross-batch dedup leaves sample_size=1
    batch2 = tmp_path / "batch2.json"
    batch2_rows = [
        {
            "player_id": "anon_0", "level_id": lid, "definition_hash": def_hash,
            "room_count": 1, "requested_difficulty": "easy", "completed": True, "hint_count": 0, "elapsed_seconds": 70,
        },
        {
            "player_id": "anon_1", "level_id": lid, "definition_hash": def_hash,
            "room_count": 1, "requested_difficulty": "easy", "completed": True, "hint_count": 0, "elapsed_seconds": 75,
        },
        {
            "player_id": "anon_new_10", "level_id": lid, "definition_hash": def_hash,
            "room_count": 1, "requested_difficulty": "easy", "completed": True, "hint_count": 0, "elapsed_seconds": 195,
        },
    ]
    batch2.write_text(json.dumps(batch2_rows, ensure_ascii=False), encoding="utf-8")
    out2 = tmp_path / "out2.json"
    r2 = subprocess.run([
        sys.executable, "-X", "utf8", "-B", str(script),
        "--input", str(batch2), "--output", str(out2),
        "--write-db", str(db_path), "--batch-id", "unverified-b2",
    ], capture_output=True, text=True, check=False)
    assert r2.returncode == 0, r2.stderr
    rep2 = json.loads(out2.read_text(encoding="utf-8"))
    assert rep2["evidence_source_tier"] == "human_playtest_imported_unverified"
    assert rep2["db_write_summary"]["cross_batch_deduped_records"] == 2
    assert rep2["levels"][0]["sample_size"] == 1
    assert rep2["levels"][0]["cohorts"]["repeat"]["records"] == 2


def test_explore_playability_paths_mechanical_invariants():
    for rooms, diff in ((1, "easy"), (2, "normal"), (3, "hard")):
        compiled = _compiled_for(rooms, diff, seed=1)
        res = explore_playability_paths(compiled, trials=4, seed=42)
        assert res["passed"] is True, res["violations"]
        assert res["scope"] == "mechanical_invariants_only_not_human_prose_validation"
        assert res["completed_trials"] == 4
        assert res["save_restore_checks"] > 0


def test_per_model_custom_pricing_and_metadata(tmp_path, monkeypatch):
    def handler(request):
        return httpx.Response(
            200,
            json={
                "model": "custom-expensive-model",
                "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": "ok"}}],
                "usage": {"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150, "prompt_cache_hit_tokens": 20},
            },
        )

    ledger = BudgetLedger(tmp_path / "custom_pricing_budget.sqlite")
    custom = OpenAICompatibleProvider(
        OpenAICompatibleConfig(
            api_key=CANARY,
            model="custom-expensive-model",
            base_url="https://example.invalid/v1",
            input_miss_units=5_000,
            input_hit_units=100,
            output_units=20_000,
        ),
        ledger,
        transport=httpx.MockTransport(handler),
    )
    import asyncio
    res = asyncio.run(custom.complete([{"role": "user", "content": "hi"}], []))
    expected_units = (100 - 20) * 5_000 + 20 * 100 + 50 * 20_000
    assert abs(res.cost_upper_cny - expected_units / 1e9) < 1e-12
    assert custom.last_response_metadata["pricing_source"] == "custom_model_rates"

    default_provider = OpenAICompatibleProvider(
        OpenAICompatibleConfig(api_key=CANARY, model="custom-model", base_url="https://example.invalid/v1"),
        BudgetLedger(tmp_path / "default_pricing_budget.sqlite"),
        transport=httpx.MockTransport(handler),
    )
    asyncio.run(default_provider.complete([{"role": "user", "content": "hi"}], []))
    assert default_provider.last_response_metadata["pricing_source"] == "default_global_estimate"

    # Partial pricing config must fail closed
    with pytest.raises(ProviderError, match="UNAPPROVED_PROVIDER_CONFIG"):
        OpenAICompatibleProvider(
            OpenAICompatibleConfig(api_key=CANARY, model="custom", base_url="https://example.invalid/v1", input_miss_units=100),
            ledger,
            transport=httpx.MockTransport(handler),
        )
    monkeypatch.setenv("CAMPUS_AI_BASE_URL", "https://example.invalid/v1")
    monkeypatch.setenv("CAMPUS_AI_MODEL", "custom")
    monkeypatch.setenv("CAMPUS_AI_MODEL_INPUT_MISS_UNITS", "1000")
    with pytest.raises(ai_v5.ServiceError, match="MODEL_UNAVAILABLE"):
        ai_v5._provider(CANARY)
