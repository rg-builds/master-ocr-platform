# Requirements Document

## Introduction

MasterOCR is a schema-driven Document Intelligence platform that converts unstructured
documents (PDFs and images) into validated, structured JSON using Vision Language Models.
Users define the output schema they want; the platform returns JSON matching that schema.
The positioning is deliberately *not* "an OCR service" — it is structured extraction for
downstream automation.

This spec covers v1: closing the gap between the existing backend and the PRD. The
extraction engine, Bedrock integration, recursive schema handling, multi-page PDF
rendering, and Swagger docs already exist and work. v1 adds file upload, a public demo
frontend, the PRD's endpoint surface, output validation, security controls, and
deployment infrastructure.

### Current state

Already implemented and in scope only for modification, not rebuild:

- `MasterOCR` engine (`utils/master_ocr_utils.py`) — source loading, MIME sniffing, PDF
  page rendering, recursive prompt building, Bedrock invocation, response parsing
- `POST /api/v1/ocr/extract` and `POST /api/v1/ocr/batch` (URL input only)
- `GET /health`, request logging middleware, open CORS
- Dockerfile, `examples/`, `docs/`, README

### Decisions carried into this spec

Three conflicts were identified between the PRD and the existing codebase. The
resolutions below are proposed, not yet confirmed — see "Open decisions" at the end.

- **D1 — Credentials:** Bedrock auth resolves via the standard boto3 credential chain
  (IAM role on EC2). The `AWS_BEARER_TOKEN_BEDROCK` bearer token becomes optional for
  local development rather than a hard startup requirement.
- **D2 — Auth boundary:** `POST /extract` requires an API key. The demo endpoints stay
  unauthenticated but rate-limited with a smaller file size cap.
- **D3 — Folder layout:** The existing `app.py` + `routes/` + `utils/` layout is kept.
  The PRD's `app/services/` structure is not adopted, to avoid churn across the README,
  docs, and example scripts with no functional gain.

---

## Glossary

- **Schema / output_schema** — A map of field name to FieldSpec supplied by the caller,
  describing the JSON the caller wants back. The contract lives in the request, not in
  server-side code.
- **FieldSpec** — The definition of a single field: `description`, `type`, and optionally
  `values` (enum), `items` (array element), or `properties` (object fields).
- **Auto mode** — Extraction with an empty `output_schema`, where the vision model chooses
  the output structure itself.
- **Recognized type** — One of `string`, `number`, `integer`, `boolean`, `date`,
  `datetime`, `array`, `object`, `enum`. These receive coercion and validation.
- **Free-form type hint** — Any other `type` value, passed to the model verbatim as a
  natural-language shape instruction and returned without coercion.
- **Coercion** — Best-effort normalization of a model-returned value to its declared type.
- **Demo endpoint** — The unauthenticated, rate-limited extraction path used by the public
  demo page, distinct from the API-key-protected `POST /extract`.
- **VLM** — Vision Language Model; the Bedrock-hosted model performing extraction.

## Requirements

### Requirement 1: File upload extraction

**User Story:** As a demo visitor or API consumer, I want to upload a PDF or image
directly, so that I can extract structured data without first hosting the file at a
public URL.

#### Acceptance Criteria

1. WHEN a client sends `POST /extract` as `multipart/form-data` with a `file` part and an
   `output_schema` part THEN the system SHALL extract data from the uploaded bytes and
   return JSON matching the schema.
2. WHEN a client sends `POST /extract` with a `url` field instead of a `file` part THEN
   the system SHALL fetch and process that URL, preserving existing behavior.
3. IF a request contains neither `file` nor `url` THEN the system SHALL return HTTP 422
   with an error explaining that exactly one input is required.
4. IF a request contains both `file` and `url` THEN the system SHALL return HTTP 422.
5. WHEN an uploaded file is a multi-page PDF THEN the system SHALL render and process the
   pages selected by the `pages` option and merge results, matching current URL behavior.
6. WHEN the uploaded file's declared content type disagrees with its magic bytes THEN the
   system SHALL trust the magic bytes, consistent with the existing MIME resolution order.
7. WHEN extraction completes or fails THEN the system SHALL release all temporary file
   handles and buffers for that request.

### Requirement 2: PRD endpoint surface

**User Story:** As an API consumer reading the docs, I want the endpoint paths to match
the published API, so that examples work as written.

#### Acceptance Criteria

1. WHEN a client calls `POST /extract` THEN the system SHALL perform single-document
   extraction.
2. WHEN a client calls `GET /examples` THEN the system SHALL return the example gallery
   entries as JSON, each with a document reference, schema, and expected output.
3. WHEN a client calls `GET /health` THEN the system SHALL return a liveness payload.
4. WHEN a client calls `GET /docs` THEN the system SHALL serve interactive Swagger UI
   covering every public endpoint, including the multipart upload form.
5. WHEN existing clients call `POST /api/v1/ocr/extract` or `POST /api/v1/ocr/batch` THEN
   the system SHALL continue to serve them without behavior change.

### Requirement 3: Output schema validation

