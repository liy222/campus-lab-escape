"""Independent append-only persistence for versioned level difficulty calibrations.

Never alters existing V5 primary tables (generated_levels, sessions, saves,
shared_levels, challenge_attempts) and never mutates frozen definition_hash,
requested_difficulty, answers, or historical scores.
"""
from __future__ import annotations

from contextlib import closing
from copy import deepcopy
from threading import Lock
import json
from typing import Any

from .core import canonical, new_id, utc_now
from ..domain.difficulty_calibration import (
    THRESHOLD_VERSION, calibrate_level, extract_structural_profile, summarize_attempt_rows,
)
from ..domain.generated import CompiledLevel, compile_level

_STRUCTURAL_PROFILE_CACHE: dict[tuple[str, str], dict[str, Any]] = {}
_STRUCTURAL_PROFILE_CACHE_LIMIT = 256
_CACHE_LOCK = Lock()


def _cache_structural_profile(definition_hash: str, requested_difficulty: str, profile: dict[str, Any]) -> None:
    key = (definition_hash, requested_difficulty)
    with _CACHE_LOCK:
        if key not in _STRUCTURAL_PROFILE_CACHE and len(_STRUCTURAL_PROFILE_CACHE) >= _STRUCTURAL_PROFILE_CACHE_LIMIT:
            del _STRUCTURAL_PROFILE_CACHE[next(iter(_STRUCTURAL_PROFILE_CACHE))]
        _STRUCTURAL_PROFILE_CACHE[key] = deepcopy(profile)



def resolve_structural_profile(
    level_row,
    requested_difficulty: str,
    *,
    compiled: CompiledLevel | None = None,
    current_summary: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return cached structural profile when possible, compiling only once on cache miss."""
    definition_hash = level_row["definition_hash"]
    if compiled is not None and compiled.definition_hash != definition_hash:
        raise ValueError("DEFINITION_HASH")
    with _CACHE_LOCK:
        cached = _STRUCTURAL_PROFILE_CACHE.get((definition_hash, requested_difficulty))
    if cached is not None:
        return deepcopy(cached)

    if compiled is not None:
        profile = extract_structural_profile(compiled, requested_difficulty=requested_difficulty)
    elif (
        isinstance(current_summary, dict)
        and current_summary.get("calibration_id") is not None
        and current_summary.get("definition_hash") == definition_hash
        and isinstance(current_summary.get("structural_profile"), dict)
        and current_summary["structural_profile"].get("definition_hash") == definition_hash
        and current_summary["structural_profile"].get("proxy_version") == "action_density_v1"
    ):
        profile = deepcopy(current_summary["structural_profile"])
    else:
        profile = None
    if profile is not None:
        _cache_structural_profile(definition_hash, requested_difficulty, profile)
        return profile

    private = json.loads(level_row["definition_json"])
    metadata = json.loads(level_row["metadata_json"])
    fresh = compile_level(
        private["draft"],
        metadata["room_count"],
        requested_difficulty,
        policy_version=private["policy_version"],
    )
    if fresh.definition_hash != definition_hash:
        raise ValueError("DEFINITION_HASH")
    profile = extract_structural_profile(fresh, requested_difficulty=requested_difficulty)
    _cache_structural_profile(definition_hash, requested_difficulty, profile)
    return profile


def migrate(connection) -> None:
    """Create independent sidecar calibration tables without altering main V5 tables."""
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS level_calibrations (
            calibration_id TEXT PRIMARY KEY,
            level_id TEXT NOT NULL REFERENCES generated_levels(level_id),
            definition_hash TEXT NOT NULL,
            requested_difficulty TEXT NOT NULL,
            calibration_version TEXT NOT NULL,
            threshold_version TEXT NOT NULL,
            sample_window TEXT NOT NULL,
            evidence_status TEXT NOT NULL,
            observed_difficulty TEXT,
            calibrated_difficulty TEXT,
            calibration_confidence TEXT NOT NULL,
            calibrated_difficulty_eligible INTEGER NOT NULL CHECK(calibrated_difficulty_eligible IN (0, 1)),
            display_label TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            recorded_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS level_calibrations_lookup
            ON level_calibrations(level_id, recorded_at DESC, calibration_id DESC);
        CREATE TABLE IF NOT EXISTS challenge_attempt_calibrations (
            attempt_id TEXT PRIMARY KEY REFERENCES challenge_attempts(attempt_id),
            share_id TEXT NOT NULL REFERENCES shared_levels(share_id),
            level_id TEXT NOT NULL REFERENCES generated_levels(level_id),
            calibration_id TEXT,
            calibration_version TEXT NOT NULL,
            calibrated_difficulty TEXT,
            evidence_status TEXT NOT NULL,
            calibration_confidence TEXT NOT NULL,
            sample_window TEXT NOT NULL,
            display_label TEXT NOT NULL,
            recorded_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS playtest_import_batches (
            batch_id TEXT PRIMARY KEY,
            source_sha256 TEXT NOT NULL UNIQUE,
            input_filename TEXT NOT NULL,
            verification_status TEXT NOT NULL,
            manifest_sha256 TEXT,
            level_count INTEGER NOT NULL,
            record_count INTEGER NOT NULL,
            imported_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS playtest_import_players (
            level_id TEXT NOT NULL,
            player_id TEXT NOT NULL,
            first_batch_id TEXT NOT NULL REFERENCES playtest_import_batches(batch_id),
            first_imported_at TEXT NOT NULL,
            PRIMARY KEY(level_id, player_id)
        );
        """
    )


