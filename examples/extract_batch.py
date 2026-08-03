"""Apply one schema across many documents and write the results to CSV.

Usage:
    python examples/extract_batch.py urls.txt [schema.json] [out.csv]

urls.txt holds one document URL per line; blank lines and lines starting with
"#" are skipped.
"""
import csv
import json
import os
import sys
from pathlib import Path

import requests

API_BASE = os.getenv("OCR_API_BASE", "http://127.0.0.1:8000")
DEFAULT_SCHEMA = Path(__file__).parent / "schemas" / "invoice.json"


def flatten(value):
    """Collapse nested values into something a CSV cell can hold."""
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return value


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 1

    urls = [
        line.strip()
        for line in Path(sys.argv[1]).read_text().splitlines()
        if line.strip() and not line.startswith("#")
    ]
    schema_path = sys.argv[2] if len(sys.argv) > 2 else str(DEFAULT_SCHEMA)
    out_path = sys.argv[3] if len(sys.argv) > 3 else "batch_results.csv"
    schema = json.loads(Path(schema_path).read_text())

    print(f"submitting {len(urls)} document(s) to {API_BASE}", file=sys.stderr)
    resp = requests.post(
        f"{API_BASE}/api/v1/ocr/batch",
        json={"urls": urls, "output_schema": schema, "options": {"pages": "all"}},
        timeout=1800,
    )
    payload = resp.json()

    if payload.get("status") != "success":
        print(json.dumps(payload, indent=2), file=sys.stderr)
        return 1

    results = payload["results"]
    columns = ["source", "status", *schema.keys(), "error"]

    with open(out_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        for item in results:
            row = {"source": item["source"], "status": item["status"]}
            if item["status"] == "success":
                row.update({k: flatten(v) for k, v in (item.get("data") or {}).items()})
            else:
                row["error"] = f"{item.get('code')}: {item.get('message')}"
            writer.writerow(row)

    ok = sum(1 for item in results if item["status"] == "success")
    usage = payload.get("usage", {})
    print(
        f"{ok}/{len(results)} succeeded -> {out_path}  "
        f"tokens: {usage.get('total_tokens', 0)}  time: {payload.get('processing_time')}s",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
