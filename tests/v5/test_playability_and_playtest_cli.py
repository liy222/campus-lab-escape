"""Playability invariant checks, sequence zero-leak verification, randomized cohort invariants, and human playtest CLI."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import random
import subprocess
import sys

import pytest

from backend.app.domain import generated
from backend.app.domain import generation_content_v2 as content
from backend.app.domain.difficulty_calibration import (
    aggregate_cohorts,
    audit_playability_invariants,
    calibrate_level,
)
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