def default_uncalibrated_summary(
    level_id: str,
    *,
    definition_hash: str,
    requested_difficulty: str,
) -> dict[str, Any]:
    """Read-only default calibration metadata for levels without human calibration samples."""
    return {
        "calibration_id": None,
        "level_id": level_id,
        "definition_hash": definition_hash,
        "definition_hash_unchanged": True,
        "requested_difficulty": requested_difficulty,
        "observed_difficulty": None,
        "calibrated_difficulty": None,
        "calibration_confidence": "low",
        "calibration_version": "0.0.0-rule",
        "threshold_version": THRESHOLD_VERSION,
        "sample_window": "uncollected",
        "sample_size": 0,
        "evidence_status": "uncalibrated",
        "evidence_source_tier": "rule_only",
        "calibrated_difficulty_eligible": False,
        "display_label": "规则难度（待实测）",
        "explanation_reasons": ["尚无独立无辅助首次通关样本，当前展示为基于结构规则的预设难度。"],
        "recorded_at": None,
    }


def _row_to_summary(row) -> dict[str, Any]:
    payload = json.loads(row["payload_json"])
    return {
        "calibration_id": row["calibration_id"],
        "level_id": row["level_id"],
        "definition_hash": row["definition_hash"],
        "definition_hash_unchanged": True,
        "requested_difficulty": row["requested_difficulty"],
        "observed_difficulty": row["observed_difficulty"],
        "calibrated_difficulty": row["calibrated_difficulty"],
        "calibration_confidence": row["calibration_confidence"],
        "calibration_version": row["calibration_version"],
        "threshold_version": row["threshold_version"],
        "sample_window": row["sample_window"],
        "sample_size": int(payload.get("sample_size") or 0),
        "evidence_status": row["evidence_status"],
        "evidence_source_tier": payload.get("evidence_source_tier", "rule_only"),
        "calibrated_difficulty_eligible": bool(row["calibrated_difficulty_eligible"]),
        "display_label": row["display_label"],
        "explanation_reasons": list(payload.get("explanation_reasons") or []),
        "structural_profile": payload.get("structural_profile"),
        "metrics": payload.get("metrics"),
        "recorded_at": row["recorded_at"],
    }


def latest_calibration(
    connection,
    level_id: str,
    *,
    definition_hash: str,
    requested_difficulty: str,
) -> dict[str, Any]:
    """Return latest append-only calibration snapshot, or read-only rule default."""
    row = connection.execute(
        "SELECT * FROM level_calibrations WHERE level_id=? ORDER BY rowid DESC LIMIT 1",
        (level_id,),
    ).fetchone()
    if row is None:
        return default_uncalibrated_summary(
            level_id,
            definition_hash=definition_hash,
            requested_difficulty=requested_difficulty,
        )
    return _row_to_summary(row)


def calibration_history(connection, level_id: str) -> list[dict[str, Any]]:
    """Return full chronological append-only calibration history for a level."""
    rows = connection.execute(
        "SELECT * FROM level_calibrations WHERE level_id=? ORDER BY rowid ASC",
        (level_id,),
    ).fetchall()
    return [_row_to_summary(row) for row in rows]


