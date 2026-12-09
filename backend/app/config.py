"""Application configuration loaded from environment variables."""

import os
import re
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")
APP_VERSION = "1.0.0"

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "")

OPENAI_MODEL = os.getenv("OPENAI_MODEL", "")
AI_PROVIDER = os.getenv("AI_PROVIDER", "mock")


def _path_from_env(name: str, default: Path) -> Path:
    """Return an expanded path from the environment, or the project default."""
    configured = os.getenv(name, "").strip()
    if not configured:
        return default
    return Path(configured).expanduser()


DATABASE_PATH = _path_from_env("DATABASE_PATH", PROJECT_ROOT / "storage" / "scamshield.db")
REPORTS_DIR = _path_from_env("REPORTS_DIR", PROJECT_ROOT / "reports")
STORAGE_ENCRYPTION = os.getenv("SCAMSHIELD_STORAGE_ENCRYPTION", "off").strip().lower()
STORAGE_KEY = os.getenv("SCAMSHIELD_STORAGE_KEY", "")
RETENTION_DAYS = os.getenv("SCAMSHIELD_RETENTION_DAYS", "")
SCAMSHIELD_API_KEY = os.getenv("SCAMSHIELD_API_KEY", "").strip()
DEPLOYMENT_MODE = os.getenv("SCAMSHIELD_DEPLOYMENT_MODE", "local").strip().lower()
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").strip() or "INFO"
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "").split(",")
    if origin.strip()
]


def protected_key_is_valid(secret: str) -> bool:
    key = secret.lower()
    return (
        re.fullmatch(r"[0-9a-f]{64}", key) is not None
        and len(set(key)) >= 8
        and not any(key == key[:size] * (64 // size) for size in (8, 16, 32))
    )


def deployment_configuration_issue() -> str | None:
    """Validate settings only. Proxy authentication and TLS are operator responsibilities."""
    if DEPLOYMENT_MODE not in {"local", "protected", "container-internal"}:
        return "Set SCAMSHIELD_DEPLOYMENT_MODE to a supported mode."
    if "*" in CORS_ORIGINS:
        return "Use explicit CORS origins or leave CORS_ORIGINS empty."
    if DEPLOYMENT_MODE == "protected" and not protected_key_is_valid(SCAMSHIELD_API_KEY):
        return "Set SCAMSHIELD_API_KEY to a securely generated 32-byte hex secret."
    return None


def provider_configuration_issue(provider: str, model: str | None) -> str | None:
    """Validate local provider settings without contacting a provider."""
    if provider == "mock":
        return None
    if provider == "openrouter":
        if not OPENROUTER_API_KEY.strip() or any(char.isspace() for char in OPENROUTER_API_KEY):
            return "Set a nonempty OPENROUTER_API_KEY without whitespace and restart the API."
        if not model or any(char.isspace() for char in model):
            return "Set OPENROUTER_MODEL to a model identifier and restart the API."
        return None
    if provider != "openai":
        return "Set AI_PROVIDER to mock, openai, or openrouter and restart the API."
    if not OPENAI_API_KEY.strip() or any(char.isspace() for char in OPENAI_API_KEY):
        return "Set a nonempty OPENAI_API_KEY without whitespace and restart the API."
    if not model or any(char.isspace() for char in model):
        return "Set a nonempty OPENAI_MODEL identifier without whitespace and restart the API."
    return None


def provider_model(provider: str) -> str:
    return OPENROUTER_MODEL if provider == "openrouter" else OPENAI_MODEL
