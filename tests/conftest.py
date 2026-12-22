"""Shared test fixtures.

The whole suite runs offline: no AWS credentials, no network. The extraction
engine is replaced with a stub, and configuration is pinned to small, fast limits
so size and rate limit behaviour is cheap to exercise.
"""
from __future__ import annotations

import os

# Pin configuration before anything imports config or app. load_dotenv() does not
# override values already present in the environment, so these win over any .env.
os.environ["MASTER_OCR_API_KEYS"] = "test-key-primary,test-key-secondary"
os.environ["MASTER_OCR_MAX_UPLOAD_BYTES"] = str(1024 * 1024)          # 1 MB
os.environ["MASTER_OCR_MAX_DEMO_UPLOAD_BYTES"] = str(64 * 1024)       # 64 KB
os.environ["MASTER_OCR_MAX_PDF_PAGES"] = "10"
os.environ["MASTER_OCR_MAX_DEMO_PDF_PAGES"] = "2"
os.environ["MASTER_OCR_RATE_LIMIT_REQUESTS"] = "1000"
os.environ["MASTER_OCR_RATE_LIMIT_WINDOW"] = "60"
os.environ["MASTER_OCR_DEMO_RATE_LIMIT_REQUESTS"] = "3"
os.environ["MASTER_OCR_DEMO_RATE_LIMIT_WINDOW"] = "300"
os.environ["MASTER_OCR_CORS_ORIGINS"] = "http://localhost:3000"
# Make sure nothing tries to reach Bedrock or OpenAI even if a stub is missed.
# OPENAI_API_KEY is set to empty (not removed) so load_dotenv() cannot fill it from .env.
os.environ.pop("AWS_BEARER_TOKEN_BEDROCK", None)
os.environ["OPENAI_API_KEY"] = ""
for _name in ("MASTER_OCR_PROVIDER", "MASTER_OCR_MODEL", "MASTER_OCR_ALLOWED_MODELS"):
    os.environ.pop(_name, None)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import config  # noqa: E402
from utils import engine as engine_module  # noqa: E402
from utils import security  # noqa: E402

API_KEY = "test-key-primary"
AUTH = {"X-API-Key": API_KEY}

MINIMAL_PDF = b"%PDF-1.4\n%%EOF\n"


class StubEngine:
    """Stands in for MasterOCR. Records calls, returns canned output."""

    def __init__(self, result=None, usage=None, error: Exception | None = None, notices=None):
        self.result = result if result is not None else {}
        self.notices = notices or []
        self.usage = usage or {"input_tokens": 10, "output_tokens": 5, "total_tokens": 15}
        self.error = error
        self.calls: list[dict] = []

    def process(self, **kwargs):
        self.calls.append(kwargs)
        if self.error is not None:
            raise self.error
        if kwargs.get("notices") is not None:
            kwargs["notices"].extend(self.notices)
        if kwargs.get("return_usage"):
            return self.result, self.usage
        return self.result

    @property
    def last_call(self) -> dict:
        assert self.calls, "engine was never called"
        return self.calls[-1]


@pytest.fixture(autouse=True)
def _clean_state():
    """Reset cached settings, limiters, and engine between tests."""
    config.reset_settings_cache()
    security.reset_limiters()
    engine_module.reset_engine()
    yield
    config.reset_settings_cache()
    security.reset_limiters()
    engine_module.reset_engine()


@pytest.fixture
def stub_engine():
    """Install a stub engine and hand it to the test."""
    stub = StubEngine()
    engine_module.set_engine(stub)
    return stub


@pytest.fixture
def client():
    from app import app

    return TestClient(app)
