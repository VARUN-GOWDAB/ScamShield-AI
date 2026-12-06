"""Exercise persistent analysis provenance with isolated storage and mocked providers."""

import sqlite3
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from threading import Event
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import UUID

import pytest
import requests
from fastapi.testclient import TestClient
from pypdf import PdfReader
from reportlab.pdfgen.canvas import Canvas
from streamlit.testing.v1 import AppTest

from backend.app import config
from backend.app.database import get_connection, initialize_database
from backend.app.main import app
from backend.app.services import analysis_service


@pytest.fixture
def isolated_storage(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "cases.sqlite3")
    monkeypatch.setattr(config, "REPORTS_DIR", tmp_path / "reports")
    monkeypatch.setattr(config, "AI_PROVIDER", "mock")
    monkeypatch.setattr(config, "SCAMSHIELD_API_KEY", "")
    monkeypatch.setattr(config, "OPENAI_API_KEY", "")
    monkeypatch.setattr(config, "OPENAI_MODEL", "")
    return tmp_path


def _submit(client, content):
    return client.post("/api/v1/analyze", json={
        "evidence_type": "EMAIL", "content": content, "acknowledge_external_ai": True
    })


def _pdf_text(data):
    return "\n".join(page.extract_text() for page in PdfReader(BytesIO(data)).pages)


def _assert_terminal(attempt, status):
    assert attempt["status"] == status
    assert UUID(attempt["attempt_id"]).version == 4
    for key in ("started_at", "completed_at"):
        assert datetime.fromisoformat(attempt[key]).utcoffset() == timedelta(0)
    assert isinstance(attempt["duration_ms"], int) and attempt["duration_ms"] >= 0


def _legacy_case():
    """Create the pre-Task-3 schema and a completed case with a previously issued PDF."""
    evidence = "Original fictional legacy evidence"
    evidence_digest = sha256(evidence.encode()).hexdigest()
    created = "2025-01-01T00:00:00+00:00"
    stream = BytesIO()
    pdf = Canvas(stream)
    pdf.drawString(40, 750, "Previously issued legacy PDF")
    pdf.save()
    historical_pdf = stream.getvalue()
    historical_digest = sha256(historical_pdf).hexdigest()
    with sqlite3.connect(config.DATABASE_PATH) as db:
        db.executescript("""
            CREATE TABLE cases (
                case_id TEXT PRIMARY KEY,
                evidence_type TEXT NOT NULL CHECK (evidence_type IN ('EMAIL', 'SMS', 'ADVERTISEMENT')),
                original_content TEXT NOT NULL, analysis_status TEXT NOT NULL,
                risk_level TEXT, scam_type TEXT, summary TEXT, created_at TEXT NOT NULL,
                evidence_sha256 TEXT, evidence_collected_at TEXT, indicators TEXT,
                recommended_actions TEXT, limitations TEXT, analysis_provider TEXT
            );
            CREATE TABLE evidence_events (
                event_id TEXT PRIMARY KEY, case_id TEXT NOT NULL REFERENCES cases(case_id),
                event_type TEXT NOT NULL, event_timestamp TEXT NOT NULL, details TEXT NOT NULL
            );
            CREATE TABLE reports (
                report_id TEXT PRIMARY KEY, case_id TEXT NOT NULL REFERENCES cases(case_id),
                filename TEXT NOT NULL, content_sha256 TEXT NOT NULL, generated_at TEXT NOT NULL
            );
        """)
        db.execute(
            "INSERT INTO cases VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            ("legacy", "EMAIL", evidence, "ANALYSIS_COMPLETED", "INCONCLUSIVE", "Unassessed",
             "Old advisory result", created, evidence_digest, created, "[]", "[]", "[]", "mock"),
        )
        db.execute(
            "INSERT INTO evidence_events VALUES (?, ?, ?, ?, ?)",
            ("legacy-event", "legacy", "AI_ANALYSIS_COMPLETED", created, "Legacy event"),
        )
        db.execute(
            "INSERT INTO reports VALUES (?, ?, ?, ?, ?)",
            ("historical", "legacy", "historical.pdf", historical_digest, created),
        )
    config.REPORTS_DIR.mkdir()
    (config.REPORTS_DIR / "historical.pdf").write_bytes(historical_pdf)
    return evidence, historical_pdf, historical_digest


