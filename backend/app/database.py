"""SQLite connection management and database initialization."""

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Iterator
from uuid import uuid4

from backend.app import config
from backend.app import protected_storage as protected


REQUIRED_COLUMNS = {
    "cases": {
        "case_id", "evidence_type", "original_content", "analysis_status",
        "risk_level", "scam_type", "summary", "created_at", "evidence_sha256",
        "evidence_collected_at", "indicators", "recommended_actions", "limitations",
        "analysis_provider", "analysis_attempt_id",
    },
    "analysis_attempts": {
        "attempt_id", "case_id", "provider", "configured_model", "reported_model",
        "prompt_version", "prompt_sha256", "provider_response_id", "trigger",
        "started_at", "completed_at", "duration_ms", "status", "error_code",
    },
    "evidence_events": {"event_id", "case_id", "event_type", "event_timestamp", "details"},
    "reports": {"report_id", "case_id", "filename", "content_sha256", "generated_at"},
    "retention_cleanup": {"filename"},
}


def _database_uri(mode: str) -> str:
    return f"{Path(config.DATABASE_PATH).absolute().as_uri()}?mode={mode}"


@contextmanager
def get_connection(*, initialize: bool = False) -> Iterator[sqlite3.Connection]:
    """Open existing storage. Only startup may create a database."""
    if initialize:
        path = Path(config.DATABASE_PATH)
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        if os.name == "posix":
            try:
                descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            except FileExistsError:
                pass
            else:
                os.close(descriptor)
    if protected.enabled():
        with protected.database_lock(Path(config.DATABASE_PATH)):
            with encrypted_connection(initialize=initialize) as connection:
                yield connection
        return
    mode = "rwc" if initialize else "rw"
    connection = sqlite3.connect(_database_uri(mode), uri=True, timeout=5.0)
    try:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        if initialize:
            connection.execute("PRAGMA journal_mode = WAL")
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


@contextmanager
def encrypted_connection(*, initialize: bool):
    path = Path(config.DATABASE_PATH)
    connection = sqlite3.connect(":memory:")
    try:
        original = path.read_bytes() if path.exists() else None
        if original:
            connection.deserialize(protected.unseal(original))
        elif not initialize:
            raise protected.StorageProtectionError("The encrypted database is missing.")
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        yield connection
        connection.commit()
        image = connection.serialize()
        if not original or image != protected.unseal(original):
            protected.atomic_write(path, protected.seal(image))
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


SCHEMA_VERSION = 3


class SchemaVersionError(RuntimeError):
    """The database needs a compatible application version."""


def initialize_database() -> None:
    """Serialize startup and atomically migrate schema plus version marker."""
    with get_connection(initialize=True) as connection:
        connection.execute("BEGIN IMMEDIATE")
        current = connection.execute("PRAGMA user_version").fetchone()[0]
        if current > SCHEMA_VERSION:
            raise SchemaVersionError(
                f"Database schema version {current} is newer than supported version {SCHEMA_VERSION}."
            )
        if current < 1:
            _migration_1(connection)
            connection.execute("PRAGMA user_version = 1")
        if not _has_required_schema(connection, include_retention=False):
            raise sqlite3.DatabaseError("Required investigation schema is incomplete.")
        if current < 2:
            # Validate before recording the adoption of validated reads.
            from backend.app.services.analysis_service import analysis_from_storage
            for row in connection.execute("SELECT * FROM cases"):
                analysis_from_storage(dict(row))
            connection.execute("PRAGMA user_version = 2")
        connection.execute(
            "CREATE TABLE IF NOT EXISTS retention_cleanup (filename TEXT PRIMARY KEY)"
        )
        if current < 3:
            connection.execute("PRAGMA user_version = 3")


