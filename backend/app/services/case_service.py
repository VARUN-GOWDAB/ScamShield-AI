"""Database operations for investigation cases."""

import sqlite3
from typing import Any
from uuid import uuid4

from backend.app.database import get_connection
from backend.app.schemas import ScamAnalysis, AnalysisAttemptResponse
from pydantic import ValidationError
from backend.app.stored_data import StoredDataError
from backend.app.services.forensic_service import (
    generate_sha256,
    get_utc_timestamp,
    verify_integrity,
)
from backend.app.services.analysis_service import (
    AnalysisExecution,
    analysis_from_storage,
    analysis_to_storage,
    persisted_model,
)

ANALYSIS_PENDING = "PENDING_AI_ANALYSIS"


def _validated_attempt(row: sqlite3.Row) -> dict[str, Any]:
    attempt = dict(row)
    try:
        AnalysisAttemptResponse.model_validate(attempt)
    except ValidationError:
        raise StoredDataError(attempt["case_id"], "analysis_attempts") from None
    return attempt


def create_case(evidence_type: str, original_content: str) -> dict[str, Any]:
    """Create a pending investigation record and return its stored fields."""
    case = {
        "case_id": str(uuid4()),
        "evidence_type": evidence_type,
        "original_content": original_content,
        "analysis_status": ANALYSIS_PENDING,
        "risk_level": None,
        "scam_type": None,
        "summary": None,
        "indicators": None,
        "recommended_actions": None,
        "limitations": None,
        "analysis_provider": None,
        "created_at": get_utc_timestamp(),
        "evidence_sha256": generate_sha256(original_content),
        "evidence_collected_at": get_utc_timestamp(),
    }

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO cases (
                case_id, evidence_type, original_content, analysis_status,
                risk_level, scam_type, summary, created_at,
                evidence_sha256, evidence_collected_at, indicators,
                recommended_actions, limitations, analysis_provider
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                case["case_id"],
                case["evidence_type"],
                case["original_content"],
                case["analysis_status"],
                case["risk_level"],
                case["scam_type"],
                case["summary"],
                case["created_at"],
                case["evidence_sha256"],
                case["evidence_collected_at"],
                case["indicators"],
                case["recommended_actions"],
                case["limitations"],
                case["analysis_provider"],
            ),
        )
        connection.execute(
            """
            INSERT INTO evidence_events (
                event_id, case_id, event_type, event_timestamp, details
            ) VALUES (?, ?, ?, ?, ?)
            """,
            (
                str(uuid4()),
                case["case_id"],
                "EVIDENCE_COLLECTED",
                case["evidence_collected_at"],
                "Original submitted content was recorded with its SHA-256 baseline.",
            ),
        )
    return case


def get_all_cases(
    limit: int | None = None, offset: int = 0
) -> list[dict[str, Any]]:
    """Return cases, newest first. Omit limit to return the full list."""
    query = """
        SELECT case_id, evidence_type, analysis_status,
               risk_level, scam_type, summary, created_at,
               evidence_sha256, evidence_collected_at, indicators,
               recommended_actions, limitations, analysis_provider, analysis_attempt_id
        FROM cases
        ORDER BY created_at DESC, case_id DESC
    """
    parameters: list[Any] = []
    if limit is not None:
        query += " LIMIT ? OFFSET ?"
        parameters.extend([limit, offset])
    elif offset:
        query += " LIMIT -1 OFFSET ?"
        parameters.append(offset)

    with get_connection() as connection:
        rows = connection.execute(query, parameters).fetchall()
    return [analysis_from_storage(dict(row)) for row in rows]


def _get_case(connection: sqlite3.Connection, case_id: str) -> dict[str, Any] | None:
    row = connection.execute(
        "SELECT * FROM cases WHERE case_id = ?", (case_id,)
    ).fetchone()
    if row is None:
        return None
    case = analysis_from_storage(dict(row))
    attempt = connection.execute(
        """
        SELECT * FROM analysis_attempts
        WHERE case_id = ? AND attempt_id = ? AND status = 'SUCCEEDED'
        """,
        (case_id, case["analysis_attempt_id"]),
    ).fetchone()
    if case["analysis_attempt_id"] and attempt is None:
        raise StoredDataError(case_id, "analysis_attempt_id")
    case["analysis_provenance"] = _validated_attempt(attempt) if attempt is not None else None
    return case


def get_case(case_id: str, *, include_attempts: bool = False) -> dict[str, Any] | None:
    """Read the current result and its provenance from one SQLite snapshot."""
    with get_connection() as connection:
        connection.execute("BEGIN")
        case = _get_case(connection, case_id)
        if case is not None and include_attempts:
            attempts = connection.execute(
                """
                SELECT * FROM analysis_attempts WHERE case_id = ?
                ORDER BY started_at ASC, rowid ASC
                """,
                (case_id,),
            )
            case["analysis_attempts"] = [_validated_attempt(attempt) for attempt in attempts]
    return case


