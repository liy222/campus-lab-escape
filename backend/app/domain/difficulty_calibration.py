"""Difficulty label calibration, structural profiling, deterministic consistency checks, and cohort isolation.

Pure domain module with zero database, network, credential, or paid-model dependencies.
Never mutates frozen level definitions, definition hashes, answers, saves, or historical scores.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
import copy
from dataclasses import dataclass
import math
import statistics
from typing import Any

from .generated import CompiledLevel, TOOL_MODELS
from .narrative_policy import unsupported_narrative_operations

CALIBRATION_ALGORITHM_VERSION = "2.1.0"
THRESHOLD_VERSION = "1.0.0"
MIN_SAMPLE_SIZE = 10
HIGH_CONFIDENCE_SAMPLE_SIZE = 20
HOLDOUT_TARGET_WITHIN_ONE_TIER_RATE = 0.85

DIFFICULTY_TIERS = ("easy", "normal", "hard")
TIER_INDEX = {"easy": 0, "normal": 1, "hard": 2}
DIFFICULTY_LABELS_ZH = {"easy": "简单", "normal": "普通", "hard": "困难"}

PRIMARY_METRICS = (
    "unaided_first_clear_rate",
    "median_first_clear_seconds",
    "p75_first_clear_seconds",
    "any_hint_rate",
    "median_mistakes",
    "abandon_rate",
    "post_full_hint_completion_rate",
)

PROVISIONAL_THRESHOLDS: dict[str, dict[str, Any]] = {
    "easy": {
        "unaided_first_clear_rate_min": 0.70,
        "any_hint_rate_max": 0.30,
    },
    "normal": {
        "unaided_first_clear_rate_range": (0.45, 0.70),
        "relative_median_seconds_min_vs_easy": 1.25,
    },
    "hard": {
        "unaided_first_clear_rate_range": (0.15, 0.45),
        "relative_median_seconds_min_vs_normal": 1.25,
    },
    "all_levels": {
        "post_full_hint_completion_rate_min": 0.85,
        "critical_ambiguities_max": 0,
    },
}

_MISLEADING_KEY_PATTERNS = ("不必带走", "无需带走", "不需要带走", "不用带走", "不必携带", "无需携带")


@dataclass(frozen=True)
class ObjectRuleCheck:
    object_id: str
    name: str
    description: str
    required_for_completion: bool = False


@dataclass(frozen=True)
class SemanticAuditSubject:
    story: str
    available_tools: frozenset[str] = frozenset(TOOL_MODELS.keys())
    objects: tuple[ObjectRuleCheck, ...] = ()
    visible_object_names: tuple[str, ...] = ()
    hint_targets: tuple[str, ...] = ()
    unimplemented_story_operations: tuple[str, ...] = ()
    reported_critical_ambiguities: int = 0


def protocol_spec() -> dict[str, Any]:
    """Return the pre-registered calibration protocol (frozen before holdout evaluation)."""
    return {
        "schema_version": "1.0.0",
        "calibration_version": CALIBRATION_ALGORITHM_VERSION,
        "threshold_version": THRESHOLD_VERSION,
        "min_sample_size": MIN_SAMPLE_SIZE,
        "high_confidence_sample_size": HIGH_CONFIDENCE_SAMPLE_SIZE,
        "holdout_target_within_one_tier_rate": HOLDOUT_TARGET_WITHIN_ONE_TIER_RATE,
        "difficulty_semantics": {
            "room_count": "scale",
            "difficulty": "reasoning_complexity_within_same_room_count",
        },
        "sample_rules": {
            "population": "first_time_non_author_unaided",
            "exclude_author_from_unaided": True,
            "exclude_repeat_attempts_from_unaided": True,
            "exclude_external_walkthrough": True,
            "assisted_records": "separate_cohort",
            "settlement_rating_is_not_difficulty": True,
        },
        "primary_metrics": list(PRIMARY_METRICS),
        "optional_subjective_metric": "subjective_difficulty",
        "provisional_thresholds": copy.deepcopy(PROVISIONAL_THRESHOLDS),
        "freeze_rule": "Thresholds are frozen prior to holdout evaluation and may not be edited post-hoc.",
        "legacy_version_handling": (
            "Historical 1.0.0 and 2.0.0 rows remain append-only untouched. "
            "2.0.0 unifies cohorts/records denominators, rejects <0.15 as extreme_low_clear_rate_anomaly, "
            "and gates high confidence on Wilson 95% CI and room_baseline. "
            "2.1.0 uses action density and qualified same-room batch time references."
        ),
    }


def _puzzle_depth_map(puzzles: Sequence[Any]) -> dict[str, int]:
    by_id = {p.puzzle_id: p for p in puzzles}
    memo: dict[str, int] = {}

    def depth(pid: str) -> int:
        if pid in memo:
            return memo[pid]
        prereqs = by_id[pid].prerequisite_ids
        value = 1 + (max(depth(parent) for parent in prereqs) if prereqs else 0)
        memo[pid] = value
        return value

    for pid in by_id:
        depth(pid)
    return memo


def _estimate_guess_space_bits(compiled: CompiledLevel) -> float:
    bits = 0.0
    for puzzle in compiled.draft.puzzles:
        answer = compiled.answers.get(puzzle.puzzle_id)
        if puzzle.mechanism == "code" and isinstance(answer, str) and answer.isdigit():
            bits = max(bits, math.log2(10 ** len(answer)))
        elif puzzle.mechanism == "sequence" and isinstance(answer, list) and len(answer) > 0:
            bits = max(bits, math.log2(math.factorial(len(answer))))
        elif puzzle.mechanism == "circuit":
            bits = max(bits, 8.0)
        elif puzzle.mechanism == "item":
            bits = max(bits, 2.0)
    return round(bits, 1)


def audit_level_semantics(
    subject: CompiledLevel | SemanticAuditSubject,
    *,
    telemetry: Mapping[str, Any] | None = None,
    protocol: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Run deterministic rule checks for story tools, object prose, hint targets, and post-hint telemetry.

    Read-only: never modifies the supplied level definition or invents missing tools/prose.
    """
    thresholds = (protocol or PROVISIONAL_THRESHOLDS).get("provisional_thresholds", protocol or PROVISIONAL_THRESHOLDS)
    min_post_hint = float(thresholds.get("all_levels", {}).get("post_full_hint_completion_rate_min", 0.85))
    findings: list[dict[str, str]] = []
    post_full_hint_possible = True
    if isinstance(subject, CompiledLevel):
        draft = subject.draft
        required_items = {
            puzzle.required_item_id
            for puzzle in draft.puzzles
            if puzzle.mechanism == "item" and puzzle.required_item_id
        }
        subject = SemanticAuditSubject(
            story=draft.story or "",
            objects=tuple(
                ObjectRuleCheck(obj.object_id, obj.name, obj.description,
                                obj.kind == "item" and obj.item_id in required_items)
                for room in draft.rooms for obj in room.objects
            ),
        )
    if not isinstance(subject, SemanticAuditSubject):
        raise TypeError("subject must be CompiledLevel or SemanticAuditSubject")

    operations = set(subject.unimplemented_story_operations)
    operations.update(unsupported_narrative_operations(subject.story, [obj.name for obj in subject.objects]))
    for operation in sorted(operations - subject.available_tools):
        findings.append({
            "code": "story_operation_unavailable",
            "detail": f"故事需要操作 {operation}，但当前工具集不支持。",
        })
    visible_names = tuple(name for name in subject.visible_object_names if name.strip())
    for target in subject.hint_targets:
        if visible_names and not any(name in target for name in visible_names):
            findings.append({
                "code": "hint_target_not_visible",
                "detail": f"提示目标“{target}”未命中任何当前可见物件。",
            })
    for obj in subject.objects:
        if obj.required_for_completion and any(token in obj.description for token in _MISLEADING_KEY_PATTERNS):
            findings.append({
                "code": "object_prose_conflicts_with_rule",
                "detail": f"必需物件 {obj.object_id}（{obj.name}）的说明暗示无需带走，与关卡规则冲突。",
            })
    declared_ambiguities = subject.reported_critical_ambiguities

    if isinstance(telemetry, Mapping):
        post_rate = telemetry.get("post_full_hint_completion_rate")
        if post_rate is not None and float(post_rate) < min_post_hint:
            post_full_hint_possible = False
            findings.append(
                {
                    "code": "post_full_hint_completion_too_low",
                    "detail": f"完整提示后完成率 {float(post_rate):.2f} 低于底线 {min_post_hint:.2f}，须判定为内容/提示缺陷。",
                }
            )
        telemetry_ambig = int(telemetry.get("critical_ambiguities") or 0)
        if telemetry_ambig > 0:
            declared_ambiguities = max(declared_ambiguities, telemetry_ambig)
            findings.append(
                {
                    "code": "telemetry_critical_ambiguity",
                    "detail": str(
                        telemetry.get("observed_problem")
                        or f"遥测记录报告 {telemetry_ambig} 处关键歧义，不得计为健康困难。"
                    ),
                }
            )

    critical_ambiguities = max(declared_ambiguities, len(findings))
    healthy = critical_ambiguities == 0 and post_full_hint_possible
    return {
        "healthy": healthy,
        "health_status": "healthy" if healthy else "content_or_hint_defect",
        "critical_ambiguities": critical_ambiguities,
        "post_full_hint_completion_possible": post_full_hint_possible,
        "can_classify_as_healthy_hard": healthy,
        "findings": findings,
    }


