"""Read-only, deterministic checks for one offline run. No target imports or execution."""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
import re
import sys

from .common import EvaluationError, PROJECT_ROOT, json_bytes, sha256, strict_json
from .reader import safe_read
from .v5 import _semantic

VERSION = "campus-offline-2"
FIXTURE = "tests/v5/fixtures/planner_fixed_inputs.json"
FIXTURE_SHA = "ff7188cd4cccd42f732c385a98b00da6c05f490f57a33d71bc78ced65f30b46f"
TESTS = {
    "V5-C1": ("test_planner_fixed.py::test_affected_nine_and_twenty_original_inputs",),
    "V5-C2": ("test_security.py::test_all_private_ids_read_write_denied_without_owner_change",),
    "V5-C3": ("test_integration.py::test_three_archives_restore_delete_reset_relogin_reopen",
              "test_integration.py::test_bad_definition_or_archive_does_not_overwrite[checksum]"),
    "DQ-01": ("test_difficulty_calibration.py::test_dq01_real_9cell_matrix_and_deterministic_algorithm_cases",
              "test_calibration_batch.py::test_blind_batch_same_rooms_and_null_hint_outcome",
              "test_calibration_batch.py::test_cross_batch_counts_and_snapshot_use_same_first_attempts"),
    "DQ-02": ("test_difficulty_calibration.py::test_dq02_live_recalibration_during_active_shared_challenge",),
    "SHARE": ("test_sharing.py::test_continuous_clock_reopen_and_duplicate_final_action_only_one_score",
              "test_sharing.py::test_best_per_account_author_flag_and_tied_times_have_stable_order"),
    "RECOVERY": ("test_sharing.py::test_existing_v5_backup_and_migration_are_idempotent_preserve_old_json",),
    "K1-K6": ("test_evaluation.py::test_independent_k1_k6_four_states_no_false_pass",),
}
K_STATES = ("PASS", "FAIL", "INSUFFICIENT_EVIDENCE", "FAIL", "INSUFFICIENT_EVIDENCE",
            "NOT_APPLICABLE", "INSUFFICIENT_EVIDENCE")
NODES = ["tests/v5/" + test for tests in TESTS.values() for test in tests]
ARTIFACTS = ("pytest.txt", "C1-admission-affected.json", "C2-observations.json",
             "C3-moments.json", "C3-bad-checksum.json", "difficulty.json", "calibration-cases.json",
             "sharing-results.json", "difficulty-change.json", "batch-calibration.json", "batch-repeats.json")
INCOMPLETE = "INSUFFICIENT_EVIDENCE"
FORMAT = ("-B", "-m", "pytest", "-p", "no:cacheprovider", "-vv", "--no-header",
          "--color=no", "--tb=short", "-o", "console_output_style=classic", "--durations=8")
# These inputs are the allowlist for a fresh runtime directory. Browser
# interactions have their own checks. Hash binary art without text conversion.
PATTERNS = (
    "backend/**/*.py", "backend/requirements*.txt", "backend/requirements.in",
    "contracts/**/*.py", "contracts/**/*.json", "contracts/**/*.md",
    "tests/__init__.py", "tests/api/**/*.py", "tests/api/fixtures/**/*.json",
    "tests/v5/**/*.py", "tests/v5/fixtures/**/*.json", "scripts/*.py",
    "frontend/src/**/*.ts", "frontend/src/**/*.tsx", "frontend/src/**/*.json",
    "frontend/src/**/*.css", "frontend/package*.json", "frontend/vite.config.ts",
    "frontend/public/**/*.jpg", "frontend/public/**/*.webp", "frontend/public/**/*.html",
    "frontend/index.html", "frontend/tsconfig.json",
    "evaluation/*.py", "evaluation/schemas/*.json", "evaluation/v5/**/*.json",
    "evaluation/trusted/root-config.json", "experiments/v5/*.py", "启动新版.cmd",
)


