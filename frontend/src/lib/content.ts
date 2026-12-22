/** Static marketing copy and the landing page's worked example. */

export const POSITIONING =
  "Accountimate is a schema-driven Document Intelligence API that transforms PDFs and " +
  "images into structured JSON using Vision Language Models. Instead of extracting raw " +
  "text, you define the output schema you need, and Accountimate returns production-ready " +
  "structured data suitable for automation and downstream systems.";

export const DOCUMENT_TYPES = [
  { name: "Invoice", detail: "Header fields, totals, line item tables" },
  { name: "Resume", detail: "Contact details, skills, work history" },
  { name: "Passport", detail: "Biographical fields and the MRZ" },
  { name: "Aadhaar", detail: "Identity fields from front and back" },
  { name: "PAN", detail: "Card number, name, date of birth" },
  { name: "Driver License", detail: "Licence number, validity, classes" },
  { name: "GST Invoice", detail: "CGST and SGST splits, HSN codes" },
  { name: "Bank Statement", detail: "Transaction rows as typed arrays" },
  { name: "Medical Report", detail: "Analytes, units, reference ranges" },
  { name: "Insurance Claim", detail: "Form fields and checkbox selections" },
] as const;

export const HOW_IT_WORKS = [
  {
    step: "01",
    title: "Upload document",
    body: "Send a PDF or image as a file upload, or point us at a URL. Multi-page PDFs are rendered page by page.",
  },
  {
    step: "02",
    title: "Provide schema",
    body: "Describe the JSON you want: field names, types, nested objects, arrays, enums. No template to train.",
  },
  {
    step: "03",
    title: "Receive structured JSON",
    body: "Get back exactly the keys you declared, validated and coerced, with null for anything not on the page.",
  },
] as const;

export const DIFFERENTIATORS = [
  {
    title: "Works with any schema",
    body: "The output contract lives in the request. Onboarding a new document type is a schema change, not a code change.",
  },
  {
    title: "No template training",
    body: "Nothing to label, no coordinates to map. A layout the system has never seen works on the first call.",
  },
  {
    title: "Multi-page PDFs",
    body: "Pages render individually and merge into one result. Narrow the range when you only need part of a document.",
  },
  {
    title: "Supports images",
    body: "JPEG, PNG, and WebP alongside PDF. Photos of documents work, not just clean scans.",
  },
  {
    title: "Nested JSON output",
    body: "Objects inside arrays inside objects, at arbitrary depth. Table rows become typed arrays of objects.",
  },
  {
    title: "Production-ready API",
    body: "API key auth, rate limits, request timeouts, token accounting, and typed error responses.",
  },
] as const;

/** The worked example rendered on the landing page. */
export const WORKED_EXAMPLE = {
  document: {
    title: "INVOICE",
    lines: [
      "Northwind Traders Pvt Ltd",
      "GSTIN 29ABCDE1234F1Z5",
      "",
      "Invoice Number    INV-2026-0417",
      "Invoice Date      14 March 2026",
      "",
      "Laptop, 14 inch      2    52,000.00",
      "Docking station      1    22,000.00",
      "",
      "Grand Total      INR 126,000.00",
    ],
  },
  schema: {
    invoice_number: { type: "string" },
    total_amount: { type: "number" },
    vendor: {
      type: "object",
      properties: { name: { type: "string" }, gstin: { type: "string" } },
    },
    items: {
      type: "array",
      items: {
        type: "object",
        properties: {
          name: { type: "string" },
          qty: { type: "integer" },
          price: { type: "number" },
        },
      },
    },
  },
  output: {
    invoice_number: "INV-2026-0417",
    total_amount: 126000,
    vendor: { name: "Northwind Traders Pvt Ltd", gstin: "29ABCDE1234F1Z5" },
    items: [
      { name: "Laptop, 14 inch", qty: 2, price: 52000 },
      { name: "Docking station", qty: 1, price: 22000 },
    ],
  },
} as const;

/** Shown in the schema-driven workflow section. */
export const SCHEMA_WORKFLOW = {
  input: {
    customer: "",
    items: [{ name: "", qty: "", price: "" }],
  },
  output: {
    customer: "John Doe",
    items: [{ name: "Laptop", qty: 1, price: 50000 }],
  },
} as const;