def _migration_1(connection: sqlite3.Connection) -> None:
    """Adopt unversioned legacy schemas using the existing additive migration."""
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS cases (
            case_id TEXT PRIMARY KEY,
            evidence_type TEXT NOT NULL
                CHECK (evidence_type IN ('EMAIL', 'SMS', 'ADVERTISEMENT')),
            original_content TEXT NOT NULL,
            analysis_status TEXT NOT NULL,
            risk_level TEXT,
            scam_type TEXT,
            summary TEXT,
            created_at TEXT NOT NULL
        )
        """
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS analysis_attempts (
            attempt_id TEXT PRIMARY KEY,
            case_id TEXT NOT NULL REFERENCES cases(case_id),
            provider TEXT NOT NULL,
            configured_model TEXT,
            reported_model TEXT,
            prompt_version TEXT,
            prompt_sha256 TEXT,
            provider_response_id TEXT,
            trigger TEXT NOT NULL CHECK (trigger IN ('INITIAL', 'RETRY', 'REPLACEMENT')),
            started_at TEXT NOT NULL,
            completed_at TEXT,
            duration_ms INTEGER CHECK (duration_ms >= 0),
            status TEXT NOT NULL CHECK (status IN ('RUNNING', 'SUCCEEDED', 'FAILED')),
            error_code TEXT
        )
        """
    )
    existing_columns = {
        row["name"] for row in connection.execute("PRAGMA table_info(cases)")
    }
    forensic_columns = {
        "evidence_sha256": "TEXT",
        "evidence_collected_at": "TEXT",
        "indicators": "TEXT",
        "recommended_actions": "TEXT",
        "limitations": "TEXT",
        "analysis_provider": "TEXT",
        "analysis_attempt_id": "TEXT REFERENCES analysis_attempts(attempt_id)",
    }
    for column_name, column_type in forensic_columns.items():
        if column_name not in existing_columns:
            connection.execute(
                f"ALTER TABLE cases ADD COLUMN {column_name} {column_type}"
            )

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS evidence_events (
            event_id TEXT PRIMARY KEY,
            case_id TEXT NOT NULL,
            event_type TEXT NOT NULL,
            event_timestamp TEXT NOT NULL,
            details TEXT NOT NULL,
            FOREIGN KEY (case_id) REFERENCES cases(case_id)
        )
        """
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS reports (
            report_id TEXT PRIMARY KEY,
            case_id TEXT NOT NULL,
            filename TEXT NOT NULL,
            content_sha256 TEXT NOT NULL,
            generated_at TEXT NOT NULL,
            FOREIGN KEY (case_id) REFERENCES cases(case_id)
        )
        """
    )
    connection.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_evidence_events_case_id
        ON evidence_events (case_id, event_timestamp)
        """
    )
    connection.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_analysis_attempts_case_id
        ON analysis_attempts (case_id, started_at)
        """
    )
    connection.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_reports_case_id
        ON reports (case_id, generated_at)
        """
    )

def _has_required_schema(connection: sqlite3.Connection, *, include_retention: bool = True) -> bool:
    tables = {
        row[0] for row in connection.execute(
            "SELECT name FROM sqlite_schema WHERE type = 'table'"
        )
    }
    return all(
        table in tables and columns <= {
            row[1] for row in connection.execute(f"PRAGMA table_info({table})")
        }
        for table, columns in REQUIRED_COLUMNS.items()
        if include_retention or table != "retention_cleanup"
    )


def database_readiness() -> str:
    """Check the existing schema and roll back a real write to the main database."""
    try:
        if protected.enabled():
            with get_connection() as connection:
                current = connection.execute("PRAGMA user_version").fetchone()[0]
                if current > SCHEMA_VERSION:
                    return "schema_future"
                if current < SCHEMA_VERSION:
                    return "migration_required"
                if not _has_required_schema(connection):
                    return "schema_incomplete"
                connection.execute("BEGIN")
                connection.execute(f"CREATE TABLE readiness_{uuid4().hex} (probe INTEGER)")
                connection.rollback()
                # Verify replace capability without modifying the database image.
                with NamedTemporaryFile(dir=Path(config.DATABASE_PATH).parent):
                    pass
            return "ok"
        connection = sqlite3.connect(_database_uri("rw"), uri=True, timeout=0.5)
        try:
            connection.execute("BEGIN")
            current = connection.execute("PRAGMA user_version").fetchone()[0]
            if current > SCHEMA_VERSION:
                return "schema_future"
            if current < SCHEMA_VERSION:
                return "migration_required"
            if not _has_required_schema(connection):
                return "schema_incomplete"
            connection.execute(f"CREATE TABLE main.readiness_{uuid4().hex} (probe INTEGER)")
            return "ok"
        finally:
            connection.rollback()
            connection.close()
    except (OSError, sqlite3.Error, protected.StorageProtectionError):
        return "unavailable"
