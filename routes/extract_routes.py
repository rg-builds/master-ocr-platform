"""v1 extraction endpoints: the documented public API surface.

``POST /extract`` is the primary endpoint. It accepts either an uploaded file or a
URL, plus the output schema the caller wants back.

``POST /demo/extract`` is the same operation with no API key, a smaller size cap,
and a much stricter rate limit. It exists so the public demo page can work for
visitors without handing out credentials.
"""
from __future__ import annotations

import json
import logging
import time
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status

from config import RequestLimits, get_settings
from routes.schemas import (
    SAMPLE_SCHEMA,
    ErrorResponse,
    ExtractionResult,
    ExtractOptions,
    FieldSpec,
    Notice,
    TokenUsage,
)
from utils.engine import get_engine
from utils.master_ocr_utils import (
    ModelNotAllowed,
    ModelProviderError,
    ModelTimeout,
    PageLimitExceeded,
    SourceFetchError,
)
from utils.security import demo_rate_limit, require_api_key
from utils.validation import SchemaError, validate_output, validate_schema

logger = logging.getLogger("master-ocr.extract")

router = APIRouter(tags=["extraction"])

UPLOAD_CHUNK_BYTES = 64 * 1024

SCHEMA_FORM_DESCRIPTION = (
    "JSON object mapping field name to its definition, e.g. "
    '{"invoice_number": {"description": "Unique bill number", "type": "string"}}. '
    "Send {} to let the model infer its own structure."
)


def _parse_json_form(raw: str, label: str) -> Any:
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, TypeError) as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"{label} is not valid JSON: {e}",
        ) from e


def _parse_schema(raw: str) -> dict[str, Any]:
    """Parse and structurally validate the caller's schema.

    Done before any model call so a malformed schema costs nothing.
    """
    parsed = _parse_json_form(raw, "output_schema")
    if not isinstance(parsed, dict):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="output_schema must be a JSON object of field definitions.",
        )
    try:
        validate_schema(parsed)
        # Round-trip through FieldSpec so defaults are filled and unknown keys
        # are rejected consistently with the legacy endpoint.
        specs = {name: FieldSpec.model_validate(spec or {}) for name, spec in parsed.items()}
    except SchemaError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e)
        ) from e
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"output_schema is not a valid field definition map: {e}",
        ) from e
    return {name: spec.model_dump(exclude_none=True) for name, spec in specs.items()}


def _parse_options(raw: str) -> ExtractOptions:
    parsed = _parse_json_form(raw, "options")
    try:
        return ExtractOptions.model_validate(parsed)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=f"Invalid options: {e}"
        ) from e


async def _read_capped(upload: UploadFile, max_bytes: int) -> bytes:
    """Read an upload, aborting as soon as it exceeds ``max_bytes``.

    Reading in chunks means an oversized file is rejected without ever being
    fully buffered, so a hostile 2 GB upload costs one chunk of memory rather
    than all of it.
    """
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await upload.read(UPLOAD_CHUNK_BYTES)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=(
                    f"File exceeds the {max_bytes // (1024 * 1024)} MB limit for this "
                    "endpoint."
                ),
            )
        chunks.append(chunk)

    if total == 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Uploaded file is empty."
        )
    return b"".join(chunks)


def _precheck_content_length(request: Request, max_bytes: int) -> None:
    """Reject on the declared body size before touching the stream at all."""
    declared = request.headers.get("content-length")
    if not declared:
        return
    try:
        size = int(declared)
    except ValueError:
        return
    if size > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=(
                f"Request body of {size // (1024 * 1024)} MB exceeds the "
                f"{max_bytes // (1024 * 1024)} MB limit for this endpoint."
            ),
        )


