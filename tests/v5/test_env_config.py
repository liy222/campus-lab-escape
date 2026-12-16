"""V5 runtime configuration contracts with isolated synthetic data."""
import os
from pathlib import Path
import subprocess
import sys

from fastapi.testclient import TestClient

from .conftest import assert_error


def test_campus_allowed_hosts_and_secure_cookie(monkeypatch, system):
    from backend.app.main import create_v5_app

    original, generator = system
    monkeypatch.setenv("CAMPUS_ALLOWED_HOSTS", " campus.test:8443 , secondary.test:8443 ")
    monkeypatch.setenv("CAMPUS_COOKIE_SECURE", "true")
    app = create_v5_app(original.state.v5_database.path, generation_service=generator)
    origin = "https://campus.test:8443"
    with TestClient(app, base_url=origin) as client:
        response = client.get("/api/v2/auth/csrf", headers={"Origin": origin})
        assert response.status_code == 200
        assert "; Secure" in response.headers["set-cookie"]
        data = response.json()["data"]
        assert set(data) == {"csrf_token", "auth_context", "user"}
        headers = {"Origin": origin, "X-CSRF-Token": data["csrf_token"]}
        registered = client.post("/api/v2/auth/register", headers=headers,
                                 json={"username": "config_user", "password": "Synthetic-config-only!"})
        assert registered.status_code == 201
        session_cookies = [cookie for cookie in registered.headers.get_list("set-cookie")
                           if cookie.startswith("campus_v5_session=")]
        assert len(session_cookies) == 1 and "; Secure" in session_cookies[0]
        assert_error(client.get("/api/v2/auth/csrf", headers={"Host": "localhost:8001"}), 400, "INVALID_HOST")
        assert_error(client.get("/api/v2/auth/csrf", headers={"Origin": "https://unlisted.invalid"}), 403, "INVALID_ORIGIN")
        assert client.get("/api/v2/auth/csrf", headers={"Host": "secondary.test:8443",
                          "Origin": "http://secondary.test:8443"}).status_code == 403


def test_campus_trust_proxy_preserves_host_origin_and_csrf(monkeypatch, tmp_path):
    from backend.app.main import create_v5_app

    base = "http://127.0.0.1:8001"
    forwarded_headers = (
        {"Forwarded": "for=192.0.2.2;proto=https;host=unlisted.invalid"},
        {"X-Forwarded-For": "192.0.2.2", "X-Forwarded-Host": "unlisted.invalid"},
    )
    monkeypatch.delenv("CAMPUS_TRUST_PROXY", raising=False)
    monkeypatch.setenv("CAMPUS_ALLOWED_HOSTS", "127.0.0.1:8001")
    app = create_v5_app(tmp_path / "game-v5.sqlite")
    with TestClient(app, base_url=base) as client:
        for headers in forwarded_headers:
            assert_error(client.get("/api/v2/auth/csrf", headers={"Origin": base, **headers}),
                         400, "FORWARDED_HEADERS_REJECTED")

    monkeypatch.setenv("CAMPUS_TRUST_PROXY", "true")
    app = create_v5_app(tmp_path / "game-v5.sqlite")
    with TestClient(app, base_url=base) as client:
        # Claiming HTTPS in a forwarded header cannot upgrade a plaintext socket.
        assert_error(client.get("/api/v2/auth/csrf", headers={"X-Forwarded-Proto": "https"}),
                     400, "HTTPS_REQUIRED")
    monkeypatch.setenv("CAMPUS_COOKIE_SECURE", "true")
    app = create_v5_app(tmp_path / "game-v5.sqlite")
    base = "https://127.0.0.1:8001"
    with TestClient(app, base_url=base) as client:
        for headers in forwarded_headers:
            allowed = client.get("/api/v2/auth/csrf", headers={"Origin": base, **headers})
            assert allowed.status_code == 200
            assert_error(client.get("/api/v2/auth/csrf", headers={"Host": "unlisted.invalid", **headers}),
                         400, "INVALID_HOST")
            assert_error(client.get("/api/v2/auth/csrf", headers={"Origin": "http://unlisted.invalid", **headers}),
                         403, "INVALID_ORIGIN")
        headers = {"Origin": base, **forwarded_headers[1]}
        credentials = {"username": "proxy_user", "password": "Synthetic-proxy-only!"}
        denied = client.post("/api/v2/auth/register", headers=headers, json=credentials)
        assert_error(denied, 403, "CSRF_FAILED")
        headers["X-CSRF-Token"] = allowed.json()["data"]["csrf_token"]
        assert client.post("/api/v2/auth/register", headers=headers, json=credentials).status_code == 201


def test_campus_budget_environment_isolated_in_child(tmp_path):
    environment = {
        **os.environ,
        "CAMPUS_AI_BUDGET_LEDGER": str(tmp_path / "budget.sqlite"),
        "CAMPUS_AI_CAP_UNITS": "83",
        "CAMPUS_AI_INPUT_MISS_UNITS": "7",
        "CAMPUS_AI_INPUT_HIT_UNITS": "2",
        "CAMPUS_AI_OUTPUT_UNITS": "11",
        "CAMPUS_AI_PROBE_MAX_CALL_UNITS": "23",
        "CAMPUS_AI_PROBE_CAP_UNITS": "32",
    }
    code = """
import os
from pathlib import Path
from backend.app.ai import budget

assert (budget.CAP_UNITS, budget.INPUT_MISS_UNITS, budget.INPUT_HIT_UNITS,
        budget.OUTPUT_UNITS, budget.PROBE_MAX_CALL_UNITS, budget.PROBE_CAP_UNITS) == (83, 7, 2, 11, 23, 32)
ledger = budget.BudgetLedger()
assert ledger.path == Path(os.environ["CAMPUS_AI_BUDGET_LEDGER"]).resolve()
assert ledger.cap_units == 83
assert budget.cost_units(4, 2, 1) == 45

def reject(scope, units, expected):
    try:
        ledger.reserve(scope, units)
    except budget.BudgetError as error:
        assert error.code == expected
    else:
        raise AssertionError("Configured budget did not reject reservation")

reject("probe", 24, "PROBE_BUDGET_EXHAUSTED")
ledger.reserve("probe", 23)
reject("probe", 10, "PROBE_BUDGET_EXHAUSTED")
ledger.reserve("probe", 9)
reject("generation", 52, "AI_BUDGET_EXHAUSTED")
"""
    child = subprocess.run([sys.executable, "-X", "utf8", "-B", "-c", code],
                           cwd=Path(__file__).resolve().parents[2], env=environment,
                           capture_output=True, encoding="utf-8", timeout=15)
    assert child.returncode == 0, child.stderr