def source_map(root=PROJECT_ROOT):
    """Reproducible for Git LF blobs and Windows checkouts, excluding outputs and secrets."""
    paths = {p.relative_to(root).as_posix() for pattern in PATTERNS for p in root.glob(pattern)
             if p.is_file() and "__pycache__" not in p.parts}
    result = {}
    for name in sorted(paths):
        path = root / name
        if path.is_symlink() or path.resolve() != path.absolute():
            raise ValueError("SOURCE_LINK:" + name)
        data = path.read_bytes()
        result[name] = sha256(data if path.suffix in {".jpg", ".webp"} else data.replace(b"\r\n", b"\n"))
    if result.get(FIXTURE) != FIXTURE_SHA or not all(node.split("::")[0] in result for node in NODES):
        raise ValueError("REQUIRED_TEST_INPUT_MISSING_OR_CHANGED")
    return result


def command(full):
    return ["python", *FORMAT, *(["tests/api", "tests/v5"] if full else NODES)]


def _claim(key, records):
    """Inspect values, including failures that a misleading summary could hide."""
    failures, gaps = [], []
    if key.startswith("V5-"):
        if key == "V5-C1":
            checks = records[ARTIFACTS[1]]
            if checks.get("frozen_input_file_sha256") != FIXTURE_SHA:
                gaps.append("INPUT_BINDING")
            expected = {r["case_id"]: r for r in strict_json((PROJECT_ROOT / FIXTURE).read_bytes())
                        if r["category"] != "limit"}
            all_rows = checks["admissions"] + checks["rejections"]
            if len(all_rows) != len(expected) or {r["case_id"] for r in all_rows} != set(expected):
                gaps.append("FIXED_CASE_SET")
            for row in all_rows:
                original = expected[row["case_id"]]
                raw = json.dumps(original["raw"], ensure_ascii=False, sort_keys=True, separators=(",", ":"))
                if row["input_sha256"] != sha256(raw.encode()):
                    gaps.append("CASE_INPUT_CHANGED")
                if original["category"] == "good":
                    if (row.get("room_count"), row.get("difficulty")) != (original["room_count"], original["difficulty"]):
                        gaps.append("CASE_MAPPING")
                elif row.get("category") != {"semantics": "semantic"}.get(original["category"], original["category"]):
                    gaps.append("REJECTION_MAPPING")
                elif row.get("error_code") != "ADMISSION_REJECTED":
                    failures.append("UNEXPECTED_REJECTION_REASON")
        elif key == "V5-C2":
            checks = records[ARTIFACTS[2]]
            if Counter(row["operation"] for row in checks["requests"]) != Counter(
                    read=4, actions=1, reset=1, saves=1, restore=1, delete=1, create_session=1, **{"ai/turns": 1}):
                gaps.append("REQUEST_SET")
        else:
            checks = {**records[ARTIFACTS[3]], "bad_saves": [records[ARTIFACTS[4]]]}
            if any(row["http_status"] != 200 for row in checks["restores"]):
                failures.append("RESTORE_HTTP_STATUS")
            if checks["bad_saves"][0]["http_status"] != 409:
                failures.append("CHECKSUM_HTTP_STATUS")
            if checks["bad_saves"][0]["case_id"] != "checksum":
                gaps.append("BAD_SAVE_CASE")
        negative, missing = _semantic(key, {"checks": checks})
        failures.extend(negative)
        gaps.extend(missing)
    elif key == "DQ-01":
        report = records["difficulty.json"]
        cells, cases = report["real_blueprint_matrix"], report["deterministic_algorithm_cases"]
        expected = {(r, d) for r in (1, 2, 3) for d in ("easy", "normal", "hard")}
        if len(cells) != 9 or {(c["room_count"], c["requested_difficulty"]) for c in cells} != expected:
            gaps.append("MATRIX_INCOMPLETE")
        if any(c["requested_difficulty"] != c["structural_predicted_difficulty"] for c in cells):
            failures.append("STRUCTURAL_MATRIX_MISMATCH")
        if len(cases["cases"]) != 18 or cases["total_cases"] != 18:
            gaps.append("CASE_COUNT")
        tiers = {"easy": 0, "normal": 1, "hard": 2}
        trials = cases["cases"]
        distances = [abs(tiers[r["structural_predicted_difficulty"]] - tiers[r["observed_difficulty"]])
                     for r in trials]
        near = sum(distance <= 1 for distance in distances)
        if (len({r["id"] for r in trials}) != 18 or near < 18 * .85
                or near != cases["within_one_tier_count"] or distances.count(0) != cases["exact_match_count"]
                or sum(r["evidence_status"] == "label_mismatch_exceeds_one_tier" for r in trials) != 1
                or cases["pre_registered_target_rate"] != .85):
            failures.append("CASE_RESULTS_DISAGREE")
        if not (cases["target_met"] is True and cases["flagged_over_one_tier_drift_count"] == 1
                and all(cases["room_group_monotonicity"][f"{i}_room"]["monotonic_order_valid"] is True
                        for i in (1, 2, 3))):
            failures.append("DRIFT_OR_ORDERING")
        if report["human_small_sample"]["sample_size"] != 0:
            gaps.append("HUMAN_DATA_OUT_OF_SCOPE")
        calibration = {
            "2-easy": ("high", {"normal": 400.0}), "2-normal": ("high", {"easy": 200.0}),
            "2-hard": ("high", {"easy": 200.0, "normal": 400.0}),
            "3-hard": ("medium", {}),
        }
        batch = records["batch-calibration.json"]
        if set(batch) != set(calibration):
            gaps.append("BATCH_SET")
        elif any(row["sample_size"] != 100 or
                 (row["calibration_confidence"], row["room_baseline_seconds"]) != calibration[k]
                 for k, row in batch.items()):
            failures.append("SAME_ROOM_BASELINES")
        if records["batch-repeats.json"] != {"easy": [3, 13], "normal": [1, 15]}:
            failures.append("BATCH_REPEATS")
    elif key == "DQ-02":
        actual = records["difficulty-change.json"]
        if actual["clock"] != "controlled_ms" or actual["scope"] != "per_level_fastest_time":
            gaps.append("CALIBRATION_SCOPE")
        if actual["definition_matches"] is not True or actual["current_version"] != "1.1.0":
            failures.append("LEVEL_CALIBRATION_MISMATCH")
        if actual["entries"] != [
            {"state": "won", "elapsed_ms": 45000, "snapshot": "1.0.0",
             "board_version": "1.0.0", "window": "2026-11-01/2026-11-30"},
            {"state": "won", "elapsed_ms": 50000, "snapshot": "1.1.0",
             "board_version": "1.1.0", "window": "2026-12-01/2026-12-06"},
        ]:
            failures.append("HISTORICAL_SNAPSHOT_OR_CLOCK")
    elif key in ("SHARE", "RECOVERY"):
        expectations = {
            "SHARE": ("continuous-time-reopen-replay", {"elapsed_ms": 123456, "scores": 1}),
            "RECOVERY": ("migration-recovery-copy", {
                "existing_target_rejected": True, "sessions_match_backup": True,
                "generated_save_matches_backup": True, "classic_save_matches_backup": True,
                "generated_save_loads_after_upgrade": True, "classic_save_loads_after_upgrade": True,
                "shared_level_count_after_upgrade": 0}),
        }
        cases = [expectations[key]]
        if key == "SHARE":
            cases.append(("rank-best", {"tied_ms": [10000, 10000, 10000], "faster_ms": 5000,
                          "after_slower_ms": 5000, "author": True, "rank": 1, "players": 3}))
        for case, expected in cases:
            matches = [r for r in records["sharing-results.json"] if r["case"] == case]
            if len(matches) != 1 or json_bytes(matches[0]["expected"]) != json_bytes(expected):
                gaps.append("SHARING_CASE_BINDING")
            elif json_bytes(matches[0]["actual"]) != json_bytes(expected):
                failures.append("SHARING_OBSERVATION_MISMATCH")
    elif key == "K1-K6":
        matrix = records["calibration-cases.json"]
        if not isinstance(matrix, list) or len(matrix) != len(K_STATES):
            gaps.append("K_MATRIX_INCOMPLETE")
        else:
            for i, row in enumerate(matrix):
                if row["index"] != i or row["expected"] != K_STATES[i]:
                    gaps.append("K_CASE_BINDING")
                elif row["observed"] != K_STATES[i] or row["paid"] is not False:
                    failures.append("K_RESULT_MISMATCH")
    return sorted(set(failures)), sorted(set(gaps))