async def _run_extraction(
    *,
    request: Request,
    file: UploadFile | None,
    url: str | None,
    output_schema: str,
    options: str,
    limits: RequestLimits,
) -> ExtractionResult:
    """Shared implementation behind the authenticated and demo endpoints."""
    started = time.time()

    if file is not None and url:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Send either 'file' or 'url', not both.",
        )
    if file is None and not url:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="A document is required: send either a 'file' upload or a 'url'.",
        )

    schema = _parse_schema(output_schema)
    opts = _parse_options(options)

    if file is not None:
        _precheck_content_length(request, limits.max_upload_bytes)
        raw = await _read_capped(file, limits.max_upload_bytes)
        source: Any = raw
        source_type = "bytes"
        reported_type = "upload"
        # The browser-declared content type is only a hint; magic bytes win.
        mime_hint = file.content_type
    else:
        source = url
        source_type = "document_url" if url.split("?")[0].lower().endswith(".pdf") else "image_url"
        reported_type = source_type
        mime_hint = None

    engine = get_engine()
    notices: list[dict] = []
    try:
        raw_data, usage = engine.process(
            source=source,
            fields=list(schema.keys()),
            source_type=source_type,
            schema=schema,
            pages=opts.pages,
            mime=mime_hint,
            model=opts.model,
            return_usage=True,
            max_pages=limits.max_pdf_pages,
            notices=notices,
        )
    except (PageLimitExceeded, ModelNotAllowed) as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e)
        ) from e
    except ModelTimeout as e:
        raise HTTPException(status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail=str(e)) from e
    except (SourceFetchError, ModelProviderError) as e:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e)) from e
    except HTTPException:
        raise
    except Exception as e:
        # Log the type and message, never the document or extracted values.
        logger.exception("Extraction failed: %s", type(e).__name__)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Extraction failed: {type(e).__name__}",
        ) from e
    finally:
        if file is not None:
            await file.close()

    data, warnings = validate_output(raw_data, schema)

    return ExtractionResult(
        source_type=reported_type,
        data=data,
        warnings=warnings,
        notices=[Notice(**notice) for notice in notices],
        usage=TokenUsage(**usage),
        processing_time=round(time.time() - started, 2),
    )


@router.post(
    "/extract",
    response_model=ExtractionResult,
    responses={
        401: {"model": ErrorResponse},
        413: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
        504: {"model": ErrorResponse},
    },
    summary="Extract structured JSON from a document",
    description=(
        "Upload a PDF or image, or pass a public URL, together with the JSON schema "
        "you want back. Requires an API key.\n\n"
        "The response contains exactly the keys you declared, with `null` for anything "
        "not found on the document, plus a `warnings` list for values that did not match "
        "their declared type, and a `notices` list when the document was too small or "
        "unclear to read reliably."
    ),
)
async def extract(
    request: Request,
    file: UploadFile | None = File(default=None, description="PDF or image to extract from"),
    url: str | None = Form(default=None, description="Public URL of a PDF or image"),
    output_schema: str = Form(default="{}", description=SCHEMA_FORM_DESCRIPTION),
    options: str = Form(default='{"pages": "all"}', description="JSON options object"),
    _key: str = Depends(require_api_key),
) -> ExtractionResult:
    settings = get_settings()
    return await _run_extraction(
        request=request,
        file=file,
        url=url,
        output_schema=output_schema,
        options=options,
        limits=settings.limits_for(demo=False),
    )


@router.post(
    "/demo/extract",
    response_model=ExtractionResult,
    responses={
        413: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
        504: {"model": ErrorResponse},
    },
    summary="Extract structured JSON (public demo, no API key)",
    description=(
        "Identical to `/extract` but unauthenticated, for the public demo. Carries a "
        "smaller file size cap, a lower page limit, and a strict rate limit per client."
    ),
)
async def demo_extract(
    request: Request,
    file: UploadFile | None = File(default=None, description="PDF or image to extract from"),
    url: str | None = Form(default=None, description="Public URL of a PDF or image"),
    output_schema: str = Form(default="{}", description=SCHEMA_FORM_DESCRIPTION),
    options: str = Form(default='{"pages": "all"}', description="JSON options object"),
    _identity: str = Depends(demo_rate_limit),
) -> ExtractionResult:
    settings = get_settings()
    return await _run_extraction(
        request=request,
        file=file,
        url=url,
        output_schema=output_schema,
        options=options,
        limits=settings.limits_for(demo=True),
    )


@router.get(
    "/demo",
    summary="Demo configuration",
    description="Limits and a starter schema, so the demo UI can configure itself.",
)
async def demo_info() -> dict[str, Any]:
    settings = get_settings()
    limits = settings.limits_for(demo=True)
    return {
        "endpoint": "/demo/extract",
        "authentication": "none",
        "limits": {
            "max_upload_bytes": limits.max_upload_bytes,
            "max_pdf_pages": limits.max_pdf_pages,
            "requests_per_window": settings.demo_rate_limit_requests,
            "window_seconds": settings.demo_rate_limit_window_seconds,
        },
        "accepted_types": ["application/pdf", "image/jpeg", "image/png", "image/webp"],
        "default_schema": SAMPLE_SCHEMA,
    }
