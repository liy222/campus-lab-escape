#!/usr/bin/env python3
"""Offline DQ-01 evaluator: real 9-cell V5 blueprint matrix + independent synthetic holdout set.

Strictly separates evidence tiers:
  1. real_blueprint_matrix  (real V5 select_blueprint + compile_level, 0 AI calls)
  2. synthetic_holdout      (independent synthetic holdout records, frozen thresholds v1.0.0)
  3. human_small_sample     (explicitly reported as not_collected_pending_human_playtest)
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.app.domain.blueprints import CONTENT_VERSION, DEVICES, assemble_draft, select_blueprint
from backend.app.domain.difficulty_calibration import (
    CALIBRATION_ALGORITHM_VERSION,
    DIFFICULTY_TIERS,
    HOLDOUT_TARGET_WITHIN_ONE_TIER_RATE,
    PRIMARY_METRICS,
    THRESHOLD_VERSION,
    TIER_INDEX,
    calibrate_level,
    calibrate_room_group,
    extract_structural_profile,
    protocol_spec,
)
from backend.app.domain.generated import compile_level


def _build_blueprint_content(blueprint) -> dict[str, Any]:
    """Deterministic valid slot text/parameters for real blueprint compilation (no AI call)."""
    count = len(blueprint.puzzles)
    if blueprint.family == "position_v1":
        params: dict[str, Any] = {
            "digits": ["4", "8", "1", "6"],
            "positions": [2, 4, 1, 3],
        }
        if count >= 3:
            params["devices"] = list(DEVICES)
    else:
        params = {
            "code_symbols": ["B", "D", "A", "C"],
            "digit_map": {"A": "3", "B": "7", "C": "5", "D": "9"},
        }
        if count >= 3:
            params["sequence_symbols"] = ["F", "H", "E", "G"]
            params["device_map"] = {"E": "device_a", "F": "device_b", "G": "device_c", "H": "device_d"}
    if count >= 5:
        params["extra_digits"] = ["2", "9", "5", "1"]
    if count >= 6:
        params["extra_devices"] = ["device_c", "device_a", "device_d", "device_b"]

    rooms = {
        rid: {"name": f"实验区域{idx + 1}", "description": f"第 {idx + 1} 间安静的校园实验室。"}
        for idx, rid in enumerate(blueprint.room_ids)
    }
    objects = {
        obj.object_id: {
            "name": f"物件{idx + 1}",
            "description": "一张记录清晰且可查验的校园实验器材或记录。",
        }
        for idx, obj in enumerate(blueprint.objects)
    }
    return {
        "content_version": CONTENT_VERSION,
        "blueprint_id": blueprint.blueprint_id,
        "title": f"{blueprint.room_count}房{blueprint.difficulty}结构样本",
        "story": "沿实验记录核对线索并依次解锁校园实验室通道。",
        "rooms": rooms,
        "objects": objects,
        "parameters": params,
    }


def evaluate_real_blueprint_matrix() -> list[dict[str, Any]]:
    """Compile all 9 real V5 blueprint cells (1-3 rooms x easy/normal/hard)."""
    rows: list[dict[str, Any]] = []
    for room_count in (1, 2, 3):
        for difficulty in DIFFICULTY_TIERS:
            blueprint = select_blueprint(room_count, difficulty, seed=0)
            draft_dict = assemble_draft(blueprint, _build_blueprint_content(blueprint))
            compiled = compile_level(draft_dict, room_count, difficulty)
            profile = extract_structural_profile(compiled, requested_difficulty=difficulty)
            rows.append(
                {
                    "blueprint_id": blueprint.blueprint_id,
                    "room_count": room_count,
                    "requested_difficulty": difficulty,
                    "structural_predicted_difficulty": profile["structural_predicted_difficulty"],
                    "structural_complexity_score": profile["structural_complexity_score"],
                    "puzzle_count": profile["puzzle_count"],
                    "combination_puzzles": profile["combination_puzzles"],
                    "max_dependency_depth": profile["max_dependency_depth"],
                    "cross_room_dependencies": profile["cross_room_dependencies"],
                    "minimal_required_actions": profile["minimal_required_actions"],
                    "distinct_mechanisms": profile["distinct_mechanisms"],
                    "critical_ambiguities": profile["critical_ambiguities"],
                    "definition_hash": compiled.definition_hash,
                }
            )
    return rows


# Independent synthetic holdout set (never used to choose v1.0.0 thresholds).
# Covers 1/2/3 rooms across easy/normal/hard (2 independent levels per cell = 18 levels).
SYNTHETIC_HOLDOUT_CASES: list[dict[str, Any]] = [
    # 1-room holdout (6 cases)
    {"id": "HO-R1-E1", "room_count": 1, "requested_difficulty": "easy", "puzzle_count": 2, "combination_puzzles": 0, "max_dependency_depth": 1, "cross_room_dependencies": 0, "minimal_required_actions": 8, "distinct_mechanisms": 2, "telemetry": {"sample_size": 18, "unaided_first_clear_rate": 0.83, "median_first_clear_seconds": 180, "p75_first_clear_seconds": 245, "any_hint_rate": 0.17, "median_mistakes": 0.5, "abandon_rate": 0.0, "post_full_hint_completion_rate": 1.0, "subjective_difficulty": 1.8}},
    {"id": "HO-R1-E2", "room_count": 1, "requested_difficulty": "easy", "puzzle_count": 2, "combination_puzzles": 0, "max_dependency_depth": 1, "cross_room_dependencies": 0, "minimal_required_actions": 9, "distinct_mechanisms": 2, "telemetry": {"sample_size": 16, "unaided_first_clear_rate": 0.75, "median_first_clear_seconds": 205, "p75_first_clear_seconds": 270, "any_hint_rate": 0.25, "median_mistakes": 1.0, "abandon_rate": 0.0, "post_full_hint_completion_rate": 1.0, "subjective_difficulty": 2.1}},
    {"id": "HO-R1-N1", "room_count": 1, "requested_difficulty": "normal", "puzzle_count": 3, "combination_puzzles": 1, "max_dependency_depth": 2, "cross_room_dependencies": 0, "minimal_required_actions": 12, "distinct_mechanisms": 3, "telemetry": {"sample_size": 18, "unaided_first_clear_rate": 0.56, "median_first_clear_seconds": 300, "p75_first_clear_seconds": 410, "any_hint_rate": 0.44, "median_mistakes": 2.0, "abandon_rate": 0.06, "post_full_hint_completion_rate": 0.94, "subjective_difficulty": 3.0}},
    {"id": "HO-R1-N2", "room_count": 1, "requested_difficulty": "normal", "puzzle_count": 3, "combination_puzzles": 1, "max_dependency_depth": 2, "cross_room_dependencies": 0, "minimal_required_actions": 13, "distinct_mechanisms": 3, "telemetry": {"sample_size": 15, "unaided_first_clear_rate": 0.47, "median_first_clear_seconds": 340, "p75_first_clear_seconds": 465, "any_hint_rate": 0.53, "median_mistakes": 2.5, "abandon_rate": 0.07, "post_full_hint_completion_rate": 0.93, "subjective_difficulty": 3.3}},
    {"id": "HO-R1-H1", "room_count": 1, "requested_difficulty": "hard", "puzzle_count": 4, "combination_puzzles": 2, "max_dependency_depth": 3, "cross_room_dependencies": 0, "minimal_required_actions": 17, "distinct_mechanisms": 4, "telemetry": {"sample_size": 20, "unaided_first_clear_rate": 0.30, "median_first_clear_seconds": 480, "p75_first_clear_seconds": 660, "any_hint_rate": 0.70, "median_mistakes": 4.0, "abandon_rate": 0.10, "post_full_hint_completion_rate": 0.90, "subjective_difficulty": 4.2}},
    {"id": "HO-R1-H2", "room_count": 1, "requested_difficulty": "hard", "puzzle_count": 4, "combination_puzzles": 2, "max_dependency_depth": 3, "cross_room_dependencies": 0, "minimal_required_actions": 18, "distinct_mechanisms": 4, "telemetry": {"sample_size": 16, "unaided_first_clear_rate": 0.44, "median_first_clear_seconds": 430, "p75_first_clear_seconds": 590, "any_hint_rate": 0.56, "median_mistakes": 3.0, "abandon_rate": 0.06, "post_full_hint_completion_rate": 0.94, "subjective_difficulty": 3.8}},
    # 2-room holdout (6 cases)
    {"id": "HO-R2-E1", "room_count": 2, "requested_difficulty": "easy", "puzzle_count": 3, "combination_puzzles": 0, "max_dependency_depth": 1, "cross_room_dependencies": 1, "minimal_required_actions": 13, "distinct_mechanisms": 3, "telemetry": {"sample_size": 18, "unaided_first_clear_rate": 0.78, "median_first_clear_seconds": 290, "p75_first_clear_seconds": 395, "any_hint_rate": 0.22, "median_mistakes": 1.0, "abandon_rate": 0.0, "post_full_hint_completion_rate": 1.0, "subjective_difficulty": 2.0}},
    {"id": "HO-R2-E2", "room_count": 2, "requested_difficulty": "easy", "puzzle_count": 3, "combination_puzzles": 0, "max_dependency_depth": 1, "cross_room_dependencies": 1, "minimal_required_actions": 14, "distinct_mechanisms": 3, "telemetry": {"sample_size": 14, "unaided_first_clear_rate": 0.64, "median_first_clear_seconds": 350, "p75_first_clear_seconds": 470, "any_hint_rate": 0.36, "median_mistakes": 1.5, "abandon_rate": 0.07, "post_full_hint_completion_rate": 0.93, "subjective_difficulty": 2.6}},
    {"id": "HO-R2-N1", "room_count": 2, "requested_difficulty": "normal", "puzzle_count": 4, "combination_puzzles": 1, "max_dependency_depth": 2, "cross_room_dependencies": 1, "minimal_required_actions": 20, "distinct_mechanisms": 4, "telemetry": {"sample_size": 20, "unaided_first_clear_rate": 0.50, "median_first_clear_seconds": 470, "p75_first_clear_seconds": 640, "any_hint_rate": 0.50, "median_mistakes": 2.0, "abandon_rate": 0.05, "post_full_hint_completion_rate": 0.95, "subjective_difficulty": 3.1}},
    {"id": "HO-R2-N2", "room_count": 2, "requested_difficulty": "normal", "puzzle_count": 4, "combination_puzzles": 1, "max_dependency_depth": 2, "cross_room_dependencies": 1, "minimal_required_actions": 21, "distinct_mechanisms": 4, "telemetry": {"sample_size": 16, "unaided_first_clear_rate": 0.56, "median_first_clear_seconds": 455, "p75_first_clear_seconds": 620, "any_hint_rate": 0.44, "median_mistakes": 2.0, "abandon_rate": 0.06, "post_full_hint_completion_rate": 0.94, "subjective_difficulty": 3.0}},
    {"id": "HO-R2-H1", "room_count": 2, "requested_difficulty": "hard", "puzzle_count": 5, "combination_puzzles": 2, "max_dependency_depth": 3, "cross_room_dependencies": 1, "minimal_required_actions": 26, "distinct_mechanisms": 4, "telemetry": {"sample_size": 20, "unaided_first_clear_rate": 0.25, "median_first_clear_seconds": 710, "p75_first_clear_seconds": 960, "any_hint_rate": 0.75, "median_mistakes": 4.0, "abandon_rate": 0.15, "post_full_hint_completion_rate": 0.90, "subjective_difficulty": 4.4}},
    {"id": "HO-R2-H2", "room_count": 2, "requested_difficulty": "hard", "puzzle_count": 5, "combination_puzzles": 2, "max_dependency_depth": 3, "cross_room_dependencies": 1, "minimal_required_actions": 25, "distinct_mechanisms": 4, "telemetry": {"sample_size": 15, "unaided_first_clear_rate": 0.33, "median_first_clear_seconds": 670, "p75_first_clear_seconds": 910, "any_hint_rate": 0.67, "median_mistakes": 3.5, "abandon_rate": 0.13, "post_full_hint_completion_rate": 0.87, "subjective_difficulty": 4.1}},
    # 3-room holdout (6 cases; includes 1 intentional >1-tier drift case to test honest detection)
    {"id": "HO-R3-E1", "room_count": 3, "requested_difficulty": "easy", "puzzle_count": 4, "combination_puzzles": 0, "max_dependency_depth": 1, "cross_room_dependencies": 1, "minimal_required_actions": 19, "distinct_mechanisms": 3, "telemetry": {"sample_size": 20, "unaided_first_clear_rate": 0.75, "median_first_clear_seconds": 430, "p75_first_clear_seconds": 590, "any_hint_rate": 0.25, "median_mistakes": 1.0, "abandon_rate": 0.0, "post_full_hint_completion_rate": 1.0, "subjective_difficulty": 2.1}},
    {"id": "HO-R3-E2", "room_count": 3, "requested_difficulty": "easy", "puzzle_count": 4, "combination_puzzles": 0, "max_dependency_depth": 1, "cross_room_dependencies": 1, "minimal_required_actions": 20, "distinct_mechanisms": 3, "telemetry": {"sample_size": 18, "unaided_first_clear_rate": 0.72, "median_first_clear_seconds": 445, "p75_first_clear_seconds": 615, "any_hint_rate": 0.28, "median_mistakes": 1.0, "abandon_rate": 0.06, "post_full_hint_completion_rate": 0.94, "subjective_difficulty": 2.2}},
    {"id": "HO-R3-N1", "room_count": 3, "requested_difficulty": "normal", "puzzle_count": 5, "combination_puzzles": 1, "max_dependency_depth": 2, "cross_room_dependencies": 1, "minimal_required_actions": 25, "distinct_mechanisms": 4, "telemetry": {"sample_size": 20, "unaided_first_clear_rate": 0.50, "median_first_clear_seconds": 680, "p75_first_clear_seconds": 940, "any_hint_rate": 0.50, "median_mistakes": 2.0, "abandon_rate": 0.05, "post_full_hint_completion_rate": 0.95, "subjective_difficulty": 3.2}},
    {"id": "HO-R3-N2", "room_count": 3, "requested_difficulty": "normal", "puzzle_count": 5, "combination_puzzles": 1, "max_dependency_depth": 2, "cross_room_dependencies": 1, "minimal_required_actions": 26, "distinct_mechanisms": 4, "telemetry": {"sample_size": 16, "unaided_first_clear_rate": 0.44, "median_first_clear_seconds": 720, "p75_first_clear_seconds": 980, "any_hint_rate": 0.56, "median_mistakes": 2.5, "abandon_rate": 0.06, "post_full_hint_completion_rate": 0.94, "subjective_difficulty": 3.4}},
    {"id": "HO-R3-H1", "room_count": 3, "requested_difficulty": "hard", "puzzle_count": 6, "combination_puzzles": 2, "max_dependency_depth": 3, "cross_room_dependencies": 1, "minimal_required_actions": 33, "distinct_mechanisms": 4, "telemetry": {"sample_size": 20, "unaided_first_clear_rate": 0.25, "median_first_clear_seconds": 1050, "p75_first_clear_seconds": 1460, "any_hint_rate": 0.75, "median_mistakes": 4.0, "abandon_rate": 0.15, "post_full_hint_completion_rate": 0.90, "subjective_difficulty": 4.5}},
    {"id": "HO-R3-H2-DRIFT", "room_count": 3, "requested_difficulty": "hard", "puzzle_count": 6, "combination_puzzles": 2, "max_dependency_depth": 3, "cross_room_dependencies": 1, "minimal_required_actions": 31, "distinct_mechanisms": 4, "telemetry": {"sample_size": 16, "unaided_first_clear_rate": 0.75, "median_first_clear_seconds": 460, "p75_first_clear_seconds": 620, "any_hint_rate": 0.25, "median_mistakes": 1.0, "abandon_rate": 0.0, "post_full_hint_completion_rate": 1.0, "subjective_difficulty": 2.1}},
]


def evaluate_synthetic_holdout() -> dict[str, Any]:
    """Run frozen v1.0.0 calibration protocol on independent synthetic holdout cases."""
    proto = protocol_spec()
    # Compute per-room baseline medians from easy/normal holdout averages for relative ratio checks
    room_baselines: dict[int, dict[str, float]] = {}
    room_group_reports: dict[str, dict[str, Any]] = {}
    for room_count in (1, 2, 3):
        tier_stats: dict[str, dict[str, Any]] = {}
        for tier in DIFFICULTY_TIERS:
            subset = [
                c["telemetry"]
                for c in SYNTHETIC_HOLDOUT_CASES
                if c["room_count"] == room_count
                and c["requested_difficulty"] == tier
                and not c["id"].endswith("DRIFT")
            ]
            agg: dict[str, Any] = {"sample_size": sum(int(s["sample_size"]) for s in subset)}
            for metric in (*PRIMARY_METRICS, "subjective_difficulty"):
                vals = [float(s[metric]) for s in subset if s.get(metric) is not None]
                agg[metric] = round(sum(vals) / len(vals), 3) if vals else None
            tier_stats[tier] = agg
        room_baselines[room_count] = {
            "easy": float(tier_stats["easy"]["median_first_clear_seconds"]),
            "normal": float(tier_stats["normal"]["median_first_clear_seconds"]),
        }
        room_group_reports[f"{room_count}_room"] = calibrate_room_group(
            room_count,
            tier_stats,
            protocol=proto,
            calibration_version=CALIBRATION_ALGORITHM_VERSION,
            threshold_version=THRESHOLD_VERSION,
        )

    case_results: list[dict[str, Any]] = []
    within_one_tier = 0
    exact_match = 0
    flagged_drift = 0
    for item in SYNTHETIC_HOLDOUT_CASES:
        profile = extract_structural_profile(item, requested_difficulty=item["requested_difficulty"])
        cal = calibrate_level(
            requested_difficulty=item["requested_difficulty"],
            structural_profile=profile,
            telemetry=item["telemetry"],
            room_baseline=room_baselines[item["room_count"]],
            protocol=proto,
            calibration_version=CALIBRATION_ALGORITHM_VERSION,
            threshold_version=THRESHOLD_VERSION,
            sample_window="synthetic-holdout-2026-12",
            evidence_source_tier="synthetic_holdout",
        )
        predicted = profile["structural_predicted_difficulty"]
        observed = cal["observed_difficulty"]
        diff_tiers = abs(TIER_INDEX[predicted] - TIER_INDEX[observed]) if observed else 99
        if diff_tiers <= 1:
            within_one_tier += 1
        if diff_tiers == 0:
            exact_match += 1
        if cal["evidence_status"] == "label_mismatch_exceeds_one_tier":
            flagged_drift += 1
        case_results.append(
            {
                "id": item["id"],
                "room_count": item["room_count"],
                "requested_difficulty": item["requested_difficulty"],
                "structural_predicted_difficulty": predicted,
                "observed_difficulty": observed,
                "calibrated_difficulty": cal["calibrated_difficulty"],
                "calibration_confidence": cal["calibration_confidence"],
                "evidence_status": cal["evidence_status"],
                "calibrated_difficulty_eligible": cal["calibrated_difficulty_eligible"],
                "tier_error": diff_tiers,
                "metrics": cal["metrics"],
                "subjective_difficulty": cal["subjective_difficulty"],
            }
        )

    total = len(case_results)
    within_rate = round(within_one_tier / total, 4)
    exact_rate = round(exact_match / total, 4)
    return {
        "evidence_source_tier": "synthetic_holdout",
        "disclaimer": "合成留出集仅用于验证冻结阈值 v1.0.0 与校准算法逻辑，不代表真人游玩实测结论。",
        "total_holdout_cases": total,
        "exact_match_count": exact_match,
        "exact_match_rate": exact_rate,
        "within_one_tier_count": within_one_tier,
        "within_one_tier_rate": within_rate,
        "pre_registered_target_rate": HOLDOUT_TARGET_WITHIN_ONE_TIER_RATE,
        "target_met": within_rate >= HOLDOUT_TARGET_WITHIN_ONE_TIER_RATE,
        "flagged_over_one_tier_drift_count": flagged_drift,
        "room_group_monotonicity": room_group_reports,
        "cases": case_results,
    }


def build_full_report() -> dict[str, Any]:
    return {
        "schema_version": "1.0.0",
        "protocol": protocol_spec(),
        "data_tiering": {
            "real_blueprint_matrix": "executed_offline_real_v5_compiler",
            "synthetic_holdout": "executed_offline_synthetic_holdout_18_cases",
            "human_small_sample": "not_collected_pending_human_playtest",
        },
        "real_blueprint_matrix": evaluate_real_blueprint_matrix(),
        "synthetic_holdout": evaluate_synthetic_holdout(),
        "human_small_sample": {
            "status": "not_collected_pending_human_playtest",
            "sample_size": 0,
            "note": "当前阶段尚未开展独立盲测真人样本采集；严禁将自动结构矩阵或合成留出集结果外推为真人难度通过。",
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run DQ-01 real blueprint matrix + synthetic holdout evaluation.")
    parser.add_argument("--output", type=Path, default=None, help="Optional JSON output path.")
    args = parser.parse_args(argv)
    report = build_full_report()
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    ho = report["synthetic_holdout"]
    print(f"DQ-01 HOLDOUT EVALUATION (calibration_version={CALIBRATION_ALGORITHM_VERSION}, threshold_version={THRESHOLD_VERSION})")
    print(f"  real_blueprint_matrix_cells: {len(report['real_blueprint_matrix'])}")
    print(f"  synthetic_holdout_cases:     {ho['total_holdout_cases']}")
    print(f"  within_one_tier_rate:        {ho['within_one_tier_rate']:.4f} (target >= {ho['pre_registered_target_rate']:.2f}) -> {'PASS' if ho['target_met'] else 'FAIL'}")
    print(f"  exact_match_rate:            {ho['exact_match_rate']:.4f}")
    print(f"  flagged_drift_cases:         {ho['flagged_over_one_tier_drift_count']}")
    print(f"  human_small_sample_status:   {report['human_small_sample']['status']}")
    return 0 if ho["target_met"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
