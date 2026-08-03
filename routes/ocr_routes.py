import os
import json
import time
import logging
from typing import Any, Literal

from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, ValidationError

from utils.master_ocr_utils import MasterOCR

logger = logging.getLogger("ocr")

router = APIRouter(prefix="/api/v1/ocr", tags=["ocr"])

# =========================
# OCR ENGINE INIT
# =========================
ocr_engine = MasterOCR()


# =========================
# INPUT MODELS
# =========================
# Types the engine recognizes for special handling. `type` is NOT restricted to
# these — it is free-form. Recognized values drive coercion + nested prompting;
# anything else (e.g. "json of arrays with x as key, y as value") is passed to
# the model verbatim as a natural-language shape hint and treated as a string.
RECOGNIZED_TYPES = {
    "string", "number", "integer", "boolean",
    "date", "datetime", "array", "object", "enum",
}


class FieldSpec(BaseModel):
    """Definition of a single field to extract.

    ``type`` is free-form. You can either:
      - use a recognized type for a strict, predictable contract:
          * "enum":   supply ``values`` (list of allowed values)
          * "array":  supply ``items`` (a FieldSpec for each element)
          * "object": supply ``properties`` (nested field name -> FieldSpec)
      - or write a natural-language shape instruction (including the exact key
        names you want), e.g. "json array of objects with keys name and price",
        and let the model interpret it.
    """
    description: str | None = Field(default=None, description="Instruction telling the model what to extract for this field")
    type: str = Field(
        default="string",
        description="Expected output type or free-form shape hint. Recognized types get coercion; anything else is passed to the model verbatim.",
    )
    values: list[Any] | None = Field(default=None, description="Allowed values when type == 'enum'")
    items: "FieldSpec | None" = Field(default=None, description="Element spec when type == 'array'")
    properties: "dict[str, FieldSpec] | None" = Field(default=None, description="Nested fields when type == 'object'")


FieldSpec.model_rebuild()


class ExtractOptions(BaseModel):
    """Optional processing controls."""
    pages: str = Field(default="all", description="'all', a single page e.g. '2', or a range e.g. '1-3' (PDF only)")
    model: str | None = Field(default=None, description="Optional Bedrock model id override")


class ExtractRequest(BaseModel):
    """Single-document extraction request.

    Two core parameters:
      - url: the input document (URL only by default; PDF or image)
      - output_schema: the fields you want back, keyed by field name
    """
    url: str = Field(..., description="Publicly reachable URL of the document (PDF or image)")
    output_schema: dict[str, FieldSpec] = Field(
        ...,
        description="Fields to extract: field name -> {description, type}",
    )
    options: ExtractOptions = Field(default_factory=ExtractOptions)

    model_config = {
        "json_schema_extra": {
            "example": {
                "url": "https://example.com/invoice.pdf",
                "output_schema": {
                    "invoice_number": {"description": "Unique invoice/bill number", "type": "string"},
                    "invoice_date": {"description": "Date the invoice was issued", "type": "date"},
                    "total_amount": {"description": "Grand total payable", "type": "number"},
                    "vendor": {
                        "description": "Vendor/seller details",
                        "type": "object",
                        "properties": {
                            "name": {"description": "Vendor name", "type": "string"},
                            "gstin": {"description": "Vendor GSTIN", "type": "string"},
                        },
                    },
                    "items": {
                        "description": "Line items on the invoice",
                        "type": "array",
                        "items": {
                            "description": "A single line item",
                            "type": "object",
                            "properties": {
                                "name": {"description": "Item description", "type": "string"},
                                "qty": {"description": "Quantity", "type": "integer"},
                                "price": {"description": "Unit price", "type": "number"},
                            },
                        },
                    },
                    "payment_mode": {
                        "description": "How payment was made",
                        "type": "enum",
                        "values": ["cash", "upi", "card", "bank_transfer"],
                    },
                },
                "options": {"pages": "all"},
            }
        }
    }


class BatchRequest(BaseModel):
    """Batch extraction: same output_schema applied to many document URLs."""
    urls: list[str] = Field(..., description="List of document URLs (PDF or image)")
    output_schema: dict[str, FieldSpec] = Field(
        default_factory=dict,
        description="Fields to extract: field name -> {description, type}. Leave empty to let the model infer its own structure.",
    )
    options: ExtractOptions = Field(default_factory=ExtractOptions)


# =========================
# RESPONSE MODELS
# =========================
class TokenUsage(BaseModel):
    input_tokens: int = Field(default=0, description="Prompt tokens sent to the vision model (summed across pages)")
    output_tokens: int = Field(default=0, description="Completion tokens returned by the model (summed across pages)")
    total_tokens: int = Field(default=0, description="Total tokens (input + output)")


class ExtractResponse(BaseModel):
    status: Literal["success"] = "success"
    source_type: str = Field(..., description="Detected input type: 'image_url' or 'document_url'")
    data: dict[str, Any] = Field(..., description="Extracted field name -> value (null if not found)")
    usage: TokenUsage = Field(..., description="Vision-model token usage")
    processing_time: float = Field(..., description="Server processing time in seconds")


