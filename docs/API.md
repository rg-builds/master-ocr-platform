# Master OCR API

Schema-driven, document-agnostic extraction. Send a document + the JSON shape you want; get structured JSON back. Extraction only — no validation.

Base path: `/api/v1/ocr`

---

## POST `/extract`

Single document. Parameters are **query params**.

| Param | Req | Type | Notes |
|-------|-----|------|-------|
| `url` | yes | string | Document URL (PDF or image). Google Drive share links auto-normalized. |
| `output_schema` | no | string (JSON) | Fields to extract. Omit or `{}` → **auto mode** (model infers structure). |
| `options` | no | string (JSON) | Defaults to `{"pages": "all"}`. |

**Response**

```json
{
  "status": "success",
  "source_type": "document_url",
  "data": { "...": "..." },
  "usage": { "input_tokens": 100, "output_tokens": 20, "total_tokens": 120 },
  "processing_time": 5.34
}
```

**Error** (HTTP 500, or 422 on bad schema JSON)

```json
{ "status": "error", "code": "ValidationError", "message": "..." }
```

---

## POST `/batch`

Same schema over many URLs. **JSON body**.

```json
{
  "urls": ["https://.../a.pdf", "https://.../b.jpg"],
  "output_schema": { "...": "..." },
  "options": { "pages": "all" }
}
```

**Response**: `{ status, count, results[], usage, processing_time }` where each `results[]` item is `{ status, source, source_type, data, usage }` or `{ status: "error", source, code, message }`. Top-level `usage` is the aggregate.

---

## Schema

`output_schema` = map of **field name → FieldSpec**. Field name is the key returned in `data`. All keys optional.

| Key | Purpose |
|-----|---------|
| `description` | Instruction hint. Falls back to the field name if omitted. |
| `type` | Output type / shape hint. Default `string`. |
| `values` | Allowed values (when `type` = `enum`). |
| `items` | Element FieldSpec (when `type` = `array`). |
| `properties` | Nested field map (when `type` = `object`). |

**Recognized types**: `string`, `number`, `integer`, `boolean`, `date`, `datetime`, `array`, `object`, `enum`.
- Scalars get best-effort coercion (numbers strip commas; booleans map `true/yes/1`). Dates/strings pass through.
- Any other `type` value is treated as a free-form shape hint passed to the model verbatim, returned as-is.
- Leanest valid field: `{}`. Leanest request: `output_schema={}` (auto mode).

## Options

| Key | Default | Notes |
|-----|---------|-------|
| `pages` | `"all"` | `"all"`, one page `"2"`, or range `"1-3"` (PDF only). |
| `model` | `null` | Vision model id override. |

---

## Examples

**Flat**

```json
{
  "invoice_number": { "description": "Unique invoice number", "type": "string" },
  "total_amount":   { "description": "Grand total", "type": "number" }
}
```

**Nested object + array of objects + enum**

```json
{
  "vendor": { "type": "object", "properties": {
    "name":  { "description": "Vendor name" },
    "gstin": { "description": "Vendor GSTIN" }
  }},
  "items": { "type": "array", "items": { "type": "object", "properties": {
    "item_name": { "description": "Item name" },
    "quantity":  { "description": "Qty", "type": "number" },
    "amount":    { "description": "Line amount", "type": "number" }
  }}},
  "payment_mode": { "type": "enum", "values": ["cash", "upi", "card", "bank_transfer"] }
}
```

**cURL**

```sh
curl -X POST "http://HOST:8000/api/v1/ocr/extract" \
  --data-urlencode "url=https://.../invoice.pdf" \
  --data-urlencode 'output_schema={"invoice_number":{"type":"string"},"total_amount":{"type":"number"}}' \
  --data-urlencode 'options={"pages":"all"}'
```

**Python**

```python
import requests, json
r = requests.post("http://HOST:8000/api/v1/ocr/extract", params={
    "url": "https://.../invoice.pdf",
    "output_schema": json.dumps({"invoice_number": {"type": "string"}}),
    "options": json.dumps({"pages": "all"}),
})
print(r.json())
```

---

## Notes

- Coercion is best-effort and never raises; unparseable values are kept as-is (e.g. `"1,26,000/-"` stays a string).
- Dates are not reformatted.
- Auto mode key names/structure are the model's choice — pass a schema when you need a stable contract.
- Multi-page PDFs: extracted per page, merged (first non-null per top-level key wins). `usage` is summed across pages.
