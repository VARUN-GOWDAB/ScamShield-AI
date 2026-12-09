"""FastAPI application entry point."""

import logging
import re
import sqlite3
from contextlib import asynccontextmanager
from ipaddress import ip_address
from pathlib import Path
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.app import config
from backend.app.database import initialize_database
from backend.app.request_limits import LimitRequestBody
from backend.app.routes import router
from backend.app.stored_data import StoredDataError
from backend.app.protected_storage import StorageProtectionError

logger = logging.getLogger("scamshield")


def configure_logging() -> None:
    """Configure process logging once, without printing secrets or evidence."""
    level = getattr(logging, config.LOG_LEVEL.upper(), logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    # Use our sanitized provider outcomes even when application logging is DEBUG.
    for name in ("openai", "httpx", "httpcore", "httpx2", "httpcore2"):
        logging.getLogger(name).setLevel(logging.CRITICAL + 1)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    issue = config.deployment_configuration_issue()
    if issue:
        raise RuntimeError(issue)
    # The built-in access log includes request targets, which may carry sensitive data.
    logging.getLogger("uvicorn.access").disabled = True
    try:
        initialize_database()
    except (OSError, sqlite3.Error):
        raise RuntimeError(
            "Database startup failed. Check DATABASE_PATH, directory permissions, "
            "and the intended SQLite database schema before restarting."
        ) from None
    try:
        Path(config.REPORTS_DIR).mkdir(parents=True, exist_ok=True, mode=0o700)
    except OSError:
        logger.warning("Report directory initialization failed. Check REPORTS_DIR and permissions.")
    provider = config.AI_PROVIDER.strip().lower()
    issue = config.provider_configuration_issue(provider, config.provider_model(provider))
    if issue:
        logger.warning("AI provider configuration is incomplete. %s", issue)
    logger.info(
        "ScamShield AI %s started provider=%s",
        config.APP_VERSION,
        provider if provider in {"mock", "openai", "openrouter"} else "unconfigured",
    )
    yield


def create_app() -> FastAPI:
    """Build the API application."""
    configure_logging()
    local_docs = config.DEPLOYMENT_MODE != "protected"
    application = FastAPI(
        title="ScamShield AI API",
        version=config.APP_VERSION,
        description=(
            "Backend API for preserving suspicious email, SMS, and advertisement "
            "content, producing advisory scam analysis, and issuing PDF reports. "
            "Results are advisory and are not proof of fraud."
        ),
        lifespan=lifespan,
        docs_url="/docs" if local_docs else None,
        redoc_url="/redoc" if local_docs else None,
        openapi_url="/openapi.json" if local_docs else None,
    )
    if config.CORS_ORIGINS:
        application.add_middleware(
            CORSMiddleware,
            allow_origins=config.CORS_ORIGINS,
            allow_credentials=False,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    application.add_middleware(LimitRequestBody)

    @application.middleware("http")
    async def add_security_headers(request: Request, call_next):
        if _blocked_network_request(request):
            response = JSONResponse({"detail": "Direct network access is disabled."}, status_code=403)
        else:
            try:
                response = await call_next(request)
            except Exception as exc:
                logger.error("Unhandled application error (%s)", type(exc).__name__)
                response = JSONResponse({"detail": "An unexpected error occurred."}, status_code=500)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        logger.info(
            "%s %s -> %s",
            request.method,
            getattr(request.scope.get("route"), "path", "<unmatched>"),
            response.status_code,
        )
        return response

    @application.exception_handler(sqlite3.Error)
    async def database_unavailable(_: Request, exc: sqlite3.Error) -> JSONResponse:
        logger.warning("Investigation storage operation failed (%s)", type(exc).__name__)
        return JSONResponse(
            status_code=503,
            content={"detail": {
                "message": "Investigation storage is unavailable. Check database access and retry.",
                "code": "DATABASE_UNAVAILABLE",
            }},
        )

    @application.exception_handler(StoredDataError)
    async def invalid_stored_record(_: Request, exc: StoredDataError) -> JSONResponse:
        logger.error("Invalid stored case record field=%s", exc.field)
        return JSONResponse(status_code=409, content={"detail": {
            "code": "INVALID_STORED_RECORD", "case_id": exc.record_id,
            "field": exc.field, "message": "Stored case data needs operator review.",
        }})

    @application.exception_handler(StorageProtectionError)
    async def protection_unavailable(_: Request, exc: StorageProtectionError) -> JSONResponse:
        return JSONResponse(status_code=503, content={"detail": {
            "code": "STORAGE_PROTECTION_UNAVAILABLE",
            "message": "Protected storage could not be opened. Check the configured key and storage.",
        }})

    @application.exception_handler(RequestValidationError)
    async def invalid_request(_: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={"detail": [
                {"loc": error["loc"], "type": error["type"], "msg": "Invalid request value."}
                for error in exc.errors()
            ]},
        )

    application.include_router(router)
    return application


def _blocked_network_request(request: Request) -> bool:
    server = request.scope.get("server")
    if not server:
        return False  # Unix sockets and in-process adapters have no TCP address.
    try:
        address = ip_address(server[0])
    except ValueError:
        return False  # In-process adapters can supply a symbolic address.
    container = config.DEPLOYMENT_MODE == "container-internal"
    if not address.is_loopback and not container:
        return True
    hosts = r"localhost|127\.0\.0\.1|\[::1\]"
    if container:
        hosts += "|api"
    host = request.headers.get("host", "")
    return re.fullmatch(rf"(?:{hosts})(?::[0-9]{{1,5}})?", host, re.I) is None


app = create_app()