def record_calibration(
    connection,
    level_row,
    calibration_result: dict[str, Any],
    *,
    sample_window: str | None = None,
    calibration_version: str | None = None,
) -> dict[str, Any]:
    """Append a new calibration version without modifying generated_levels or prior rows."""
    metadata = json.loads(level_row["metadata_json"])
    expected_hash = level_row["definition_hash"]
    expected_difficulty = metadata["difficulty"]
    supplied_hash = calibration_result.get("definition_hash")
    if supplied_hash is not None and supplied_hash != expected_hash:
        raise ValueError("DEFINITION_HASH")
    if calibration_result.get("requested_difficulty") != expected_difficulty:
        raise ValueError("REQUESTED_DIFFICULTY_IMMUTABLE")

    cal_id = new_id()
    version = str(calibration_version or calibration_result.get("calibration_version") or "1.0.0")
    threshold_ver = str(calibration_result.get("threshold_version") or THRESHOLD_VERSION)
    window = str(sample_window or calibration_result.get("sample_window") or "uncollected")
    recorded_at = utc_now()

    payload = {
        **calibration_result,
        "calibration_id": cal_id,
        "level_id": level_row["level_id"],
        "definition_hash": expected_hash,
        "definition_hash_unchanged": True,
        "requested_difficulty": expected_difficulty,
        "calibration_version": version,
        "threshold_version": threshold_ver,
        "sample_window": window,
        "recorded_at": recorded_at,
    }
    connection.execute(
        """INSERT INTO level_calibrations(
            calibration_id, level_id, definition_hash, requested_difficulty,
            calibration_version, threshold_version, sample_window, evidence_status,
            observed_difficulty, calibrated_difficulty, calibration_confidence,
            calibrated_difficulty_eligible, display_label, payload_json, recorded_at
        ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            cal_id,
            level_row["level_id"],
            expected_hash,
            expected_difficulty,
            version,
            threshold_ver,
            window,
            str(calibration_result.get("evidence_status") or "uncalibrated"),
            calibration_result.get("observed_difficulty"),
            calibration_result.get("calibrated_difficulty"),
            str(calibration_result.get("calibration_confidence") or "low"),
            int(bool(calibration_result.get("calibrated_difficulty_eligible"))),
            str(calibration_result.get("display_label") or "规则难度（待实测）"),
            canonical(payload),
            recorded_at,
        ),
    )
    row = connection.execute(
        "SELECT * FROM level_calibrations WHERE calibration_id=?",
        (cal_id,),
    ).fetchone()
    return _row_to_summary(row)


def refresh_live_calibration_post_commit(
    database, share_id: str, *, compiled: CompiledLevel | None = None,
) -> dict[str, Any] | None:
    """Compute from a read snapshot and append only after an optimistic recheck."""
    with closing(database.base.connect()) as connection:
        # Retry only if this share's terminal attempts or this level's calibration changed.
        # Bound retries so concurrent completions cannot starve a committed action.
        for _ in range(3):
            with connection:
                connection.execute("BEGIN")
                level = connection.execute(
                    """SELECT g.*, s.author_id FROM shared_levels s
                       JOIN generated_levels g ON g.level_id=s.level_id WHERE s.share_id=?""",
                    (share_id,),
                ).fetchone()
                if level is None:
                    return None
                rows = connection.execute(
                    """SELECT attempt_id, user_id, status, started_ms, started_at, finished_at,
                              elapsed_ms, hint_count, companion_count
                       FROM challenge_attempts WHERE share_id=? AND status IN ('finished', 'practice')
                       ORDER BY started_ms ASC, attempt_id ASC""",
                    (share_id,),
                ).fetchall()
                if not rows:
                    return None
                attempt_fingerprint = tuple(
                    (row["attempt_id"], row["status"], row["finished_at"]) for row in rows
                )
                metadata = json.loads(level["metadata_json"])
                requested = metadata["difficulty"]
                definition_hash = level["definition_hash"]
                current = latest_calibration(
                    connection, level["level_id"], definition_hash=definition_hash,
                    requested_difficulty=requested,
                )

            report = summarize_attempt_rows(rows, author_id=level["author_id"])
            telemetry = report["unaided_first_clear_summary"]
            source = "live_challenge_attempts"
            if (current["calibration_id"] is not None and current["evidence_source_tier"] != source
                    and telemetry["sample_size"] <= current["sample_size"]):
                return None

            profile = resolve_structural_profile(
                level, requested, compiled=compiled, current_summary=current,
            )
            end = max(row["finished_at"] or row["started_at"] for row in rows)
            result = calibrate_level(
                requested_difficulty=requested,
                structural_profile=profile,
                telemetry=telemetry,
                sample_window=f'{rows[0]["started_at"]}/{end}',
                evidence_source_tier=source,
                definition_hash=definition_hash,
            )
            result["cohort_summary"] = report
            core_fields = (
                "sample_size", "evidence_status", "observed_difficulty",
                "calibrated_difficulty", "calibration_confidence",
            )
            if all(result[key] == current[key] for key in core_fields):
                return None

            with connection:
                connection.execute("BEGIN IMMEDIATE")
                latest = connection.execute(
                    "SELECT calibration_id FROM level_calibrations WHERE level_id=? ORDER BY rowid DESC LIMIT 1",
                    (level["level_id"],),
                ).fetchone()
                latest_id = latest["calibration_id"] if latest else None
                current_rows = connection.execute(
                    """SELECT attempt_id, status, finished_at
                       FROM challenge_attempts WHERE share_id=? AND status IN ('finished', 'practice')
                       ORDER BY started_ms ASC, attempt_id ASC""",
                    (share_id,),
                ).fetchall()
                current_fingerprint = tuple(
                    (row["attempt_id"], row["status"], row["finished_at"]) for row in current_rows
                )
                if latest_id != current["calibration_id"] or current_fingerprint != attempt_fingerprint:
                    continue
                count = connection.execute(
                    "SELECT COUNT(*) FROM level_calibrations WHERE level_id=?", (level["level_id"],),
                ).fetchone()[0]
                return record_calibration(connection, level, result, calibration_version=f"live-{count + 1}")
    return None


def bind_attempt_calibration(
    connection,
    attempt_id: str,
    share_id: str,
    level_id: str,
    *,
    definition_hash: str,
    requested_difficulty: str,
) -> dict[str, Any]:
    """Atomically bind a newly started challenge attempt to the active calibration snapshot."""
    current = latest_calibration(
        connection,
        level_id,
        definition_hash=definition_hash,
        requested_difficulty=requested_difficulty,
    )
    recorded_at = utc_now()
    connection.execute(
        """INSERT OR IGNORE INTO challenge_attempt_calibrations(
            attempt_id, share_id, level_id, calibration_id, calibration_version,
            calibrated_difficulty, evidence_status, calibration_confidence,
            sample_window, display_label, recorded_at
        ) VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
        (
            attempt_id,
            share_id,
            level_id,
            current["calibration_id"],
            current["calibration_version"],
            current["calibrated_difficulty"],
            current["evidence_status"],
            current["calibration_confidence"],
            current["sample_window"],
            current["display_label"],
            recorded_at,
        ),
    )
    return attempt_calibration_snapshot(connection, attempt_id) or {
        "calibration_id": current["calibration_id"],
        "calibration_version": current["calibration_version"],
        "calibrated_difficulty": current["calibrated_difficulty"],
        "evidence_status": current["evidence_status"],
        "calibration_confidence": current["calibration_confidence"],
        "sample_window": current["sample_window"],
        "display_label": current["display_label"],
        "recorded_at": recorded_at,
    }


