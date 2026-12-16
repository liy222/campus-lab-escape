"""Compare actual ranking reads against a transactionally maintained best row."""
from contextlib import contextmanager
import json
from statistics import median
import sqlite3
from time import perf_counter_ns

from backend.app.storage import calibration
from backend.app.storage.sharing import SharingDatabaseMixin


ATTEMPTS = """
CREATE TABLE challenge_attempts (
  attempt_id TEXT PRIMARY KEY, share_id TEXT, user_id TEXT, status TEXT,
  elapsed_ms INTEGER, finished_at TEXT, hint_count INTEGER, companion_count INTEGER
);
CREATE INDEX challenge_ranking
  ON challenge_attempts(share_id,status,elapsed_ms,finished_at,attempt_id);
CREATE TABLE users(user_id TEXT PRIMARY KEY, username TEXT);
"""
MATERIALIZED = """
CREATE TABLE best_scores (
  attempt_id TEXT, share_id TEXT, user_id TEXT, status TEXT,
  elapsed_ms INTEGER, finished_at TEXT, hint_count INTEGER, companion_count INTEGER,
  PRIMARY KEY (share_id, user_id)
);
CREATE INDEX best_order ON best_scores(share_id,elapsed_ms,finished_at,attempt_id);
"""
UPSERT = """
INSERT INTO best_scores VALUES(?,?,?,?,?,?,?,?)
ON CONFLICT(share_id,user_id) DO UPDATE SET
  attempt_id=excluded.attempt_id, elapsed_ms=excluded.elapsed_ms,
  finished_at=excluded.finished_at, hint_count=excluded.hint_count, companion_count=excluded.companion_count
WHERE (excluded.elapsed_ms,excluded.finished_at,excluded.attempt_id) <
      (best_scores.elapsed_ms,best_scores.finished_at,best_scores.attempt_id)
"""
RANK_BEST = """
SELECT b.*, u.username, ROW_NUMBER() OVER(ORDER BY elapsed_ms,finished_at,attempt_id) AS rank
FROM best_scores b JOIN users u ON b.user_id=u.user_id WHERE share_id=? ORDER BY rank
"""
REBUILD = """
INSERT INTO best_scores
SELECT attempt_id,share_id,user_id,status,elapsed_ms,finished_at,hint_count,companion_count
FROM (
  SELECT a.*,ROW_NUMBER() OVER(PARTITION BY share_id,user_id ORDER BY elapsed_ms,finished_at,attempt_id) AS choice
  FROM challenge_attempts a WHERE status='finished' AND elapsed_ms IS NOT NULL
) WHERE choice=1
"""


class FixtureDatabase(SharingDatabaseMixin):
    def __init__(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row
        self.connection.executescript(ATTEMPTS)
        calibration.migrate(self.connection)

    @contextmanager
    def transaction(self):
        yield self.connection

    def _accessible_share(self, connection, uid, share_id):
        return {"author_id": "0000", "metadata_json": '{"difficulty":"normal"}',
                "level_id": "fixture-level", "definition_hash": "a" * 64}

    def derived_leaderboard(self, uid, share_id):
        with self.transaction() as connection:
            share = self._accessible_share(connection, uid, share_id)
            rows = connection.execute(RANK_BEST, (share_id,)).fetchall()
            summary = calibration.latest_calibration(
                connection, share["level_id"], definition_hash=share["definition_hash"],
                requested_difficulty=json.loads(share["metadata_json"])["difficulty"])
            snapshots = calibration.attempt_calibration_map(connection, [r["attempt_id"] for r in rows])
        fields = ("rank", "attempt_id", "username", "elapsed_ms", "finished_at", "hint_count", "companion_count")
        def public(row):
            snap = snapshots.get(row["attempt_id"])
            return {k: row[k] for k in fields} | {
                "is_author": row["user_id"] == share["author_id"],
                "calibration_version": snap["calibration_version"] if snap else "0.0.0-rule",
                "calibration_sample_window": snap["sample_window"] if snap else "uncollected",
                "calibration_evidence_status": snap["evidence_status"] if snap else "uncalibrated",
            }
        return {"share_id": share_id, "entries": [public(row) for row in rows[:50]],
                "own_entry": next((public(row) for row in rows if row["user_id"] == uid), None),
                "total_players": len(rows), "leaderboard_scope": "per_level_fastest_time",
                "level_calibration": summary}


def timed(operation):
    start = perf_counter_ns()
    operation()
    return round((perf_counter_ns() - start) / 1e6, 4)


def compare(players):
    db = FixtureDatabase()
    c = db.connection
    c.executescript(MATERIALIZED)
    users = [(f"{n:04d}", f"fixture-{n}") for n in range(players)]
    rows = [(f"{attempt:02d}-{uid}", "fixture", uid, "finished",
             10_000 + n * 10 + (20 - attempt) // 2, f"2026-11-25T00:00:{attempt // 2:02d}Z",
             attempt % 3, attempt % 2)
            for attempt in range(20) for n, (uid, _) in enumerate(users)]
    try:
        with c:
            c.executemany("INSERT INTO users VALUES(?,?)", users)
            c.executemany("INSERT INTO challenge_attempts VALUES(?,?,?,?,?,?,?,?)", rows)
            c.executemany(UPSERT, rows)
            # Add a practice row faster than any valid finish to check both eligibility paths.
            c.execute("INSERT INTO challenge_attempts VALUES(?,?,?,?,?,?,?,?)",
                      ("practice", "fixture", "0000", "practice", 1, "2026-11-25T00:00:00Z", 0, 0))
        uid = users[-1][0]
        current = lambda: db.leaderboard(uid, "fixture")
        materialized = lambda: db.derived_leaderboard(uid, "fixture")
        expected = current()
        assert expected == materialized() and expected["total_players"] == players
        assert expected["own_entry"]["rank"] == players
        for _ in range(3):
            current()
            materialized()
        samples = []
        for i in range(21):
            if i % 2:
                alternate = timed(materialized)
                samples.append((timed(current), alternate))
            else:
                samples.append((timed(current), timed(materialized)))
        with c:
            try:
                c.execute("SAVEPOINT simulated_result")
                new = ("fast", "fixture", uid, "finished", 7, "2026-11-25T01:00:00Z", 0, 0)
                c.execute("INSERT INTO challenge_attempts VALUES(?,?,?,?,?,?,?,?)", new)
                c.execute(UPSERT, new)
                assert current() == materialized() and current()["own_entry"]["rank"] == 1
            finally:
                c.execute("ROLLBACK TO simulated_result")
                c.execute("RELEASE simulated_result")
        assert current() == materialized() == expected
        with c:
            c.execute("DELETE FROM best_scores")
            rebuild = timed(lambda: c.execute(REBUILD))
        assert current() == materialized() == expected
        return {
            "players": players, "finished_attempts": len(rows), "practice_rows_excluded": 1,
            "full_response_equal": True, "same_transaction_rollback_preserves_ranking": True,
            "rebuild_matches_original": True, "derived_rebuild_ms": rebuild,
            "query_ms": {
                "current": {"samples": [p[0] for p in samples], "median": median(p[0] for p in samples)},
                "derived": {"samples": [p[1] for p in samples], "median": median(p[1] for p in samples)},
            },
        }
    finally:
        c.close()


if __name__ == "__main__":
    print(json.dumps({
        "sqlite": sqlite3.sqlite_version, "storage": "in-memory single share and process",
        "scope": "21 alternating read pairs, default calibration with no snapshots. No network or disk.",
        "cases": [compare(50), compare(500)],
    }, indent=2))
