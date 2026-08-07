"""Lazy accessor for the shared MasterOCR engine.

Constructing ``MasterOCR`` touches AWS credential resolution, so building it at
import time would make the whole app unimportable without credentials, and would
make the test suite require them. This defers construction to first use and lets
tests inject a stub.
"""
from __future__ import annotations

from utils.master_ocr_utils import MasterOCR

_engine: MasterOCR | None = None


def get_engine() -> MasterOCR:
    """Return the process-wide engine, building it on first call."""
    global _engine
    if _engine is None:
        _engine = MasterOCR()
    return _engine


def set_engine(engine) -> None:
    """Replace the engine. Intended for tests."""
    global _engine
    _engine = engine


def reset_engine() -> None:
    """Drop the cached engine so the next call rebuilds it."""
    global _engine
    _engine = None
