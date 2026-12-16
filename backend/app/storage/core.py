"""SQLite connections and shared schema, independent of gameplay rules."""
import hashlib
import json
import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from .ai import AIStoreMixin
from .saves import SaveStoreMixin

def canonical(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def new_id() -> str:
    return uuid4().hex


def checksum(snapshot: dict) -> str:
    return hashlib.sha256(canonical({key: value for key, value in snapshot.items() if key != "checksum"}).encode("utf-8")).hexdigest()


def error_body(event_id: str, code: str, message: str, state=None) -> dict:
    return {"ok": False, "event_id": event_id, "error": {"code": code, "message": message}, "visible_state": state}



class CoreStore(AIStoreMixin, SaveStoreMixin):
    def __init__(self, path: str | Path):
        self.runtime_owner = new_id()
        self.path = str(path)
        if self.path == ":memory:":
            raise ValueError("Use a file-backed SQLite path so requests share state")
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with closing(self.connect()) as connection:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY, token_hash TEXT NOT NULL,
                    state_json TEXT NOT NULL, created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS events (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT, event_id TEXT NOT NULL UNIQUE,
                    session_id TEXT, created_at TEXT NOT NULL, operation TEXT NOT NULL,
                    outcome TEXT NOT NULL, request_json TEXT, result_json TEXT NOT NULL,
                    revision_before INTEGER, revision_after INTEGER, generation TEXT
                );
                CREATE TABLE IF NOT EXISTS action_receipts (
                    session_id TEXT NOT NULL, request_id TEXT NOT NULL,
                    request_hash TEXT NOT NULL, generation TEXT NOT NULL,
                    response_json TEXT NOT NULL, http_status INTEGER NOT NULL,
                    PRIMARY KEY (session_id, request_id)
                );
                CREATE TABLE IF NOT EXISTS saves (
                    session_id TEXT PRIMARY KEY REFERENCES sessions(session_id),
                    snapshot_json TEXT NOT NULL, summary_json TEXT NOT NULL
                );
            """)

            self.migrate_ai(connection)
            self.migrate_saves(connection)

    def connect(self):
        connection = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA busy_timeout=10000")
        return connection

    @contextmanager
    def transaction(self):
        connection = self.connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()
