"""Encrypted storage, consistent backups, and retryable retention."""

import sqlite3
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from backend.app import config, protected_storage as protected
from backend.app.database import get_connection, initialize_database
from backend.app.main import app
from backend.app.storage_cli import backup, snapshot, unpack, write_destination, retention


@pytest.fixture
def storage(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATABASE_PATH", tmp_path / "cases.db")
    monkeypatch.setattr(config, "REPORTS_DIR", tmp_path / "reports")
    monkeypatch.setattr(config, "STORAGE_ENCRYPTION", "on")
    monkeypatch.setattr(config, "STORAGE_KEY", Fernet.generate_key().decode())
    monkeypatch.setattr(config, "AI_PROVIDER", "mock")
    monkeypatch.setattr(config, "SCAMSHIELD_API_KEY", "")
    return tmp_path


def create(client):
    case = client.post("/api/v1/analyze", json={
        "evidence_type": "SMS", "content": "Fictional private evidence for storage test."
    })
    assert case.status_code == 201, case.text
    path = f"/api/v1/cases/{case.json()['case_id']}"
    report = client.post(path + "/reports")
    assert report.status_code == 201, report.text
    return path, report.json()


def test_encrypted_roundtrip_backup_restore_and_rotation(storage, monkeypatch):
    with TestClient(app) as client:
        path, report = create(client)
        assert client.get("/health/ready").status_code == 200
        original = client.get(path).json()
        pdf = client.get(report["download_path"]).content
    assert config.DATABASE_PATH.read_bytes().startswith(protected.MAGIC)
    assert b"Fictional private evidence" not in config.DATABASE_PATH.read_bytes()
    assert not (config.REPORTS_DIR / (report["report_id"] + ".pdf")).read_bytes().startswith(b"%PDF")
    bundle = storage / "backup.ssb"
    backup(bundle)
    destination = storage / "restored"
    write_destination(destination, *unpack(bundle))
    with pytest.raises(ValueError, match="new destination"):
        write_destination(destination, *unpack(bundle))
    monkeypatch.setattr(config, "DATABASE_PATH", destination / "cases.sqlite3")
    monkeypatch.setattr(config, "REPORTS_DIR", destination / "reports")
    with TestClient(app) as restored:
        assert restored.get(path).json()["original_content"] == original["original_content"]
        assert restored.get(path).json()["analysis_provenance"] == original["analysis_provenance"]
        assert restored.get(report["download_path"]).content == pdf
        assert restored.post(path + "/verify-integrity").json()["integrity_status"] == "VERIFIED"
    new_key = Fernet.generate_key().decode()
    rotated = storage / "rotated"
    write_destination(rotated, *snapshot(), key=new_key)
    monkeypatch.setattr(config, "DATABASE_PATH", rotated / "cases.sqlite3")
    monkeypatch.setattr(config, "REPORTS_DIR", rotated / "reports")
    monkeypatch.setattr(config, "STORAGE_KEY", new_key)
    with TestClient(app) as client:
        assert client.get(report["download_path"]).content == pdf


@pytest.mark.parametrize("key", ["", "invalid", "wrong-valid"])
def test_key_errors_fail_clearly(storage, monkeypatch, key):
    initialize_database()
    monkeypatch.setattr(config, "STORAGE_KEY", Fernet.generate_key().decode() if key == "wrong-valid" else key)
    with pytest.raises(protected.StorageProtectionError):
        initialize_database()


def test_tampered_backup_is_rejected(storage):
    with TestClient(app) as client:
        create(client)
    archive = storage / "backup.ssb"
    backup(archive)
    data = bytearray(archive.read_bytes())
    data[-30] ^= 1
    archive.write_bytes(data)
    with pytest.raises(protected.StorageProtectionError):
        unpack(archive)


def test_plaintext_migration_preserves_original(storage, monkeypatch):
    monkeypatch.setattr(config, "STORAGE_ENCRYPTION", "off")
    with TestClient(app) as client:
        path, report = create(client)
        pdf = client.get(report["download_path"]).content
    before = config.DATABASE_PATH.read_bytes()
    destination = storage / "migrated"
    write_destination(destination, *snapshot())
    assert config.DATABASE_PATH.read_bytes() == before
    monkeypatch.setattr(config, "STORAGE_ENCRYPTION", "on")
    monkeypatch.setattr(config, "DATABASE_PATH", destination / "cases.sqlite3")
    monkeypatch.setattr(config, "REPORTS_DIR", destination / "reports")
    with TestClient(app) as client:
        assert client.get(report["download_path"]).content == pdf


def test_retention_dry_run_and_retry(storage, monkeypatch):
    with TestClient(app) as client:
        path, report = create(client)
    with get_connection() as db:
        db.execute("UPDATE cases SET created_at='2000-01-01T00:00:00+00:00'")
    retention(1, False)
    with get_connection() as db:
        assert db.execute("SELECT count(*) FROM cases").fetchone()[0] == 1
    unlink = Path.unlink
    report_path = config.REPORTS_DIR / (report["report_id"] + ".pdf")
    def deny(path, *args, **kwargs):
        if path == report_path:
            raise PermissionError("controlled cleanup failure")
        return unlink(path, *args, **kwargs)
    with monkeypatch.context() as failure:
        failure.setattr(Path, "unlink", deny)
        with pytest.raises(PermissionError):
            retention(1, True)
    with get_connection() as db:
        assert db.execute("SELECT count(*) FROM cases").fetchone()[0] == 0
        assert db.execute("SELECT count(*) FROM retention_cleanup").fetchone()[0] == 1
    retention(1, True)
    retention(1, True)
    assert not report_path.exists()
    with get_connection() as db:
        assert not db.execute("SELECT * FROM retention_cleanup").fetchall()
