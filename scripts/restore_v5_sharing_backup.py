"""Copy a pre-sharing V5 backup into a new file and verify the copy."""
from __future__ import annotations

import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3


def inspect(connection: sqlite3.Connection) -> dict[str, int]:
    if connection.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
        raise ValueError("SQLite quick_check failed")
    if connection.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise ValueError("SQLite foreign_key_check failed")
    metadata = dict(connection.execute("SELECT key, value FROM v5_metadata"))
    if metadata.get("database_version") != "5" or "sharing_schema_version" in metadata:
        raise ValueError("Expected a V5 backup taken before the sharing migration")
    names = {name for name, in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if names & {"shared_levels", "shared_sessions", "challenge_attempts", "shared_save_origins"}:
        raise ValueError("Unexpected sharing tables in a pre-sharing backup")
    return {
        "users": connection.execute("SELECT count(*) FROM users").fetchone()[0],
        "levels": connection.execute("SELECT count(*) FROM generated_levels").fetchone()[0],
        "sessions": connection.execute("SELECT count(*) FROM sessions").fetchone()[0],
        "save_slots": connection.execute("SELECT count(*) FROM save_slots").fetchone()[0],
        "legacy_saves": connection.execute("SELECT count(*) FROM saves").fetchone()[0],
    }


def restore_copy(backup: Path, destination: Path) -> dict[str, int]:
    source_path = backup.resolve(strict=True)
    if not source_path.is_file() or not source_path.stat().st_size:
        raise ValueError("The backup must be an existing, non-empty database file")
    target = destination.parent.resolve(strict=True) / destination.name
    if target.name != "game-v5.sqlite":
        raise ValueError("Name the new recovery copy game-v5.sqlite")
    if any(Path(str(target) + suffix).exists() for suffix in ("-journal", "-wal", "-shm")):
        raise ValueError("Use a fresh destination without SQLite sidecars")

    with closing(sqlite3.connect(source_path.as_uri() + "?mode=ro", uri=True)) as source:
        before = inspect(source)
        with target.open("xb"):
            pass
        try:
            with closing(sqlite3.connect(target)) as copied:
                source.backup(copied)
                after = inspect(copied)
                if before != after:
                    raise ValueError("Restored copy differs from backup")
        except (sqlite3.Error, ValueError) as error:
            raise ValueError("Discard this incomplete recovery copy") from error
    return after


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backup", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    try:
        counts = restore_copy(args.backup, args.destination)
    except (OSError, sqlite3.Error, ValueError) as error:
        parser.exit(1, f"Recovery copy failed: {error}\n")
    print(json.dumps({"status": "ok", "counts": counts}, sort_keys=True))


if __name__ == "__main__":
    main()