def _assess(root, raw):
    run = strict_json(raw)
    sources = source_map()
    if (run["contract"] != VERSION or run["sources"] != sources
            or sha256(json_bytes(sources)) != run["after_sha256"]
            or run["mode"] not in ("full", "focused")
            or run["command"] != command(run["mode"] == "full")
            or run["operator"] != "automated-local" or run["provider"] != "mock"
            or run["workspace"] != "temporary-source-copy" or run["source_copy_verified"] is not True
            or type(run["exit_code"]) is not int):
        raise ValueError("UNBOUND_RUN")
    if set(run["artifacts"]) != set(ARTIFACTS):
        raise ValueError("ARTIFACT_SET")
    records = {}
    for path in ARTIFACTS:
        content = safe_read(root, path, limit=4_000_000)
        if sha256(content) != run["artifacts"][path]:
            raise ValueError("ARTIFACT_CHANGED")
        records[path] = strict_json(content) if path.endswith(".json") else content.decode()
    log = records["pytest.txt"].splitlines()
    if not log or log[0] != " ".join(run["command"]) or log[-1] != f"exit={run['exit_code']}":
        raise ValueError("LOG_BINDING")
    results = {}
    for key, tests in TESTS.items():
        failures, gaps = _claim(key, records)
        matched = []
        for test in tests:
            nodes = ([test + f"[{i}-{state}]" for i, state in enumerate(K_STATES)]
                     if key == "K1-K6" else [test])
            for node in nodes:
                prefix = "tests/v5/" + node
                lines = [(i, line.split()[-1]) for i, line in enumerate(log, 1)
                         if line.startswith(prefix + " ") and line.split()[0] == prefix]
                if len(lines) != 1:
                    gaps.append("MISSING_OR_DUPLICATE_TEST")
                    continue
                line, outcome = lines[0]
                matched.append(line)
                if outcome in ("FAILED", "ERROR"):
                    failures.append("TEST_FAILED")
                elif outcome != "PASSED":
                    gaps.append("TEST_NOT_PASSED")
        results[key] = {"status": "FAIL" if failures else INCOMPLETE if gaps else "PASS",
                        "reasons": sorted(set(failures + gaps)), "log_lines": matched}
    if safe_read(root, "run.json") != raw:
        raise ValueError("RUN_CHANGED")
    states = [r["status"] for r in results.values()]
    status = "FAIL" if "FAIL" in states or run["exit_code"] else INCOMPLETE if INCOMPLETE in states else "PASS"
    return {"status": status, "checks": results, "source_count": len(sources)}


def assess(root, expected=None):
    """Require a pin from outside the submitted files. It is not a signature or human approval."""
    try:
        raw = safe_read(root, "run.json")
        if not expected:
            raise ValueError("EXPECTED_DIGEST_REQUIRED")
        if sha256(raw) != expected:
            raise ValueError("REGISTRATION_DIGEST_MISMATCH")
        result = _assess(root, raw)
        result.update(registry_sha256=sha256(raw), digest_checked=True)
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, EvaluationError) as exc:
        code = getattr(exc, "code", str(exc))
        result = {"status": INCOMPLETE, "reason": code if re.fullmatch("[A-Z_]+", code) else "INVALID_OR_INCOMPLETE_INPUT"}
    result.update(contract=VERSION, scope="Named offline observations only", human_signoff=None,
                  real_model_calls=0, release_approval=False)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--expected-sha256", help="Trusted external digest for this run (missing -> insufficient evidence)")
    args = parser.parse_args()
    result = assess(args.directory.resolve(), args.expected_sha256)
    sys.stdout.buffer.write(json_bytes(result))
    return {"PASS": 0, "FAIL": 1, INCOMPLETE: 2}[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