def test_lifecycle_and_reports_survive_restart(isolated_storage, monkeypatch):
    evidence, historical_pdf, historical_digest = _legacy_case()
    original = "Fictional prize notice from example.invalid"
    with TestClient(app) as client:
        initialize_database()
        legacy = client.get("/api/v1/cases/legacy").json()
        assert legacy["original_content"] == evidence
        assert legacy["summary"] == "Old advisory result"
        assert legacy["analysis_attempt_id"] is None
        assert legacy["analysis_provenance"] is None
        assert legacy["analysis_attempts"] == []
        assert client.get("/api/v1/cases/legacy/events").json()[0]["event_id"] == "legacy-event"
        legacy_report = client.post("/api/v1/cases/legacy/reports").json()
        assert "Provenance is unavailable" in _pdf_text(
            client.get(legacy_report["download_path"]).content
        )

        with monkeypatch.context() as failing:
            failing.setattr(config, "AI_PROVIDER", "openai")
            failure = _submit(client, original)
        assert failure.status_code == 503
        base = "/api/v1/cases/" + failure.json()["detail"]["case_id"]
        failed_case = client.get(base).json()
        failed, = failed_case["analysis_attempts"]
        _assert_terminal(failed, "FAILED")
        assert failed["error_code"] == "CONFIGURATION" and failed["provider"] == "openai"
        assert failed["trigger"] == "INITIAL"
        assert failed["attempt_id"] == failure.json()["detail"]["attempt_id"]
        assert failed_case["analysis_provenance"] is None
        assert failed_case["original_content"] == original
        assert client.post(base + "/verify-integrity").json()["integrity_status"] == "VERIFIED"

        saved = client.post(base + "/analyze", json={}).json()
        first = saved["analysis_provenance"]
        _assert_terminal(first, "SUCCEEDED")
        assert first["trigger"] == "RETRY"
        assert first["attempt_id"] == saved["analysis_attempt_id"]
        assert first["provider"] == "mock" and saved["risk_level"] == "INCONCLUSIVE"
        assert first["provider_response_id"] is None
        assert first["configured_model"] is None and first["reported_model"] is None
        assert first["prompt_version"] == analysis_service.MOCK_IMPLEMENTATION_VERSION
        assert len(first["prompt_sha256"]) == 64
        assert client.post(base + "/analyze", json={}).status_code == 409

        generated = client.post(base + "/reports").json()
        response = client.get(generated["download_path"])
        pdf_bytes = response.content
        assert response.status_code == 200
        assert sha256(pdf_bytes).hexdigest() == generated["content_sha256"]
        text = _pdf_text(pdf_bytes)
        assert "AI analysis provenance" in text and first["attempt_id"] in text
        assert first["prompt_sha256"] in text and first["prompt_version"] in text

        replaced = client.post(base + "/analyze", json={"replace_completed": True}).json()
        current = replaced["analysis_provenance"]
        assert current["trigger"] == "REPLACEMENT"
        assert current["attempt_id"] != first["attempt_id"]
        with monkeypatch.context() as failing:
            failing.setattr(config, "AI_PROVIDER", "openai")
            failure = client.post(base + "/analyze", json={
                "replace_completed": True, "acknowledge_external_ai": True
            })
        assert failure.status_code == 503
        case = client.get(base).json()
        assert case["analysis_provenance"] == current
        assert case["summary"] == replaced["summary"]
        assert case["analysis_attempts"][:3] == [failed, first, current]
        failed_replacement = case["analysis_attempts"][3]
        _assert_terminal(failed_replacement, "FAILED")
        assert failed_replacement["trigger"] == "REPLACEMENT"
        assert failed_replacement["attempt_id"] == failure.json()["detail"]["attempt_id"]
        assert len({row["attempt_id"] for row in case["analysis_attempts"]}) == 4
        events = client.get(base + "/events").json()
        replacement_event, = [e for e in events if e["event_type"] == "ANALYSIS_REPLACED"]
        assert current["attempt_id"] in replacement_event["details"]
        assert first["attempt_id"] in replacement_event["details"]
        assert failed_replacement["attempt_id"] in events[-1]["details"]
        updated_report = client.post(base + "/reports").json()
        assert current["attempt_id"] in _pdf_text(client.get(updated_report["download_path"]).content)

    with TestClient(app) as restarted:
        assert restarted.get(base).json() == case
        assert case["original_content"] == original
        assert case["evidence_sha256"] == sha256(original.encode()).hexdigest()
        assert restarted.get(generated["download_path"]).content == pdf_bytes
        assert generated in restarted.get(base + "/reports").json()
        historical_path = "/api/v1/cases/legacy/reports/historical"
        assert restarted.get(historical_path).content == historical_pdf
        assert restarted.get("/api/v1/cases/legacy/reports").json()[-1]["content_sha256"] == historical_digest