def _attempt_row_to_snapshot(row) -> dict[str, Any]:
    return {
        "calibration_id": row["calibration_id"],
        "calibration_version": row["calibration_version"],
        "calibrated_difficulty": row["calibrated_difficulty"],
        "evidence_status": row["evidence_status"],
        "calibration_confidence": row["calibration_confidence"],
        "sample_window": row["sample_window"],
        "display_label": row["display_label"],
        "recorded_at": row["recorded_at"],
    }


def attempt_calibration_snapshot(connection, attempt_id: str) -> dict[str, Any] | None:
    row = connection.execute(
        "SELECT * FROM challenge_attempt_calibrations WHERE attempt_id=?",
        (attempt_id,),
    ).fetchone()
    return _attempt_row_to_snapshot(row) if row is not None else None


def attempt_calibration_map(connection, attempt_ids: list[str]) -> dict[str, dict[str, Any]]:
    if not attempt_ids:
        return {}
    placeholders = ",".join("?" for _ in attempt_ids)
    rows = connection.execute(
        f"SELECT * FROM challenge_attempt_calibrations WHERE attempt_id IN ({placeholders})",
        tuple(attempt_ids),
    ).fetchall()
    return {row["attempt_id"]: _attempt_row_to_snapshot(row) for row in rows}
