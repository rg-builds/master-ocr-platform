# Accountimate

Client bills to clean, checked entries for CA firms. (Repository and code name: Master OCR Platform.)

**Turn any document into the exact JSON you asked for — no per-document code.**

A schema-driven OCR extraction service built on FastAPI and a vision LLM (OpenAI
`gpt-6-luna` by default, Amazon Bedrock optional). You send a document plus a
description of the JSON you want; you get that JSON back. Send no description and
it works out the structure itself.

[![Python](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688.svg)](https://fastapi.tiangolo.com/)

---

## Try it live

| | Link |
|---|---|
| **Website**: for CA firms | **https://accountimate.duckdns.org** |
| **Live demo**: upload a bill or pick a real one, no signup | **https://accountimate.duckdns.org/demo** |
| Real bills gallery: handwritten, GST, thermal, regional | https://accountimate.duckdns.org/bills |
| Developer examples: invoice, PAN, Aadhaar, passport, licence, résumé | https://accountimate.duckdns.org/examples |
| Interactive API docs (Swagger) | https://accountimate.duckdns.org/docs |

- **Auto mode by default.** Drop in any document and the model identifies it
  (`document_type`) and returns every field it can read, as JSON it structures
  itself. Pick a sample, or write a schema, to get exactly the keys you want.
- **Demo limits:** 5 MB and 5 PDF pages per file, 5 requests per 5 minutes per visitor.
- **HTTPS only.** Plain HTTP links, including the old IP address, redirect to the domain.
- **API access** (`POST /extract`) needs an API key. Ask the maintainer for one.

## Why this exists

Traditional OCR pipelines hard-code a parser per document type. Add a new vendor's
invoice layout and someone writes new regex, new coordinates, new tests. The
backlog grows linearly with the number of document types.

This service inverts that. It is **document-agnostic**: it knows nothing about
invoices, receipts, KYC forms, licenses, or bank statements. The output shape lives
entirely in the request, so onboarding a new document type is a **schema change, not
a code change, and needs no redeploy.**

Think of it as an LLM API with a typed contract bolted on.

Scope is deliberately narrow: **extraction only.** Business rules, fraud checks, and
workflow decisions belong in downstream services.

## Highlights

- **Schema-driven output**: define fields inline per request; the response matches your keys exactly
- **Recursive schemas**: nested objects, arrays of objects, and enums, at arbitrary depth
- **Auto mode**: send an empty schema and the model designs the structure, starting with `document_type`
- **PDF and image input**: multi-page PDFs render per page and merge into one result
- **Output validation**: values are checked against declared types and mismatches come back as `warnings`
- **Reading notices**: a photo under 1000 px on its long side, or one the model reports it couldn't read confidently, comes back with `notices` (`low_resolution`, `hard_to_read`). Treat the values as unverified when present.
- **Token accounting**: every response reports input/output token usage for cost tracking
- **API keys and rate limits**: per-key limits on the API, per-visitor limits on the public demo
- **Model allowlist**: callers cannot switch a request to a model you didn't approve

## How it works

```
Client
  │  POST /extract   (file upload or URL, output_schema, options, X-API-Key)
  ▼
Source loader ......... read upload or fetch URL, follow redirects, normalize
                        Google Drive links, sniff real MIME from magic bytes
  ▼
Page renderer ......... PDF → JPEG per page @100 DPI (PyMuPDF)
                        images → resize to 1024px longest side, JPEG q85
  ▼
Prompt builder ........ walk the schema recursively into field instructions
                        plus a JSON skeleton the model fills in
                        (empty schema → auto prompt)
  ▼
Vision model .......... OpenAI gpt-6-luna in JSON mode (default)
                        or a Bedrock vision model (MASTER_OCR_PROVIDER=bedrock)
  ▼
Response parser ....... parse JSON, merge multi-page results,
                        validate against the schema → data + warnings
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
| `app.py` | FastAPI app, CORS, error envelope, health check |
| `config.py` | All settings, read from the environment (provider, model, limits, keys) |
| `routes/extract_routes.py` | `POST /extract` (API key) and `POST /demo/extract` (public, rate limited) |
| `routes/ocr_routes.py` | Legacy `/api/v1/ocr/extract` and `/batch` (API key) |
| `routes/examples_routes.py` | Sample documents and schemas for the gallery |
| `utils/master_ocr_utils.py` | `MasterOCR` engine: source loading, rendering, prompts, model calls, parsing |
| `utils/validation.py`, `utils/security.py` | Schema/output validation; API keys and rate limiting |
| `frontend/` | Next.js site: landing page, live demo, example gallery |
| `deploy/` | Single-VM deployment: Docker Compose + nginx ([guide](deploy/DEPLOY.md)) |
| `examples/` | Sample PDFs, reusable schemas, client scripts |
| `docs/` | API reference and schema-authoring guide |
| `tests/` | Offline test suite (no network, no credentials) |

## Quick start

**1. Install**

```sh
git clone https://github.com/rg-builds/master-ocr-platform.git
cd master-ocr-platform
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

**2. Configure**

```sh
cp .env.example .env
```

Set at least:

```sh
OPENAI_API_KEY=sk-...            # a project key with a monthly spend limit
MASTER_OCR_API_KEYS=<any secret> # keys accepted by POST /extract
```

To use Bedrock instead, set `MASTER_OCR_PROVIDER=bedrock` plus AWS credentials
(a Bedrock API key in `AWS_BEARER_TOKEN_BEDROCK`, or an IAM role). Every setting is
documented in [`.env.example`](.env.example).

**3. Run**

```sh
uvicorn app:app --reload --port 8000
```

Interactive Swagger UI: http://127.0.0.1:8000/docs

**Full stack (API + website + nginx) with Docker:**

```sh
docker compose up -d --build     # then open http://localhost
```

## Usage

### Extract from one document

Upload a file (or send `url=` instead) with the schema you want:

```sh
curl -X POST "http://127.0.0.1:8000/extract" \
  -H "X-API-Key: $MASTER_OCR_API_KEY" \
  -F "file=@examples/samples/invoice.pdf" \
  -F 'output_schema={
    "invoice_number": {"description": "Unique invoice number", "type": "string"},
    "invoice_date":   {"description": "Date issued", "type": "date"},
    "total_amount":   {"description": "Grand total payable", "type": "number"}
  }' \
  -F 'options={"pages": "all"}'
```

```json
{
  "status": "success",
  "source_type": "upload",
  "data": {
    "invoice_number": "INV-2026-0417",
    "invoice_date": "2026-03-14",
    "total_amount": 126000
  },
  "warnings": [],
  "notices": [],
  "usage": { "input_tokens": 1758, "output_tokens": 352, "total_tokens": 2110 },
  "processing_time": 3.08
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

with open("examples/samples/invoice.pdf", "rb") as f:
    resp = requests.post(
        "http://127.0.0.1:8000/extract",
        headers={"X-API-Key": "<your key>"},
        files={"file": f},
        data={"output_schema": json.dumps(schema)},
        timeout=130,
    )
print(resp.json()["data"])
```

More runnable scripts live in [`examples/`](examples/).

### Auto mode

Send an empty schema (`{}`, the default) and the model decides the structure. The
first key is always `document_type`, followed by descriptive snake_case keys,
nested blocks for related fields, and arrays of objects for table rows. Images with
no readable text return `{"document_type": "...", "text_found": false}`.

```sh
curl -X POST "http://127.0.0.1:8000/extract" -H "X-API-Key: $MASTER_OCR_API_KEY" \
  -F "file=@examples/samples/medical_report.pdf"
```

```json
{
  "document_type": "laboratory_report",
  "laboratory_name": "Specimen Diagnostics",
  "patient": { "patient_name": "Specimen Patient", "patient_id": "SP-0099", "age": "34", "sex": "F" },
  "report_date": "19 February 2026",
  "results": [ { "analyte": "Haemoglobin", "value": "13.4", "unit": "g/dL" } ]
}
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

Full authoring guide: [`docs/SCHEMA_GUIDE.md`](docs/SCHEMA_GUIDE.md).

## Options

| Key | Default | Notes |
|-----|---------|-------|
| `pages` | `"all"` | `"all"`, a single page (`"2"`), or a range (`"1-3"`). PDF only. |
| `model` | `null` | Model override for one request. Must be the default model or listed in `MASTER_OCR_ALLOWED_MODELS`, otherwise 422. |

## API reference

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `POST` | `/extract` | API key | Extract from one uploaded file or URL (multipart form) |
| `POST` | `/demo/extract` | none, rate limited | Same as `/extract` with stricter size and page caps |
| `GET`  | `/demo` | none | Demo limits and accepted file types |
| `GET`  | `/examples` | none | Sample documents with matching schemas |
| `POST` | `/api/v1/ocr/extract` | API key | Legacy: extract from a URL (query params) |
| `POST` | `/api/v1/ocr/batch` | API key | Legacy: one schema across many URLs (JSON body) |
| `GET`  | `/health` | none | Liveness probe |

Errors share one envelope: `{"status": "error", "code": "...", "message": "..."}`.
Model timeouts return 504; source-fetch and model-provider failures return 502.
Details in [`docs/API.md`](docs/API.md).

## Deployment

The live demo runs on one AWS EC2 instance (Mumbai) with Docker Compose: the
FastAPI backend, the Next.js frontend, and nginx on port 80. Step-by-step guide:
[`deploy/DEPLOY.md`](deploy/DEPLOY.md).

## Testing

```sh
pip install -r requirements-dev.txt
pytest
```

The suite runs offline (no network or credentials): coercion and validation, MIME
resolution, page ranges, Google Drive URLs, prompt rendering, auth and rate limits,
the endpoints, and the OpenAI call path against a mocked HTTP transport.

## Limitations

Worth knowing before you build on it:

- **Extraction only.** Output is type-checked, but there is no business-rule checking.
- **Coercion never raises.** Unparseable values pass through untouched, so
  `"1,26,000/-"` stays a string because of the trailing `/-`. Check `warnings`.
- **Dates are not reformatted.** You get the string the model read off the page.
- **Multi-page merge is first-non-null-wins** per top-level key. A field that appears
  with different values on several pages resolves to the earliest page that had it.
- **Vision models are not deterministic.** Expect small differences across runs.
- **Handwriting and low-resolution scans** degrade accuracy, as with any OCR.
- **The public demo is HTTP only** until TLS is added. Don't send real personal data.

## Roadmap

- [x] API key auth and rate limiting
- [x] Pluggable model backends (OpenAI, Bedrock)
- [ ] HTTPS and a custom domain for the demo
- [ ] Per-field confidence scores
- [ ] Response caching keyed on document hash + schema hash
- [ ] Async batch processing with a job queue and callbacks
