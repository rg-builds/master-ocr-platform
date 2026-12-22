"""Central configuration for the Master OCR platform.

Every tunable lives here and is sourced from the environment, so deployments can
be reconfigured without code changes. Defaults are chosen so that
``uvicorn app:app`` works with no ``.env`` at all for local development.

Security note: API key auth is always enforced on the authenticated API. If no
keys are configured, a random development key is generated at startup and logged
once. That keeps the local experience frictionless without ever shipping an
"auth disabled" code path into production.
"""
from __future__ import annotations

import logging
import os
import secrets

from pydantic import BaseModel, Field

logger = logging.getLogger("master-ocr.config")

MB = 1024 * 1024

PROVIDERS = ("openai", "bedrock")
DEFAULT_OPENAI_MODEL = "gpt-6-luna"
DEFAULT_BEDROCK_MODEL = "qwen.qwen3-vl-235b-a22b"


def _env_str(name: str, default: str) -> str:
    value = os.getenv(name)
    return value if value not in (None, "") else default


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw in (None, ""):
        return default
    try:
        return int(raw)
    except ValueError:
        logger.warning("%s=%r is not an integer; falling back to %d", name, raw, default)
        return default


def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw in (None, ""):
        return default
    try:
        return float(raw)
    except ValueError:
        logger.warning("%s=%r is not a number; falling back to %s", name, raw, default)
        return default


def _env_list(name: str, default: list[str]) -> list[str]:
    raw = os.getenv(name)
    if raw in (None, ""):
        return list(default)
    return [item.strip() for item in raw.split(",") if item.strip()]


class Settings(BaseModel):
    """Resolved runtime configuration. Immutable once constructed."""

    model_config = {"frozen": True}

    # ---- auth ----
    api_keys: tuple[str, ...] = Field(
        default=(),
        description="Accepted API keys for the authenticated extraction API",
    )
    api_key_header: str = Field(
        default="X-API-Key",
        description="Header carrying the API key",
    )
    api_key_generated: bool = Field(
        default=False,
        description="True when no keys were configured and a dev key was generated",
    )

    # ---- CORS ----
    cors_origins: tuple[str, ...] = Field(
        default=(),
        description="Exact origins allowed to call the API from a browser",
    )

    # ---- upload limits ----
    max_upload_bytes: int = Field(
        default=20 * MB,
        description="Maximum accepted upload size on the authenticated API",
    )
    max_demo_upload_bytes: int = Field(
        default=5 * MB,
        description="Maximum accepted upload size on the public demo endpoint",
    )
    max_pdf_pages: int = Field(
        default=20,
        description="Maximum PDF pages rendered per request on the authenticated API",
    )
    max_demo_pdf_pages: int = Field(
        default=5,
        description="Maximum PDF pages rendered per request on the demo endpoint",
    )

    # ---- rate limiting ----
    rate_limit_requests: int = Field(
        default=60,
        description="Authenticated API requests allowed per window, per API key",
    )
    rate_limit_window_seconds: int = Field(
        default=60,
        description="Length of the authenticated API rate limit window",
    )
    demo_rate_limit_requests: int = Field(
        default=5,
        description="Demo requests allowed per window, per client address",
    )
    demo_rate_limit_window_seconds: int = Field(
        default=300,
        description="Length of the demo rate limit window",
    )

    # ---- timeouts ----
    model_timeout_seconds: float = Field(
        default=120.0,
        description="Read timeout for a single vision model call",
    )
    model_connect_timeout_seconds: float = Field(
        default=10.0,
        description="Connect timeout for the vision model client",
    )
    fetch_timeout_seconds: float = Field(
        default=30.0,
        description="Timeout for fetching a source document by URL",
    )

    # ---- vision model ----
    provider: str = Field(
        default="openai",
        description="Vision model provider: 'openai' or 'bedrock'",
    )
    model_id: str = Field(
        default=DEFAULT_OPENAI_MODEL,
        description="Default vision model id for the selected provider",
    )
    allowed_models: tuple[str, ...] = Field(
        default=(),
        description=(
            "Model ids a caller may pick with the 'model' option. The default "
            "model is always allowed; anything else is rejected, so a public "
            "caller cannot switch the request to a more expensive model."
        ),
    )
    openai_base_url: str = Field(
        default="https://api.openai.com/v1",
        description="Base URL of the OpenAI-compatible API",
    )
    aws_region: str = Field(
        default="ap-south-1",
        description="Region hosting the Bedrock model (bedrock provider only)",
    )

    def limits_for(self, *, demo: bool) -> RequestLimits:
        """Return the size and page limits that apply to a request surface."""
        if demo:
            return RequestLimits(
                max_upload_bytes=self.max_demo_upload_bytes,
                max_pdf_pages=self.max_demo_pdf_pages,
            )
        return RequestLimits(
            max_upload_bytes=self.max_upload_bytes,
            max_pdf_pages=self.max_pdf_pages,
        )