def predict_structural_difficulty(profile: Mapping[str, Any]) -> tuple[str, float, list[str]]:
    """Predict structural tier from multi-feature profile (never puzzle_count alone)."""
    room_count = int(profile["room_count"])
    puzzle_count = int(profile["puzzle_count"])
    combos = int(profile["combination_puzzles"])
    depth = int(profile["max_dependency_depth"])
    cross_room = int(profile["cross_room_dependencies"])
    min_actions = int(profile["minimal_required_actions"])
    mechanisms = int(profile["distinct_mechanisms"])

    # A structural prior, never a human label. Fixed complexity bands do not read
    # the generator's requested tier or its formula for choosing puzzle counts.
    if room_count < 1 or min(combos, depth, cross_room, min_actions, mechanisms) < 0:
        raise ValueError("INVALID_STRUCTURAL_PROFILE")
    action_density = min_actions / room_count
    integration = combos * 2.0 + max(0, depth - 1) * 0.5
    variation = min(2, max(0, mechanisms - 2)) * 0.5 + min(1.0, cross_room / room_count) * 0.5
    score = round(action_density + integration + variation, 2)
    reasons = [
        "proxy=action_density_v1",
        f"room_count={room_count}", f"puzzle_count={puzzle_count} (descriptive only)",
        f"combination_puzzles={combos}", f"max_dependency_depth={depth}",
        f"cross_room_dependencies={cross_room}", f"minimal_required_actions={min_actions}",
        f"actions_per_room={action_density:.2f}", f"distinct_mechanisms={mechanisms}",
    ]
    # Many rotations alone do not establish reasoning complexity. Require both
    # multi-clue integration and a sustained path for the high band.
    if combos >= 2 and depth >= 3 and score >= 20:
        tier = "hard"
    elif (combos or depth >= 2) and (score >= 16 or (action_density >= 9 and score >= 11)):
        tier = "normal"
    else:
        tier = "easy"
    return tier, score, reasons


