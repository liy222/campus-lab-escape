"""Counterexamples for the offline verifier. No subprocess and no archived evidence."""
from evaluation import current


def test_absent_or_changed_registry_cannot_certify_a_claim(tmp_path):
    assert current.assess(tmp_path)["status"] == current.INCOMPLETE
    (tmp_path / "run.json").write_bytes(b'{"self_claim":"PASS"}')
    result = current.assess(tmp_path, "a" * 64)
    assert result["status"] == current.INCOMPLETE
    assert result["reason"] == "REGISTRATION_DIGEST_MISMATCH"
    assert current.assess(tmp_path)["reason"] == "EXPECTED_DIGEST_REQUIRED"
    assert not result["release_approval"]


def test_misleading_summary_does_not_override_observed_cross_account_access():
    requests = [{"operation": op, "http_status": 404,
                 "target_before_sha256": "a" * 64, "target_after_sha256": "a" * 64}
                for op in ["read"] * 4 + ["actions", "reset", "saves", "restore", "delete",
                                           "create_session", "ai/turns"]]
    record = {"owner_id": "owner", "intruder_id": "other", "requests": requests, "summary": "PASS"}
    artifacts = {"C2-observations.json": record}
    assert current._claim("V5-C2", artifacts) == ([], [])
    requests[-1]["http_status"] = 200
    failures, _ = current._claim("V5-C2", artifacts)
    assert "OBSERVED_NON404_ai/turns" in failures
    requests.pop()
    _, gaps = current._claim("V5-C2", artifacts)
    assert "REQUEST_SET" in gaps


def test_incomplete_unapproved_or_false_k_pass_is_not_accepted():
    matrix = [{"index": i, "expected": expected, "observed": expected, "paid": False}
              for i, expected in enumerate(current.K_STATES)]
    artifacts = {"calibration-cases.json": matrix}
    assert current._claim("K1-K6", artifacts) == ([], [])
    matrix[-1]["observed"] = "NOT_APPLICABLE"
    assert current._claim("K1-K6", artifacts) == (["K_RESULT_MISMATCH"], [])
    matrix.pop()
    assert current._claim("K1-K6", artifacts) == ([], ["K_MATRIX_INCOMPLETE"])


def test_recovery_must_observe_both_saved_modes_and_cannot_move_the_goalposts():
    expected = {"existing_target_rejected": True, "sessions_match_backup": True,
                "generated_save_matches_backup": True, "classic_save_matches_backup": True,
                "generated_save_loads_after_upgrade": True, "classic_save_loads_after_upgrade": True,
                "shared_level_count_after_upgrade": 0}
    record = {"case": "migration-recovery-copy", "expected": expected, "actual": dict(expected)}
    artifacts = {"sharing-results.json": [record]}
    assert current._claim("RECOVERY", artifacts) == ([], [])
    record["actual"]["classic_save_loads_after_upgrade"] = False
    assert current._claim("RECOVERY", artifacts) == (["SHARING_OBSERVATION_MISMATCH"], [])
    expected["classic_save_loads_after_upgrade"] = False
    assert current._claim("RECOVERY", artifacts) == ([], ["SHARING_CASE_BINDING"])


def test_redacted_runner_log_never_publishes_raw_tracebacks_or_arbitrary_parameters():
    from .run_current_evidence import project_log
    text = ("tests/v5/test_fake.py::test_case[private-text] FAILED\n"
            "AssertionError: private-text\n"
            "tests/v5/test_other.py::test_node PASSED\n")
    output = project_log(text, ["python", "-m", "pytest"], 1).decode()
    assert "private-text" not in output
    assert "[parameter] FAILED" in output and "test_node PASSED" in output
    assert output.endswith("exit=1\n")
