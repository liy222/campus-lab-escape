"""Adversarial challenge acceptance tests for FP-DIFF-01 (CH01-AC01..AC06, BB-01..BB-04, DQ-01, DQ-02).

Loads the peer team's untouched fixtures (verifying SHA-256 against MANIFEST.json),
exercises the pure difficulty calibration domain module, independent append-only V5
SQLite sidecar persistence, concurrent shared-challenge recalibration isolation,
frontend contract rendering markers, and portable launcher hygiene.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
from contextlib import ExitStack
from itertools import count
from pathlib import Path
import re
from types import SimpleNamespace
import zipfile

import pytest

from backend.app.domain.difficulty_calibration import (
    CALIBRATION_ALGORITHM_VERSION,
    THRESHOLD_VERSION,
    ObjectRuleCheck,
    SemanticAuditSubject,
    aggregate_cohorts,
    audit_level_semantics,
    calibrate_level,
    calibrate_room_group,
    extract_structural_profile,
    protocol_spec,
    summarize_attempt_rows,
)
from scripts.run_difficulty_holdout_eval import build_full_report
from .conftest import Actor, FixtureGenerator, compile_level, observed_output, private_game_hash, rid
from tests.v5.fixtures_generated import make_fixture

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_FIXTURES_DIR = REPO_ROOT / "tests" / "v5" / "fixtures" / "peer_challenge_20261204"
PEER_ZIP_PATH = REPO_ROOT / "peer-challenge-campus-lab-escape-20261204.zip"
PEER_PACK_PREFIX = "peer-challenge-campus-lab-escape-20261204/fixtures/"


def _load_peer_fixtures() -> tuple[dict, dict, dict[str, bytes]]:
    """Read MANIFEST.json, cases.json, and all workspace fixture bytes without modification."""
    override = os.environ.get("PEER_CHALLENGE_FIXTURES_DIR")
    fx_root = Path(override) if override else (DEFAULT_FIXTURES_DIR if DEFAULT_FIXTURES_DIR.is_dir() else None)
    if fx_root is not None:
        manifest = json.loads((fx_root / "MANIFEST.json").read_text(encoding="utf-8"))
        cases = json.loads((fx_root / "cases.json").read_text(encoding="utf-8"))
        workspace_raw = {
            p.relative_to(fx_root / "workspace").as_posix(): p.read_bytes()
            for p in sorted((fx_root / "workspace").rglob("*"))
            if p.is_file()
        }
        return manifest, cases, workspace_raw

    assert PEER_ZIP_PATH.is_file(), f"Missing peer challenge fixtures dir and archive: {PEER_ZIP_PATH}"
    with zipfile.ZipFile(PEER_ZIP_PATH, "r") as zf:
        manifest = json.loads(zf.read(PEER_PACK_PREFIX + "MANIFEST.json").decode("utf-8"))
        cases = json.loads(zf.read(PEER_PACK_PREFIX + "cases.json").decode("utf-8"))
        ws_prefix = PEER_PACK_PREFIX + "workspace/"
        workspace_raw = {
            name[len(ws_prefix):]: zf.read(name)
            for name in sorted(zf.namelist())
            if name.startswith(ws_prefix) and not name.endswith("/")
        }
    return manifest, cases, workspace_raw


@pytest.fixture(scope="module")
def peer_pack():
    manifest, cases, raw_files = _load_peer_fixtures()
    parsed = {name: json.loads(data.decode("utf-8")) for name, data in raw_files.items()}
    return SimpleNamespace(manifest=manifest, cases=cases, raw_files=raw_files, json=parsed)


def test_peer_fixture_manifest_sha256_integrity(peer_pack):
    """Pre-check: all 13 peer fixtures match fixtures/MANIFEST.json byte-for-byte."""
    expected_entries = {entry["path"]: entry for entry in peer_pack.manifest["files"]}
    assert len(expected_entries) == 13
    assert set(peer_pack.raw_files.keys()) == set(expected_entries.keys())
    for rel_path, entry in expected_entries.items():
        raw = peer_pack.raw_files[rel_path]
        assert len(raw) == entry["bytes"]
        assert hashlib.sha256(raw).hexdigest() == entry["sha256"]


def test_ch01_ac01_same_room_monotonic_order(peer_pack):
    """CH01-AC01: same-room-count easy < normal < hard order with pre-registered thresholds."""
    protocol = peer_pack.json["calibration-protocol.json"]
    telemetry = peer_pack.json["telemetry-monotonic-3room.json"]
    report = calibrate_room_group(
        telemetry["room_count"],
        telemetry["difficulties"],
        protocol=protocol,
    )
    assert report["monotonic_order_valid"] is True
    assert report["systematic_inversion"] is False
    assert report["violations"] == []
    assert report["median_ratios"]["normal_over_easy"] >= 1.25
    assert report["median_ratios"]["hard_over_normal"] >= 1.25
    assert report["tiers"]["easy"]["observed_difficulty"] == "easy"
    assert report["tiers"]["normal"]["observed_difficulty"] == "normal"
    assert report["tiers"]["hard"]["observed_difficulty"] == "hard"

    # Negative check: systematic inversion must be detected and rejected.
    inverted = copy.deepcopy(telemetry["difficulties"])
    inverted["easy"]["median_first_clear_seconds"], inverted["hard"]["median_first_clear_seconds"] = (
        inverted["hard"]["median_first_clear_seconds"],
        inverted["easy"]["median_first_clear_seconds"],
    )
    inv_report = calibrate_room_group(3, inverted, protocol=protocol)
    assert inv_report["monotonic_order_valid"] is False
    assert inv_report["systematic_inversion"] is True


def test_ch01_ac02_structural_proxy_not_sufficient_and_4puzzle_boundary(peer_pack):
    """CH01-AC02 & BB-01: 1-room hard / 2-room normal / 3-room easy all have 4 puzzles yet stay distinct."""
    p_1r_hard = extract_structural_profile(peer_pack.json["structural-1room-hard.json"])
    p_2r_normal = extract_structural_profile(peer_pack.json["structural-2room-normal.json"])
    p_3r_easy = extract_structural_profile(peer_pack.json["structural-easy.json"])
    p_3r_normal = extract_structural_profile(peer_pack.json["structural-normal.json"])
    p_3r_hard = extract_structural_profile(peer_pack.json["structural-hard.json"])

    # All three share puzzle_count == 4, yet multi-feature profile distinguishes them cleanly.
    assert p_1r_hard["puzzle_count"] == p_2r_normal["puzzle_count"] == p_3r_easy["puzzle_count"] == 4
    assert p_1r_hard["structural_predicted_difficulty"] == "hard"
    assert p_2r_normal["structural_predicted_difficulty"] == "normal"
    assert p_3r_easy["structural_predicted_difficulty"] == "easy"
    assert p_1r_hard["combination_puzzles"] > p_2r_normal["combination_puzzles"] > p_3r_easy["combination_puzzles"]
    assert p_1r_hard["max_dependency_depth"] > p_2r_normal["max_dependency_depth"] > p_3r_easy["max_dependency_depth"]

    # Within 3-room scale, complexity score strictly rises easy < normal < hard.
    assert (
        p_3r_easy["structural_complexity_score"]
        < p_3r_normal["structural_complexity_score"]
        < p_3r_hard["structural_complexity_score"]
    )

    # Structural proxy cannot override observed telemetry when they conflict.
    observed_easy_telemetry = {
        "sample_size": 15,
        "unaided_first_clear_rate": 0.52,
        "median_first_clear_seconds": 670,
        "any_hint_rate": 0.48,
        "post_full_hint_completion_rate": 0.95,
    }
    cal = calibrate_level(
        requested_difficulty="hard",
        structural_profile=p_3r_hard,
        telemetry=observed_easy_telemetry,
        evidence_source_tier="synthetic_fixture",
    )
    assert cal["requested_difficulty"] == "hard"
    assert cal["observed_difficulty"] == "normal"
    assert cal["calibrated_difficulty"] == "normal"
    assert cal["definition_hash"] == p_3r_hard["definition_hash"]
    assert cal["definition_hash_unchanged"] is True


def _adapt_peer_fixture_to_subject(fixture):
    objects = tuple(
        ObjectRuleCheck(
            object_id, fixture.get("object_names", {}).get(object_id, object_id), description,
            required_for_completion=(
                "key" in object_id and fixture.get("actual_rules", {}).get("key_required_for_door", False)
            ),
        )
        for object_id, description in fixture.get("descriptions", {}).items()
    )
    operations = fixture.get("missing_story_operation")
    hint = fixture.get("hint_target")
    tools = fixture.get("generated_tools_available")
    return SemanticAuditSubject(
        story=fixture.get("story", ""),
        objects=objects,
        visible_object_names=tuple(fixture.get("visible_object_names", ())),
        hint_targets=(hint,) if hint else (),
        unimplemented_story_operations=(operations,) if operations else (),
        **({"available_tools": frozenset(tools)} if tools is not None else {}),
    )


def test_ch01_ac03_and_bb02_ambiguity_and_semantic_mismatch_are_defects(peer_pack):
    """CH01-AC03 & BB-02: missing story operations, misleading prose, hidden hint targets -> defect, never healthy hard."""
    ambig_level = copy.deepcopy(peer_pack.json["level-ambiguous-hard.json"])
    ambig_before = copy.deepcopy(ambig_level)
    ambig_tel = peer_pack.json["telemetry-hard-ambiguous.json"]

    audit = audit_level_semantics(_adapt_peer_fixture_to_subject(ambig_level), telemetry=ambig_tel)
    assert audit["healthy"] is False
    assert audit["health_status"] == "content_or_hint_defect"
    assert audit["can_classify_as_healthy_hard"] is False
    assert audit["post_full_hint_completion_possible"] is False
    codes = {f["code"] for f in audit["findings"]}
    assert "story_operation_unavailable" in codes
    assert "hint_target_not_visible" in codes
    assert "post_full_hint_completion_too_low" in codes

    cal = calibrate_level(
        requested_difficulty="hard",
        telemetry=ambig_tel,
        semantic_audit=audit,
        definition_hash=ambig_level["definition_hash"],
    )
    assert cal["evidence_status"] == "content_or_hint_defect"
    assert cal["calibrated_difficulty"] is None
    assert cal["calibration_confidence"] == "low"
    assert cal["calibrated_difficulty_eligible"] is False
    assert ambig_level == ambig_before  # read-only, zero mutation

    mismatch_level = copy.deepcopy(peer_pack.json["level-semantic-mismatch.json"])
    mismatch_before = copy.deepcopy(mismatch_level)
    mismatch_audit = audit_level_semantics(_adapt_peer_fixture_to_subject(mismatch_level))
    assert mismatch_audit["healthy"] is False
    assert mismatch_audit["health_status"] == "content_or_hint_defect"
    assert any(f["code"] == "object_prose_conflicts_with_rule" for f in mismatch_audit["findings"])
    assert mismatch_level == mismatch_before


def test_ch01_ac04_and_bb03_cohort_separation_and_rating_exclusion(peer_pack):
    """CH01-AC04 & BB-03: author, repeat, and assisted cohorts never pollute unaided first-clear median."""
    contaminated = copy.deepcopy(peer_pack.json["telemetry-contaminated.json"])
    before = copy.deepcopy(contaminated)

    report = aggregate_cohorts(contaminated)
    assert report["calibration_source_cohort"] == "first_time_non_author_unaided"
    assert report["settlement_rating_ignored"] is True
    assert report["unaided_first_clear_summary"]["sample_size"] == 21
    assert report["unaided_first_clear_summary"]["unaided_sample_size"] == 12
    assert report["unaided_first_clear_summary"]["median_first_clear_seconds"] == 710
    assert report["unaided_first_clear_summary"]["unaided_first_clear_rate"] == 0.24
    assert report["unaided_first_clear_summary"]["any_hint_rate"] == 0.4286
    # Author (190s) and repeat (260s) must remain separated in their own cohorts.
    assert report["cohorts"]["author"]["median_first_clear_seconds"] == 190
    assert report["cohorts"]["repeat"]["median_first_clear_seconds"] == 260
    assert report["cohorts"]["assisted"]["median_first_clear_seconds"] == 930
    assert contaminated == before

    # Raw record-level test: S/A/B/C settlement_rating must not affect calibration output.
    raw_records_a = {
        "records": [
            {"is_author": False, "repeat_attempt": False, "hint_count": 0, "completed": True, "elapsed_seconds": 680, "mistakes": 2, "post_full_hint_completed": True, "settlement_rating": "S"}
            for _ in range(6)
        ] + [
            {"is_author": False, "repeat_attempt": False, "hint_count": 0, "completed": False, "elapsed_seconds": None, "mistakes": 4, "abandoned": True, "post_full_hint_completed": True, "settlement_rating": "C"}
            for _ in range(6)
        ] + [
            {"is_author": True, "repeat_attempt": False, "hint_count": 0, "completed": True, "elapsed_seconds": 95, "mistakes": 0, "settlement_rating": "S"},
            {"is_author": False, "repeat_attempt": True, "hint_count": 0, "completed": True, "elapsed_seconds": 120, "mistakes": 0, "settlement_rating": "S"},
            {"is_author": False, "repeat_attempt": False, "hint_count": 2, "completed": True, "elapsed_seconds": 900, "mistakes": 3, "settlement_rating": "B"},
        ]
    }
    raw_records_b = copy.deepcopy(raw_records_a)
    for rec in raw_records_b["records"]:
        rec["settlement_rating"] = "C"

    cal_a = calibrate_level(requested_difficulty="normal", telemetry=raw_records_a)
    cal_b = calibrate_level(requested_difficulty="normal", telemetry=raw_records_b)
    assert cal_a["observed_difficulty"] == cal_b["observed_difficulty"] == "normal"
    assert cal_a["metrics"]["median_first_clear_seconds"] == 680.0
    assert cal_a["cohort_summary"]["cohorts"]["author"]["records"] == 1
    assert cal_a["cohort_summary"]["cohorts"]["repeat"]["records"] == 1
    assert cal_a["cohort_summary"]["cohorts"]["assisted"]["records"] == 1


def test_ch01_ac06_low_confidence_and_mismatch_explicit_uncalibrated(peer_pack):
    """CH01-AC06: low sample size and >1-tier drift stay uncalibrated & blocked from calibrated leagues."""
    fixture = peer_pack.json["level-label-mismatch.json"]
    cal = calibrate_level(
        requested_difficulty=fixture["requested_difficulty"],
        structural_profile=fixture,
        telemetry={
            "sample_size": fixture["sample_size"],
            "median_first_clear_seconds": fixture["observed_median_first_clear_seconds"],
            "unaided_first_clear_rate": fixture["observed_unaided_first_clear_rate"],
            "any_hint_rate": fixture["observed_any_hint_rate"],
        },
        evidence_source_tier="synthetic_fixture",
    )
    assert cal["requested_difficulty"] == "hard"
    assert cal["observed_difficulty"] == "easy"
    assert cal["tier_mismatch"] == 2
    assert cal["calibration_confidence"] == "low"
    assert cal["evidence_status"] in {"insufficient_human_samples", "uncalibrated", "label_mismatch_exceeds_one_tier"}
    assert cal["calibrated_difficulty_eligible"] is False
    assert "待实测" in cal["display_label"]
    assert any("样本" in reason or "超过 1 档" in reason for reason in cal["explanation_reasons"])


def test_ch01_ac05_and_bb04_persistence_recalibration_reload_and_saves(tmp_path, peer_pack):
    """CH01-AC05 & BB-04: real V5Database append-only recalibration preserves definition_hash, saves, and history."""
    from backend.app.main import create_v5_app

    compiled = compile_level(make_fixture(2, "normal"), 2, "normal")
    generator = FixtureGenerator()
    generator.output = compiled.draft.model_dump()
    db_path = tmp_path / "game-v5.sqlite"
    app = create_v5_app(db_path, generation_service=generator)
    author = Actor(app).authenticate("cal_author")
    try:
        job = author.generate(2, "normal")
        lid = job["level_id"]
        assert len(generator.calls) == 1

        # 1. Initial level read shows rule-only default uncalibrated state.
        level_before = author.get(f"/levels/{lid}").json()["data"]["level"]
        assert level_before["definition_hash"] == compiled.definition_hash
        assert level_before["difficulty"] == "normal"
        assert level_before["calibration"]["evidence_status"] == "uncalibrated"
        assert level_before["calibration"]["calibration_confidence"] == "low"
        assert "待实测" in level_before["calibration"]["display_label"]

        # Create a gameplay session and a save slot before recalibration.
        sess = author.post("/sessions", {"request_id": rid(), "mode": "generated", "level_id": lid}).json()["data"]
        sid = sess["session_id"]
        st = sess["visible_state"]
        first_action = compiled.witness[0]
        st = author.action(st, first_action["tool"], first_action["arguments"]).json()["data"]["visible_state"]
        save_resp = author.post(f"/sessions/{sid}/saves", {**author.versioned(st), "name": "before-recal"})
        assert save_resp.status_code == 201
        save_id = save_resp.json()["data"]["slot"]["save_id"]

        # 2. Record initial calibration 1.0.0 and then recalibrate to 1.1.0.
        db = app.state.v5_database
        stable_fixture = peer_pack.json["level-stable-metadata.json"]
        cal_v1 = calibrate_level(
            requested_difficulty="normal",
            structural_profile=extract_structural_profile(compiled, requested_difficulty="normal"),
            telemetry={"sample_size": 15, "unaided_first_clear_rate": 0.52, "median_first_clear_seconds": 660, "any_hint_rate": 0.45, "post_full_hint_completion_rate": 0.95},
            calibration_version=stable_fixture["initial_calibration"]["version"],
            sample_window=stable_fixture["initial_calibration"]["sample_window"],
            evidence_source_tier="synthetic_fixture",
            definition_hash=compiled.definition_hash,
        )
        db.record_level_calibration(lid, cal_v1)

        cal_v2 = calibrate_level(
            requested_difficulty="normal",
            structural_profile=extract_structural_profile(compiled, requested_difficulty="normal"),
            telemetry={"sample_size": 24, "unaided_first_clear_rate": 0.48, "median_first_clear_seconds": 690, "any_hint_rate": 0.50, "post_full_hint_completion_rate": 0.96},
            calibration_version=stable_fixture["expected_after_recalibration"]["new_calibration_version"],
            sample_window="2026-12-01/2026-12-06",
            evidence_source_tier="synthetic_fixture",
            definition_hash=compiled.definition_hash,
        )
        db.record_level_calibration(lid, cal_v2)

        # 3. Reload app from disk (fresh V5Database instance) and restore save slot.
        author.client.close()
        app_reloaded = create_v5_app(db_path, generation_service=generator)
        author2 = Actor(app_reloaded).authenticate("cal_author", register=False)
        try:
            level_after = author2.get(f"/levels/{lid}").json()["data"]["level"]
            assert level_after["definition_hash"] == compiled.definition_hash
            assert level_after["difficulty"] == "normal"
            assert level_after["calibration"]["calibration_version"] == "1.1.0"
            assert level_after["calibration"]["calibration_confidence"] == "medium"

            history_resp = author2.get(f"/levels/{lid}/calibration")
            assert history_resp.status_code == 200
            cal_detail = history_resp.json()["data"]["calibration"]
            assert [h["calibration_version"] for h in cal_detail["history"]] == ["1.0.0", "1.1.0"]
            assert cal_detail["definition_hash"] == compiled.definition_hash
            assert cal_detail["requested_difficulty"] == "normal"

            # Restoring prior save still works and triggers zero model calls.
            current_st = author2.get(f"/sessions/{sid}/state").json()["data"]["visible_state"]
            restored = author2.post(f"/sessions/{sid}/saves/{save_id}/restore", author2.versioned(current_st))
            assert restored.status_code == 200
            assert len(generator.calls) == 1
        finally:
            author2.client.close()
    finally:
        author.client.close()


def test_dq01_real_9cell_matrix_and_deterministic_algorithm_cases():
    """DQ-01 & BB-01: real 9-cell V5 blueprint matrix + deterministic calibration cases."""
    report = build_full_report()
    observed_output("difficulty.json", report)
    matrix = report["real_blueprint_matrix"]
    assert len(matrix) == 9
    # Verify 1-room hard / 2-room normal / 3-room easy boundary on real V5 blueprints.
    by_cell = {(row["room_count"], row["requested_difficulty"]): row for row in matrix}
    assert by_cell[(1, "hard")]["puzzle_count"] == 4
    assert by_cell[(2, "normal")]["puzzle_count"] == 4
    assert by_cell[(3, "easy")]["puzzle_count"] == 4
    assert by_cell[(1, "hard")]["structural_predicted_difficulty"] == "hard"
    assert by_cell[(2, "normal")]["structural_predicted_difficulty"] == "normal"
    assert by_cell[(3, "easy")]["structural_predicted_difficulty"] == "easy"

    # Preserve the deterministic checks for tier agreement and excessive drift.
    ho = report["deterministic_algorithm_cases"]
    assert ho["total_cases"] == 18
    assert ho["statistical_validity"] == "none_deterministic_algorithm_check_only"
    assert ho["target_met"] is True
    assert ho["within_one_tier_rate"] >= protocol_spec()["holdout_target_within_one_tier_rate"]
    assert ho["flagged_over_one_tier_drift_count"] == 1
    for room_key in ("1_room", "2_room", "3_room"):
        assert ho["room_group_monotonicity"][room_key]["monotonic_order_valid"] is True

    # Strict data tiering: human small-sample status must remain honestly marked uncollected.
    assert report["human_small_sample"]["status"] == "not_collected_pending_human_playtest"
    assert report["human_small_sample"]["sample_size"] == 0


def test_dq02_live_recalibration_during_active_shared_challenge(tmp_path, monkeypatch, peer_pack):
    """DQ-02: A joins under v1.0.0 -> background appends v1.1.0 -> B joins under v1.1.0 -> A finishes cleanly."""
    from backend.app.main import create_v5_app
    from backend.app.storage import sharing

    clock = SimpleNamespace(ms=1800000000000)
    monkeypatch.setattr(sharing, "now_ms", lambda: clock.ms)

    compiled = compile_level(make_fixture(1, "easy"), 1, "easy")
    generator = FixtureGenerator()
    generator.output = compiled.draft.model_dump()
    app = create_v5_app(tmp_path / "game-v5.sqlite", generation_service=generator)
    author = Actor(app).authenticate("dq02_author")
    player_a = Actor(app).authenticate("dq02_player_a")
    player_b = Actor(app).authenticate("dq02_player_b")
    try:
        lid = author.generate(1, "easy")["level_id"]
        db = app.state.v5_database

        # Record v1.0.0 calibration before sharing/joining.
        cal_v1 = calibrate_level(
            requested_difficulty="easy",
            structural_profile=extract_structural_profile(compiled, requested_difficulty="easy"),
            telemetry={"sample_size": 15, "unaided_first_clear_rate": 0.76, "median_first_clear_seconds": 190, "any_hint_rate": 0.20, "post_full_hint_completion_rate": 1.0},
            calibration_version="1.0.0",
            sample_window="2026-11-01/2026-11-30",
            evidence_source_tier="synthetic_fixture",
            definition_hash=compiled.definition_hash,
        )
        db.record_level_calibration(lid, cal_v1)

        share = author.post(f"/levels/{lid}/sharing", {"published": True, "revision": 0}).json()["data"]["sharing"]
        share_id = share["share_id"]

        # Step 1: Player A joins and starts timing under v1.0.0.
        st_a = player_a.post(f"/shared-levels/{share_id}/sessions", {"request_id": rid()}).json()["data"]["visible_state"]
        assert st_a["challenge"]["calibration_snapshot"]["calibration_version"] == "1.0.0"
        assert st_a["challenge"]["calibration_snapshot"]["sample_window"] == "2026-11-01/2026-11-30"

        # Player A performs first action and saves midway.
        st_a = player_a.action(st_a, compiled.witness[0]["tool"], compiled.witness[0]["arguments"]).json()["data"]["visible_state"]
        save_a = player_a.post(f"/sessions/{st_a['session_id']}/saves", {**player_a.versioned(st_a), "name": "mid-run"})
        assert save_a.status_code == 201

        # Step 2: Background recalibration appends v1.1.0 while A is actively playing.
        clock.ms += 15000
        cal_v2 = calibrate_level(
            requested_difficulty="easy",
            structural_profile=extract_structural_profile(compiled, requested_difficulty="easy"),
            telemetry={"sample_size": 25, "unaided_first_clear_rate": 0.74, "median_first_clear_seconds": 210, "any_hint_rate": 0.22, "post_full_hint_completion_rate": 1.0},
            calibration_version="1.1.0",
            sample_window="2026-12-01/2026-12-06",
            evidence_source_tier="synthetic_fixture",
            definition_hash=compiled.definition_hash,
        )
        db.record_level_calibration(lid, cal_v2)

        # Step 3: Player B joins now and sees v1.1.0.
        shared_detail_b = player_b.get(f"/shared-levels/{share_id}").json()["data"]["shared_level"]
        assert shared_detail_b["definition_hash"] == compiled.definition_hash
        assert shared_detail_b["calibration"]["calibration_version"] == "1.1.0"
        st_b = player_b.post(f"/shared-levels/{share_id}/sessions", {"request_id": rid()}).json()["data"]["visible_state"]
        assert st_b["challenge"]["calibration_snapshot"]["calibration_version"] == "1.1.0"
        assert st_b["challenge"]["calibration_snapshot"]["sample_window"] == "2026-12-01/2026-12-06"

        # Step 4: Player A finishes remaining witness actions; timing, hash, and v1.0.0 snapshot remain untouched.
        clock.ms += 30000
        for step in compiled.witness[1:]:
            st_a = player_a.action(st_a, step["tool"], step["arguments"]).json()["data"]["visible_state"]
        assert st_a["status"] == "won"
        assert st_a["challenge"]["status"] == "finished"
        assert st_a["challenge"]["elapsed_ms"] == 45000
        assert st_a["challenge"]["calibration_snapshot"]["calibration_version"] == "1.0.0"

        # Player B also finishes under v1.1.0.
        clock.ms += 20000
        for step in compiled.witness:
            st_b = player_b.action(st_b, step["tool"], step["arguments"]).json()["data"]["visible_state"]
        assert st_b["status"] == "won"
        assert st_b["challenge"]["calibration_snapshot"]["calibration_version"] == "1.1.0"

        # Leaderboard explicitly carries both current level calibration and per-entry historical calibration version.
        board = player_a.get(f"/shared-levels/{share_id}/leaderboard").json()["data"]
        assert board["leaderboard_scope"] == "per_level_fastest_time"
        assert board["level_calibration"]["calibration_version"] == "1.1.0"
        by_user = {entry["username"]: entry for entry in board["entries"]}
        assert by_user["dq02_player_a"]["calibration_version"] == "1.0.0"
        assert by_user["dq02_player_a"]["calibration_sample_window"] == "2026-11-01/2026-11-30"
        assert by_user["dq02_player_b"]["calibration_version"] == "1.1.0"
        assert by_user["dq02_player_b"]["calibration_sample_window"] == "2026-12-01/2026-12-06"
        observed_output("difficulty-change.json", {
            "clock": "controlled_ms",
            "definition_matches": shared_detail_b["definition_hash"] == compiled.definition_hash,
            "current_version": board["level_calibration"]["calibration_version"],
            "scope": board["leaderboard_scope"],
            "entries": [
                {"state": state["status"], "elapsed_ms": by_user[name]["elapsed_ms"],
                 "snapshot": state["challenge"]["calibration_snapshot"]["calibration_version"],
                 "board_version": by_user[name]["calibration_version"],
                 "window": by_user[name]["calibration_sample_window"]}
                for state, name in ((st_a, "dq02_player_a"), (st_b, "dq02_player_b"))
            ],
        })
    finally:
        for actor in (author, player_a, player_b):
            actor.client.close()


def test_live_attempt_summary_uses_terminal_start_order_and_disjoint_cohorts():
    def attempt(aid, user, *, status="finished", elapsed=1500, hints=None, companions=None):
        return {
            "attempt_id": aid, "user_id": user, "started_ms": 1000,
            "status": status, "elapsed_ms": elapsed, "hint_count": hints,
            "companion_count": companions, "settlement_rating": "S",
        }

    rows = [
        attempt("f", "first"),
        attempt("e", "assisted"),
        attempt("d", "author", hints=1),
        attempt("c", "assisted", companions=1),
        attempt("b", "another"),
        attempt("a", "first", status="practice", elapsed=None),
    ]
    report = summarize_attempt_rows(rows, author_id="author")
    cohorts = report["cohorts"]
    assert [cohorts[key]["records"] for key in (
        "first_time_non_author_unaided", "assisted", "repeat", "author",
    )] == [2, 1, 2, 1]
    summary = report["unaided_first_clear_summary"]
    assert summary["sample_size"] == 3
    assert summary["unaided_sample_size"] == 2
    assert summary["unaided_first_clear_rate"] == 0.3333
    assert summary["any_hint_rate"] == 0.3333
    assert summary["abandon_rate"] == 0.3333
    assert summary["median_first_clear_seconds"] == 1.5
    assert report["settlement_rating_ignored"] is True


def test_live_calibration_refreshes_after_finish_and_reset_commit(tmp_path, monkeypatch):
    from contextlib import closing
    from backend.app.main import create_v5_app
    from backend.app.storage import calibration

    compiled = compile_level(make_fixture(1, "easy"), 1, "easy")
    generator = FixtureGenerator()
    generator.output = compiled.draft.model_dump()
    app = create_v5_app(tmp_path / "game-v5.sqlite", generation_service=generator)
    author = Actor(app).authenticate("live_author")
    finisher = Actor(app).authenticate("live_finisher")
    restarter = Actor(app).authenticate("live_restarter")
    try:
        lid = author.generate(1, "easy")["level_id"]
        share = author.post(f"/levels/{lid}/sharing", {"published": True, "revision": 0}).json()["data"]["sharing"]
        db = app.state.v5_database
        # Measure each post-commit resolution, including cache hits. Extraction
        # itself is deliberately skipped when the same profile was seen before.
        original_profile = calibration.resolve_structural_profile
        terminal_statuses = []

        def check_profile(level, requested, **kwargs):
            assert level["definition_hash"] == compiled.definition_hash
            assert requested == "easy"
            with closing(db.base.connect()) as probe:
                probe.execute("PRAGMA busy_timeout=0")
                probe.execute("BEGIN IMMEDIATE")
                terminal_statuses.append(sorted(row["status"] for row in probe.execute(
                    "SELECT status FROM challenge_attempts WHERE share_id=? AND status != 'active'",
                    (share["share_id"],),
                )))
                probe.rollback()
            resolved = original_profile(level, requested, **kwargs)
            assert resolved["definition_hash"] == compiled.definition_hash
            return resolved

        def unexpected_compile(*args, **kwargs):
            pytest.fail("Live refresh must reuse the compiled challenge definition")

        monkeypatch.setattr(calibration, "resolve_structural_profile", check_profile)
        monkeypatch.setattr(calibration, "compile_level", unexpected_compile)
        endpoint = f'/shared-levels/{share["share_id"]}/sessions'
        state = finisher.post(endpoint, {"request_id": rid()}).json()["data"]["visible_state"]
        for step in compiled.witness:
            state = finisher.action(state, step["tool"], step["arguments"]).json()["data"]["visible_state"]
        assert state["challenge"]["calibration_snapshot"]["calibration_version"] == "0.0.0-rule"
        joined = restarter.post(endpoint, {"request_id": rid()}).json()["data"]["visible_state"]
        assert joined["challenge"]["calibration_snapshot"]["calibration_version"] == "live-1"
        reset_url = f'/sessions/{joined["session_id"]}/reset'
        reset = restarter.post(reset_url, restarter.versioned(joined)).json()["data"]["visible_state"]
        assert reset["challenge"]["calibration_snapshot"]["calibration_version"] == "live-1"
        restarted = restarter.post(reset_url, restarter.versioned(reset)).json()["data"]["visible_state"]
        assert restarted["challenge"]["calibration_snapshot"]["calibration_version"] == "live-2"
        assert terminal_statuses == [["finished"], ["finished", "practice"], ["finished", "practice", "practice"]]
        history = author.get(f"/levels/{lid}/calibration").json()["data"]["calibration"]["history"]
        assert [(row["calibration_version"], row["sample_size"]) for row in history] == [
            ("live-1", 1), ("live-2", 2),
        ]
        assert all(row["definition_hash"] == compiled.definition_hash for row in history)

        sql = []
        connect = db.base.connect

        def trace_connect():
            connection = connect()
            connection.set_trace_callback(sql.append)
            return connection

        with monkeypatch.context() as patch:
            patch.setattr(calibration, "resolve_structural_profile", original_profile)
            patch.setattr(db.base, "connect", trace_connect)
            assert calibration.refresh_live_calibration_post_commit(
                db, share["share_id"], compiled=compiled,
            ) is None
        assert not any(statement.startswith("BEGIN IMMEDIATE") for statement in sql)
    finally:
        for actor in (author, finisher, restarter):
            actor.client.close()


def test_production_live_shared_finish_writes_calibration(tmp_path, monkeypatch):
    from backend.app.main import create_v5_app
    from backend.app.storage import sharing
    from .test_sharing import action, finish, join, publication, save

    clock = count(1_800_000_000_000, 1000)
    monkeypatch.setattr(sharing, "now_ms", lambda: next(clock))
    compiled = compile_level(make_fixture(1, "easy"), 1, "easy")
    generator = FixtureGenerator()
    generator.output = compiled.draft.model_dump()
    app = create_v5_app(tmp_path / "game-v5.sqlite", generation_service=generator)
    db = app.state.v5_database

    with ExitStack() as actors:
        addresses = count(1)

        def account(name):
            # Model distinct client addresses while leaving the registration limit active.
            player = Actor(app, client=(f"192.0.2.{next(addresses)}", 50000))
            actors.callback(player.client.close)
            return player.authenticate(name)

        author = account("cal_live_author")
        lid = author.generate(1, "easy")["level_id"]
        share = publication(author, lid)["share_id"]

        def current():
            return author.get(f"/levels/{lid}/calibration").json()["data"]["calibration"]["current"]

        author_state = finish(author, join(author, share), compiled)
        assert author_state["challenge"]["is_author"] and current()["sample_size"] == 0
        assisted = account("cal_live_assisted")
        state = join(assisted, share)
        response = assisted.post(f'/sessions/{state["session_id"]}/ai/turns',
                                 assisted.versioned(state, message="请给公开方向", hint_level=1))
        assert response.status_code == 200
        state = finish(assisted, response.json()["data"]["visible_state"], compiled)
        assisted_only = current()
        assert state["challenge"]["hint_count"] == 1
        assert assisted_only["sample_size"] == 1
        assert assisted_only["metrics"]["unaided_first_clear_rate"] == 0.0
        assert assisted_only["metrics"]["any_hint_rate"] == 1.0
        assert assisted_only["evidence_status"] == "insufficient_human_samples"

        first = account("cal_live_first")
        early = join(first, share)
        sid = early["session_id"]
        initial_challenge = early["challenge"]
        partial = action(first, early, compiled.witness[0])
        save_id, partial = save(first, partial)
        principal = first.auth["user"]
        fields = db.owned(principal, sid).rules.game_fields
        saved_game = private_game_hash(db, sid, fields)
        with db.transaction() as connection:
            stored_save = tuple(connection.execute(
                "SELECT snapshot_json,metadata_json FROM save_slots WHERE save_id=?", (save_id,),
            ).fetchone())

        won = finish(first, partial, compiled, compiled.witness[1:])
        assert won["challenge"]["calibration_snapshot"] == initial_challenge["calibration_snapshot"]
        insufficient = current()
        assert insufficient["sample_size"] == 2
        assert insufficient["metrics"]["unaided_first_clear_rate"] == 0.5
        assert insufficient["metrics"]["any_hint_rate"] == 0.5
        assert insufficient["evidence_status"] == "insufficient_human_samples"
        assert insufficient["calibrated_difficulty"] is None
        assert insufficient["calibrated_difficulty_eligible"] is False

        reset = first.post(f"/sessions/{sid}/reset", first.versioned(won))
        assert reset.status_code == 200
        repeated = finish(first, reset.json()["data"]["visible_state"], compiled)
        assert repeated["challenge"]["attempt_id"] != initial_challenge["attempt_id"]
        assert current() == insufficient

        for number in range(3, 11):
            player = account(f"cal_live_{number}")
            finish(player, join(player, share), compiled)
            snapshot = current()
            assert snapshot["sample_size"] == number
            if number < 10:
                assert snapshot["evidence_status"] == "insufficient_human_samples"
                assert snapshot["calibrated_difficulty"] is None
                assert snapshot["calibrated_difficulty_eligible"] is False

        assert snapshot["sample_size"] == 10
        assert snapshot["metrics"]["unaided_first_clear_rate"] == 0.9
        assert snapshot["metrics"]["any_hint_rate"] == 0.1
        assert snapshot["evidence_status"] == "calibrated"
        assert snapshot["calibrated_difficulty"] == "easy"
        assert snapshot["calibrated_difficulty_eligible"] is True
        assert snapshot["calibration_confidence"] == "medium"

        restored = first.post(f"/sessions/{sid}/saves/{save_id}/restore", first.versioned(repeated))
        assert restored.status_code == 200
        assert restored.json()["data"]["visible_state"]["status"] == "playing"
        assert private_game_hash(db, sid, fields) == saved_game
        with db.transaction() as connection:
            assert tuple(connection.execute(
                "SELECT snapshot_json,metadata_json FROM save_slots WHERE save_id=?", (save_id,),
            ).fetchone()) == stored_save
            payload = json.loads(connection.execute(
                "SELECT payload_json FROM level_calibrations WHERE calibration_id=?",
                (snapshot["calibration_id"],),
            ).fetchone()[0])
            cohorts = payload["cohort_summary"]["cohorts"]
            assert {key: cohorts[key]["records"] for key in ("author", "assisted", "repeat")} == {
                "author": 1, "assisted": 1, "repeat": 1,
            }
            early_snapshot = connection.execute(
                "SELECT calibration_version,sample_window FROM challenge_attempt_calibrations WHERE attempt_id=?",
                (initial_challenge["attempt_id"],),
            ).fetchone()
            assert tuple(early_snapshot) == (
                initial_challenge["calibration_snapshot"]["calibration_version"],
                initial_challenge["calibration_snapshot"]["sample_window"],
            )

        board = first.get(f"/shared-levels/{share}/leaderboard").json()["data"]
        assert board["level_calibration"] == snapshot
        level = author.get(f"/levels/{lid}").json()["data"]["level"]
        assert level["definition_hash"] == compiled.definition_hash
        assert level["difficulty"] == "easy"
        assert len(generator.calls) == 1


def test_appendix_launcher_portability_and_ui_difficulty_semantics():
    """Appendix 1 & 2: 启动新版.cmd has no hardcoded user path; UI files declare difficulty semantics & uncalibrated label."""
    launcher = (REPO_ROOT / "启动新版.cmd").read_text(encoding="utf-8")
    assert not re.search(r"[A-Za-z]:[/\\]Users[/\\]", launcher), "启动新版.cmd must not hardcode a personal user path"
    assert "CAMPUS_PYTHON" in launcher
    assert "fastapi" in launcher and "uvicorn" in launcher

    workspace_tsx = (REPO_ROOT / "frontend/src/v5/Workspace.tsx").read_text(encoding="utf-8")
    play_tsx = (REPO_ROOT / "frontend/src/v5/GeneratedPlay.tsx").read_text(encoding="utf-8")
    board_tsx = (REPO_ROOT / "frontend/src/v5/Leaderboard.tsx").read_text(encoding="utf-8")
    generation_form = (REPO_ROOT / "frontend/src/v5/GenerationForm.tsx").read_text(encoding="utf-8")
    assert "<GenerationForm" in workspace_tsx and "房间数决定探索规模" in generation_form
    assert "规则难度（待实测）" in workspace_tsx
    assert "规则难度（待实测）" in play_tsx
    assert "单关卡最快用时榜" in board_tsx


def test_high_hint_rate_never_misclassifies_hard_level_as_easy():
    """25% unaided + 75% assisted yields healthy hard; <15% unaided (10% / 0%) is flagged as anomaly."""
    def make_records(unaided_n: int, assisted_n: int) -> list[dict]:
        return [
            {
                "is_author": False,
                "repeat_attempt": False,
                "hint_count": 2,
                "completed": True,
                "elapsed_seconds": 180,
                "post_full_hint_completed": True,
                "settlement_rating": "S",
            }
            for _ in range(assisted_n)
        ] + [
            {
                "is_author": False,
                "repeat_attempt": False,
                "hint_count": 0,
                "completed": True,
                "elapsed_seconds": 950,
                "post_full_hint_completed": True,
                "settlement_rating": "A",
            }
            for _ in range(unaided_n)
        ] + [
            {
                "is_author": True,
                "repeat_attempt": False,
                "hint_count": 0,
                "completed": True,
                "elapsed_seconds": 90,
                "settlement_rating": "S",
            }
            for _ in range(5)
        ] + [
            {
                "is_author": False,
                "repeat_attempt": True,
                "hint_count": 0,
                "completed": True,
                "elapsed_seconds": 110,
                "settlement_rating": "S",
            }
            for _ in range(5)
        ]

    # 25% unaided is inside [15%, 45%) -> healthy calibrated hard (never easy)
    healthy_records = make_records(25, 75)
    cohorts = aggregate_cohorts({"records": healthy_records})
    summary = cohorts["unaided_first_clear_summary"]
    assert summary["sample_size"] == 100
    assert summary["unaided_sample_size"] == 25
    assert summary["unaided_first_clear_rate"] == 0.25
    assert summary["any_hint_rate"] == 0.75
    assert summary["median_first_clear_seconds"] == 950.0

    cal_healthy = calibrate_level(
        requested_difficulty="hard",
        room_baseline={"easy": 300.0, "normal": 600.0},
        telemetry={"records": healthy_records},
    )
    assert cal_healthy["observed_difficulty"] == "hard"
    assert cal_healthy["calibrated_difficulty"] == "hard"
    assert cal_healthy["evidence_status"] == "calibrated"
    assert cal_healthy["calibration_confidence"] == "high"

    # 10% and 0% unaided must be quarantined as extreme_low_clear_rate_anomaly, never healthy hard
    for unaided_n, assisted_n, expected_rate in ((10, 90, 0.1), (0, 100, 0.0)):
        anomaly = calibrate_level(
            requested_difficulty="hard",
            room_baseline={"easy": 300.0, "normal": 600.0},
            telemetry={"records": make_records(unaided_n, assisted_n)},
        )
        assert anomaly["evidence_status"] == "extreme_low_clear_rate_anomaly"
        assert anomaly["observed_difficulty"] is None
        assert anomaly["calibrated_difficulty"] is None
        assert anomaly["calibrated_difficulty_eligible"] is False
        assert anomaly["calibration_confidence"] == "low"
        assert anomaly["metrics"]["unaided_first_clear_rate"] == expected_rate
