"""Controlled, synthetic samples for statistical and accounting regressions only."""
import json
from pathlib import Path

import pytest

from backend.app.domain.difficulty_calibration import (
    calibrate_level, extract_structural_profile, predict_structural_difficulty,
)
from backend.app.storage import calibration
from scripts import import_human_playtest as importer
from .conftest import observed_output
from .test_playability_and_playtest_cli import _compiled_for


def rows(tier, successes, seconds, *, rooms=2, count=100):
    return [{"level_id": f"{rooms}-{tier}", "requested_difficulty": tier, "room_count": rooms,
             "player_id": f"anonymous-{i}", "completed": i < successes,
             "elapsed_seconds": seconds if i < successes else None}
            for i in range(count)]


def batch(tmp_path, records):
    path = tmp_path / "synthetic.json"
    path.write_text(json.dumps(records), encoding="utf-8")
    return path


def test_blind_batch_same_rooms_and_null_hint_outcome(tmp_path):
    inputs = rows("easy", 85, 200) + rows("normal", 58, 400) + rows("hard", 30, 650)
    inputs += rows("hard", 30, 650, rooms=3)
    data = importer.build_playtest_report(batch(tmp_path, inputs))
    by_id = {entry["level_id"]: entry for entry in data["levels"]}
    for tier in ("easy", "normal", "hard"):
        item = by_id[f"2-{tier}"]
        assert item["calibrated_difficulty"] == tier
        assert item["calibration_confidence"] == "high"
        assert item["room_baseline_checked"] and item["sample_size"] == 100
        assert tier not in item["room_baseline_seconds"]
    assert by_id["2-normal"]["room_baseline_seconds"] == {"easy": 200}
    assert by_id["2-hard"]["room_baseline_seconds"] == {"easy": 200, "normal": 400}
    assert by_id["3-hard"]["room_baseline_seconds"] == {}
    assert not by_id["3-hard"]["room_baseline_checked"]
    assert by_id["3-hard"]["calibration_confidence"] == "medium"
    assert data["room_group_monotonicity"]["2_room"]["monotonic_order_valid"]
    assert data["verification_status"] != "verified"
    observed_output("batch-calibration.json", {
        key: {field: value[field] for field in
              ("calibration_confidence", "sample_size", "room_baseline_seconds")}
        for key, value in by_id.items()
    })


def test_short_or_contaminated_baseline_is_not_used(tmp_path):
    small = rows("easy", 9, 300, count=9)
    inputs = small + small + [{**row, "player_id": "writer", "is_author": True} for row in small]
    result = importer.build_playtest_report(batch(tmp_path, inputs + rows("normal", 58, 400)))
    easy, normal = result["levels"]
    assert easy["sample_size"] == 9
    assert normal["room_baseline_seconds"] == {}
    assert normal["calibration_confidence"] == "medium"
    valid = rows("easy", 80, 360) + rows("normal", 58, 400)
    normal = importer.build_playtest_report(batch(tmp_path, valid))["levels"][1]
    assert normal["calibrated_difficulty"] is None


@pytest.mark.parametrize("tier,successes,n,next_tier", [
    ("easy", 1, 100, "normal"),    # Outlier: only one player completed in a second.
    ("easy", 9, 10, "normal"),     # High rate but fewer than ten usable times.
    ("easy", 55, 100, "normal"),   # The supposed easy reference behaves like normal.
    ("normal", 85, 100, "hard"),   # The supposed normal reference behaves like easy.
])
def test_unhealthy_or_too_small_time_reference_does_not_raise_confidence(
        tmp_path, tier, successes, n, next_tier):
    records = rows(tier, successes, 1, count=n)
    records += rows(next_tier, 58 if next_tier == "normal" else 30, 400)
    data = importer.build_playtest_report(batch(tmp_path, records))
    audit = data["room_reference_audit"]["2"][tier]
    assert audit["timed_completions"] == successes
    assert not audit["accepted_as_reference"]
    candidate = next(r for r in data["levels"] if r["requested_difficulty"] == next_tier)
    assert tier not in candidate["room_baseline_seconds"]
    assert not candidate["room_baseline_checked"] and candidate["calibration_confidence"] == "medium"


