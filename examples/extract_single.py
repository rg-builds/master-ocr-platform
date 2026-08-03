"""Extract structured fields from one document via the running API.

Usage:
    python examples/extract_single.py <document_url> [schema.json]

If no schema file is given, examples/schemas/invoice.json is used.
Pass "auto" as the schema argument to let the model design the structure.
"""
import json
import os
import sys
from pathlib import Path

import requests

API_BASE = os.getenv("OCR_API_BASE", "http://127.0.0.1:8000")
DEFAULT_SCHEMA = Path(__file__).parent / "schemas" / "invoice.json"


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 1

    url = sys.argv[1]
    schema_arg = sys.argv[2] if len(sys.argv) > 2 else str(DEFAULT_SCHEMA)

    if schema_arg == "auto":
        schema: dict = {}
    else:
        schema = json.loads(Path(schema_arg).read_text())

    resp = requests.post(
        f"{API_BASE}/api/v1/ocr/extract",
        params={
            "url": url,
            "output_schema": json.dumps(schema),
            "options": json.dumps({"pages": "all"}),
        },
        timeout=180,
    )

    payload = resp.json()
    print(json.dumps(payload, indent=2, ensure_ascii=False))

    if payload.get("status") != "success":
        return 1

    usage = payload.get("usage", {})
    print(
        f"\ntokens: {usage.get('total_tokens', 0)} "
        f"(in {usage.get('input_tokens', 0)} / out {usage.get('output_tokens', 0)})"
        f"  time: {payload.get('processing_time')}s",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
