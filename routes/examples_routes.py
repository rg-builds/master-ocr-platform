"""Example gallery endpoints.

Serves the curated examples (document, schema, expected output) that the landing
page and gallery render, plus the sample document files themselves so the demo can
run an extraction against them without the visitor supplying a file.
"""
from __future__ import annotations

import pathlib
from typing import Any

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse

from examples.gallery import DEMO_SAMPLES, gallery_entries

router = APIRouter(tags=["examples"])

SAMPLES_DIR = (pathlib.Path(__file__).parent.parent / "examples" / "samples").resolve()


@router.get(
    "/examples",
    summary="Example gallery",
    description=(
        "Curated examples across document types. Each entry carries the source "
        "document path, the input schema, and the extracted JSON it produces. All "
        "sample data is synthetic."
    ),
)
async def examples() -> dict[str, Any]:
    entries = gallery_entries()
    return {
        "count": len(entries),
        "examples": [
            {
                "id": entry["id"],
                "title": entry["title"],
                "summary": entry["summary"],
                "document_url": f"/examples/{entry['id']}/document",
                "schema": entry["schema"],
                "output": entry["output"],
            }
            for entry in entries
        ],
    }


@router.get(
    "/examples/{example_id}/document",
    summary="Download a sample document",
    response_class=FileResponse,
)
async def example_document(example_id: str) -> FileResponse:
    entry = DEMO_SAMPLES.get(example_id)
    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"No example named '{example_id}'."
        )

    # Resolve and confirm the path stays inside the samples directory. The id is
    # matched against a fixed registry above, so this is belt and braces against
    # a future change that makes the filename caller-influenced.
    filename = pathlib.Path(entry["document"]).name
    path = (SAMPLES_DIR / filename).resolve()
    if not path.is_relative_to(SAMPLES_DIR) or not path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                f"Sample document for '{example_id}' is missing. Run "
                "'python examples/generate_samples.py' to build the samples."
            ),
        )

    return FileResponse(path, media_type="application/pdf", filename=filename)
