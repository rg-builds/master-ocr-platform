"""Request and response models shared across route modules."""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from utils.validation import ValidationWarning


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

    description: str | None = Field(
        default=None,
        description="Instruction telling the model what to extract for this field",
    )
    type: str = Field(
        default="string",
        description=(
            "Expected output type or free-form shape hint. Recognized types get "
            "coercion; anything else is passed to the model verbatim."
        ),
    )
    values: list[Any] | None = Field(
        default=None, description="Allowed values when type == 'enum'"
    )
    items: FieldSpec | None = Field(
        default=None, description="Element spec when type == 'array'"
    )
    properties: dict[str, FieldSpec] | None = Field(
        default=None, description="Nested fields when type == 'object'"
    )


FieldSpec.model_rebuild()


class ExtractOptions(BaseModel):
    """Optional processing controls."""

    pages: str = Field(
        default="all",
        description="'all', a single page e.g. '2', or a range e.g. '1-3' (PDF only)",
    )
    model: str | None = Field(
        default=None, description="Optional model override; must be the default model or listed in MASTER_OCR_ALLOWED_MODELS"
    )


class TokenUsage(BaseModel):
    input_tokens: int = Field(
        default=0,
        description="Prompt tokens sent to the vision model (summed across pages)",
    )
    output_tokens: int = Field(
        default=0, description="Completion tokens returned by the model (summed across pages)"
    )
    total_tokens: int = Field(default=0, description="Total tokens (input + output)")


class ErrorResponse(BaseModel):
    status: Literal["error"] = "error"
    code: str = Field(..., description="Error class name")
    message: str = Field(..., description="Human-readable error message")


class Notice(BaseModel):
    """A reading-quality notice: the values need checking against the document."""

    code: Literal["low_resolution", "hard_to_read"] = Field(
        ...,
        description=(
            "'low_resolution': the image is too small for small print to be read "
            "reliably. 'hard_to_read': the model reported that it could not "
            "confidently read most of the key details."
        ),
    )
    message: str = Field(..., description="Plain-language explanation for the user")


class ExtractionResult(BaseModel):
    """Response for the v1 extraction endpoints."""

    status: Literal["success"] = "success"
    source_type: str = Field(
        ..., description="Resolved input type: 'upload', 'image_url', or 'document_url'"
    )
    data: dict[str, Any] = Field(
        ..., description="Extracted field name -> value (null if not found)"
    )
    warnings: list[ValidationWarning] = Field(
        default_factory=list,
        description="Fields whose value did not match the declared type",
    )
    notices: list[Notice] = Field(
        default_factory=list,
        description=(
            "Reading-quality notices. When present, values may be wrong: check them "
            "against the document or send a clearer copy."
        ),
    )
    usage: TokenUsage = Field(..., description="Vision-model token usage")
    processing_time: float = Field(..., description="Server processing time in seconds")


SAMPLE_SCHEMA = {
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
}
