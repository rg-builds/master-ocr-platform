"""Free pilot applications from the marketing site.

A CA firm fills in a short form; each request is appended as one JSON line to
``<MASTER_OCR_DATA_DIR>/pilot_requests.jsonl``. That is deliberately simple: a
handful of applications a week does not need a database, and the file can be
read with ``cat`` or imported into a sheet. In Docker the data directory is a
named volume, so applications survive rebuilds.

Personal details are never written to the application log, only a short id.
"""
from __future__ import annotations

import json
import logging
import os
import pathlib
import threading
import uuid
from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field, field_validator

from utils.security import RateLimiter, client_identity

logger = logging.getLogger("master-ocr.pilot")

router = APIRouter(tags=["pilot"])

# A real firm applies once; a few retries for typos are fine. Anything more is a bot.
_limiter = RateLimiter(limit=5, window_seconds=3600)
_write_lock = threading.Lock()

ClientCount = Literal["1-20", "21-50", "51-150", "150+"]
Software = Literal["TallyPrime", "Tally ERP 9", "Busy", "Zoho Books", "Marg", "Other"]


def data_dir() -> pathlib.Path:
    return pathlib.Path(os.getenv("MASTER_OCR_DATA_DIR", "data")).resolve()


class PilotRequest(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    firm: str = Field(min_length=2, max_length=120)
    city: str = Field(min_length=2, max_length=60)
    phone: str = Field(min_length=10, max_length=20, description="WhatsApp number")
    email: str | None = Field(default=None, max_length=120)
    clients: ClientCount
    software: Software
    message: str | None = Field(default=None, max_length=1000)
    ref: str | None = Field(default=None, max_length=60, description="Outreach link tag")
    # Honeypot: hidden in the form, so only bots fill it in.
    website: str | None = Field(default=None, max_length=200)

    @field_validator("name", "firm", "city", "message", "ref", "email", mode="before")
    @classmethod
    def _strip(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("phone")
    @classmethod
    def _phone(cls, value: str) -> str:
        digits = "".join(ch for ch in value if ch.isdigit())
        if not 10 <= len(digits) <= 13:
            raise ValueError("Enter a 10-digit mobile number, optionally with +91.")
        return digits

    @field_validator("email")
    @classmethod
    def _email(cls, value: str | None) -> str | None:
        if not value:
            return None
        if "@" not in value or "." not in value.rsplit("@", 1)[-1]:
            raise ValueError("That email address doesn't look right.")
        return value


async def pilot_rate_limit(request: Request) -> str:
    identity = client_identity(request)
    allowed, retry_after = _limiter.check(identity)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many applications from this connection. Please try again later.",
            headers={"Retry-After": str(retry_after)},
        )
    return identity


def reset_pilot_limiter() -> None:
    """Used by tests."""
    _limiter.reset()


@router.post(
    "/pilot-requests",
    summary="Apply for the free CA pilot",
    description="Records a pilot application from the website form.",
    status_code=status.HTTP_201_CREATED,
)
async def apply_for_pilot(
    body: PilotRequest,
    _identity: str = Depends(pilot_rate_limit),
) -> dict[str, str]:
    request_id = uuid.uuid4().hex[:10]

    if body.website:
        # Pretend success so bots learn nothing, but keep nothing.
        logger.info("Pilot honeypot triggered id=%s", request_id)
        return {"status": "received", "id": request_id}

    record = body.model_dump(exclude={"website"})
    record.update(id=request_id, received_at=datetime.now(UTC).isoformat())

    directory = data_dir()
    try:
        directory.mkdir(parents=True, exist_ok=True)
        with _write_lock, open(directory / "pilot_requests.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    except OSError as exc:
        logger.exception("Could not store pilot request id=%s", request_id)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="We couldn't save your application. Please try again in a minute.",
        ) from exc

    logger.info("Pilot request stored id=%s clients=%s", request_id, body.clients)
    return {"status": "received", "id": request_id}
