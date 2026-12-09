"""Local operational probes for the public readiness endpoint."""

from pathlib import Path
from tempfile import NamedTemporaryFile

from backend.app import config
from backend.app.database import database_readiness
from backend.app.schemas import ReadyResponse


def directory_is_writable(path: Path) -> bool:
    """Create, flush, and remove a unique file without touching existing data."""
    try:
        with NamedTemporaryFile(dir=path, prefix=".readiness-", delete=True) as probe:
            probe.write(b"ok")
            probe.flush()
    except OSError:
        return False
    return True


def check_readiness() -> ReadyResponse:
    database = database_readiness()
    evidence_ok = directory_is_writable(Path(config.DATABASE_PATH).parent)
    reports_ok = directory_is_writable(Path(config.REPORTS_DIR))
    provider = config.AI_PROVIDER.strip().lower()
    provider_issue = config.provider_configuration_issue(provider, config.provider_model(provider))
    issues = {}
    if database == "schema_incomplete":
        issues["database"] = "Restart the API to apply migrations using the intended database."
    elif database == "schema_future":
        issues["database"] = "Use an application version compatible with the newer database schema."
    elif database == "migration_required":
        issues["database"] = "Restart the API to complete database migrations."
    elif database != "ok":
        issues["database"] = "Check that the intended SQLite database exists and is writable."
    if not evidence_ok:
        issues["evidence_storage"] = "Restore write access to the database directory."
    if not reports_ok:
        issues["report_storage"] = "Restore a writable report directory."
    if provider_issue:
        issues["provider"] = provider_issue
    if issue := config.deployment_configuration_issue():
        issues["deployment"] = issue
    return ReadyResponse(
        status="not_ready" if issues else "ok",
        database=database,
        evidence_storage="ok" if evidence_ok else "unavailable",
        report_storage="ok" if reports_ok else "unavailable",
        provider=provider if provider in {"mock", "openai", "openrouter"} else "unconfigured",
        provider_configuration="invalid" if provider_issue else "ok",
        external_provider="not_required" if provider == "mock" else "not_checked",
        issues=issues,
    )
