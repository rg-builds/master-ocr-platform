# Schema Authoring Guide

`output_schema` is the whole interface. This guide covers how to write one that
produces stable, predictable output.

## Mental model

You are not configuring a parser. You are writing instructions for a model that can
read, plus a contract for the shape it must return. Two things drive quality:

1. **The key name** — becomes a key in the response, and doubles as the instruction when `description` is absent.
2. **The description** — the actual instruction. Precision here matters more than anything else.

## Anatomy

```json
{
  "<field_name>": {
    "description": "what to look for",
    "type": "string",
    "values": ["only for enum"],
    "items": { "only for array": "..." },
    "properties": { "only for object": "..." }
  }
}
```

Everything is optional. `{ "invoice_number": {} }` is valid: the key name becomes
the instruction and the type defaults to `string`.

## Types

### Scalars

`string`, `number`, `integer`, `boolean`, `date`, `datetime`

```json
{
  "invoice_number": { "description": "Unique invoice/bill number", "type": "string" },
  "total_amount":   { "description": "Grand total payable", "type": "number" },
  "line_count":     { "description": "Number of line items", "type": "integer" },
  "is_paid":        { "description": "Whether the invoice is marked paid", "type": "boolean" },
  "invoice_date":   { "description": "Date the invoice was issued", "type": "date" }
}
```

Coercion is best-effort and never raises:

| Declared | Input | Output |
|----------|-------|--------|
| `number` | `"1,26,000"` | `126000` |
| `number` | `"1,26,000/-"` | `"1,26,000/-"` (unchanged, trailing `/-`) |
| `integer` | `"42.0"` | `42` |
| `boolean` | `"Yes"` | `true` |
| `date` | `"14/03/2024"` | `"14/03/2024"` (never reformatted) |

Anything that fails to convert is returned as the model produced it, so validate
types downstream if you depend on them.

### Objects

Group related fields with `properties`:

```json
{
  "vendor": {
    "description": "Seller details",
    "type": "object",
    "properties": {
      "name":    { "description": "Registered vendor name" },
      "gstin":   { "description": "15-character GSTIN" },
      "address": { "description": "Full billing address as one line" }
    }
  }
}
```

### Arrays

Use `items` to describe a single element. For table rows, the element is an object:

```json
{
  "items": {
    "description": "Line items in the invoice table",
    "type": "array",
    "items": {
      "type": "object",
      "properties": {
        "item_name": { "description": "Item or service description" },
        "quantity":  { "description": "Quantity ordered", "type": "number" },
        "rate":      { "description": "Price per unit", "type": "number" },
        "amount":    { "description": "Line total", "type": "number" }
      }
    }
  }
}
```

For a flat list, declare the element type directly:

```json
{
  "hsn_codes": {
    "description": "All HSN codes appearing in the table",
    "type": "array",
    "items": { "type": "string" }
  }
}
```

Nesting is recursive, so arrays of objects containing arrays work fine.

### Enums

Constrain the output to a fixed set. The model is instructed to return one value
verbatim, or `null` when nothing matches.

```json
{
  "payment_mode": {
    "description": "How the invoice was paid",
    "type": "enum",
    "values": ["cash", "upi", "card", "bank_transfer", "cheque"]
  }
}
```

### Free-form type hints

Any unrecognized `type` string is passed to the model verbatim as a shape
instruction:

```json
{
  "tax_breakup": {
    "description": "GST breakup from the tax table",
    "type": "json object with tax rate as key and tax amount as value"
  }
}
```

The value comes back exactly as the model produced it, with no coercion. Name the
keys you want explicitly inside the hint, because the model picks them otherwise.
Reach for this only when a recognized type genuinely cannot express the shape.

## Auto mode

Omit the schema (`output_schema={}`) and the model designs the structure: descriptive
snake_case keys, nested blocks for related fields, arrays of objects for table rows.

Good for exploring a document type you have not seen. Not good for production, since
the keys can shift between runs. The usual workflow is to run auto mode once, read
the output, then hand-write a schema based on what it found.

## Writing good descriptions

What separates a schema that works from one that half-works:

**Name the label on the page.** The model is looking at pixels, so anchor it to the
visible text.

```json
"gross_weight": { "description": "Value next to the 'Gross Wt.' label in the header" }
```

**Disambiguate lookalikes.** Documents often carry several dates and several totals.

```json
"due_date": { "description": "Payment due date, NOT the invoice issue date" }
```

**Say where to look.** Section hints cut down on cross-contamination.

```json
"buyer_gstin": { "description": "GSTIN inside the 'Billed To' block, not the seller's" }
```

**State the format when it matters.**

```json
"vehicle_number": { "description": "Registration number without spaces, e.g. MH12AB1234" }
```

**Keep it to one fact per field.** A field asking for two things gets you one of
them, unpredictably. Split it.

## Anti-patterns

| Don't | Why | Instead |
|-------|-----|---------|
| `"amount": {}` on a doc with 6 amounts | Ambiguous, picks arbitrarily | `"grand_total": { "description": "Final payable after tax" }` |
| Free-form type for a simple list | Loses coercion and key stability | `"type": "array"` with `items` |
| One field for several values | Model returns one | Separate fields |
| Relying on auto mode in production | Keys drift between runs | Pin a schema |
| Assuming a `number` is numeric | Coercion silently passes through | Validate downstream |

## Multi-page documents

Pages are extracted independently and merged with **first non-null wins** per
top-level key. Consequences:

- A field on page 3 only is picked up correctly.
- A field appearing on pages 1 and 2 with different values resolves to page 1.
- Arrays are **not** concatenated across pages. The first page with a non-null array
  wins, so a table spanning pages returns only the first page's rows.

For a long table across pages, extract one page at a time with `options.pages` and
join the results yourself.

## Cost control

`usage` in every response reports input and output tokens. Input tokens scale with
page count, since each page becomes an image. Two easy levers:

- Narrow `pages` to the page that actually holds your fields
- Request fewer fields per call when you only need a couple

## Worked example

An e-way bill / challan, using most of the features together:

```json
{
  "document_number": {
    "description": "Challan or e-way bill number in the header",
    "type": "string"
  },
  "document_date": {
    "description": "Date of issue, not the validity date",
    "type": "date"
  },
  "consignor": {
    "description": "Sender details from the 'From' block",
    "type": "object",
    "properties": {
      "name":  { "description": "Sender name" },
      "gstin": { "description": "Sender GSTIN" }
    }
  },
  "consignee": {
    "description": "Receiver details from the 'To' block",
    "type": "object",
    "properties": {
      "name":  { "description": "Receiver name" },
      "gstin": { "description": "Receiver GSTIN" }
    }
  },
  "goods": {
    "description": "Rows of the goods description table",
    "type": "array",
    "items": {
      "type": "object",
      "properties": {
        "description": { "description": "Goods description" },
        "hsn_code":    { "description": "HSN code" },
        "quantity":    { "description": "Quantity", "type": "number" },
        "taxable_value": { "description": "Taxable value for the row", "type": "number" }
      }
    }
  },
  "transport_mode": {
    "description": "Mode of transport",
    "type": "enum",
    "values": ["road", "rail", "air", "ship"]
  },
  "vehicle_number": {
    "description": "Vehicle registration number, no spaces",
    "type": "string"
  },
  "total_invoice_value": {
    "description": "Total invoice value including tax",
    "type": "number"
  }
}
```
