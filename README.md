# Master OCR Platform

**Turn any document into the exact JSON you asked for — no per-document code.**

A schema-driven OCR extraction service built on FastAPI and a vision LLM hosted on
Amazon Bedrock. You send a document URL plus a description of the JSON you want;
you get that JSON back.

[![Python](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688.svg)](https://fastapi.tiangolo.com/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

---

## Why this exists

Traditional OCR pipelines hard-code a parser per document type. Add a new vendor's
invoice layout and someone writes new regex, new coordinates, new tests. The
backlog grows linearly with the number of document types.

This service inverts that. It is **document-agnostic**: it knows nothing about
invoices, receipts, KYC forms, licenses, or bank statements. The output shape lives
entirely in the request, so onboarding a new document type is a **schema change, not
a code change, and needs no redeploy.**

Think of it as an LLM API with a typed contract bolted on.

Scope is deliberately narrow: **extraction only.** Validation, business rules, fraud
checks, and workflow decisions belong in downstream services.

## Highlights

- **Schema-driven output** — define fields inline per request; the response matches your keys exactly
- **Recursive schemas** — nested objects, arrays of objects, and enums, at arbitrary depth
- **Auto mode** — send an empty schema and the model designs the structure itself
- **PDF and image input** — multi-page PDFs render per page and merge into one result
- **Free-form type hints** — `"type"` accepts plain English when a rigid type won't do
- **Token accounting** — every response reports input/output token usage for cost tracking
- **Best-effort coercion** — numbers, integers, and booleans normalize without ever throwing

## How it works

```
Client
  │  POST /api/v1/ocr/extract  { url, output_schema, options }
  ▼
Source loader ......... fetch URL, follow redirects, normalize Google Drive links,
                        sniff real MIME from magic bytes
  ▼
Page renderer ......... PDF → JPEG per page @100 DPI (PyMuPDF)
                        images → resize to 1024px longest side, JPEG q85
  ▼
Prompt builder ........ walk the schema recursively into field instructions
                        plus a JSON skeleton the model fills in
  ▼
Vision model .......... Qwen3-VL on Amazon Bedrock, temperature 0
  ▼
Response parser ....... strip code fences, parse JSON, coerce to declared types,
                        merge multi-page results
  ▼
Structured JSON  →  Client
```

Two design details worth calling out:

**MIME sniffing beats headers.** Object stores routinely serve PDFs with an
`image/*` content type. The loader checks magic bytes (`%PDF-`) first, then the URL
extension, and only then trusts the header. Getting this order wrong silently
corrupts every PDF that comes from a misconfigured bucket.

**The prompt carries a JSON skeleton.** Rather than describing the shape in prose,
the builder renders your schema into a literal JSON skeleton with `null`
placeholders and asks the model to fill it in. This is what keeps deeply nested
output stable across runs.

## Project layout

| Path | Responsibility |
|------|----------------|
| `app.py` | FastAPI app, CORS, request logging, health check |
| `routes/ocr_routes.py` | `/extract` and `/batch` endpoints, Pydantic models, type coercion |
| `utils/master_ocr_utils.py` | `MasterOCR` engine: source loading, rendering, prompt building, model invocation, parsing |
| `examples/` | Runnable client scripts and reusable schema files |
| `docs/` | API reference and schema-authoring guide (Markdown + PDF) |
| `tests/` | Unit tests for coercion, MIME resolution, page parsing, prompt building |

## Quick start

**1. Install**

```sh
git clone https://github.com/<your-username>/master-ocr-platform.git
cd master-ocr-platform
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

**2. Configure**

```sh
cp .env.example .env
```

Set `AWS_BEARER_TOKEN_BEDROCK` to a Bedrock API key from the AWS console
(Bedrock → API keys), and `AWS_REGION` to a region where your chosen vision model
is available. The engine raises on startup if the key is missing, so failures are
loud rather than silent.

**3. Run**

```sh
uvicorn app:app --reload --port 8000
```

Interactive Swagger UI: http://127.0.0.1:8000/docs

**Docker instead:**

```sh
docker build -t master-ocr .
docker run --rm -p 8000:8000 --env-file .env master-ocr
```

## Usage

### Extract from one document

```sh
curl -X POST "http://127.0.0.1:8000/api/v1/ocr/extract" \
  --data-urlencode "url=https://example.com/invoice.pdf" \
  --data-urlencode 'output_schema={
    "invoice_number": {"description": "Unique invoice number", "type": "string"},
    "invoice_date":   {"description": "Date issued", "type": "date"},
    "total_amount":   {"description": "Grand total payable", "type": "number"}
  }' \
  --data-urlencode 'options={"pages": "all"}'