class ErrorResponse(BaseModel):
    status: Literal["error"] = "error"
    code: str = Field(..., description="Error class name")
    message: str = Field(..., description="Human-readable error message")


class BatchItem(BaseModel):
    status: Literal["success", "error"]
    source: str
    source_type: str | None = None
    data: dict[str, Any] | None = None
    usage: TokenUsage | None = None
    code: str | None = None
    message: str | None = None


class BatchResponse(BaseModel):
    status: Literal["success"] = "success"
    count: int
    results: list[BatchItem]
    usage: TokenUsage = Field(..., description="Aggregate token usage across all items")
    processing_time: float


# =========================
# HELPERS
# =========================
def detect_source_type(url: str) -> str:
    """URL-only inputs: PDF -> document_url, everything else -> image_url."""
    return "document_url" if url.split("?")[0].lower().endswith(".pdf") else "image_url"


def _coerce_value(value, spec: FieldSpec):
    """Recursive, light coercion. Never raises: on failure the value is kept."""
    if value is None:
        return None

    ftype = spec.type

    if ftype == "object":
        props = spec.properties or {}
        if isinstance(value, dict) and props:
            return {name: _coerce_value(value.get(name), sub) for name, sub in props.items()}
        return value

    if ftype == "array":
        if isinstance(value, list) and spec.items is not None:
            return [_coerce_value(v, spec.items) for v in value]
        return value

    if ftype in ("number", "integer"):
        try:
            num = float(str(value).replace(",", "").strip())
        except (ValueError, AttributeError):
            return value
        if ftype == "integer":
            return int(num)
        return int(num) if num.is_integer() else num

    if ftype == "boolean":
        if isinstance(value, bool):
            return value
        s = str(value).strip().lower()
        if s in ("true", "yes", "1", "y"):
            return True
        if s in ("false", "no", "0", "n"):
            return False
        return value

    # string, date, datetime, enum -> passthrough
    return value


def _extract_one(url: str, output_schema: dict[str, FieldSpec], options: ExtractOptions) -> tuple[str, dict, dict]:
    source_type = detect_source_type(url)
    schema = {name: spec.model_dump(exclude_none=True) for name, spec in output_schema.items()}
    result, usage = ocr_engine.process(
        source=url,
        fields=list(schema.keys()),
        source_type=source_type,
        schema=schema,
        pages=options.pages,
        model=options.model,
        return_usage=True,
    )
    if output_schema:
        # Schema provided: return exactly those keys, coerced to declared types.
        data = {name: _coerce_value(result.get(name), spec) for name, spec in output_schema.items()}
    else:
        # Auto mode (empty schema): return the model's self-structured JSON as-is.
        data = result
    return source_type, data, usage


# =========================
# ROUTES
# =========================
@router.post(
    "/extract",
    response_model=ExtractResponse,
    responses={500: {"model": ErrorResponse}},
    summary="Extract fields from a single document",
)
async def extract(
    url: str = Query(..., description="Publicly reachable URL of the document (PDF or image)"),
    output_schema: str = Query(
        default="{}",
        description='JSON object of fields to extract, e.g. {"invoice_number": {"description": "Unique bill number", "type": "string"}}. Leave empty ({}) to let the model infer its own structure.',
    ),
    options: str = Query(
        default='{"pages": "all"}',
        description='JSON options object, e.g. {"pages": "all", "model": null}',
    ),
):
    start = time.time()
    try:
        try:
            schema_raw = json.loads(output_schema)
            parsed_schema = {name: FieldSpec.model_validate(spec) for name, spec in schema_raw.items()}
            parsed_options = ExtractOptions.model_validate(json.loads(options))
        except (json.JSONDecodeError, ValidationError, AttributeError) as e:
            return JSONResponse(
                status_code=422,
                content=ErrorResponse(code="ValidationError", message=str(e)).model_dump(),
            )
        source_type, data, usage = _extract_one(url, parsed_schema, parsed_options)
        return ExtractResponse(
            source_type=source_type,
            data=data,
            usage=TokenUsage(**usage),
            processing_time=round(time.time() - start, 2),
        )
    except Exception as e:
        logger.exception("OCR extract failed")
        return JSONResponse(
            status_code=500,
            content=ErrorResponse(code=type(e).__name__, message=str(e)).model_dump(),
        )


@router.post(
    "/batch",
    response_model=BatchResponse,
    summary="Extract the same fields from multiple documents",
)
async def batch(req: BatchRequest):
    start = time.time()
    results: list[BatchItem] = []
    total_usage = {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0}
    for url in req.urls:
        try:
            source_type, data, usage = _extract_one(url, req.output_schema, req.options)
            for k in total_usage:
                total_usage[k] += usage.get(k, 0)
            results.append(BatchItem(
                status="success", source=url, source_type=source_type,
                data=data, usage=TokenUsage(**usage),
            ))
        except Exception as e:
            logger.exception("OCR batch item failed: %s", url)
            results.append(BatchItem(status="error", source=url, code=type(e).__name__, message=str(e)))

    return BatchResponse(
        count=len(results),
        results=results,
        usage=TokenUsage(**total_usage),
        processing_time=round(time.time() - start, 2),
    )
