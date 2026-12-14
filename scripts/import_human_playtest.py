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
import hashlib
import json
import math
from pathlib import Path
import re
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
from backend.app.storage.sqlite import utc_now  # noqa: E402

_BATCH_ID_RE = re.compile(r"^[A-Za-z0-9._:-]{3,64}$")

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


def _strict_bool(row: dict[str, Any], field: str, default: bool) -> bool:
    if field not in row:
        return default
    value = row[field]
    if type(value) is not bool:
        raise ValueError(f"INVALID_BOOL:{field}")
    return value


def _opt_strict_bool(row: dict[str, Any], field: str) -> bool | None:
    if field not in row or row[field] is None:
        return None
    value = row[field]
    if type(value) is not bool:
        raise ValueError(f"INVALID_BOOL:{field}")
    return value


def _non_neg_int(row: dict[str, Any], field: str, default: int = 0) -> int:
    value = row.get(field, default)
    if type(value) is not int or value < 0:
        raise ValueError(f"INVALID_INT:{field}")
    return value


def _opt_non_neg_float(row: dict[str, Any], field: str) -> float | None:
    value = row.get(field)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)) or value < 0:
        raise ValueError(f"INVALID_FLOAT:{field}")
    return float(value)


def _validate_verified_manifest(
    manifest_path: Path | None,
    *,
    batch_id: str | None,
    source_sha256: str,
) -> tuple[str, str, str | None]:
    if manifest_path is None:
        return "human_playtest_imported_unverified", "imported_unverified", None
    if not batch_id or not _BATCH_ID_RE.fullmatch(batch_id):
        raise ValueError("INVALID_VERIFIED_MANIFEST:MISSING_BATCH_ID")
    if not manifest_path.is_file():
        raise ValueError(f"INVALID_VERIFIED_MANIFEST:NOT_FOUND:{manifest_path}")
    manifest_bytes = manifest_path.read_bytes()
    manifest_data = json.loads(manifest_bytes.decode("utf-8-sig"))
    if not isinstance(manifest_data, dict):
        raise ValueError("INVALID_VERIFIED_MANIFEST:NOT_OBJECT")
    if manifest_data.get("batch_id") != batch_id or manifest_data.get("source_sha256") != source_sha256:
        raise ValueError("INVALID_VERIFIED_MANIFEST:FINGERPRINT_MISMATCH")
    for required_text in ("reviewer", "collected_at"):
        val = manifest_data.get(required_text)
        if not isinstance(val, str) or not val.strip():
            raise ValueError(f"INVALID_VERIFIED_MANIFEST:MISSING_{required_text.upper()}")
    return "human_playtest_verified", "verified", hashlib.sha256(manifest_bytes).hexdigest()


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
        abandoned = _strict_bool(row, "abandoned", not completed)
        started_at = str(row.get("started_at") or "")
        attempt_order = _non_neg_int(row, "attempt_index", index)
        raw_hash = row.get("definition_hash")
        if raw_hash is not None and (not isinstance(raw_hash, str) or not raw_hash.strip()):
            raise ValueError("INVALID_DEFINITION_HASH")
        definition_hash = raw_hash.strip() if isinstance(raw_hash, str) else None

        normalized = {
            "player_id": player_id,
            "definition_hash": definition_hash,
            "is_author": _strict_bool(row, "is_author", False),
            "explicit_repeat": _strict_bool(row, "repeat_attempt", False),
            "used_external_walkthrough": _strict_bool(row, "used_external_walkthrough", False),
            "assisted": _strict_bool(row, "assisted", False),
            "hint_count": hint_count,
            "companion_count": companion_count,
            "completed": completed,
            "abandoned": abandoned,
            "elapsed_seconds": elapsed if completed else None,
            "mistakes": mistakes,
            "post_full_hint_completed": _opt_strict_bool(row, "post_full_hint_completed"),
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


def build_playtest_report(
    path: Path,
    *,
    batch_id: str | None = None,
    verified_manifest: Path | None = None,
) -> dict[str, Any]:
    if batch_id is not None and not _BATCH_ID_RE.fullmatch(batch_id):
        raise ValueError("MISSING_OR_INVALID_BATCH_ID")
    raw_rows = _load_raw_records(path)
    source_sha256 = hashlib.sha256(path.read_bytes()).hexdigest()
    source_tier, verification_status, manifest_sha256 = _validate_verified_manifest(
        verified_manifest,
        batch_id=batch_id,
        source_sha256=source_sha256,
    )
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
            sample_window=f"batch:{batch_id}" if batch_id else f"human-playtest:{path.name}",
            evidence_source_tier=source_tier,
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
            "unaided_rate_ci_95": cal["unaided_rate_ci_95"],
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
        "schema_version": "2.0.0",
        "batch_id": batch_id,
        "source_sha256": source_sha256,
        "verification_status": verification_status,
        "manifest_sha256": manifest_sha256,
        "evidence_source_tier": source_tier,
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
    batch_id: str | None,
    calibration_version: str = f"human-import-{CALIBRATION_ALGORITHM_VERSION}",
) -> dict[str, Any]:
    """Fail-closed append-only persistence of imported human calibration snapshots into V5 SQLite."""
    if not db_path.is_file():
        raise ValueError(f"DB_NOT_FOUND:{db_path}")
    if not calibration_version.strip():
        raise ValueError("INVALID_CALIBRATION_VERSION")
    if not batch_id or not _BATCH_ID_RE.fullmatch(batch_id):
        raise ValueError("MISSING_OR_INVALID_BATCH_ID")

    source_sha256 = report["source_sha256"]
    verification_status = report["verification_status"]
    manifest_sha256 = report.get("manifest_sha256")
    source_tier = report["evidence_source_tier"]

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
        cross_batch_deduped = 0
        imported_at = utc_now()
        try:
            connection.execute("BEGIN IMMEDIATE")
            dup_batch = connection.execute(
                "SELECT batch_id, source_sha256 FROM playtest_import_batches WHERE batch_id=? OR source_sha256=?",
                (batch_id, source_sha256),
            ).fetchone()
            if dup_batch is not None:
                raise ValueError(f"DUPLICATE_PLAYTEST_IMPORT:{dup_batch['batch_id']}")

            total_records = sum(len(recs) for recs in grouped.values())
            connection.execute(
                """INSERT INTO playtest_import_batches(
                    batch_id, source_sha256, input_filename, verification_status,
                    manifest_sha256, level_count, record_count, imported_at
                ) VALUES(?,?,?,?,?,?,?,?)""",
                (
                    batch_id,
                    source_sha256,
                    input_name,
                    verification_status,
                    manifest_sha256,
                    len(report["levels"]),
                    total_records,
                    imported_at,
                ),
            )

            for item in report["levels"]:
                level_id = item["level_id"]
                room_count = item["room_count"]
                requested = item["requested_difficulty"]
                raw_records = grouped[(level_id, room_count, requested)]

                level_row = connection.execute(
                    "SELECT * FROM generated_levels WHERE level_id=?",
                    (level_id,),
                ).fetchone()
                if level_row is None:
                    raise ValueError(f"LEVEL_NOT_FOUND:{level_id}")

                metadata = json.loads(level_row["metadata_json"])
                if metadata.get("room_count") != room_count or metadata.get("difficulty") != requested:
                    raise ValueError(f"LEVEL_METADATA_MISMATCH:{level_id}")

                if any(rec.get("definition_hash") is None for rec in raw_records):
                    raise ValueError(f"MISSING_DEFINITION_HASH:{level_id}")
                supplied_hashes = {rec["definition_hash"] for rec in raw_records}
                if len(supplied_hashes) != 1 or next(iter(supplied_hashes)) != level_row["definition_hash"]:
                    raise ValueError(f"DEFINITION_HASH_MISMATCH:{level_id}")

                prior_players = {
                    row["player_id"]
                    for row in connection.execute(
                        "SELECT player_id FROM playtest_import_players WHERE level_id=?",
                        (level_id,),
                    ).fetchall()
                }
                adjusted_records: list[dict[str, Any]] = []
                new_players: set[str] = set()
                for rec in raw_records:
                    rec_copy = dict(rec)
                    pid = rec_copy["player_id"]
                    if pid in prior_players and not rec_copy["repeat_attempt"]:
                        rec_copy["repeat_attempt"] = True
                        cross_batch_deduped += 1
                    elif pid not in prior_players:
                        new_players.add(pid)
                    adjusted_records.append(rec_copy)

                cohorts = aggregate_cohorts({"records": adjusted_records})
                summary = cohorts["unaided_first_clear_summary"]
                if summary["sample_size"] == 0:
                    raise ValueError(f"NO_FIRST_TIME_NON_AUTHOR_SAMPLES:{level_id}")

                current = calibration_storage.latest_calibration(
                    connection,
                    level_id,
                    definition_hash=level_row["definition_hash"],
                    requested_difficulty=requested,
                )
                profile = calibration_storage.resolve_structural_profile(
                    level_row, requested, current_summary=current,
                )
                cal = calibrate_level(
                    requested_difficulty=requested,
                    structural_profile=profile,
                    telemetry={"records": adjusted_records},
                    protocol=proto,
                    calibration_version=calibration_version,
                    threshold_version=THRESHOLD_VERSION,
                    sample_window=f"batch:{batch_id}",
                    evidence_source_tier=source_tier,
                    definition_hash=level_row["definition_hash"],
                )
                cal["cohort_summary"] = cohorts
                cal["import_audit"] = {
                    "batch_id": batch_id,
                    "source_sha256": source_sha256,
                    "verification_status": verification_status,
                    "manifest_sha256": manifest_sha256,
                    "cross_batch_deduped_records": cross_batch_deduped,
                }
                saved = calibration_storage.record_calibration(
                    connection,
                    level_row,
                    cal,
                    calibration_version=calibration_version,
                )
                written_ids.append(saved["calibration_id"])

                for pid in sorted(new_players):
                    connection.execute(
                        """INSERT OR IGNORE INTO playtest_import_players(
                            level_id, player_id, first_batch_id, first_imported_at
                        ) VALUES(?,?,?,?)""",
                        (level_id, pid, batch_id, imported_at),
                    )

                item.update({
                    "sample_size": summary["sample_size"],
                    "unaided_sample_size": summary["unaided_sample_size"],
                    "evidence_status": cal["evidence_status"],
                    "observed_difficulty": cal["observed_difficulty"],
                    "calibrated_difficulty": cal["calibrated_difficulty"],
                    "calibration_confidence": cal["calibration_confidence"],
                    "calibrated_difficulty_eligible": cal["calibrated_difficulty_eligible"],
                    "unaided_rate_ci_95": cal["unaided_rate_ci_95"],
                    "metrics": cal["metrics"],
                    "cohorts": cohorts["cohorts"],
                    "explanation_reasons": cal["explanation_reasons"],
                })
            report["levels_calibrated"] = sum(
                1 for item in report["levels"] if item["evidence_status"] == "calibrated"
            )
            connection.commit()
        except Exception:
            if connection.in_transaction:
                connection.rollback()
            raise

    return {
        "db_path": str(db_path),
        "batch_id": batch_id,
        "source_sha256": source_sha256,
        "verification_status": verification_status,
        "cross_batch_deduped_records": cross_batch_deduped,
        "written_count": len(written_ids),
        "calibration_ids": written_ids,
        "definition_hash_unchanged": True,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Import anonymized human playtest logs for V5 calibration.")
    parser.add_argument("--input", type=Path, required=True, help="Path to anonymized JSON or JSONL playtest file.")
    parser.add_argument("--output", type=Path, default=None, help="Optional output JSON report path.")
    parser.add_argument("--write-db", type=Path, default=None, help="Optional V5 SQLite DB path for append-only persistence.")
    parser.add_argument("--batch-id", default=None, help="Unique experiment batch ID (required when --write-db is set).")
    parser.add_argument("--verified-manifest", type=Path, default=None, help="Optional reviewer signoff JSON manifest upgrading tier to human_playtest_verified.")
    parser.add_argument("--calibration-version", default=f"human-import-{CALIBRATION_ALGORITHM_VERSION}", help="Version tag when writing calibration rows.")
    args = parser.parse_args(argv)
    try:
        raw_rows = _load_raw_records(args.input)
        grouped = normalize_playtest_records(raw_rows)
        report = build_playtest_report(
            args.input,
            batch_id=args.batch_id,
            verified_manifest=args.verified_manifest,
        )
        if args.write_db is not None:
            report["db_write_summary"] = write_playtest_report_to_db(
                args.write_db,
                grouped,
                report,
                input_name=args.input.name,
                batch_id=args.batch_id,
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
