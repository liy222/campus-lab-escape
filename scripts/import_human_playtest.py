#!/usr/bin/env python3
"""Import anonymized human playtest logs and run unbiased V5 difficulty calibration.

Reads external JSON or JSONL playtest records, isolates author/repeat/assisted/external-walkthrough
cohorts with the corrected first-time non-author denominator, enforces MIN_SAMPLE_SIZE >= 10,
and writes an auditable report without touching production databases or fabricating samples.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.app.domain.difficulty_calibration import (  # noqa: E402
    CALIBRATION_ALGORITHM_VERSION,
    DIFFICULTY_TIERS,
    MIN_SAMPLE_SIZE,
    THRESHOLD_VERSION,
    aggregate_cohorts,
    calibrate_level,
    calibrate_room_group,
    protocol_spec,
)
from backend.app.storage import calibration as calibration_storage  # noqa: E402

REQUIRED_FIELDS = (
    "player_id",
    "level_id",
    "room_count",
    "requested_difficulty",
    "completed",
)


def _load_raw_records(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        raise ValueError(f"INPUT_NOT_FOUND:{path}")
    text = path.read_text(encoding="utf-8-sig").strip()
    if not text:
        raise ValueError("EMPTY_PLAYTEST_INPUT")
    if path.suffix.lower() == ".jsonl":
        items: list[dict[str, Any]] = []
        for idx, line in enumerate(text.splitlines(), 1):
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            if not isinstance(row, dict):
                raise ValueError(f"INVALID_JSONL_ROW:{idx}")
            items.append(row)
        return items
    payload = json.loads(text)
    if isinstance(payload, dict) and isinstance(payload.get("records"), list):
        items = payload["records"]
    elif isinstance(payload, list):
        items = payload
    else:
        raise ValueError("EXPECTED_LIST_OR_RECORDS_OBJECT")
    if not items or any(not isinstance(row, dict) for row in items):
        raise ValueError("INVALID_RECORDS_PAYLOAD")
    return items


def _non_neg_int(row: dict[str, Any], field: str, default: int = 0) -> int:
    value = row.get(field, default)
    if type(value) is not int or value < 0:
        raise ValueError(f"INVALID_INT:{field}")
    return value


def _opt_non_neg_float(row: dict[str, Any], field: str) -> float | None:
    value = row.get(field)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
        raise ValueError(f"INVALID_FLOAT:{field}")
    return float(value)


def normalize_playtest_records(raw_rows: list[dict[str, Any]]) -> dict[tuple[str, int, str], list[dict[str, Any]]]:
    """Validate records fail-closed and group by (level_id, room_count, requested_difficulty)."""
    grouped: dict[tuple[str, int, str], list[tuple[str, int, dict[str, Any]]]] = defaultdict(list)
    for index, row in enumerate(raw_rows):
        missing = [field for field in REQUIRED_FIELDS if field not in row]
        if missing:
            raise ValueError(f"MISSING_REQUIRED_FIELDS:{','.join(missing)}")
        player_id = str(row["player_id"]).strip()
        level_id = str(row["level_id"]).strip()
        room_count = row["room_count"]
        requested = row["requested_difficulty"]
        completed = row["completed"]
        if not player_id or not level_id:
            raise ValueError("EMPTY_IDENTIFIER")
        if type(room_count) is not int or room_count not in (1, 2, 3):
            raise ValueError(f"INVALID_ROOM_COUNT:{room_count}")
        if requested not in DIFFICULTY_TIERS:
            raise ValueError(f"INVALID_DIFFICULTY:{requested}")
        if type(completed) is not bool:
            raise ValueError("INVALID_COMPLETED_FLAG")

        elapsed = _opt_non_neg_float(row, "elapsed_seconds")
        if completed and elapsed is None:
            raise ValueError("COMPLETED_REQUIRES_ELAPSED_SECONDS")
        hint_count = _non_neg_int(row, "hint_count", 0)
        companion_count = _non_neg_int(row, "companion_count", 0)
        mistakes = _non_neg_int(row, "mistakes", 0)
        abandoned = bool(row.get("abandoned", not completed))
        started_at = str(row.get("started_at") or "")
        attempt_order = _non_neg_int(row, "attempt_index", index)
        raw_hash = row.get("definition_hash")
        definition_hash = str(raw_hash).strip() if isinstance(raw_hash, str) and raw_hash.strip() else None

        normalized = {
            "player_id": player_id,
            "definition_hash": definition_hash,
            "is_author": bool(row.get("is_author", False)),
            "explicit_repeat": bool(row.get("repeat_attempt", False)),
            "used_external_walkthrough": bool(row.get("used_external_walkthrough", False)),
            "assisted": bool(row.get("assisted", False)),
            "hint_count": hint_count,
            "companion_count": companion_count,
            "completed": completed,
            "abandoned": abandoned,
            "elapsed_seconds": elapsed if completed else None,
            "mistakes": mistakes,
            "post_full_hint_completed": row.get("post_full_hint_completed"),
            "subjective_difficulty": _opt_non_neg_float(row, "subjective_difficulty"),
            "started_at": started_at,
        }
        grouped[(level_id, room_count, requested)].append((started_at, attempt_order, normalized))

    output: dict[tuple[str, int, str], list[dict[str, Any]]] = {}
    for key, entries in grouped.items():
        entries.sort(key=lambda item: (item[0], item[1]))
        seen_players: set[str] = set()
        records: list[dict[str, Any]] = []
        for _started, _order, rec in entries:
            player_id = rec["player_id"]
            is_repeat = rec["explicit_repeat"] or (player_id in seen_players)
            seen_players.add(player_id)
            rec_out = {k: v for k, v in rec.items() if k not in {"explicit_repeat", "started_at"}}
            rec_out["repeat_attempt"] = is_repeat
            records.append(rec_out)
        output[key] = records
    return output


def build_playtest_report(path: Path) -> dict[str, Any]:
    raw_rows = _load_raw_records(path)
    grouped = normalize_playtest_records(raw_rows)
    proto = protocol_spec()

    levels_report: list[dict[str, Any]] = []
    by_room_tier: dict[int, dict[str, list[dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))

    for (level_id, room_count, requested), records in sorted(grouped.items()):
        cohorts = aggregate_cohorts({"records": records})
        summary = cohorts["unaided_first_clear_summary"]
        for rec in records:
            if not (rec.get("used_external_walkthrough") or rec.get("is_author") or rec.get("repeat_attempt")):
                by_room_tier[room_count][requested].append(rec)
        cal = calibrate_level(
            requested_difficulty=requested,
            telemetry={"records": records},
            protocol=proto,
            calibration_version=CALIBRATION_ALGORITHM_VERSION,
            threshold_version=THRESHOLD_VERSION,
            sample_window=f"human-playtest:{path.name}",
            evidence_source_tier="human_playtest",
        )
        levels_report.append({
            "level_id": level_id,
            "room_count": room_count,
            "requested_difficulty": requested,
            "sample_size": summary["sample_size"],
            "unaided_sample_size": summary["unaided_sample_size"],
            "evidence_status": cal["evidence_status"],
            "observed_difficulty": cal["observed_difficulty"],
            "calibrated_difficulty": cal["calibrated_difficulty"],
            "calibration_confidence": cal["calibration_confidence"],
            "calibrated_difficulty_eligible": cal["calibrated_difficulty_eligible"],
            "metrics": cal["metrics"],
            "cohorts": cohorts["cohorts"],
            "explanation_reasons": cal["explanation_reasons"],
        })

    room_group_reports: dict[str, Any] = {}
    for room_count, tiers in sorted(by_room_tier.items()):
        tier_summaries = {
            tier: aggregate_cohorts({"records": tier_records})["unaided_first_clear_summary"]
            for tier, tier_records in tiers.items()
        }
        if all(
            tier in tier_summaries and tier_summaries[tier].get("median_first_clear_seconds") is not None
            for tier in DIFFICULTY_TIERS
        ):
            room_group_reports[f"{room_count}_room"] = calibrate_room_group(room_count, tier_summaries, protocol=proto)

    calibrated_count = sum(1 for item in levels_report if item["evidence_status"] == "calibrated")
    return {
        "schema_version": "1.0.0",
        "evidence_source_tier": "human_playtest",
        "min_sample_size": MIN_SAMPLE_SIZE,
        "total_input_records": len(raw_rows),
        "levels_evaluated": len(levels_report),
        "levels_calibrated": calibrated_count,
        "levels": levels_report,
        "room_group_monotonicity": room_group_reports,
    }


def write_playtest_report_to_db(
    db_path: Path,
    grouped: dict[tuple[str, int, str], list[dict[str, Any]]],
    report: dict[str, Any],
    *,
    input_name: str,
    calibration_version: str = "human-import-1.0.0",
) -> dict[str, Any]:
    """Fail-closed append-only persistence of imported human calibration snapshots into V5 SQLite."""
    if not db_path.is_file():
        raise ValueError(f"DB_NOT_FOUND:{db_path}")
    if not calibration_version.strip():
        raise ValueError("INVALID_CALIBRATION_VERSION")

    proto = protocol_spec()
    with closing(sqlite3.connect(str(db_path))) as connection:
        connection.row_factory = sqlite3.Row
        tables = {r[0] for r in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        meta_row = connection.execute(
            "SELECT value FROM v5_metadata WHERE key='database_version'"
        ).fetchone()
        if (
            "v5_metadata" not in tables
            or "generated_levels" not in tables
            or meta_row is None
            or meta_row[0] != "5"
        ):
            raise ValueError("NOT_A_V5_DATABASE")
        calibration_storage.migrate(connection)

        written_ids: list[str] = []
        try:
            connection.execute("BEGIN IMMEDIATE")
            for item in report["levels"]:
                level_id = item["level_id"]
                room_count = item["room_count"]
                requested = item["requested_difficulty"]
                records = grouped[(level_id, room_count, requested)]

                if item["sample_size"] == 0:
                    raise ValueError(f"NO_FIRST_TIME_NON_AUTHOR_SAMPLES:{level_id}")

                level_row = connection.execute(
                    "SELECT * FROM generated_levels WHERE level_id=?",
                    (level_id,),
                ).fetchone()
                if level_row is None:
                    raise ValueError(f"LEVEL_NOT_FOUND:{level_id}")

                metadata = json.loads(level_row["metadata_json"])
                if metadata.get("room_count") != room_count or metadata.get("difficulty") != requested:
                    raise ValueError(f"LEVEL_METADATA_MISMATCH:{level_id}")

                supplied_hashes = {
                    rec["definition_hash"] for rec in records if rec.get("definition_hash") is not None
                }
                if len(supplied_hashes) > 1 or (
                    supplied_hashes and next(iter(supplied_hashes)) != level_row["definition_hash"]
                ):
                    raise ValueError(f"DEFINITION_HASH_MISMATCH:{level_id}")

                current = calibration_storage.latest_calibration(
                    connection,
                    level_id,
                    definition_hash=level_row["definition_hash"],
                    requested_difficulty=requested,
                )
                profile = calibration_storage.resolve_structural_profile(
                    level_row, requested, current_summary=current,
                )
                cohorts = aggregate_cohorts({"records": records})
                cal = calibrate_level(
                    requested_difficulty=requested,
                    structural_profile=profile,
                    telemetry={"records": records},
                    protocol=proto,
                    calibration_version=calibration_version,
                    threshold_version=THRESHOLD_VERSION,
                    sample_window=f"human-playtest:{input_name}",
                    evidence_source_tier="human_playtest_import",
                    definition_hash=level_row["definition_hash"],
                )
                cal["cohort_summary"] = cohorts
                saved = calibration_storage.record_calibration(
                    connection,
                    level_row,
                    cal,
                    calibration_version=calibration_version,
                )
                written_ids.append(saved["calibration_id"])
            connection.commit()
        except Exception:
            if connection.in_transaction:
                connection.rollback()
            raise

    return {
        "db_path": str(db_path),
        "written_count": len(written_ids),
        "calibration_ids": written_ids,
        "definition_hash_unchanged": True,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Import anonymized human playtest logs for V5 calibration.")
    parser.add_argument("--input", type=Path, required=True, help="Path to anonymized JSON or JSONL playtest file.")
    parser.add_argument("--output", type=Path, default=None, help="Optional output JSON report path.")
    parser.add_argument("--write-db", type=Path, default=None, help="Optional V5 SQLite DB path for append-only persistence.")
    parser.add_argument("--calibration-version", default="human-import-1.0.0", help="Version tag when writing calibration rows.")
    args = parser.parse_args(argv)
    try:
        raw_rows = _load_raw_records(args.input)
        grouped = normalize_playtest_records(raw_rows)
        report = build_playtest_report(args.input)
        if args.write_db is not None:
            report["db_write_summary"] = write_playtest_report_to_db(
                args.write_db,
                grouped,
                report,
                input_name=args.input.name,
                calibration_version=args.calibration_version,
            )
    except (ValueError, json.JSONDecodeError, sqlite3.Error) as error:
        print(f"HUMAN PLAYTEST IMPORT FAILED: {error}", file=sys.stderr)
        return 1
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"HUMAN PLAYTEST CALIBRATION: levels={report['levels_evaluated']} "
        f"calibrated={report['levels_calibrated']} min_sample_size={report['min_sample_size']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
