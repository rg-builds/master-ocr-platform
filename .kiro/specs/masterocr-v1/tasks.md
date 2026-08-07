# Implementation Plan

## Overview

Three phases. Phase 1 brings the existing FastAPI backend to PRD parity: file upload,
schema validation, security controls, IAM-role credentials, and the documented endpoint
surface. Phase 2 builds the Next.js frontend that the PRD's landing page, demo, and gallery
require. Phase 3 wires up nginx, compose, and documentation.

Decisions confirmed: D1 (IAM role chain with optional bearer token), D2 (API key on
`/extract`, open rate-limited demo endpoint), D3 (keep `app.py` + `routes/` + `utils/`).

The extraction engine, Bedrock integration, recursive prompt building, and multi-page PDF
rendering already work and are modified rather than rebuilt.

## Task Dependency Graph

```json
{
  "waves": [
    { "wave": 1, "tasks": ["1"], "dependsOn": [] },
    { "wave": 2, "tasks": ["2", "3", "4", "5"], "dependsOn": ["1"] },
    { "wave": 3, "tasks": ["6"], "dependsOn": ["2", "3", "4", "5"] },
    { "wave": 4, "tasks": ["7", "8"], "dependsOn": ["6"] },
    { "wave": 5, "tasks": ["9"], "dependsOn": ["7", "8"] },
    { "wave": 6, "tasks": ["10"], "dependsOn": ["9"] },
    { "wave": 7, "tasks": ["11", "12"], "dependsOn": ["10"] },
    { "wave": 8, "tasks": ["13"], "dependsOn": ["12"] },
    { "wave": 9, "tasks": ["14"], "dependsOn": ["11", "13"] },
    { "wave": 10, "tasks": ["15"], "dependsOn": ["14"] }
  ]
}
```

Tasks 2, 3, 4, and 5 are independent of each other and all depend only on task 1, so they
can run in parallel. Task 6 integrates them. Task 13 depends on task 12 for the
load-into-demo action.

## Tasks

### Phase 1 — Backend to PRD parity

- [x] 1. Central configuration module
  - Add `config.py` with a Pydantic settings object covering API keys, CORS origins, file
    size caps (API and demo), rate limits, model/fetch timeouts, and max PDF pages
  - Provide defaults so local development runs with no `.env`
  - _Requirements: 7.4, 8.2, 8.3, 8.4, 8.6, 9.2_

- [x] 2. Bedrock credential resolution
  - Make `AWS_BEARER_TOKEN_BEDROCK` optional in `MasterOCR.__init__`; fall through to the
    default boto3 credential chain when unset
  - Fail at startup with a message naming both auth options only when no credentials
    resolve at all
  - Apply connect/read timeouts to the Bedrock client via botocore config
  - _Requirements: 9.1, 9.2, 9.3, 9.4, 8.4_

- [x] 3. Raw bytes input in the extraction engine
  - Add a `bytes` source type to `_load_source` so uploaded files skip the URL fetch path
  - Reuse existing magic-byte MIME resolution for uploaded bytes
  - Enforce the max PDF page count in `_pdf_to_images`
  - _Requirements: 1.1, 1.5, 1.6, 1.7, 8.6_

- [x] 4. Schema validator
  - Add `utils/validation.py` that walks the caller schema against model output, filling
    missing keys with null, dropping unknown keys, and coercing recognized types
  - Collect per-field coercion failures as structured warnings instead of raising
  - Skip validation entirely when the schema is empty (auto mode)
  - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6_

- [x] 5. Security layer
  - Add `utils/security.py` with an API key dependency and an in-process rate limiter
    keyed by client identity
  - Return 401 on missing or invalid keys without invoking the model; never log key values
  - Restrict CORS to configured origins
  - _Requirements: 7.1, 7.2, 7.3, 7.5, 7.6, 8.1_

- [x] 6. `POST /extract` with file upload
  - Add a multipart endpoint accepting either `file` or `url`, plus `output_schema` and
    `options`
  - Reject requests with neither or both inputs as 422; validate the schema before calling
    the model
  - Enforce size cap by streaming, returning 413 before buffering the whole body
  - Return 504 on model timeout
  - Wire through the validator and return `warnings` alongside `data`
  - _Requirements: 1.1, 1.2, 1.3, 1.4, 2.1, 3.7, 8.2, 8.4_

- [x] 7. Examples registry and demo endpoint
  - Add synthetic sample documents and matching schemas under `examples/`
  - Add `GET /examples` returning gallery entries (document reference, schema, expected
    output)
  - Add the unauthenticated demo extraction endpoint with the stricter size cap and rate
    limit
  - _Requirements: 2.2, 5.3, 5.5, 6.1, 6.2, 6.4, 7.3, 8.3_

- [x] 8. Preserve legacy routes and logging
  - Keep `/api/v1/ocr/extract` and `/api/v1/ocr/batch` behavior unchanged
  - Extend request logging with token usage; confirm document contents and extracted values
    are never logged
  - _Requirements: 2.5, 8.7_

- [x] 9. Backend test suite
  - Create `tests/` covering validation, coercion, MIME resolution, page parsing, and
    prompt rendering
  - Cover upload rejection paths, auth, and rate limiting with a stubbed engine
  - Ensure the suite needs no network or AWS credentials
  - _Requirements: 12.1, 12.2, 12.3, 12.4_

### Phase 2 — Frontend

- [ ] 10. Scaffold the Next.js app with Tailwind under `frontend/`
  - _Requirements: 4.7_

- [ ] 11. Landing page: hero, document type cards, how it works, differentiators, worked
      example, closing CTA
  - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 4.7_

- [ ] 12. Demo page: three panels, upload and sample picker, Monaco schema editor with
      inline JSON validation, loading state, formatted output, copy and download
  - _Requirements: 5.1, 5.2, 5.3, 5.4, 5.5, 5.6, 5.7, 5.8, 5.9, 5.10_

- [ ] 13. Example gallery with one-action load into the demo
  - _Requirements: 6.1, 6.2, 6.3_

### Phase 3 — Infrastructure and documentation

- [ ] 14. Nginx config and `docker-compose.yml` serving frontend and API on one origin,
      with body size and proxy timeouts aligned to app limits
  - _Requirements: 10.1, 10.2, 10.3, 10.5_

- [ ] 15. README rewrite plus deployment guide covering EC2, IAM role, compose, and ngrok
  - _Requirements: 10.4, 11.1, 11.2, 11.3, 11.4_

## Notes

- The synchronous `/api/v1/ocr/batch` endpoint stays functional but is not promoted to a
  documented v1 feature; async batch is deferred per PRD section 15.
- Requirement 3.5 introduces a `warnings` field on the extract response. This is additive,
  so legacy route responses are unaffected.
- The rate limiter in task 5 is in-process, which is sufficient for a single-instance EC2
  deployment. Multi-instance deployment would need a shared store; out of scope for v1.
- Sample documents in task 7 must be synthetic. No real PAN, Aadhaar, or passport data.
- `pyproject.toml` already points `testpaths` at `tests/`, and the README already documents
  a suite that does not exist. Task 9 makes that claim true.