@pytest.mark.parametrize("has_metadata", [True, False])
def test_openai_metadata_and_prompt_fingerprint(isolated_storage, monkeypatch, has_metadata):
    monkeypatch.setattr(config, "AI_PROVIDER", "openai")
    monkeypatch.setattr(config, "OPENAI_MODEL", "configured-model")
    monkeypatch.setattr(config, "OPENAI_API_KEY", "fixture-credential")
    response = SimpleNamespace(
        output_text=analysis_service.ScamAnalysis.model_validate(
            analysis_service._mock_output()
        ).model_dump_json()
    )
    long_response_id = "resp_" + "X" * 251
    if has_metadata:
        response.id = long_response_id
        response.model = "reported-model"
    create = Mock(return_value=response)
    monkeypatch.setattr(
        analysis_service, "_create_openai_client",
        lambda: SimpleNamespace(responses=SimpleNamespace(create=create)),
    )
    with TestClient(app) as client:
        first = _submit(client, "Fictional evidence A").json()["analysis_provenance"]
        second = _submit(client, "Fictional evidence B").json()["analysis_provenance"]
        _assert_terminal(first, "SUCCEEDED")
        assert first["configured_model"] == "configured-model"
        assert first["reported_model"] == ("reported-model" if has_metadata else None)
        assert first["provider_response_id"] == (long_response_id if has_metadata else None)
        assert first["prompt_sha256"] == second["prompt_sha256"]
        assert first["case_id"] != second["case_id"]
        assert first["provider"] == "openai"
        assert create.call_args.kwargs["model"] == first["configured_model"]
        assert "Fictional evidence B" in create.call_args.kwargs["input"]
        if has_metadata:
            report = client.post(f"/api/v1/cases/{first['case_id']}/reports").json()
            pdf = client.get(report["download_path"])
            assert pdf.status_code == 200
            assert long_response_id in "".join(_pdf_text(pdf.content).split())
        monkeypatch.setattr(analysis_service, "ANALYSIS_INSTRUCTIONS", "Revised instructions")
        assert analysis_service.prepare_execution().prompt_sha256 != first["prompt_sha256"]
        changed_schema_baseline = analysis_service.prepare_execution().prompt_sha256
        schema_class = analysis_service.ScamAnalysis
        schema = schema_class.model_json_schema()
        monkeypatch.setattr(
            schema_class, "model_json_schema", lambda: {**schema, "description": "Revised schema"}
        )
        assert analysis_service.prepare_execution().prompt_sha256 != changed_schema_baseline


def test_openai_failures_are_sanitized_and_case_scoped(isolated_storage, monkeypatch):
    monkeypatch.setattr(config, "AI_PROVIDER", "openai")
    monkeypatch.setattr(config, "OPENAI_MODEL", "model")
    monkeypatch.setattr(config, "OPENAI_API_KEY", "protected-fixture-secret")
    secret = config.OPENAI_API_KEY
    provider = Mock(side_effect=analysis_service.openai.APIConnectionError(
        message=f"raw exception {secret}", request=Mock()
    ))
    monkeypatch.setattr(
        analysis_service, "_create_openai_client",
        lambda: SimpleNamespace(responses=SimpleNamespace(create=provider)),
    )
    with TestClient(app) as client:
        error = _submit(client, "Fictional provider failure")
        assert error.status_code == 502
        assert secret not in error.text and "raw exception" not in error.text
        path = "/api/v1/cases/" + error.json()["detail"]["case_id"]
        failed = client.get(path).json()["analysis_attempts"][0]
        assert failed["error_code"] == "PROVIDER_ERROR"
        assert failed["provider_response_id"] is None
        provider.side_effect = None
        provider.return_value = SimpleNamespace(
            id=secret, model="reported-model", output_text=f"Broken body {secret}"
        )
        assert client.post(path + "/analyze", json={"acknowledge_external_ai": True}).status_code == 502
        history = client.get(path)
        assert secret not in history.text
        assert secret not in client.get(path + "/events").text
        invalid = history.json()["analysis_attempts"][-1]
        assert invalid["error_code"] == "INVALID_RESPONSE"
        assert invalid["reported_model"] == "reported-model" and invalid["provider_response_id"] is None

        monkeypatch.setattr(config, "AI_PROVIDER", "mock")
        other = _submit(client, "Unrelated fictional case").json()
        other_path = "/api/v1/cases/" + other["case_id"]
        monkeypatch.setattr(config, "SCAMSHIELD_API_KEY", "test-protection-key")
        assert client.get(path).status_code == 401
        headers = {"X-API-Key": "test-protection-key"}
        assert client.get(path, headers=headers).json()["analysis_attempts"][0] == failed
        other_response = client.get(other_path, headers=headers)
        assert other_response.status_code == 200
        assert failed["attempt_id"] not in other_response.text
        assert len(other_response.json()["analysis_attempts"]) == 1


