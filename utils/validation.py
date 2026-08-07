"""Validation of model output against a caller-supplied schema.

The contract this module enforces:

- Every key the caller declared appears in the result, ``null`` if unfound.
- Keys the caller did not declare are dropped.
- Values are coerced to their declared type where possible.
- A value that cannot be coerced is passed through untouched and recorded as a
  warning, never raised. A partially-typed response is far more useful to a
  caller than a 500, and vision model output is inherently a little unruly.

Auto mode (an empty schema) bypasses all of this: the model designed the shape,
so there is nothing to validate against.
"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

# Types that get structural handling and coercion. Anything else in a spec's
# ``type`` is a free-form natural-language shape hint aimed at the model, and is
# returned exactly as the model produced it.
RECOGNIZED_TYPES = frozenset({
    "string", "number", "integer", "boolean",
    "date", "datetime", "array", "object", "enum",
})

# Depth guard. Schemas are caller-supplied, and a self-referential one would
# otherwise recurse until the interpreter gives up.
MAX_SCHEMA_DEPTH = 12


class ValidationWarning(BaseModel):
    """A single field that did not match its declared type."""

    field: str = Field(..., description="Dotted path to the offending field")
    expected: str = Field(..., description="Type the schema declared")
    message: str = Field(..., description="What went wrong")


class SchemaError(ValueError):
    """Raised when the caller's schema is itself malformed."""


def validate_schema(schema: dict[str, Any], _depth: int = 0, _path: str = "") -> None:
    """Check a caller schema for structural problems before any model call.

    Raising here saves a pointless round trip to the vision model and gives the
    caller a precise complaint instead of confusing output.
    """
    if _depth > MAX_SCHEMA_DEPTH:
        raise SchemaError(
            f"Schema nests deeper than {MAX_SCHEMA_DEPTH} levels at '{_path}'."
        )
    if not isinstance(schema, dict):
        raise SchemaError(f"Expected an object of field definitions at '{_path or 'root'}'.")

    for name, spec in schema.items():
        path = f"{_path}.{name}" if _path else name
        if not isinstance(name, str) or not name:
            raise SchemaError(f"Field names must be non-empty strings (near '{path}').")
        if spec is None:
            continue
        if not isinstance(spec, dict):
            raise SchemaError(f"Field '{path}' must map to an object, got {type(spec).__name__}.")

        ftype = spec.get("type", "string")
        if not isinstance(ftype, str):
            raise SchemaError(f"Field '{path}' has a non-string 'type'.")

        if ftype == "enum":
            values = spec.get("values")
            if not isinstance(values, list) or not values:
                raise SchemaError(
                    f"Field '{path}' is an enum, so 'values' must be a non-empty list."
                )
        elif ftype == "object":
            props = spec.get("properties")
            if props is not None:
                validate_schema(props, _depth + 1, path)
        elif ftype == "array":
            items = spec.get("items")
            if items is not None:
                if not isinstance(items, dict):
                    raise SchemaError(f"Field '{path}' has a non-object 'items'.")
                item_props = items.get("properties")
                if items.get("type") == "object" and item_props is not None:
                    validate_schema(item_props, _depth + 1, f"{path}[]")


def validate_output(
    data: dict[str, Any],
    schema: dict[str, Any],
) -> tuple[dict[str, Any], list[ValidationWarning]]:
    """Shape ``data`` to ``schema``, returning (validated_data, warnings).

    An empty schema means auto mode: the data passes through untouched.
    """
    if not schema:
        return data, []

    warnings: list[ValidationWarning] = []
    if not isinstance(data, dict):
        # The model returned something that is not an object at all. Report every
        # declared field as missing rather than exploding.
        return (
            {name: None for name in schema},
            [
                ValidationWarning(
                    field="",
                    expected="object",
                    message=f"Model returned {type(data).__name__}, not an object.",
                )
            ],
        )

    result = {}
    for name, spec in schema.items():
        result[name] = _coerce(data.get(name), spec or {}, name, warnings)
    return result, warnings


