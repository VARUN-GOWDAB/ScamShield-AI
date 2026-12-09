"""Deployment and provider-privacy regressions using fictional local data."""

import json
import logging
import os
import stat
import tomllib
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import requests
import streamlit as st
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

from backend.app import config
from backend.app.database import get_connection
from backend.app.main import create_app
from backend.app.request_limits import MAX_REQUEST_BYTES
from backend.app.services import analysis_service, case_service
from frontend.api_client import ApiError, ScamShieldClient


ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = "Fictional security test evidence from example.invalid"
KEY = sha256(b"synthetic deployment test fixture").hexdigest()


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    for name, value in {
        "DATABASE_PATH": tmp_path / "evidence" / "cases.sqlite3",
        "REPORTS_DIR": tmp_path / "reports",
        "AI_PROVIDER": "mock",
        "OPENAI_MODEL": "",
        "OPENAI_API_KEY": "",
        "SCAMSHIELD_API_KEY": "",
        "DEPLOYMENT_MODE": "local",
        "CORS_ORIGINS": [],
    }.items():
        monkeypatch.setattr(config, name, value)
    monkeypatch.setenv("SCAMSHIELD_API_KEY", "")
    monkeypatch.setenv("SCAMSHIELD_DEPLOYMENT_MODE", "local")
    return tmp_path


def submit(client, *, headers=None, **metadata):
    return client.post(
        "/api/v1/analyze", headers=headers,
        json={"evidence_type": "EMAIL", "content": EVIDENCE, **metadata},
    )


def test_local_defaults_and_private_new_storage(isolated):
    with (ROOT / ".streamlit/config.toml").open("rb") as stream:
        frontend = tomllib.load(stream)["server"]
    assert frontend["address"] == "127.0.0.1"
    assert frontend["enableXsrfProtection"] and frontend["enableCORS"]
    compose = (ROOT / "docker-compose.yml").read_text()
    assert '"127.0.0.1:8000:8000"' in compose
    assert '"127.0.0.1:8501:8501"' in compose
    with TestClient(create_app(), base_url="http://127.0.0.1") as client:
        assert client.get("/health/ready").json()["external_provider"] == "not_required"
        created = submit(client)
        assert created.status_code == 201
        assert created.json()["analysis_provenance"]["provider"] == "mock"
        base = f"/api/v1/cases/{created.json()['case_id']}"
        assert client.post(base + "/verify-integrity").json()["integrity_status"] == "VERIFIED"
        report = client.post(base + "/reports").json()
        pdf = client.get(report["download_path"])
        assert sha256(pdf.content).hexdigest() == report["content_sha256"]
    files = list(config.REPORTS_DIR.glob("*.pdf"))
    assert len(files) == 1 and not list(config.REPORTS_DIR.glob("*.tmp"))
    if os.name == "posix":
        expected = [(config.DATABASE_PATH, 0o600), (files[0], 0o600),
                    (config.DATABASE_PATH.parent, 0o700), (config.REPORTS_DIR, 0o700)]
        for path, mode in expected:
            assert stat.S_IMODE(path.stat().st_mode) == mode


@pytest.mark.parametrize("weak", ["", "replace-with-a-key", "ab" * 32, "0123456789abcdef" * 4])
def test_protected_startup_rejects_missing_or_insecure_keys(isolated, monkeypatch, weak):
    monkeypatch.setattr(config, "DEPLOYMENT_MODE", "protected")
    monkeypatch.setattr(config, "SCAMSHIELD_API_KEY", weak)
    with pytest.raises(RuntimeError, match="securely generated") as error:
        with TestClient(create_app()):
            pytest.fail("Protected startup must reject an insecure key.")
    assert not weak or weak not in str(error.value)
    assert not config.DATABASE_PATH.exists()


