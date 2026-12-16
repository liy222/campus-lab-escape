#!/usr/bin/env python3
"""Import anonymized human playtest logs and run unbiased V5 difficulty calibration.

Reads external JSON or JSONL playtest records, isolates author/repeat/assisted/external-walkthrough
cohorts with the first-time non-author denominator. Reads input once. Optional --write-db
appends calibration rows in an explicit V5 database, never changing player progress.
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


Group = tuple[str, int, str]
Groups = dict[Group, list[dict[str, Any]]]


def _load_raw_records(path: Path, data: bytes) -> list[dict[str, Any]]:
    text = data.decode("utf-8-sig").strip()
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
    definitions: dict[str, tuple[int, str, str | None]] = {}
    for index, row in enumerate(raw_rows):
        missing = [field for field in REQUIRED_FIELDS if field not in row]
        if missing:
            raise ValueError(f"MISSING_REQUIRED_FIELDS:{','.join(missing)}")
        if not all(isinstance(row[k], str) for k in ("player_id", "level_id")):
            raise ValueError("INVALID_IDENTIFIER")
        player_id = row["player_id"].strip()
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
        if completed and (elapsed is None or elapsed == 0):
            raise ValueError("COMPLETED_REQUIRES_ELAPSED_SECONDS")
        hint_count = _non_neg_int(row, "hint_count", 0)
        companion_count = _non_neg_int(row, "companion_count", 0)
        mistakes = _non_neg_int(row, "mistakes", 0)
        abandoned = _strict_bool(row, "abandoned", not completed)
        if completed and abandoned:
            raise ValueError("CONFLICTING_OUTCOME")
        started_at = str(row.get("started_at") or "")
        attempt_order = _non_neg_int(row, "attempt_index", index)
        raw_hash = row.get("definition_hash")
        if raw_hash is not None and (not isinstance(raw_hash, str) or not raw_hash.strip()):
            raise ValueError("INVALID_DEFINITION_HASH")
        definition_hash = raw_hash.strip() if isinstance(raw_hash, str) else None

        identity = (room_count, requested, definition_hash)
        if definitions.setdefault(level_id, identity) != identity:
            raise ValueError(f"INCONSISTENT_LEVEL_DEFINITION:{level_id}")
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


def _read_batch(
    path: Path, batch_id: str | None, verified_manifest: Path | None,
) -> tuple[Groups, dict[str, Any]]:
    if batch_id is not None and not _BATCH_ID_RE.fullmatch(batch_id):
        raise ValueError("MISSING_OR_INVALID_BATCH_ID")
    if not path.is_file():
        raise ValueError(f"INPUT_NOT_FOUND:{path}")
    data = path.read_bytes()
    rows = _load_raw_records(path, data)
    source_sha256 = hashlib.sha256(data).hexdigest()
    tier, status, manifest = _validate_verified_manifest(
        verified_manifest, batch_id=batch_id, source_sha256=source_sha256,
    )
    return normalize_playtest_records(rows), {
        "schema_version": "2.0.0", "batch_id": batch_id, "source_sha256": source_sha256,
        "verification_status": status, "manifest_sha256": manifest,
        "evidence_source_tier": tier, "min_sample_size": MIN_SAMPLE_SIZE,
        "total_input_records": len(rows),
    }


def _evaluate_batch(
    grouped: Groups,
    report: dict[str, Any],
    *,
    input_name: str,
    calibration_version: str = CALIBRATION_ALGORITHM_VERSION,
    profiles: dict[str, dict[str, Any]] | None = None,
    duplicate_counts: dict[str, int] | None = None,
) -> dict[str, dict[str, Any]]:
    """Use exactly the same, already deduplicated rows for all batch comparisons."""
    proto = protocol_spec()
    pools: dict[int, dict[str, list[dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))
    for (_, rooms, tier), records in grouped.items():
        pools[rooms][tier].extend(records)
    baselines = {}
    reference_audit = {}
    room_reports = {}
    for rooms, pools_by_tier in sorted(pools.items()):
        stats = {
            tier: aggregate_cohorts({"records": records})["unaided_first_clear_summary"]
            for tier, records in pools_by_tier.items()
        }
        # The denominator for a rate includes every eligible first attempt.
        # A time comparator has a separate denominator: unaided completions.
        # An anomaly or an incorrectly labelled pool must not raise confidence.
        baselines[rooms] = {}
        reference_audit[str(rooms)] = {}
        for tier in ("easy", "normal"):
            if tier not in stats:
                continue
            sample = stats[tier]
            reference = calibrate_level(
                requested_difficulty=tier, telemetry={"records": pools_by_tier[tier]},
                room_baseline=baselines[rooms], protocol=proto)
            completions = reference["cohort_summary"]["unaided_first_clear_summary"]["unaided_first_clears"]
            usable = (reference["evidence_status"] == "calibrated"
                      and reference["calibrated_difficulty"] == tier
                      and completions >= MIN_SAMPLE_SIZE
                      and (sample["median_first_clear_seconds"] or 0) > 0)
            reference_audit[str(rooms)][tier] = {
                "sample_size": sample["sample_size"], "timed_completions": completions,
                "status": reference["evidence_status"], "observed": reference["observed_difficulty"],
                "accepted_as_reference": usable,
            }
            if usable:
                baselines[rooms][tier] = sample["median_first_clear_seconds"]
        if all(t in stats and stats[t]["median_first_clear_seconds"] is not None for t in DIFFICULTY_TIERS):
            room_reports[f"{rooms}_room"] = calibrate_room_group(rooms, stats, protocol=proto)

    outputs, levels = {}, []
    batch_id = report["batch_id"]
    for (level_id, rooms, requested), records in sorted(grouped.items()):
        # A level must never provide its own comparator if its observed tier differs.
        baseline = {t: v for t, v in baselines[rooms].items() if t != requested}
        cal = calibrate_level(
            requested_difficulty=requested,
            structural_profile=(profiles or {}).get(level_id),
            telemetry={"records": records},
            room_baseline=baseline,
            protocol=proto,
            calibration_version=calibration_version,
            threshold_version=THRESHOLD_VERSION,
            sample_window=f"batch:{batch_id}" if batch_id else f"human-playtest:{input_name}",
            evidence_source_tier=report["evidence_source_tier"],
            definition_hash=records[0]["definition_hash"],
        )
        cohorts = cal["cohort_summary"]
        summary = cohorts["unaided_first_clear_summary"]
        cal["room_baseline_seconds"] = baseline
        outputs[level_id] = cal
        levels.append({
            "level_id": level_id, "room_count": rooms, "requested_difficulty": requested,
            "sample_size": summary["sample_size"], "unaided_sample_size": summary["unaided_sample_size"],
            "cohorts": cohorts["cohorts"],
            "cross_batch_deduped_records": (duplicate_counts or {}).get(level_id, 0),
            **{k: cal[k] for k in (
                "evidence_status", "observed_difficulty", "calibrated_difficulty",
                "calibration_confidence", "calibrated_difficulty_eligible",
                "room_baseline_seconds", "room_baseline_checked", "unaided_rate_ci_95",
                "metrics", "explanation_reasons",
            )},
        })
    report.update(
        levels=levels, levels_evaluated=len(levels),
        levels_calibrated=sum(item["evidence_status"] == "calibrated" for item in levels),
        room_group_monotonicity=room_reports, room_reference_audit=reference_audit,
    )
    return outputs


def build_playtest_report(
    path: Path, *, batch_id: str | None = None, verified_manifest: Path | None = None,
) -> dict[str, Any]:
    grouped, report = _read_batch(path, batch_id, verified_manifest)
    _evaluate_batch(grouped, report, input_name=path.name)
    return report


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
    if report.get("batch_id") != batch_id:
        raise ValueError("BATCH_ID_MISMATCH")
    with closing(sqlite3.connect(str(db_path))) as connection:
        connection.row_factory = sqlite3.Row
        tables = {r[0] for r in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not {"v5_metadata", "generated_levels"}.issubset(tables):
            raise ValueError("NOT_A_V5_DATABASE")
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
        counts: dict[str, int] = {}
        adjusted: Groups = {}
        level_rows, profiles = {}, {}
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
                    len(grouped),
                    total_records,
                    imported_at,
                ),
            )

            for key, raw_records in sorted(grouped.items()):
                level_id, room_count, requested = key
                counts[level_id] = 0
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
                        counts[level_id] += 1
                    elif pid not in prior_players:
                        new_players.add(pid)
                    adjusted_records.append(rec_copy)

                adjusted[key] = adjusted_records
                level_rows[level_id] = level_row
                current = calibration_storage.latest_calibration(
                    connection,
                    level_id,
                    definition_hash=level_row["definition_hash"],
                    requested_difficulty=requested,
                )
                profiles[level_id] = calibration_storage.resolve_structural_profile(
                    level_row, requested, current_summary=current,
                )
                for pid in sorted(new_players):
                    connection.execute(
                        """INSERT OR IGNORE INTO playtest_import_players(
                            level_id, player_id, first_batch_id, first_imported_at
                        ) VALUES(?,?,?,?)""",
                        (level_id, pid, batch_id, imported_at),
                    )

            results = _evaluate_batch(
                adjusted, report, input_name=input_name, calibration_version=calibration_version,
                profiles=profiles, duplicate_counts=counts,
            )
            for level_id, cal in results.items():
                if not cal["sample_size"]:
                    raise ValueError(f"NO_FIRST_TIME_NON_AUTHOR_SAMPLES:{level_id}")
                level_row = level_rows[level_id]
                cal["import_audit"] = {
                    "batch_id": batch_id,
                    "source_sha256": source_sha256,
                    "verification_status": verification_status,
                    "manifest_sha256": manifest_sha256,
                    "cross_batch_deduped_records": counts[level_id],
                }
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
        "batch_id": batch_id,
        "source_sha256": source_sha256,
        "verification_status": verification_status,
        "cross_batch_deduped_records": sum(counts.values()),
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
    output = None
    committed = False
    try:
        if args.output and any(
            other and (args.output.resolve() == other.resolve() or
                       (args.output.exists() and other.exists() and args.output.samefile(other)))
            for other in (args.input, args.write_db, args.verified_manifest)
        ):
            raise ValueError("OUTPUT_OVERLAPS_INPUT_OR_DATABASE")
        grouped, report = _read_batch(args.input, args.batch_id, args.verified_manifest)
        # Reserve the destination before any database changes. Never truncate a
        # previous report or a database via an accidental --output argument.
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            output = args.output.open("x", encoding="utf-8", newline="\n")
        if args.write_db is not None:
            report["db_write_summary"] = write_playtest_report_to_db(
                args.write_db,
                grouped,
                report,
                input_name=args.input.name,
                batch_id=args.batch_id,
                calibration_version=args.calibration_version,
            )
            committed = True
        else:
            _evaluate_batch(grouped, report, input_name=args.input.name)
        if output is not None:
            with output:
                output.write(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    except (ValueError, OSError, OverflowError, sqlite3.Error) as error:
        if output is not None:
            output.close()
            args.output.unlink(missing_ok=True)
        if committed:
            print("DATABASE COMMITTED. Report write failed. Check the batch ID before retrying.", file=sys.stderr)
        print(f"HUMAN PLAYTEST IMPORT FAILED: {error}", file=sys.stderr)
        return 1
    print(
        f"HUMAN PLAYTEST CALIBRATION: levels={report['levels_evaluated']} "
        f"calibrated={report['levels_calibrated']} min_sample_size={report['min_sample_size']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
