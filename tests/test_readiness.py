"""Readiness, recovery, and startup checks using disposable local storage."""

import shutil
import socket
import sqlite3
import subprocess
from contextlib import closing
from pathlib import Path
from unittest.mock import Mock

import pytest
import requests
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

from backend.app import config, database
from backend.app.main import app
from backend.app.services import analysis_service, case_service, readiness_service
from backend.app.services.forensic_service import get_utc_timestamp


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def settings(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "evidence" / "cases.sqlite3")
    monkeypatch.setattr(config, "REPORTS_DIR", tmp_path / "reports")
    monkeypatch.setattr(config, "AI_PROVIDER", "mock")
    monkeypatch.setattr(config, "OPENAI_API_KEY", "")
    monkeypatch.setattr(config, "OPENAI_MODEL", "")
    monkeypatch.setattr(config, "SCAMSHIELD_API_KEY", "")
    return tmp_path


@pytest.fixture
def client(settings):
    with TestClient(app) as client:
        yield client


def _submit(client, text="Fictional suspicious message from example.invalid"):
    return client.post("/api/v1/analyze", json={"evidence_type": "SMS", "content": text})


def test_ready_probes_do_not_persist_tables_files_or_cases(client):
    before = client.get("/api/v1/cases").json()
    for _ in range(2):
        response = client.get("/health/ready")
        assert response.status_code == 200
        assert response.json()["external_provider"] == "not_required"
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/api/v1/cases").json() == before == []
    with database.get_connection() as connection:
        tables = connection.execute("SELECT name FROM sqlite_schema WHERE type = 'table'")
        assert {row[0] for row in tables} == database.REQUIRED_COLUMNS.keys()
    assert not list(config.DATABASE_PATH.parent.glob(".readiness-*"))
    assert not list(config.REPORTS_DIR.iterdir())


@pytest.mark.parametrize("damage", [
    "DROP TABLE reports",
    "DROP TABLE analysis_attempts",
    "ALTER TABLE analysis_attempts DROP COLUMN error_code",
])
def test_incomplete_schema_is_not_ready(client, damage):
    with database.get_connection() as connection:
        connection.execute(damage)
    response = client.get("/health/ready")
    assert response.status_code == 503
    assert response.json()["database"] == "schema_incomplete"
    assert "migrations" in response.json()["issues"]["database"]
    assert client.get("/health").status_code == 200
    assert client.get("/api/v1/cases").status_code == 200


@pytest.mark.parametrize("bad_parent", [False, True])
def test_missing_database_is_never_recreated_at_runtime(client, settings, monkeypatch, bad_parent):
    intended = config.DATABASE_PATH
    parent = settings / "private-storage"
    if bad_parent:
        parent.write_text("ordinary file")
    missing = parent / "not-present.sqlite3"
    monkeypatch.setattr(config, "DATABASE_PATH", missing)
    provider = Mock(side_effect=AssertionError("provider must not run"))
    monkeypatch.setattr(analysis_service, "analyze_content", provider)
    health = client.get("/health/ready")
    assert health.status_code == 503
    assert health.json()["database"] == "unavailable"
    assert health.json()["evidence_storage"] == "unavailable"
    assert "private-storage" not in health.text and not missing.exists()
    assert _submit(client).status_code == 503
    assert client.get("/api/v1/cases").status_code == 503
    assert not missing.exists()
    provider.assert_not_called()
    monkeypatch.setattr(config, "DATABASE_PATH", intended)
    assert client.get("/health/ready").status_code == 200


def test_database_probe_checks_actual_write_capability(client, monkeypatch):
    uri = database._database_uri
    monkeypatch.setattr(database, "_database_uri", lambda mode: uri("ro"))
    response = client.get("/health/ready")
    assert response.status_code == 503 and response.json()["database"] == "unavailable"
    assert response.json()["evidence_storage"] == "ok"
    assert client.get("/api/v1/cases").status_code == 200
    assert _submit(client).status_code == 503


def test_locked_database_probe_recovers(client):
    with database.get_connection() as connection:
        connection.execute("BEGIN IMMEDIATE")
        assert client.get("/health/ready").json()["database"] == "unavailable"
    assert client.get("/health/ready").status_code == 200
    assert _submit(client).status_code == 201