def test_protected_routes_require_header_and_preserve_case_scoping(isolated, monkeypatch):
    monkeypatch.setattr(config, "DEPLOYMENT_MODE", "protected")
    monkeypatch.setattr(config, "SCAMSHIELD_API_KEY", KEY)
    headers = {"X-API-Key": KEY}
    with TestClient(create_app(), base_url="http://127.0.0.1") as client:
        for path in ("/health", "/health/ready"):
            health = client.get(path)
            assert health.status_code == 200 and KEY not in health.text
        for path in ("/docs", "/redoc", "/openapi.json"):
            assert client.get(path, headers=headers).status_code == 404
        assert submit(client).status_code == 401
        assert submit(client, headers={"X-API-Key": "wrong-key"}).status_code == 401
        assert submit(client, headers={"X-API-Key": b"\xff"}).status_code == 401
        first, second = (submit(client, headers=headers).json() for _ in range(2))
        base = f"/api/v1/cases/{first['case_id']}"
        other_base = f"/api/v1/cases/{second['case_id']}"
        report = client.post(base + "/reports", headers=headers).json()
        sensitive = [
            ("GET", "/api/v1/cases"), ("GET", base), ("POST", base + "/analyze"),
            ("POST", base + "/verify-integrity"), ("GET", base + "/events"),
            ("POST", base + "/reports"), ("GET", base + "/reports"),
            ("GET", report["download_path"]),
        ]
        for method, path in sensitive:
            assert client.request(method, path, json={} if method == "POST" else None).status_code == 401
        assert client.get(base, params={"api_key": KEY}).status_code == 401
        assert client.get(report["download_path"], headers=headers).status_code == 200
        assert client.get(other_base + f"/reports/{report['report_id']}", headers=headers).status_code == 404
        detail = client.get(other_base, headers=headers).json()
        assert first["analysis_attempt_id"] not in {a["attempt_id"] for a in detail["analysis_attempts"]}
        assert detail["original_content"] == EVIDENCE
        with get_connection() as connection:
            connection.execute("UPDATE reports SET filename=? WHERE report_id=?",
                               ("../unsafe.pdf", report["report_id"]))
        assert client.get(report["download_path"], headers=headers).status_code == 404


def test_non_loopback_tcp_destination_cannot_serve_case_data(isolated):
    with TestClient(create_app(), base_url="http://192.0.2.41") as client:
        response = client.get("/api/v1/cases", headers={"X-Forwarded-For": "127.0.0.1"})
        assert response.status_code == 403
    with TestClient(create_app(), base_url="http://127.0.0.1") as client:
        assert client.get("/api/v1/cases").status_code == 200
        assert client.get("/api/v1/cases", headers={"Host": "unsupported.example"}).status_code == 403


def configure_mocked_openai(monkeypatch):
    monkeypatch.setattr(config, "AI_PROVIDER", "openai")
    monkeypatch.setattr(config, "OPENAI_API_KEY", "synthetic-provider-key")
    monkeypatch.setattr(config, "OPENAI_MODEL", "fictional-model")
    output = analysis_service.ScamAnalysis.model_validate(analysis_service._mock_output())
    provider = Mock(return_value=SimpleNamespace(
        id="resp_test_privacy", model="fictional-model", output_text=output.model_dump_json()
    ))
    monkeypatch.setattr(
        analysis_service, "_create_openai_client",
        lambda: SimpleNamespace(responses=SimpleNamespace(create=provider)),
    )
    return provider


def test_every_openai_operation_needs_explicit_acknowledgment(isolated, monkeypatch):
    with TestClient(create_app()) as client:
        pending = case_service.create_case("EMAIL", EVIDENCE)
        provider = configure_mocked_openai(monkeypatch)
        assert submit(client).status_code == 403
        assert submit(client, acknowledge_external_ai="true").status_code == 422
        assert client.get("/api/v1/cases").json()[0]["case_id"] == pending["case_id"]
        pending_url = f"/api/v1/cases/{pending['case_id']}/analyze"
        assert client.post(pending_url, json={}).status_code == 403
        provider.assert_not_called()
        assert client.post(pending_url, json={"acknowledge_external_ai": True}).status_code == 200
        initial = submit(client, acknowledge_external_ai=True)
        initial.raise_for_status()
        record = initial.json()
        base = f"/api/v1/cases/{record['case_id']}"
        assert client.post(base + "/analyze", json={"replace_completed": True}).status_code == 403
        assert provider.call_count == 2
        assert len(client.get(base).json()["analysis_attempts"]) == 1
        result = client.post(
            base + "/analyze", json={"replace_completed": True, "acknowledge_external_ai": True}
        ).json()
        assert provider.call_count == 3
        assert result["analysis_attempt_id"] != record["analysis_attempt_id"]
        assert result["analysis_provenance"]["provider_response_id"] == "resp_test_privacy"
        assert json.loads(provider.call_args.kwargs["input"]) == {
            "evidence_type": "EMAIL", "submitted_content": EVIDENCE,
        }
        assert provider.call_args.kwargs["store"] is False
        monkeypatch.setattr(config, "AI_PROVIDER", "mock")
        assert submit(client).status_code == 201
        assert provider.call_count == 3


