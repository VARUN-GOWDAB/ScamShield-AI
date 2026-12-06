"""Transactional migration and legacy data regressions."""

import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from backend.app import config, database
from backend.app.main import app
from backend.app.services import case_service
from backend.app.stored_data import StoredDataError


@pytest.fixture
def storage(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "cases.db")
    monkeypatch.setattr(config, "REPORTS_DIR", tmp_path / "reports")
    monkeypatch.setattr(config, "AI_PROVIDER", "mock")
    monkeypatch.setattr(config, "SCAMSHIELD_API_KEY", "")


def version():
    with database.get_connection() as db:
        return db.execute("PRAGMA user_version").fetchone()[0]


def test_fresh_repeated_and_concurrent_startup(storage):
    database.initialize_database()
    case = case_service.create_case("SMS", "Fictional preserved evidence.")
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(lambda _: database.initialize_database(), range(3)))
    assert version() == database.SCHEMA_VERSION
    assert case_service.get_case(case["case_id"])["evidence_sha256"] == case["evidence_sha256"]


def test_unversioned_migration_and_recoverable_values(storage):
    database.initialize_database()
    case = case_service.create_case("SMS", "Exact evidence.")
    with database.get_connection() as db:
        db.execute("PRAGMA user_version = 0")
        db.execute("UPDATE cases SET analysis_status = ' pending_ai_integration '")
    database.initialize_database()
    assert version() == database.SCHEMA_VERSION
    assert case_service.get_case(case["case_id"])["analysis_status"] == "PENDING_AI_ANALYSIS"
    with database.get_connection() as db:
        assert db.execute("SELECT analysis_status FROM cases").fetchone()[0] == " pending_ai_integration "


@pytest.mark.parametrize(("field", "value"), [
    ("analysis_status", "unknown"), ("indicators", "{broken"),
    ("recommended_actions", '{"wrong":"shape"}'), ("limitations", '[7]'),
])
def test_malformed_legacy_rolls_back_and_reports_record(storage, field, value):
    database.initialize_database()
    case = case_service.create_case("SMS", "Private fictional text")
    with database.get_connection() as db:
        db.execute("PRAGMA user_version = 0")
        db.execute(f"UPDATE cases SET {field} = ?", (value,))
    with pytest.raises(StoredDataError) as error:
        database.initialize_database()
    assert error.value.record_id == case["case_id"]
    assert version() == 0
    assert "Private fictional text" not in str(error.value)


def test_future_schema_and_readiness(storage):
    database.initialize_database()
    with database.get_connection() as db:
        db.execute("PRAGMA user_version = 999")
    assert database.database_readiness() == "schema_future"
    with pytest.raises(database.SchemaVersionError, match="999.*3"):
        database.initialize_database()
    assert version() == 999


def test_runtime_bad_json_is_controlled(storage):
    with TestClient(app) as client:
        case = case_service.create_case("EMAIL", "Private fictional text")
        with database.get_connection() as db:
            db.execute("UPDATE cases SET indicators = 'bad json'")
        response = client.get(f"/api/v1/cases/{case['case_id']}")
        assert response.status_code == 409
        assert response.json()["detail"]["field"] == "indicators"
        assert response.json()["detail"]["case_id"] == case["case_id"]
        assert "bad json" not in response.text


def test_schema_changes_rollback_on_failure(storage, monkeypatch):
    migrate = database._migration_1
    def fail(db):
        migrate(db)
        raise sqlite3.OperationalError("controlled migration failure")
    monkeypatch.setattr(database, "_migration_1", fail)
    with pytest.raises(sqlite3.Error):
        database.initialize_database()
    assert version() == 0
    with database.get_connection() as db:
        assert not db.execute("SELECT name FROM sqlite_schema WHERE type='table'").fetchall()
    monkeypatch.setattr(database, "_migration_1", migrate)
    database.initialize_database()
    assert version() == database.SCHEMA_VERSION