**User Story:** As a developer integrating MasterOCR into a pipeline, I want the response
validated against my schema, so that I can trust the shape without defensive parsing.

#### Acceptance Criteria

1. WHEN the model returns data THEN the system SHALL validate it against the caller's
   `output_schema` before responding.
2. WHEN a declared field is absent from the model output THEN the system SHALL include
   that key with a `null` value.
3. WHEN the model returns keys not present in the schema THEN the system SHALL drop them
   from the response.
4. WHEN a value can be coerced to its declared type THEN the system SHALL coerce it.
5. IF a value cannot be coerced to its declared type THEN the system SHALL return the raw
   value and record the mismatch in a `warnings` field on the response.
6. WHEN `output_schema` is empty THEN the system SHALL skip validation and return the
   model's self-structured JSON, preserving existing auto mode.
7. WHEN the submitted `output_schema` is structurally invalid THEN the system SHALL return
   HTTP 422 describing the problem, without calling the vision model.

### Requirement 4: Landing page

**User Story:** As a prospective client, I want to understand what MasterOCR does within
15 seconds of landing, so that I can decide whether to try it.

#### Acceptance Criteria

1. WHEN a visitor loads `/` THEN the page SHALL present a hero with the product name, the
   positioning statement, and primary actions linking to the demo and the API docs.
2. WHEN a visitor scrolls THEN the page SHALL present supported document types as cards,
   covering at minimum invoice, resume, passport, Aadhaar, PAN, driver license, GST
   invoice, bank statement, medical report, and insurance claim.
3. WHEN a visitor scrolls THEN the page SHALL present a three-step "How it works" flow of
   upload document, provide schema, receive structured JSON.
4. WHEN a visitor scrolls THEN the page SHALL present differentiator cards covering any
   schema, no template training, multi-page PDFs, image support, nested JSON output, and
   production-ready API.
5. WHEN a visitor scrolls THEN the page SHALL show a worked example rendering a document,
   its schema, and the resulting JSON side by side.
6. WHEN a visitor reaches the end THEN the page SHALL present a closing call to action for
   the live demo and the API documentation.
7. WHEN the page is viewed on a mobile viewport THEN the layout SHALL remain readable and
   navigable without horizontal scrolling.

### Requirement 5: Demo page

**User Story:** As a visitor, I want to run a real extraction immediately without signing
up, so that I can evaluate the product with my own document.

#### Acceptance Criteria

1. WHEN a visitor opens the demo THEN the system SHALL NOT require authentication or
   account creation.
2. WHEN the demo loads THEN it SHALL present three panels: document input, schema editor,
   and output.
3. WHEN a visitor uses the input panel THEN they SHALL be able to upload a PDF or image,
   or select a bundled sample document covering invoice, resume, PAN, Aadhaar, passport,
   and driver license.
4. WHEN the demo loads THEN the schema editor SHALL be prefilled with a working default
   schema and SHALL support editing arbitrary JSON with syntax highlighting.
5. WHEN a visitor selects a sample document THEN the schema editor SHALL load the schema
   matching that document.
6. IF the schema editor contains invalid JSON THEN the demo SHALL surface the error inline
   and disable submission until it is corrected.
7. WHEN an extraction is running THEN the output panel SHALL display a loading state.
8. WHEN extraction succeeds THEN the output panel SHALL display formatted JSON with
   controls to copy it to the clipboard and download it as a `.json` file.
9. WHEN extraction fails THEN the output panel SHALL display a readable error message
   rather than a raw stack trace or an empty state.
10. WHEN a visitor uploads a document THEN the round trip from submission to rendered JSON
    SHALL complete in under 60 seconds for a single-page document.

### Requirement 6: Example gallery

**User Story:** As an evaluator, I want to see MasterOCR working across many document
types, so that I trust it will handle mine.

#### Acceptance Criteria

1. WHEN a visitor opens the gallery THEN it SHALL present at least eight examples covering
   invoice, resume, PAN, passport, GST invoice, bank statement, insurance form, and
   medical report.
2. WHEN a visitor opens an example THEN it SHALL show the source document, the input
   schema, and the extracted JSON.
3. WHEN a visitor views an example THEN they SHALL be able to load its document and schema
   into the demo in one action.
4. WHEN example documents are published THEN they SHALL contain only synthetic or
   redacted data, with no real personal information.

### Requirement 7: API authentication

**User Story:** As the platform operator, I want programmatic access gated by an API key,
so that usage is attributable and abuse is containable.

#### Acceptance Criteria

1. WHEN a client calls `POST /extract` or the batch endpoint with a valid API key header
   THEN the system SHALL process the request.
2. IF the API key header is missing or invalid THEN the system SHALL return HTTP 401
   without invoking the vision model.
3. WHEN the demo frontend calls its dedicated demo endpoint THEN the system SHALL process
   the request without an API key.
4. WHEN API keys are configured THEN they SHALL be supplied through environment
   configuration and never committed to the repository.
5. WHEN an authentication failure is logged THEN the log SHALL NOT contain the submitted
   key value.