def test_body_and_evidence_limits_reject_before_provider_execution(isolated, monkeypatch):
    provider = configure_mocked_openai(monkeypatch)
    with TestClient(create_app()) as client:
        path = "/api/v1/analyze"
        assert client.post(path, content=iter([b" " * MAX_REQUEST_BYTES, b" "]),
                           headers={"Content-Type": "application/json"}).status_code == 413
        assert client.post(path, content=b"sensitive-invalid-text",
                           headers={"Content-Type": "text/plain"}).status_code == 415
        oversized = client.post(path, json={
            "evidence_type": "SMS", "content": EVIDENCE * 500, "acknowledge_external_ai": True
        })
        assert oversized.status_code == 422 and EVIDENCE not in oversized.text
        assert client.get("/api/v1/cases").json() == []
        provider.assert_not_called()
        limit = "\U0001F600" * 20_000
        accepted = client.post(path, content=json.dumps({
            "evidence_type": "SMS", "content": limit, "acknowledge_external_ai": True
        }), headers={"Content-Type": "application/json"})
        assert accepted.status_code == 201
        assert json.loads(provider.call_args.kwargs["input"])["submitted_content"] == limit


def test_diagnostics_and_validation_do_not_echo_sensitive_values(isolated, monkeypatch, caplog):
    marker = "synthetic private exception and evidence marker"
    provider = configure_mocked_openai(monkeypatch)
    provider.side_effect = RuntimeError(marker + " " + config.OPENAI_API_KEY)
    with caplog.at_level(logging.INFO), TestClient(create_app()) as client:
        failure = submit(client, acknowledge_external_ai=True)
        assert failure.status_code == 500 and marker not in failure.text
        monkeypatch.setattr(case_service, "get_all_cases", Mock(side_effect=RuntimeError(marker)))
        assert client.get("/api/v1/cases").json()["detail"] == "An unexpected error occurred."
    assert marker not in caplog.text
    assert EVIDENCE not in caplog.text
    assert config.OPENAI_API_KEY not in caplog.text


def test_client_refuses_redirect_before_forwarding_server_key():
    response = requests.Response()
    response.status_code = 307
    session = Mock()
    session.request.return_value = response
    with pytest.raises(ApiError, match="redirect"):
        ScamShieldClient("http://127.0.0.1", api_key=KEY, session=session).list_cases()
    assert session.request.call_args.kwargs["allow_redirects"] is False
    assert session.request.call_args.kwargs["headers"]["X-API-Key"] == KEY
    session.request.assert_called_once()


@pytest.mark.parametrize("selected_provider", ["openai", "openrouter"])
def test_frontend_disclosure_and_server_only_configuration(isolated, monkeypatch, selected_provider):
    provider = configure_mocked_openai(monkeypatch)
    if selected_provider == "openrouter":
        monkeypatch.setattr(config, "AI_PROVIDER", "openrouter")
        monkeypatch.setattr(config, "OPENROUTER_API_KEY", "router-test-key")
        monkeypatch.setattr(config, "OPENROUTER_MODEL", "vendor/test-model")
        monkeypatch.setattr(analysis_service, "_create_openrouter_client", lambda: SimpleNamespace(responses=SimpleNamespace(create=provider)))
    monkeypatch.setattr(config, "SCAMSHIELD_API_KEY", KEY)
    monkeypatch.setenv("SCAMSHIELD_API_KEY", KEY)
    with TestClient(create_app()) as client:
        def local_request(_session, method, url, *, timeout, allow_redirects, **kwargs):
            return client.request(method, url, **kwargs)

        monkeypatch.setattr(requests.Session, "request", local_request)
        frontend = AppTest.from_file(str(ROOT / "frontend/app.py"), default_timeout=10).run()
        assert not frontend.exception
        assert not any(widget.label in {"API key", "API URL"} for widget in frontend.text_input)
        assert any("sends the full evidence text" in warning.value for warning in frontend.warning)
        assert KEY not in str(frontend)
        frontend.text_area(key="draft_content").set_value(EVIDENCE).run()
        provider.assert_not_called()
        action = next(b for b in frontend.button if b.label == ("Acknowledge and send to OpenRouter" if selected_provider == "openrouter" else "Acknowledge and send to OpenAI"))
        action.click().run()
        assert any("Evidence preserved" in success.value for success in frontend.success)
        provider.assert_called_once()


@pytest.mark.parametrize("unsafe", ["address", "xsrf", "protected-key"])
def test_frontend_disables_operations_with_unsafe_settings(isolated, monkeypatch, unsafe):
    options = st.get_option

    def get_option(name):
        if unsafe == "address" and name == "server.address":
            return "0.0.0.0"
        if unsafe == "xsrf" and name == "server.enableXsrfProtection":
            return False
        return options(name)

    monkeypatch.setattr(st, "get_option", get_option)
    if unsafe == "protected-key":
        monkeypatch.setenv("SCAMSHIELD_DEPLOYMENT_MODE", "protected")
    backend = Mock(side_effect=AssertionError("Unsafe frontend must not reach the backend"))
    monkeypatch.setattr(requests.Session, "request", backend)
    frontend = AppTest.from_file(str(ROOT / "frontend/app.py"), default_timeout=10).run()
    assert not frontend.exception and frontend.error
    assert not frontend.text_area
    backend.assert_not_called()