def start_analysis(
    case_id: str, execution: AnalysisExecution, started_at: str, trigger: str
) -> str:
    """Persist an attempt before executing its provider call."""
    attempt_id = str(uuid4())
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO analysis_attempts (
                attempt_id, case_id, provider, configured_model, prompt_version,
                prompt_sha256, started_at, trigger, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'RUNNING')
            """,
            (
                attempt_id, case_id, execution.provider, persisted_model(execution),
                execution.prompt_version, execution.prompt_sha256, started_at, trigger,
            ),
        )
    return attempt_id


def finish_analysis(
    case_id: str,
    attempt_id: str,
    execution: AnalysisExecution,
    completed_at: str,
    duration_ms: int,
    *,
    result: ScamAnalysis | None = None,
    error_code: str | None = None,
    replace_completed: bool = False,
) -> dict[str, Any] | None:
    """Finalize the attempt, case result, and events in one write transaction."""
    with get_connection() as connection:
        connection.execute("BEGIN IMMEDIATE")
        case = _get_case(connection, case_id)
        if case is None:
            raise RuntimeError("Analysis case no longer exists.")
        completed = case["analysis_status"] == "ANALYSIS_COMPLETED"
        conflict = result is not None and completed and not replace_completed
        if conflict:
            result = None
            error_code = "RESULT_CONFLICT"
        succeeded = result is not None
        cursor = connection.execute(
            """
            UPDATE analysis_attempts
            SET reported_model = ?, provider_response_id = ?, completed_at = ?,
                duration_ms = ?, status = ?, error_code = ?
            WHERE case_id = ? AND attempt_id = ? AND status = 'RUNNING'
            """,
            (
                execution.reported_model, execution.provider_response_id, completed_at,
                duration_ms, "SUCCEEDED" if succeeded else "FAILED", error_code,
                case_id, attempt_id,
            ),
        )
        if cursor.rowcount != 1:
            raise RuntimeError("Analysis attempt could not be finalized.")

        if succeeded:
            if completed:
                _record_analysis_replacement(connection, case, attempt_id, completed_at)
            stored = analysis_to_storage(result)
            connection.execute(
                """
                UPDATE cases
                SET risk_level = :risk_level, scam_type = :scam_type,
                    summary = :summary, indicators = :indicators,
                    recommended_actions = :recommended_actions, limitations = :limitations,
                    analysis_provider = :provider, analysis_status = 'ANALYSIS_COMPLETED',
                    analysis_attempt_id = :attempt_id
                WHERE case_id = :case_id
                """,
                dict(stored, provider=execution.provider, attempt_id=attempt_id, case_id=case_id),
            )
            event_type = "AI_ANALYSIS_COMPLETED"
            details = f"Attempt {attempt_id} completed using the {execution.provider} provider."
        else:
            if not completed:
                connection.execute(
                    """
                    UPDATE cases
                    SET analysis_status = 'ANALYSIS_FAILED', analysis_provider = ?,
                        risk_level = NULL, scam_type = NULL, summary = NULL, indicators = NULL,
                        recommended_actions = NULL, limitations = NULL, analysis_attempt_id = NULL
                    WHERE case_id = ?
                    """,
                    (execution.provider, case_id),
                )
            event_type = "AI_ANALYSIS_FAILED"
            details = f"Attempt {attempt_id} failed ({error_code})."
        _record_analysis_event(connection, case_id, event_type, completed_at, details)
        return None if conflict else _get_case(connection, case_id)


def _record_analysis_event(
    connection: sqlite3.Connection, case_id: str, event_type: str, timestamp: str, details: str
) -> None:
    if len(details) > 2000:
        details = details[:1999] + "…"
    connection.execute(
        """
        INSERT INTO evidence_events (event_id, case_id, event_type, event_timestamp, details)
        VALUES (?, ?, ?, ?, ?)
        """,
        (str(uuid4()), case_id, event_type, timestamp, details),
    )


def verify_case(case_id: str) -> dict[str, Any] | None:
    """Verify a case's evidence and record the attempt atomically."""
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT case_id, original_content, evidence_sha256,
                   evidence_collected_at
            FROM cases
            WHERE case_id = ?
            """,
            (case_id,),
        ).fetchone()
        if row is None:
            return None

        verified_at = get_utc_timestamp()
        if row["evidence_sha256"] is None:
            integrity_status = "UNAVAILABLE"
            original_sha256 = None
            calculated_sha256 = None
            event_type = "INTEGRITY_UNAVAILABLE"
            message = (
                "Integrity verification is unavailable because this legacy case "
                "has no recorded SHA-256 baseline."
            )
            details = message
        else:
            matches, calculated_sha256 = verify_integrity(
                row["original_content"], row["evidence_sha256"]
            )
            integrity_status = "VERIFIED" if matches else "FAILED"
            original_sha256 = row["evidence_sha256"]
            event_type = f"INTEGRITY_{integrity_status}"
            message = (
                "Stored evidence matches its recorded SHA-256 baseline."
                if matches
                else "Stored evidence does not match its recorded SHA-256 baseline."
            )
            details = (
                f"{message} Calculated SHA-256: {calculated_sha256}."
            )

        connection.execute(
            """
            INSERT INTO evidence_events (
                event_id, case_id, event_type, event_timestamp, details
            ) VALUES (?, ?, ?, ?, ?)
            """,
            (str(uuid4()), case_id, event_type, verified_at, details),
        )

    return {
        "case_id": case_id,
        "integrity_status": integrity_status,
        "original_sha256": original_sha256,
        "calculated_sha256": calculated_sha256,
        "evidence_collected_at": row["evidence_collected_at"],
        "verified_at": verified_at,
        "message": message,
    }


def get_case_events(case_id: str) -> list[dict[str, Any]] | None:
    """Return a case's event history in chronological order, or None if absent."""
    with get_connection() as connection:
        case = connection.execute(
            "SELECT 1 FROM cases WHERE case_id = ?",
            (case_id,),
        ).fetchone()
        if case is None:
            return None

        rows = connection.execute(
            """
            SELECT event_id, event_type, event_timestamp, details
            FROM evidence_events
            WHERE case_id = ?
            ORDER BY event_timestamp ASC, rowid ASC
            """,
            (case_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def _record_analysis_replacement(
    connection: sqlite3.Connection, case: dict[str, Any], attempt_id: str, timestamp: str
) -> None:
    """Record the result actually superseded in the current write transaction."""
    summary = case.get("summary") or "No summary was stored."
    details = (
        f"Attempt {attempt_id} replaced the completed analysis. "
        f"Prior attempt: {case.get('analysis_attempt_id') or 'not recorded'}. "
        f"Prior provider: {case.get('analysis_provider') or 'not recorded'}. "
        f"Prior risk level: {case.get('risk_level') or 'not recorded'}. "
        f"Prior summary: {summary}"
    )
    _record_analysis_event(connection, case["case_id"], "ANALYSIS_REPLACED", timestamp, details)


def record_report(
    report_id: str,
    case_id: str,
    filename: str,
    content_sha256: str,
    generated_at: str,
) -> dict[str, Any] | None:
    """Store report metadata and a generation event. Return None if the case is gone."""
    with get_connection() as connection:
        case = connection.execute(
            "SELECT 1 FROM cases WHERE case_id = ?",
            (case_id,),
        ).fetchone()
        if case is None:
            return None
        connection.execute(
            """
            INSERT INTO reports (
                report_id, case_id, filename, content_sha256, generated_at
            ) VALUES (?, ?, ?, ?, ?)
            """,
            (report_id, case_id, filename, content_sha256, generated_at),
        )
        connection.execute(
            """
            INSERT INTO evidence_events (
                event_id, case_id, event_type, event_timestamp, details
            ) VALUES (?, ?, ?, ?, ?)
            """,
            (
                str(uuid4()),
                case_id,
                "REPORT_GENERATED",
                generated_at,
                f"PDF report {report_id} generated. SHA-256: {content_sha256}.",
            ),
        )
    return {
        "report_id": report_id,
        "case_id": case_id,
        "filename": filename,
        "content_sha256": content_sha256,
        "generated_at": generated_at,
    }


def record_report_verification(
    case_id: str,
    report_id: str,
    status: str,
    recorded_sha256: str | None,
    calculated_sha256: str | None,
    message: str,
) -> None:
    """Record a report-file integrity verification attempt.

    This is separate from evidence integrity: a matching PDF digest does not
    establish that the underlying evidence is authentic.
    """
    event_type = f"REPORT_INTEGRITY_{status}"
    details = (
        f"Report {report_id} integrity outcome: {status}. "
        f"Recorded SHA-256: {recorded_sha256 or 'not available'}. "
        f"Calculated SHA-256: {calculated_sha256 or 'not available'}. "
        f"{message}"
    )
    if len(details) > 2000:
        details = details[:1999] + "…"
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO evidence_events (
                event_id, case_id, event_type, event_timestamp, details
            ) VALUES (?, ?, ?, ?, ?)
            """,
            (
                str(uuid4()),
                case_id,
                event_type,
                get_utc_timestamp(),
                details,
            ),
        )


def list_reports(case_id: str) -> list[dict[str, Any]] | None:
    """Return reports for a case, newest first, or None when the case does not exist."""
    with get_connection() as connection:
        case = connection.execute(
            "SELECT 1 FROM cases WHERE case_id = ?",
            (case_id,),
        ).fetchone()
        if case is None:
            return None
        rows = connection.execute(
            """
            SELECT report_id, case_id, filename, content_sha256, generated_at
            FROM reports
            WHERE case_id = ?
            ORDER BY generated_at DESC, report_id DESC
            """,
            (case_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def get_report(case_id: str, report_id: str) -> dict[str, Any] | None:
    """Return one stored report, or None when it does not belong to the case."""
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT report_id, case_id, filename, content_sha256, generated_at
            FROM reports
            WHERE case_id = ? AND report_id = ?
            """,
            (case_id, report_id),
        ).fetchone()
    return dict(row) if row is not None else None