@pytest.mark.parametrize("component", ["report_storage", "evidence_storage"])
def test_controlled_filesystem_permission_failure(client, monkeypatch, component):
    directory = config.REPORTS_DIR if component == "report_storage" else config.DATABASE_PATH.parent
    create = readiness_service.NamedTemporaryFile

    def deny(*args, **kwargs):
        if kwargs["dir"] == directory:
            raise PermissionError("private path or private details")
        return create(*args, **kwargs)

    monkeypatch.setattr(readiness_service, "NamedTemporaryFile", deny)
    response = client.get("/health/ready")
    assert response.status_code == 503
    assert response.json()[component] == "unavailable"
    assert "private path" not in response.text
    assert client.get("/api/v1/cases").status_code == 200


def test_report_storage_failure_at_startup_and_recovery(settings):
    root = config.REPORTS_DIR
    root.write_text("ordinary file")
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/health/ready").json()["report_storage"] == "unavailable"
        created = _submit(client).json()
        case_url = f"/api/v1/cases/{created['case_id']}"
        assert client.post(case_url + "/reports").status_code == 503
        assert client.get(case_url).json()["analysis_provenance"] == created["analysis_provenance"]
        assert root.read_text() == "ordinary file"
        root.unlink()
        assert client.get("/health/ready").status_code == 503
        assert not root.exists()
        root.mkdir()
        assert client.get("/health/ready").status_code == 200
        assert client.post(case_url + "/reports").status_code == 201


@pytest.mark.parametrize("failure", ["invalid_path", "incomplete_schema"])
def test_startup_fails_with_controlled_database_diagnostic(settings, monkeypatch, failure):
    if failure == "invalid_path":
        obstruction = settings / "private-path"
        obstruction.write_text("ordinary file")
        monkeypatch.setattr(config, "DATABASE_PATH", obstruction / "cases.sqlite3")
    else:
        config.DATABASE_PATH.parent.mkdir()
        with closing(sqlite3.connect(config.DATABASE_PATH)) as connection:
            connection.execute("CREATE TABLE cases (case_id TEXT PRIMARY KEY)")
            connection.commit()
    with pytest.raises(RuntimeError, match="Database startup failed") as caught:
        with TestClient(app):
            pytest.fail("An invalid database must prevent application startup.")
    assert "private-path" not in str(caught.value)
    if failure == "incomplete_schema":
        with closing(sqlite3.connect(config.DATABASE_PATH)) as connection:
            assert [col[1] for col in connection.execute("PRAGMA table_info(cases)")] == ["case_id"]


@pytest.mark.parametrize(("provider", "key", "model", "ready"), [
    ("mock", "", "", True),
    ("openai", "", "demo-model", False),
    ("openai", "private fixture value", "demo-model", False),
    ("openai", "fixture-key", "", False),
    ("openai", "fixture-key", "contains whitespace", False),
    ("openai", "fixture-key", "demo-model", True),
    ("private-provider-value", "", "", False),
])
def test_provider_checks_are_local_and_health_remains_open(
    client, monkeypatch, provider, key, model, ready
):
    monkeypatch.setattr(config, "AI_PROVIDER", provider)
    monkeypatch.setattr(config, "OPENAI_API_KEY", key)
    monkeypatch.setattr(config, "OPENAI_MODEL", model)
    monkeypatch.setattr(config, "SCAMSHIELD_API_KEY", "private-workstation-key")
    constructor = Mock(side_effect=AssertionError("Readiness must not call OpenAI"))
    monkeypatch.setattr(analysis_service, "_create_openai_client", constructor)
    response = client.get("/health/ready")
    assert response.status_code == (200 if ready else 503)
    assert response.json()["provider_configuration"] == ("ok" if ready else "invalid")
    assert response.json()["external_provider"] == (
        "not_required" if provider == "mock" else "not_checked"
    )
    for value in (key, model, "private-provider-value", config.SCAMSHIELD_API_KEY):
        if value:
            assert value not in response.text
    assert client.get("/health").status_code == 200
    assert _submit(client).status_code == 401
    constructor.assert_not_called()


def test_interrupted_attempt_allows_retry_after_restart(settings):
    with TestClient(app):
        case = case_service.create_case("SMS", "Fictional evidence for interrupted run")
        attempt_id = case_service.start_analysis(
            case["case_id"], analysis_service.prepare_execution(), get_utc_timestamp(), "INITIAL"
        )
    with TestClient(app) as restarted:
        assert restarted.get("/health/ready").status_code == 200
        path = f"/api/v1/cases/{case['case_id']}"
        retry = restarted.post(path + "/analyze", json={})
        assert retry.status_code == 200
        first, second = restarted.get(path).json()["analysis_attempts"]
        assert first["attempt_id"] == attempt_id and first["status"] == "RUNNING"
        assert first["completed_at"] is None and first["duration_ms"] is None
        assert second["attempt_id"] == retry.json()["analysis_attempt_id"]
        assert second["status"] == "SUCCEEDED"