class RequestLimits(BaseModel):
    """Per-surface limits, so the demo can be stricter than the paid API."""

    model_config = {"frozen": True}

    max_upload_bytes: int
    max_pdf_pages: int


def load_settings() -> Settings:
    """Build settings from the current environment.

    Call this after ``load_dotenv()`` so ``.env`` values are visible.
    """
    keys = tuple(_env_list("MASTER_OCR_API_KEYS", []))
    generated = False
    if not keys:
        keys = (secrets.token_urlsafe(24),)
        generated = True

    provider = _env_str("MASTER_OCR_PROVIDER", "openai").strip().lower()
    if provider not in PROVIDERS:
        logger.warning(
            "MASTER_OCR_PROVIDER=%r is not one of %s; falling back to 'openai'",
            provider, ", ".join(PROVIDERS),
        )
        provider = "openai"
    if provider == "openai":
        model_id = _env_str("MASTER_OCR_MODEL", DEFAULT_OPENAI_MODEL)
    else:
        # BEDROCK_MODEL_ID is the older name, still honoured for the bedrock provider.
        model_id = _env_str("MASTER_OCR_MODEL", _env_str("BEDROCK_MODEL_ID", DEFAULT_BEDROCK_MODEL))

    return Settings(
        api_keys=keys,
        api_key_generated=generated,
        api_key_header=_env_str("MASTER_OCR_API_KEY_HEADER", "X-API-Key"),
        cors_origins=tuple(
            _env_list(
                "MASTER_OCR_CORS_ORIGINS",
                ["http://localhost:3000", "http://127.0.0.1:3000"],
            )
        ),
        max_upload_bytes=_env_int("MASTER_OCR_MAX_UPLOAD_BYTES", 20 * MB),
        max_demo_upload_bytes=_env_int("MASTER_OCR_MAX_DEMO_UPLOAD_BYTES", 5 * MB),
        max_pdf_pages=_env_int("MASTER_OCR_MAX_PDF_PAGES", 20),
        max_demo_pdf_pages=_env_int("MASTER_OCR_MAX_DEMO_PDF_PAGES", 5),
        rate_limit_requests=_env_int("MASTER_OCR_RATE_LIMIT_REQUESTS", 60),
        rate_limit_window_seconds=_env_int("MASTER_OCR_RATE_LIMIT_WINDOW", 60),
        demo_rate_limit_requests=_env_int("MASTER_OCR_DEMO_RATE_LIMIT_REQUESTS", 5),
        demo_rate_limit_window_seconds=_env_int("MASTER_OCR_DEMO_RATE_LIMIT_WINDOW", 300),
        model_timeout_seconds=_env_float("MASTER_OCR_MODEL_TIMEOUT", 120.0),
        model_connect_timeout_seconds=_env_float("MASTER_OCR_MODEL_CONNECT_TIMEOUT", 10.0),
        fetch_timeout_seconds=_env_float("MASTER_OCR_FETCH_TIMEOUT", 30.0),
        provider=provider,
        model_id=model_id,
        allowed_models=tuple(_env_list("MASTER_OCR_ALLOWED_MODELS", [])),
        openai_base_url=_env_str("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
        aws_region=_env_str("AWS_REGION", "ap-south-1"),
    )


_settings: Settings | None = None


def get_settings() -> Settings:
    """Return the process-wide settings, building them on first use."""
    global _settings
    if _settings is None:
        _settings = load_settings()
        if _settings.api_key_generated:
            logger.warning(
                "MASTER_OCR_API_KEYS is not set. Generated a development API key: %s\n"
                "Set MASTER_OCR_API_KEYS in production.",
                _settings.api_keys[0],
            )
    return _settings


def reset_settings_cache() -> None:
    """Drop the cached settings. Used by tests that patch the environment."""
    global _settings
    _settings = None