def extract_structural_profile(
    compiled_or_dict: CompiledLevel | Mapping[str, Any],
    *,
    requested_difficulty: str | None = None,
) -> dict[str, Any]:
    """Extract a read-only multi-feature structural profile from CompiledLevel or fixture dict."""
    if isinstance(compiled_or_dict, CompiledLevel):
        draft = compiled_or_dict.draft
        room_count = len(draft.rooms)
        puzzle_count = len(draft.puzzles)
        combos = sum(
            1
            for puzzle in draft.puzzles
            if puzzle.mechanism in {"code", "sequence"} and len(puzzle.clue_ids) >= 2
        )
        depth_map = _puzzle_depth_map(draft.puzzles)
        max_depth = max(depth_map.values()) if depth_map else 0

        item_room = {
            obj.item_id: room.room_id
            for room in draft.rooms
            for obj in room.objects
            if obj.kind == "item" and obj.item_id
        }
        clue_room = {
            obj.clue_id: room.room_id
            for room in draft.rooms
            for obj in room.objects
            if obj.kind == "clue" and obj.clue_id
        }
        puzzle_room = {puzzle.puzzle_id: puzzle.room_id for puzzle in draft.puzzles}
        cross_room = 0
        for puzzle in draft.puzzles:
            crosses = False
            if puzzle.mechanism == "item" and puzzle.required_item_id:
                crosses = crosses or (item_room.get(puzzle.required_item_id) != puzzle.room_id)
            if any(clue_room.get(cid) != puzzle.room_id for cid in puzzle.clue_ids):
                crosses = True
            if any(puzzle_room.get(pid) != puzzle.room_id for pid in puzzle.prerequisite_ids):
                crosses = True
            if crosses:
                cross_room += 1

        semantics = audit_level_semantics(compiled_or_dict)
        profile: dict[str, Any] = {
            "room_count": room_count,
            "puzzle_count": puzzle_count,
            "combination_puzzles": combos,
            "max_dependency_depth": max_depth,
            "cross_room_dependencies": cross_room,
            "minimal_required_actions": len(compiled_or_dict.witness),
            "distinct_mechanisms": len({puzzle.mechanism for puzzle in draft.puzzles}),
            "answer_guess_space_bits": _estimate_guess_space_bits(compiled_or_dict),
            "critical_ambiguities": semantics["critical_ambiguities"],
            "definition_hash": compiled_or_dict.definition_hash,
        }
        req = requested_difficulty
    elif isinstance(compiled_or_dict, Mapping):
        src = compiled_or_dict.get("structural_profile") if isinstance(
            compiled_or_dict.get("structural_profile"), Mapping
        ) else compiled_or_dict
        min_actions = src.get("minimal_required_actions", src.get("minimal_actions", 0))
        profile = {
            "room_count": int(src.get("room_count", compiled_or_dict.get("room_count", 1))),
            "puzzle_count": int(src.get("puzzle_count", 0)),
            "combination_puzzles": int(src.get("combination_puzzles", 0)),
            "max_dependency_depth": int(src.get("max_dependency_depth", 0)),
            "cross_room_dependencies": int(src.get("cross_room_dependencies", 0)),
            "minimal_required_actions": int(min_actions),
            "distinct_mechanisms": int(src.get("distinct_mechanisms", 0)),
            "answer_guess_space_bits": float(src.get("answer_guess_space_bits", 0.0)),
            "critical_ambiguities": int(src.get("critical_ambiguities", 0)),
            "definition_hash": compiled_or_dict.get("definition_hash"),
        }
        req = requested_difficulty or compiled_or_dict.get("requested_difficulty")
    else:
        raise TypeError("compiled_or_dict must be CompiledLevel or Mapping")

    predicted_tier, score, features = predict_structural_difficulty(profile)
    profile["proxy_version"] = "action_density_v1"
    profile["structural_predicted_difficulty"] = predicted_tier
    profile["structural_complexity_score"] = score
    profile["structural_feature_summary"] = features
    if req is not None:
        profile["requested_difficulty"] = req
    return profile


def _percentile(sorted_values: Sequence[float], q: float) -> float | None:
    if not sorted_values:
        return None
    if len(sorted_values) == 1:
        return float(sorted_values[0])
    pos = (len(sorted_values) - 1) * q
    low = math.floor(pos)
    high = math.ceil(pos)
    if low == high:
        return float(sorted_values[low])
    return round(sorted_values[low] + (sorted_values[high] - sorted_values[low]) * (pos - low), 2)