def test_frontend_readiness_recovery_preserves_draft_and_protects_submission(client, monkeypatch):
    monkeypatch.setenv("SCAMSHIELD_API_KEY", "")
    mode = "offline"

    def local_request(_session, method, url, *, timeout, allow_redirects, **kwargs):
        if mode == "offline":
            raise requests.ConnectionError("private transport error")
        if mode == "unexpected" and url.endswith("/health/ready"):
            response = requests.Response()
            response.status_code = 502
            response._content = b"private proxy diagnostics"
            return response
        return client.request(method, url, **kwargs)

    monkeypatch.setattr(requests.Session, "request", local_request)
    frontend = AppTest.from_file(str(ROOT / "frontend/app.py"), default_timeout=10).run()

    def submit():
        return next(button for button in frontend.button if button.label in {
            "Preserve and analyze", "Acknowledge and send to OpenAI",
        })

    assert not frontend.exception
    assert any("Backend unreachable" in error.value for error in frontend.error)
    assert submit().proto.disabled
    frontend.text_area(key="draft_content").set_value("Fictional draft text").run()
    mode = "online"
    monkeypatch.setattr(config, "AI_PROVIDER", "openai")
    frontend.button(key="recheck-readiness").click().run()
    assert any("responding but not ready" in warning.value for warning in frontend.warning)
    assert submit().proto.disabled
    assert frontend.text_area(key="draft_content").value == "Fictional draft text"
    monkeypatch.setattr(config, "OPENAI_API_KEY", "fixture-key")
    monkeypatch.setattr(config, "OPENAI_MODEL", "fixture-model")
    frontend.button(key="recheck-readiness").click().run()
    assert any("live connectivity is unverified" in success.value for success in frontend.success)
    monkeypatch.setattr(config, "AI_PROVIDER", "mock")
    monkeypatch.setattr(config, "SCAMSHIELD_API_KEY", "fixture-key")
    frontend.button(key="recheck-readiness").click().run()
    submit().click().run()
    assert any("authentication failed" in error.value for error in frontend.error)
    monkeypatch.setenv("SCAMSHIELD_API_KEY", "fixture-key")
    frontend.button(key="recheck-readiness").click().run()
    assert not submit().proto.disabled
    submit().click().run()
    assert any("Evidence preserved" in success.value for success in frontend.success)
    assert any("mock mode" in success.value for success in frontend.success)
    mode = "unexpected"
    frontend.button(key="recheck-readiness").click().run()
    assert any("Unexpected API readiness response" in error.value for error in frontend.error)
    assert all("private proxy diagnostics" not in error.value for error in frontend.error)
    assert submit().proto.disabled
    assert frontend.text_area(key="draft_content").value == "Fictional draft text"
    assert any(button.label == "Open this investigation" for button in frontend.button)
    assert not frontend.exception


def _powershell():
    if not (shell := shutil.which("pwsh") or shutil.which("powershell")):
        pytest.skip("PowerShell is unavailable.")
    return shell


def test_startup_script_reports_port_conflict_without_stopping_listener(tmp_path):
    with socket.socket() as listener, socket.socket() as free:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        free.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        result = subprocess.run(
            [_powershell(), "-NoProfile", "-File", str(ROOT / "scripts/start.ps1"),
             "-ApiPort", str(port), "-FrontendPort", str(free.getsockname()[1])],
            cwd=tmp_path, capture_output=True, text=True, timeout=15,
        )
        assert result.returncode != 0 and f"Port {port} is already in use" in result.stderr
        with closing(socket.create_connection(("127.0.0.1", port), timeout=1)):
            pass


def test_startup_script_reports_missing_venv_without_creating_configuration(tmp_path):
    root = tmp_path / "project with spaces"
    scripts = root / "scripts"
    scripts.mkdir(parents=True)
    script = shutil.copy(ROOT / "scripts/start.ps1", scripts)
    with socket.socket() as api, socket.socket() as frontend:
        api.bind(("127.0.0.1", 0))
        frontend.bind(("127.0.0.1", 0))
        ports = (api.getsockname()[1], frontend.getsockname()[1])
    result = subprocess.run(
        [_powershell(), "-NoProfile", "-File", script,
         "-ApiPort", str(ports[0]), "-FrontendPort", str(ports[1])],
        cwd=tmp_path, capture_output=True, text=True, timeout=15,
    )
    assert result.returncode != 0 and "Project virtual environment missing" in result.stderr
    assert not (root / ".env").exists() and not (root / ".venv").exists()