def _coerce(
    value: Any,
    spec: dict[str, Any],
    path: str,
    warnings: list[ValidationWarning],
    depth: int = 0,
) -> Any:
    """Recursively coerce one value to its declared type."""
    if value is None:
        return None
    if depth > MAX_SCHEMA_DEPTH:
        return value

    ftype = spec.get("type", "string")

    # Free-form shape hints are the model's business, not ours.
    if ftype not in RECOGNIZED_TYPES:
        return value

    if ftype == "object":
        return _coerce_object(value, spec, path, warnings, depth)
    if ftype == "array":
        return _coerce_array(value, spec, path, warnings, depth)
    if ftype in ("number", "integer"):
        return _coerce_number(value, ftype, path, warnings)
    if ftype == "boolean":
        return _coerce_boolean(value, path, warnings)
    if ftype == "enum":
        return _coerce_enum(value, spec, path, warnings)

    # string, date, datetime. Dates stay as the model read them off the page;
    # reformatting would mean guessing the source locale.
    if isinstance(value, dict | list):
        warnings.append(ValidationWarning(
            field=path,
            expected=ftype,
            message=f"Expected a scalar, got {type(value).__name__}.",
        ))
        return value
    return value if isinstance(value, str) else str(value)


def _coerce_object(value, spec, path, warnings, depth):
    props = spec.get("properties") or {}
    if not isinstance(value, dict):
        warnings.append(ValidationWarning(
            field=path,
            expected="object",
            message=f"Expected an object, got {type(value).__name__}.",
        ))
        return value
    if not props:
        return value
    return {
        name: _coerce(value.get(name), sub or {}, f"{path}.{name}", warnings, depth + 1)
        for name, sub in props.items()
    }


def _coerce_array(value, spec, path, warnings, depth):
    if not isinstance(value, list):
        warnings.append(ValidationWarning(
            field=path,
            expected="array",
            message=f"Expected an array, got {type(value).__name__}.",
        ))
        return value
    items = spec.get("items")
    if not items:
        return value
    return [
        _coerce(item, items, f"{path}[{i}]", warnings, depth + 1)
        for i, item in enumerate(value)
    ]


def _coerce_number(value, ftype, path, warnings):
    if isinstance(value, bool):
        # bool is an int subclass in Python; treating True as 1 here would be
        # a silent lie about what the document said.
        warnings.append(ValidationWarning(
            field=path, expected=ftype, message="Got a boolean, not a number.",
        ))
        return value
    if isinstance(value, int | float):
        return int(value) if ftype == "integer" else value

    text = str(value).strip()
    # Strip common accounting noise: thousands separators, currency symbols,
    # and trailing marks like "/-" that are ubiquitous on Indian invoices.
    cleaned = (
        text.replace(",", "")
        .replace("\u20b9", "")
        .replace("$", "")
        .replace("\u00a3", "")
        .replace("\u20ac", "")
        .strip()
    )
    for suffix in ("/-", "/=", "-"):
        if cleaned.endswith(suffix):
            cleaned = cleaned[: -len(suffix)].strip()
    negative = cleaned.startswith("(") and cleaned.endswith(")")
    if negative:
        cleaned = cleaned[1:-1].strip()

    try:
        num = float(cleaned)
    except (TypeError, ValueError):
        warnings.append(ValidationWarning(
            field=path,
            expected=ftype,
            message=f"Could not read {text!r} as a number; left as-is.",
        ))
        return value

    if negative:
        num = -num
    if ftype == "integer":
        return int(num)
    return int(num) if num.is_integer() else num


def _coerce_boolean(value, path, warnings):
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in ("true", "yes", "y", "1"):
        return True
    if text in ("false", "no", "n", "0"):
        return False
    warnings.append(ValidationWarning(
        field=path,
        expected="boolean",
        message=f"Could not read {str(value)!r} as a boolean; left as-is.",
    ))
    return value


def _coerce_enum(value, spec, path, warnings):
    allowed = spec.get("values") or []
    if value in allowed:
        return value
    # Case-insensitive rescue before giving up; models like to capitalize.
    if isinstance(value, str):
        for candidate in allowed:
            if isinstance(candidate, str) and candidate.lower() == value.strip().lower():
                return candidate
    warnings.append(ValidationWarning(
        field=path,
        expected="enum",
        message=f"{str(value)!r} is not one of the allowed values; nulled.",
    ))
    # An out-of-range enum breaks the caller's contract, so null is safer than
    # passing through a value they have no branch for.
    return None