6. WHEN CORS is configured THEN allowed origins SHALL be restricted to the configured
   frontend origins rather than a wildcard.

### Requirement 8: Abuse and resource controls

**User Story:** As the platform operator, I want request limits enforced, so that a public
demo cannot exhaust compute budget or destabilize the service.

#### Acceptance Criteria

1. WHEN a client exceeds the configured request rate THEN the system SHALL return HTTP 429
   with a retry indication.
2. IF an uploaded file exceeds the configured maximum size THEN the system SHALL return
   HTTP 413 before reading the full body into memory.
3. WHEN the demo endpoint receives an upload THEN it SHALL enforce a lower size cap and a
   stricter rate limit than the authenticated API.
4. IF a vision model call exceeds the configured timeout THEN the system SHALL abort it and
   return HTTP 504.
5. IF a source URL fetch exceeds the configured timeout THEN the system SHALL abort it and
   return an error identifying the fetch as the failure point.
6. WHEN a PDF exceeds the configured maximum page count THEN the system SHALL reject it
   with a message stating the limit.
7. WHEN any request completes THEN the system SHALL log method, path, status, duration, and
   token usage, and SHALL NOT log document contents or extracted values.

### Requirement 9: Bedrock credential resolution

**User Story:** As the platform operator deploying to EC2, I want Bedrock accessed through
an IAM role, so that no long-lived credentials exist on the instance.

#### Acceptance Criteria

1. WHEN the application starts on an EC2 instance with an attached IAM role and no bearer
   token configured THEN it SHALL resolve credentials through the default boto3 chain and
   start successfully.
2. WHEN `AWS_BEARER_TOKEN_BEDROCK` is set THEN the system SHALL use bearer token auth,
   supporting local development.
3. IF no credentials can be resolved by any method THEN the system SHALL fail at startup
   with a message naming both supported options.
4. WHEN credentials are logged or surfaced in errors THEN the values SHALL be redacted.

### Requirement 10: Deployment infrastructure

**User Story:** As the platform operator, I want a reproducible deployment, so that the
demo can be stood up and shared reliably.

#### Acceptance Criteria

1. WHEN an operator runs the compose stack THEN it SHALL start the API and the reverse
   proxy together, with configuration supplied by environment file.
2. WHEN a request arrives at the reverse proxy THEN it SHALL be routed to the API, with
   upload body size limits and proxy timeouts set consistently with the application limits.
3. WHEN the frontend is built THEN the reverse proxy SHALL serve it and route API paths to
   the backend under a single origin.
4. WHEN an operator follows the README deployment section THEN it SHALL cover EC2 setup,
   IAM role attachment, compose startup, and public exposure via ngrok.
5. WHEN the container image is built THEN it SHALL run as a non-root user and expose a
   working healthcheck, preserving current Dockerfile behavior.

### Requirement 11: Documentation

**User Story:** As someone arriving at the GitHub repository, I want the README to read
like a product, so that I can tell this is usable rather than a code dump.

#### Acceptance Criteria

1. WHEN a reader opens the README THEN it SHALL include the positioning statement, live
   demo link, API docs link, architecture diagram, feature list, installation steps,
   example request and response, screenshots, and roadmap.
2. WHEN the README documents endpoints THEN the paths and payloads SHALL match the
   implemented API.
3. WHEN the README references a test suite THEN that suite SHALL exist and pass.
4. WHEN the schema authoring guide is published THEN it SHALL document every FieldSpec key,
   the recognized types, nested structures, and the free-form type escape hatch.

### Requirement 12: Test coverage

**User Story:** As a maintainer, I want the deterministic core covered by tests, so that
refactoring does not silently break extraction behavior.

#### Acceptance Criteria

1. WHEN the test suite runs THEN it SHALL execute without network access or AWS
   credentials.
2. WHEN the test suite runs THEN it SHALL cover schema validation, type coercion, MIME
   resolution, page range parsing, and prompt and skeleton rendering.
3. WHEN the test suite runs THEN it SHALL cover upload rejection paths for oversized files,
   missing input, conflicting input, and invalid schemas.
4. WHEN the test suite runs THEN it SHALL cover authentication and rate limit enforcement
   using a stubbed extraction engine.

---

## Out of scope for v1

Deferred per PRD section 15: batch async job queue, webhooks, OCR confidence scores, human
review mode, table extraction improvements, Excel and CSV export, multi-document ZIP
upload, client dashboards, usage analytics, team workspaces, per-client API keys, billing,
and self-hosted enterprise deployment.

The existing synchronous `POST /api/v1/ocr/batch` endpoint stays as-is; it is not being
promoted to a documented v1 feature.

## Open decisions

These need your confirmation before design:

1. **D1** — Make the Bedrock bearer token optional and fall back to the IAM role chain?
2. **D2** — API key on `POST /extract`, with a separate unauthenticated rate-limited demo
   endpoint?
3. **D3** — Keep the current `app.py` + `routes/` + `utils/` layout instead of migrating to
   the PRD's `app/services/` structure?