def test_failed_finalization_rolls_back_case_attempt_and_events(isolated_storage):
    with TestClient(app) as client:
        original = _submit(client, "Fictional transaction check").json()
        base = "/api/v1/cases/" + original["case_id"]
        events = client.get(base + "/events").json()
        with get_connection() as db:
            db.execute("""
                CREATE TRIGGER reject_completed_event BEFORE INSERT ON evidence_events
                WHEN NEW.event_type = 'AI_ANALYSIS_COMPLETED'
                BEGIN SELECT RAISE(ABORT, 'simulated storage failure'); END;
            """)
        failed = client.post(base + "/analyze", json={"replace_completed": True})
        assert failed.status_code == 500 and "simulated storage failure" not in failed.text
        case = client.get(base).json()
        assert case["analysis_provenance"] == original["analysis_provenance"]
        assert case["analysis_attempt_id"] == original["analysis_attempt_id"]
        assert case["summary"] == original["summary"]
        attempt = case["analysis_attempts"][-1]
        assert attempt["status"] == "RUNNING"
        assert attempt["completed_at"] is None and attempt["duration_ms"] is None
        assert client.get(base + "/events").json() == events


def test_concurrent_retry_cannot_replace_a_completed_result(isolated_storage, monkeypatch):
    executing = Event()
    release = Event()
    analyze = analysis_service.analyze_content

    def hold_initial_run(**kwargs):
        if not executing.is_set():
            executing.set()
            assert release.wait(10)
        return analyze(**kwargs)

    monkeypatch.setattr(analysis_service, "analyze_content", hold_initial_run)
    with TestClient(app) as client, ThreadPoolExecutor() as executor:
        initial = executor.submit(_submit, client, "Fictional concurrent case")
        try:
            assert executing.wait(10)
            case_id = client.get("/api/v1/cases").json()[0]["case_id"]
            path = f"/api/v1/cases/{case_id}"
            running, = client.get(path).json()["analysis_attempts"]
            assert running["status"] == "RUNNING"
            retry = client.post(path + "/analyze", json={})
            assert retry.status_code == 200
        finally:
            release.set()
        assert initial.result(timeout=10).status_code == 409
        case = client.get(path).json()
        assert case["analysis_provenance"] == retry.json()["analysis_provenance"]
        superseded = case["analysis_attempts"][0]
        assert superseded["status"] == "FAILED" and superseded["error_code"] == "RESULT_CONFLICT"


def test_frontend_renders_current_history_and_legacy(isolated_storage, monkeypatch):
    _legacy_case()
    with TestClient(app) as client:
        monkeypatch.setattr(config, "AI_PROVIDER", "openai")
        case_id = _submit(client, "Fictional Streamlit case").json()["detail"]["case_id"]
        monkeypatch.setattr(config, "AI_PROVIDER", "mock")
        saved = client.post(f"/api/v1/cases/{case_id}/analyze", json={}).json()

        def local_request(_session, method, url, *, timeout, allow_redirects, **kwargs):
            return client.request(method, url, **kwargs)

        monkeypatch.setattr(requests.Session, "request", local_request)
        frontend = AppTest.from_file(
            str(Path(__file__).parents[1] / "frontend/app.py"), default_timeout=10
        )
        frontend.session_state["view"] = "Investigations"
        frontend.session_state["selected_case_id"] = case_id
        frontend.run()
        assert not frontend.exception
        contents = "\n".join(element.value for element in frontend.text)
        assert "Provider: mock" in contents and "Produces current result" in contents
        assert "FAILED" in contents and "CONFIGURATION" in contents
        assert saved["analysis_attempt_id"] in contents
        assert saved["analysis_provenance"]["prompt_sha256"] in contents
        monkeypatch.setattr(config, "AI_PROVIDER", "openai")
        frontend.checkbox(key=f"replace-{case_id}").check().run()
        frontend.button(key=f"retry-openai-{case_id}").click().run()
        assert not frontend.exception
        assert any("previous completed analysis was kept" in item.value for item in frontend.error)
        assert any("REPLACEMENT · FAILED" in item.value for item in frontend.text)
        assert client.post(
            "/api/v1/cases/legacy/analyze",
            json={"replace_completed": True, "acknowledge_external_ai": True}
        ).status_code == 503
        frontend.button(key="open-legacy").click().run()
        assert not frontend.exception
        assert any("Provenance was not recorded" in item.value for item in frontend.caption)
        assert any("REPLACEMENT · FAILED" in item.value for item in frontend.text)