@pytest.mark.parametrize("value", [-1, 0, True, float("nan"), float("inf"), "100"])
def test_unusable_baseline_never_claims_high_confidence(value):
    with pytest.raises(ValueError, match="INVALID_ROOM_BASELINE"):
        calibrate_level(requested_difficulty="normal", room_baseline={"easy": value},
                        telemetry={"records": rows("normal", 58, 400)})


def test_batch_input_bound_to_one_read_and_report_never_overwrites_source(tmp_path, monkeypatch):
    path = batch(tmp_path, rows("easy", 10, 200, count=10))
    output = tmp_path / "report.json"
    data = path.read_bytes()
    actual = Path.read_bytes
    reads = []

    def counted(p):
        if p == path:
            reads.append(p)
        return actual(p)

    monkeypatch.setattr(Path, "read_bytes", counted)
    assert importer.main(["--input", str(path), "--output", str(output)]) == 0
    assert reads == [path]
    assert importer.main(["--input", str(path), "--output", str(path)]) == 1
    assert actual(path) == data


def test_output_collision_precedes_database_write_and_zero_time_is_rejected(tmp_path, monkeypatch):
    path = batch(tmp_path, rows("easy", 10, 200, count=10))
    report = tmp_path / "previous.json"
    report.write_bytes(b"retained")
    monkeypatch.setattr(importer, "write_playtest_report_to_db",
                        lambda *a, **k: pytest.fail("must reserve output before write"))
    assert importer.main(["--input", str(path), "--output", str(report), "--batch-id", "batch-test",
                          "--write-db", str(tmp_path / "fixture.sqlite")]) == 1
    assert report.read_bytes() == b"retained"
    with pytest.raises(ValueError, match="COMPLETED_REQUIRES_ELAPSED_SECONDS"):
        importer.build_playtest_report(batch(tmp_path, rows("easy", 1, 0)))


def test_room_profile_uses_work_and_definition_not_request_or_count():
    compiled = _compiled_for(2, "normal", 1)
    profile = extract_structural_profile(compiled, requested_difficulty="normal")
    altered = {**profile, "puzzle_count": 99, "requested_difficulty": "hard"}
    assert predict_structural_difficulty(profile)[:2] == predict_structural_difficulty(altered)[:2]
    row = {"definition_hash": compiled.definition_hash}
    first = calibration.resolve_structural_profile(row, "normal", compiled=compiled)
    first["structural_feature_summary"].clear()
    assert calibration.resolve_structural_profile(row, "normal")["structural_feature_summary"]
    with pytest.raises(ValueError, match="DEFINITION_HASH"):
        calibration.resolve_structural_profile({"definition_hash": "bad"}, "normal", compiled=compiled)


def test_cross_batch_counts_and_snapshot_use_same_first_attempts(tmp_path, actor, system):
    db = tmp_path / "game-v5.sqlite"
    inputs = []
    for tier in ("easy", "normal"):
        lid = actor.generate(2, tier)["level_id"]
        digest = actor.get("/levels/" + lid).json()["data"]["level"]["definition_hash"]
        inputs.extend({**row, "level_id": lid, "definition_hash": digest}
                      for row in rows(tier, 14, 200 if tier == "easy" else 420, count=16))

    def apply(records, label):
        path = batch(tmp_path, records)
        output = tmp_path / (label + ".json")
        assert importer.main(["--input", str(path), "--output", str(output), "--batch-id", label,
                              "--write-db", str(db)]) == 0
        return json.loads(output.read_text(encoding="utf-8"))

    apply(inputs[:3] + inputs[16:17], "initial")
    result = apply(inputs, "follow-up")
    assert result["db_write_summary"]["cross_batch_deduped_records"] == 4
    by_tier = {entry["requested_difficulty"]: entry for entry in result["levels"]}
    for tier, n in (("easy", 3), ("normal", 1)):
        entry = by_tier[tier]
        assert entry["cross_batch_deduped_records"] == n and entry["sample_size"] == 16 - n
        with system[0].state.v5_database.transaction() as connection:
            record = connection.execute(
                "SELECT payload_json FROM level_calibrations WHERE level_id=? AND sample_window=?",
                (entry["level_id"], "batch:follow-up")).fetchone()
        saved = json.loads(record[0])
        assert saved["sample_size"] == entry["sample_size"]
        assert saved["import_audit"]["cross_batch_deduped_records"] == n
    observed_output("batch-repeats.json", {
        tier: [entry["cross_batch_deduped_records"], entry["sample_size"]]
        for tier, entry in by_tier.items()
    })