```

```json
{
  "status": "success",
  "source_type": "document_url",
  "data": {
    "invoice_number": "INV-2024-0912",
    "invoice_date": "2024-03-14",
    "total_amount": 126000
  },
  "usage": { "input_tokens": 1841, "output_tokens": 96, "total_tokens": 1937 },
  "processing_time": 5.34
}
```

### From Python

```python
import json, requests

schema = {
    "vendor": {
        "type": "object",
        "properties": {
            "name":  {"description": "Vendor name"},
            "gstin": {"description": "Vendor GSTIN"},
        },
    },
    "items": {
        "description": "Invoice line items",
        "type": "array",
        "items": {
            "type": "object",
            "properties": {
                "item_name": {"description": "Name of the item"},
                "quantity":  {"description": "Quantity", "type": "number"},
                "amount":    {"description": "Line amount", "type": "number"},
            },
        },
    },
    "payment_mode": {"type": "enum", "values": ["cash", "upi", "card", "bank_transfer"]},
}

resp = requests.post(
    "http://127.0.0.1:8000/api/v1/ocr/extract",
    params={
        "url": "https://example.com/invoice.pdf",
        "output_schema": json.dumps(schema),
        "options": json.dumps({"pages": "all"}),
    },
    timeout=120,
)
print(resp.json()["data"])
```

More runnable scripts live in [`examples/`](examples/).

### Auto mode

Pass an empty schema and the model decides the structure, inventing descriptive
snake_case keys, nesting related fields, and turning table rows into arrays of
objects. Useful for exploring an unfamiliar document before committing to a
contract.

```sh
--data-urlencode 'output_schema={}'
```

Key names in auto mode are the model's choice, so pass an explicit schema whenever
you need a stable contract.

## Schema reference

`output_schema` is a map of **field name → FieldSpec**. The field name is the key
you get back in `data`. Every FieldSpec key is optional; the leanest valid field is
`{}`.

| Key | Purpose |
|-----|---------|
| `description` | Instruction telling the model what to look for. Falls back to the field name. |
| `type` | Output type or free-form shape hint. Defaults to `string`. |
| `values` | Allowed values, when `type` is `enum`. |
| `items` | Element FieldSpec, when `type` is `array`. |
| `properties` | Nested field map, when `type` is `object`. |

**Recognized types:** `string`, `number`, `integer`, `boolean`, `date`, `datetime`,
`array`, `object`, `enum`.

Anything else in `type` is passed to the model verbatim as a natural-language shape
hint and returned as-is, for example
`"type": "json array of objects with keys name and price"`. Handy escape hatch,
but you own the key naming when you use it.

Full authoring guide: [`docs/SCHEMA_GUIDE.md`](docs/SCHEMA_GUIDE.md) and
[`docs/OCR_Input_SOP.pdf`](docs/OCR_Input_SOP.pdf).

## Options

| Key | Default | Notes |
|-----|---------|-------|
| `pages` | `"all"` | `"all"`, a single page (`"2"`), or a range (`"1-3"`). PDF only. |
| `model` | `null` | Vision model id override for a single request. |

## API reference

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/v1/ocr/extract` | Extract from one document (query params) |
| `POST` | `/api/v1/ocr/batch` | Apply one schema across many URLs (JSON body) |
| `GET`  | `/health` | Liveness probe |

Details in [`docs/API.md`](docs/API.md), or the generated
[`docs/Master_OCR_API.pdf`](docs/Master_OCR_API.pdf).

## Testing

```sh
pip install pytest
pytest
```

The suite covers the deterministic core: type coercion, MIME resolution, page-range
parsing, Google Drive URL normalization, and prompt/skeleton rendering. No network
calls or credentials required.

## Limitations

Worth knowing before you build on it:

- **Extraction only.** No validation, verification, or business rules.
- **Coercion never raises.** Unparseable values pass through untouched, so
  `"1,26,000/-"` stays a string because of the trailing `/-`. Check types downstream.
- **Dates are not reformatted.** You get the string the model read off the page.
- **Multi-page merge is first-non-null-wins** per top-level key. A field that appears
  with different values on several pages resolves to the earliest page that had it.
- **Vision models are not deterministic.** Temperature is pinned at 0, which helps,
  but does not guarantee byte-identical output across runs.
- **No auth layer.** CORS is wide open and there is no API key check. Put it behind a
  gateway or add an auth dependency before exposing it publicly.
- **Handwriting and low-resolution scans** degrade accuracy, as with any OCR.

## Roadmap

- [ ] Response caching keyed on document hash + schema hash
- [ ] Async batch processing with a job queue and callbacks
- [ ] Per-field confidence scores
- [ ] Pluggable model backends beyond Bedrock
- [ ] Optional API key auth middleware

## License

MIT. See [LICENSE](LICENSE).