def _summarize_record_bucket(records: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    count = len(records)
    if count == 0:
        return {
            "records": 0,
            "completion_rate": None,
            "median_first_clear_seconds": None,
            "p75_first_clear_seconds": None,
            "any_hint_rate": None,
            "median_mistakes": None,
            "abandon_rate": None,
            "post_full_hint_completion_rate": None,
            "subjective_difficulty": None,
        }
    completed = [r for r in records if r.get("completed", True)]
    times = sorted(float(r["elapsed_seconds"]) for r in completed if r.get("elapsed_seconds") is not None)
    mistakes = [float(r["mistakes"]) for r in records if r.get("mistakes") is not None]
    hinted = [r for r in records if (r.get("hint_count", 0) > 0 or r.get("companion_count", 0) > 0 or r.get("assisted"))]
    abandoned = [r for r in records if r.get("abandoned")]
    post_hint_pool = [r for r in records if r.get("post_full_hint_completed") is not None]
    subjective = [float(r["subjective_difficulty"]) for r in records if r.get("subjective_difficulty") is not None]
    return {
        "records": count,
        "completion_rate": round(len(completed) / count, 4),
        "median_first_clear_seconds": round(statistics.median(times), 2) if times else None,
        "p75_first_clear_seconds": _percentile(times, 0.75),
        "any_hint_rate": round(len(hinted) / count, 4),
        "median_mistakes": round(statistics.median(mistakes), 2) if mistakes else None,
        "abandon_rate": round(len(abandoned) / count, 4),
        "post_full_hint_completion_rate": (
            round(sum(1 for r in post_hint_pool if r["post_full_hint_completed"]) / len(post_hint_pool), 4)
            if post_hint_pool
            else None
        ),
        "subjective_difficulty": round(statistics.mean(subjective), 2) if subjective else None,
    }


def wilson_interval(successes: float, n: int, *, z: float = 1.959963984540054) -> dict[str, float] | None:
    """Return 95% Wilson score confidence interval for a binomial proportion."""
    if n <= 0:
        return None
    p = min(1.0, max(0.0, float(successes) / float(n)))
    z2 = z * z
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    margin = (z * math.sqrt((p * (1.0 - p) + z2 / (4.0 * n)) / n)) / denom
    lo = max(0.0, center - margin)
    hi = min(1.0, center + margin)
    return {
        "low": round(lo, 4),
        "high": round(hi, 4),
        "half_width": round((hi - lo) / 2.0, 4),
    }


def aggregate_cohorts(telemetry_payload: Mapping[str, Any]) -> dict[str, Any]:
    """Strictly separate unaided first-clear non-author data from assisted, repeat, and author cohorts.

    Explicitly ignores player settlement ratings (S/A/B/C) for difficulty calibration.
    """
    if isinstance(telemetry_payload.get("cohorts"), Mapping):
        raw_cohorts = telemetry_payload["cohorts"]
        buckets: dict[str, dict[str, Any]] = {
            "first_time_non_author_unaided": {"records": 0},
            "assisted": {"records": 0},
            "repeat": {"records": 0},
            "author": {"records": 0},
            "external_walkthrough": {"records": 0},
        }
        excluded_cohorts: list[str] = []
        for name, item in raw_cohorts.items():
            if not isinstance(item, Mapping):
                continue
            entry = {k: v for k, v in item.items() if k != "settlement_rating"}
            is_author = bool(entry.get("author")) or "author" in name and "non_author" not in name
            is_repeat = bool(entry.get("repeat_attempt")) or "repeat" in name
            is_walkthrough = bool(entry.get("external_walkthrough")) or "walkthrough" in name
            is_assisted = (
                bool(entry.get("assisted"))
                or float(entry.get("any_hint_rate") or 0.0) > 0.0
                and name != "first_time_non_author_unaided"
                or "assisted" in name
            )
            if is_walkthrough:
                buckets["external_walkthrough"] = copy.deepcopy(entry)
                excluded_cohorts.append(name)
            elif is_author:
                buckets["author"] = copy.deepcopy(entry)
                excluded_cohorts.append(name)
            elif is_repeat:
                buckets["repeat"] = copy.deepcopy(entry)
                excluded_cohorts.append(name)
            elif is_assisted:
                buckets["assisted"] = copy.deepcopy(entry)
                excluded_cohorts.append(name)
            else:
                buckets["first_time_non_author_unaided"] = copy.deepcopy(entry)
        unaided = buckets["first_time_non_author_unaided"]
        assisted = buckets["assisted"]
        unaided_n = int(unaided.get("records") or 0)
        assisted_n = int(assisted.get("records") or 0)
        total_first = unaided_n + assisted_n
        if "completed_records" in unaided and unaided["completed_records"] is not None:
            unaided_completed: float | None = float(unaided["completed_records"])
        elif unaided.get("completion_rate") is not None:
            unaided_completed = unaided_n * float(unaided["completion_rate"])
        elif unaided_n == 0 and total_first > 0:
            unaided_completed = 0.0
        else:
            unaided_completed = None

        abandon_num = 0.0
        has_abandon = False
        post_hint_num = 0.0
        post_hint_den = 0
        for bucket, count in ((unaided, unaided_n), (assisted, assisted_n)):
            if count <= 0:
                continue
            if "abandoned_records" in bucket and bucket["abandoned_records"] is not None:
                abandon_num += float(bucket["abandoned_records"])
                has_abandon = True
            elif bucket.get("abandon_rate") is not None:
                abandon_num += count * float(bucket["abandon_rate"])
                has_abandon = True
            if bucket.get("post_full_hint_completion_rate") is not None:
                post_hint_num += count * float(bucket["post_full_hint_completion_rate"])
                post_hint_den += count

        summary_out: dict[str, Any] = {
            "sample_size": total_first,
            "unaided_sample_size": unaided_n,
            "unaided_first_clears": unaided.get("completed_records"),
            "unaided_first_clear_rate": (
                round(unaided_completed / total_first, 4) if (total_first and unaided_completed is not None) else None
            ),
            "median_first_clear_seconds": unaided.get("median_first_clear_seconds"),
            "p75_first_clear_seconds": unaided.get("p75_first_clear_seconds"),
            "any_hint_rate": round(assisted_n / total_first, 4) if total_first else None,
        }
        if has_abandon and total_first:
            summary_out["abandon_rate"] = round(abandon_num / total_first, 4)
        if post_hint_den:
            summary_out["post_full_hint_completion_rate"] = round(post_hint_num / post_hint_den, 4)
        return {
            "calibration_source_cohort": "first_time_non_author_unaided",
            "settlement_rating_ignored": True,
            "excluded_from_unaided_calibration": excluded_cohorts,
            "cohorts": buckets,
            "unaided_first_clear_summary": summary_out,
        }

    if isinstance(telemetry_payload.get("records"), Sequence):
        grouped: dict[str, list[Mapping[str, Any]]] = {
            "first_time_non_author_unaided": [],
            "assisted": [],
            "repeat": [],
            "author": [],
            "external_walkthrough": [],
        }
        for raw_rec in telemetry_payload["records"]:
            if not isinstance(raw_rec, Mapping):
                continue
            rec = {k: v for k, v in raw_rec.items() if k != "settlement_rating"}
            if rec.get("used_external_walkthrough"):
                grouped["external_walkthrough"].append(rec)
            elif rec.get("is_author") or rec.get("author"):
                grouped["author"].append(rec)
            elif rec.get("repeat_attempt"):
                grouped["repeat"].append(rec)
            elif rec.get("hint_count", 0) > 0 or rec.get("companion_count", 0) > 0 or rec.get("assisted"):
                grouped["assisted"].append(rec)
            else:
                grouped["first_time_non_author_unaided"].append(rec)

        summaries = {name: _summarize_record_bucket(items) for name, items in grouped.items()}
        unaided_items = grouped["first_time_non_author_unaided"]
        assisted_items = grouped["assisted"]
        first_time_non_author = [*unaided_items, *assisted_items]
        total_first = len(first_time_non_author)
        unaided = summaries["first_time_non_author_unaided"]
        first_pool = _summarize_record_bucket(first_time_non_author)
        unaided_completed_count = sum(1 for r in unaided_items if r.get("completed", True))
        abandoned_first_count = sum(1 for r in first_time_non_author if r.get("abandoned"))
        return {
            "calibration_source_cohort": "first_time_non_author_unaided",
            "settlement_rating_ignored": True,
            "excluded_from_unaided_calibration": ["assisted", "repeat", "author", "external_walkthrough"],
            "cohorts": summaries,
            "unaided_first_clear_summary": {
                "sample_size": total_first,
                "unaided_sample_size": len(unaided_items),
                "unaided_first_clears": unaided_completed_count,
                "unaided_first_clear_rate": round(unaided_completed_count / total_first, 4) if total_first else None,
                "median_first_clear_seconds": unaided.get("median_first_clear_seconds"),
                "p75_first_clear_seconds": unaided.get("p75_first_clear_seconds"),
                "any_hint_rate": round(len(assisted_items) / total_first, 4) if total_first else None,
                "median_mistakes": first_pool.get("median_mistakes"),
                "abandon_rate": round(abandoned_first_count / total_first, 4) if total_first else None,
                "post_full_hint_completion_rate": first_pool.get("post_full_hint_completion_rate"),
                "subjective_difficulty": first_pool.get("subjective_difficulty"),
            },
        }

    raise ValueError("telemetry_payload must contain 'cohorts' or 'records'")


def summarize_attempt_rows(rows: Sequence[Mapping[str, Any]], *, author_id: str) -> dict[str, Any]:
    """Summarize terminal attempts in start order, ignoring settlement ratings."""
    seen_users: set[str] = set()
    records = []
    for row in sorted(rows, key=lambda row: (row["started_ms"], row["attempt_id"])):
        user_id = row["user_id"]
        elapsed_ms = row["elapsed_ms"]
        completed = row["status"] == "finished" and elapsed_ms is not None
        records.append({
            "is_author": user_id == author_id,
            "repeat_attempt": user_id in seen_users,
            "hint_count": row["hint_count"] or 0,
            "companion_count": row["companion_count"] or 0,
            "completed": completed,
            "abandoned": row["status"] == "practice",
            "elapsed_seconds": elapsed_ms / 1000.0 if completed else None,
        })
        seen_users.add(user_id)
    return aggregate_cohorts({"records": records})


def infer_observed_difficulty(
    telemetry: Mapping[str, Any],
    *,
    room_baseline: Mapping[str, float] | None = None,
    protocol: Mapping[str, Any] | None = None,
) -> str | None:
    """Classify observed difficulty from pre-registered metrics (never settlement rating)."""
    rate = telemetry.get("unaided_first_clear_rate")
    hint_rate = telemetry.get("any_hint_rate")
    median_s = telemetry.get("median_first_clear_seconds")
    if rate is None:
        return None

    thresholds = (protocol or PROVISIONAL_THRESHOLDS).get("provisional_thresholds", protocol or PROVISIONAL_THRESHOLDS)
    rate = float(rate)
    easy_min = float(thresholds["easy"]["unaided_first_clear_rate_min"])
    if rate >= easy_min:
        if hint_rate is not None and float(hint_rate) <= thresholds["easy"]["any_hint_rate_max"]:
            return "easy"
        return None

    # Strict lower/upper bounds on every tier; <0.15 is anomaly, not healthy hard.
    hard_low, hard_high = thresholds["hard"]["unaided_first_clear_rate_range"]
    normal_low, normal_high = thresholds["normal"]["unaided_first_clear_rate_range"]
    if rate < float(hard_low):
        return None
    if rate < float(hard_high):
        tier, baseline_tier = "hard", "normal"
    elif max(float(normal_low), float(hard_high)) <= rate < float(normal_high):
        tier, baseline_tier = "normal", "easy"
    else:
        return None

    baseline_s = (room_baseline or {}).get(baseline_tier)
    if baseline_s is not None and (type(baseline_s) not in (int, float)
                                   or not 0 < baseline_s < float("inf")):
        raise ValueError("INVALID_ROOM_BASELINE")
    ratio = thresholds[tier][f"relative_median_seconds_min_vs_{baseline_tier}"]
    if baseline_s and (median_s is None or float(median_s) < baseline_s * ratio):
        return None
    return tier


def calibrate_room_group(
    room_count: int,
    difficulty_telemetry: Mapping[str, Mapping[str, Any]],
    *,
    protocol: Mapping[str, Any] | None = None,
    calibration_version: str = CALIBRATION_ALGORITHM_VERSION,
    threshold_version: str = THRESHOLD_VERSION,
) -> dict[str, Any]:
    """Evaluate same-room-count ordering across easy, normal, and hard tiers."""
    thresholds = (protocol or PROVISIONAL_THRESHOLDS).get("provisional_thresholds", protocol or PROVISIONAL_THRESHOLDS)
    norm_ratio_min = float(thresholds["normal"]["relative_median_seconds_min_vs_easy"])
    hard_ratio_min = float(thresholds["hard"]["relative_median_seconds_min_vs_normal"])
    min_post_hint = float(thresholds["all_levels"]["post_full_hint_completion_rate_min"])

    violations: list[str] = []
    tiers_out: dict[str, dict[str, Any]] = {}
    medians: dict[str, float] = {}
    hint_rates: dict[str, float] = {}
    clear_rates: dict[str, float] = {}

    for tier in DIFFICULTY_TIERS:
        stats = difficulty_telemetry.get(tier)
        if not isinstance(stats, Mapping):
            violations.append(f"missing_tier:{tier}")
            continue
        sample_size = int(stats.get("sample_size") or 0)
        med = float(stats["median_first_clear_seconds"])
        hint = float(stats["any_hint_rate"])
        clear = float(stats["unaided_first_clear_rate"])
        post_hint = stats.get("post_full_hint_completion_rate")
        medians[tier] = med
        hint_rates[tier] = hint
        clear_rates[tier] = clear
        if sample_size < MIN_SAMPLE_SIZE:
            violations.append(f"insufficient_samples:{tier}:{sample_size}")
        if post_hint is not None and float(post_hint) < min_post_hint:
            violations.append(f"post_full_hint_below_floor:{tier}:{post_hint:.2f}")

    if all(t in medians for t in DIFFICULTY_TIERS):
        if not (medians["easy"] < medians["normal"] < medians["hard"]):
            violations.append("median_seconds_not_strictly_increasing")
        if medians["easy"] > 0 and (medians["normal"] / medians["easy"]) < norm_ratio_min:
            violations.append("normal_vs_easy_median_ratio_below_threshold")
        if medians["normal"] > 0 and (medians["hard"] / medians["normal"]) < hard_ratio_min:
            violations.append("hard_vs_normal_median_ratio_below_threshold")
        if not (hint_rates["easy"] <= hint_rates["normal"] <= hint_rates["hard"]):
            violations.append("hint_rate_not_monotonic")
        if not (clear_rates["easy"] > clear_rates["normal"] > clear_rates["hard"]):
            violations.append("unaided_clear_rate_not_decreasing")

    room_baseline = {t: medians[t] for t in ("easy", "normal") if t in medians}
    for tier in DIFFICULTY_TIERS:
        stats = difficulty_telemetry.get(tier)
        if not isinstance(stats, Mapping):
            continue
        observed = infer_observed_difficulty(stats, room_baseline=room_baseline, protocol=protocol)
        tiers_out[tier] = {
            "requested_difficulty": tier,
            "observed_difficulty": observed,
            "sample_size": int(stats.get("sample_size") or 0),
            "metrics": {metric: stats.get(metric) for metric in PRIMARY_METRICS},
            "subjective_difficulty": stats.get("subjective_difficulty"),
        }

    return {
        "room_count": room_count,
        "calibration_version": calibration_version,
        "threshold_version": threshold_version,
        "monotonic_order_valid": len(violations) == 0,
        "systematic_inversion": any(
            v in violations
            for v in ("median_seconds_not_strictly_increasing", "hint_rate_not_monotonic", "unaided_clear_rate_not_decreasing")
        ),
        "median_ratios": {
            "normal_over_easy": round(medians["normal"] / medians["easy"], 3)
            if "easy" in medians and "normal" in medians and medians["easy"] > 0
            else None,
            "hard_over_normal": round(medians["hard"] / medians["normal"], 3)
            if "normal" in medians and "hard" in medians and medians["normal"] > 0
            else None,
        },
        "tiers": tiers_out,
        "violations": violations,
    }


def calibrate_level(
    *,
    requested_difficulty: str,
    structural_profile: Mapping[str, Any] | None = None,
    telemetry: Mapping[str, Any] | None = None,
    semantic_audit: Mapping[str, Any] | None = None,
    room_baseline: Mapping[str, float] | None = None,
    protocol: Mapping[str, Any] | None = None,
    calibration_version: str = CALIBRATION_ALGORITHM_VERSION,
    threshold_version: str = THRESHOLD_VERSION,
    sample_window: str = "uncollected",
    evidence_source_tier: str = "rule_only",
    definition_hash: str | None = None,
) -> dict[str, Any]:
    """Produce a versioned, read-only difficulty calibration record without mutating level state."""
    if requested_difficulty not in TIER_INDEX:
        raise ValueError(f"INVALID_DIFFICULTY:{requested_difficulty}")

    profile = (
        extract_structural_profile(structural_profile, requested_difficulty=requested_difficulty)
        if structural_profile is not None
        else None
    )
    resolved_hash = definition_hash or (profile.get("definition_hash") if profile else None)

    cohort_report = None
    effective_telemetry: Mapping[str, Any] | None = telemetry
    if isinstance(telemetry, Mapping) and ("cohorts" in telemetry or "records" in telemetry):
        cohort_report = aggregate_cohorts(telemetry)
        effective_telemetry = cohort_report["unaided_first_clear_summary"]

    audit = (
        dict(semantic_audit)
        if semantic_audit is not None
        else (
            audit_level_semantics(
                SemanticAuditSubject(story="", reported_critical_ambiguities=profile["critical_ambiguities"] if profile else 0),
                telemetry=effective_telemetry,
                protocol=protocol,
            )
            if (profile is not None or effective_telemetry is not None)
            else {
                "healthy": True,
                "health_status": "healthy",
                "critical_ambiguities": 0,
                "post_full_hint_completion_possible": True,
                "can_classify_as_healthy_hard": True,
                "findings": [],
            }
        )
    )

    sample_size = int(effective_telemetry.get("sample_size") or 0) if isinstance(effective_telemetry, Mapping) else 0
    raw_rate = effective_telemetry.get("unaided_first_clear_rate") if isinstance(effective_telemetry, Mapping) else None
    ci_95 = (
        wilson_interval(float(raw_rate) * sample_size, sample_size)
        if (sample_size > 0 and raw_rate is not None)
        else None
    )
    thresholds = (protocol or PROVISIONAL_THRESHOLDS).get("provisional_thresholds", protocol or PROVISIONAL_THRESHOLDS)
    hard_low, hard_high = thresholds["hard"]["unaided_first_clear_rate_range"]
    normal_low, normal_high = thresholds["normal"]["unaided_first_clear_rate_range"]
    easy_min = float(thresholds["easy"]["unaided_first_clear_rate_min"])

    observed = (
        infer_observed_difficulty(effective_telemetry, room_baseline=room_baseline, protocol=protocol)
        if isinstance(effective_telemetry, Mapping)
        else None
    )
    tier_mismatch = (
        abs(TIER_INDEX[requested_difficulty] - TIER_INDEX[observed])
        if observed in TIER_INDEX
        else 0
    )

    reasons: list[str] = []
    baseline_checked = False
    if not audit["healthy"]:
        evidence_status = "content_or_hint_defect"
        calibrated_difficulty = None
        confidence = "low"
        eligible = False
        display_label = "内容/提示缺陷（待修复）"
        reasons.append("检测到关键叙事/提示歧义或完整提示后受阻，不得归类为健康困难。")
        for finding in audit.get("findings", []):
            reasons.append(finding["detail"])
    elif sample_size == 0:
        evidence_status = "uncalibrated"
        calibrated_difficulty = None
        confidence = "low"
        eligible = False
        display_label = "规则难度（待实测）"
        reasons.append("尚无独立无辅助首次通关样本，当前展示为基于结构规则的预设难度。")
    elif sample_size < MIN_SAMPLE_SIZE:
        evidence_status = "insufficient_human_samples"
        calibrated_difficulty = None
        confidence = "low"
        eligible = False
        display_label = "规则难度（待实测）"
        reasons.append(f"有效首次非作者样本量仅 {sample_size}（低于最低门槛 {MIN_SAMPLE_SIZE}），不可宣称已校准。")
        if raw_rate is not None and float(raw_rate) < float(hard_low):
            reasons.append(f"当前无辅助首次通关率（{float(raw_rate):.2%}）低于健康困难下限 {float(hard_low):.0%}。")
        if observed is not None and tier_mismatch > 1:
            reasons.append(
                f"当前观测指向“{DIFFICULTY_LABELS_ZH[observed]}”，与请求难度“{DIFFICULTY_LABELS_ZH[requested_difficulty]}”相差 {tier_mismatch} 档（超过 1 档）。"
            )
    elif raw_rate is not None and float(raw_rate) < float(hard_low):
        evidence_status = "extreme_low_clear_rate_anomaly"
        observed = None
        calibrated_difficulty = None
        confidence = "low"
        eligible = False
        display_label = "异常过难（待复核）"
        reasons.append(
            f"无辅助首次通关率为 {float(raw_rate):.2%}（低于健康困难下限 {float(hard_low):.0%}），"
            "判定为异常过难，不得作为健康困难关卡校准发布。"
        )
    elif observed is None:
        evidence_status = "uncalibrated"
        calibrated_difficulty = None
        confidence = "low"
        eligible = False
        display_label = "规则难度（待实测）"
        reasons.append("实测指标未满足任意难度分档条件（如高提示率或未通过同房数耗时基准校验），保持未校准。")
    elif tier_mismatch > 1:
        evidence_status = "label_mismatch_exceeds_one_tier"
        calibrated_difficulty = observed
        confidence = "low"
        eligible = False
        display_label = "规则难度（待实测）"
        reasons.append(
            f"实测难度“{DIFFICULTY_LABELS_ZH[observed]}”与请求难度“{DIFFICULTY_LABELS_ZH[requested_difficulty]}”偏差 {tier_mismatch} 档（超过 1 档），暂不纳入校准难度竞争榜。"
        )
    else:
        evidence_status = "calibrated"
        calibrated_difficulty = observed
        eligible = True
        display_label = f"已校准·{DIFFICULTY_LABELS_ZH[calibrated_difficulty]}"
        tier_bounds = {
            "easy": (easy_min, 1.0),
            "normal": (max(float(normal_low), float(hard_high)), float(normal_high)),
            "hard": (float(hard_low), float(hard_high)),
        }[calibrated_difficulty]
        ci_within_tier = bool(
            ci_95 is not None and ci_95["low"] >= tier_bounds[0]
            and (ci_95["high"] <= 1.0 if calibrated_difficulty == "easy" else ci_95["high"] < tier_bounds[1])
        )
        baseline_checked = (calibrated_difficulty == "easy") or bool(
            room_baseline and room_baseline.get("easy" if calibrated_difficulty == "normal" else "normal")
        )
        if sample_size >= HIGH_CONFIDENCE_SAMPLE_SIZE and ci_within_tier and baseline_checked:
            confidence = "high"
        else:
            confidence = "medium"
            if sample_size >= HIGH_CONFIDENCE_SAMPLE_SIZE:
                if not ci_within_tier:
                    reasons.append("Wilson 95% 置信区间跨越相邻难度档位边界，高置信度条件未满足，置信度封顶为 medium。")
                if not baseline_checked:
                    reasons.append("缺少同房间规模基准中位耗时以核验相对倍率，置信度封顶为 medium。")
        if profile and profile.get("structural_predicted_difficulty") != calibrated_difficulty:
            reasons.append(
                f"结构代理预测为“{DIFFICULTY_LABELS_ZH[profile['structural_predicted_difficulty']]}”，综合实际观测与置信度校准为“{DIFFICULTY_LABELS_ZH[calibrated_difficulty]}”。"
            )

    metrics_snapshot = (
        {
            metric: effective_telemetry.get(metric)
            for metric in PRIMARY_METRICS
        }
        if isinstance(effective_telemetry, Mapping)
        else {metric: None for metric in PRIMARY_METRICS}
    )

    return {
        "requested_difficulty": requested_difficulty,
        "structural_profile": profile,
        "observed_difficulty": observed,
        "calibrated_difficulty": calibrated_difficulty,
        "calibration_confidence": confidence,
        "calibration_version": calibration_version,
        "threshold_version": threshold_version,
        "sample_window": sample_window,
        "sample_size": sample_size,
        "evidence_status": evidence_status,
        "evidence_source_tier": evidence_source_tier,
        "calibrated_difficulty_eligible": eligible,
        "display_label": display_label,
        "tier_mismatch": tier_mismatch,
        "unaided_rate_ci_95": ci_95,
        "room_baseline_checked": baseline_checked,
        "semantic_health": audit,
        "metrics": metrics_snapshot,
        "subjective_difficulty": (
            effective_telemetry.get("subjective_difficulty") if isinstance(effective_telemetry, Mapping) else None
        ),
        "cohort_summary": cohort_report,
        "explanation_reasons": reasons,
        "definition_hash": resolved_hash,
        "definition_hash_unchanged": True,
        "settlement_rating_ignored": True,
    }
