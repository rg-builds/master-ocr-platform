"""Example gallery, demo metadata, health, and the legacy route surface."""
from __future__ import annotations

import json

from conftest import AUTH

from examples.gallery import GALLERY
from utils.validation import validate_output, validate_schema

REQUIRED_TYPES = {
    "invoice",
    "resume",
    "pan",
    "passport",
    "gst_invoice",
    "bank_statement",
    "insurance_claim",
    "medical_report",
}


class TestGalleryContent:
    def test_all_required_document_types_are_present(self):
        assert REQUIRED_TYPES.issubset({entry["id"] for entry in GALLERY})

    def test_at_least_eight_examples(self):
        assert len(GALLERY) >= 8

    def test_every_entry_is_complete(self):
        for entry in GALLERY:
            assert entry["title"]
            assert entry["summary"]
            assert entry["document"]
            assert entry["schema"]
            assert entry["output"]

    def test_every_schema_is_structurally_valid(self):
        for entry in GALLERY:
            validate_schema(entry["schema"])

    def test_every_documented_output_matches_its_own_schema(self):
        """The published output must be what the validator would actually return.

        Guards against the gallery drifting into showing output the API could
        never produce for the given schema.
        """
        for entry in GALLERY:
            data, warnings = validate_output(entry["output"], entry["schema"])
            assert warnings == [], f"{entry['id']} has warnings: {warnings}"
            assert data == entry["output"], f"{entry['id']} output does not round-trip"


class TestExamplesEndpoint:
    def test_examples_are_listed(self, client):
        body = client.get("/examples").json()
        assert body["count"] >= 8
        assert len(body["examples"]) == body["count"]

    def test_each_entry_exposes_a_document_url(self, client):
        for entry in client.get("/examples").json()["examples"]:
            assert entry["document_url"] == f"/examples/{entry['id']}/document"

    def test_sample_documents_are_downloadable(self, client):
        for entry in client.get("/examples").json()["examples"]:
            resp = client.get(entry["document_url"])
            assert resp.status_code == 200, entry["id"]
            assert resp.headers["content-type"] == "application/pdf"
            assert resp.content.startswith(b"%PDF")

    def test_unknown_example_is_a_404(self, client):
        assert client.get("/examples/nope/document").status_code == 404


class TestDemoInfo:
    def test_demo_metadata_describes_the_public_surface(self, client):
        body = client.get("/demo").json()
        assert body["endpoint"] == "/demo/extract"
        assert body["authentication"] == "none"
        assert body["limits"]["max_upload_bytes"] == 64 * 1024
        assert body["limits"]["max_pdf_pages"] == 2
        assert body["default_schema"]

    def test_default_schema_is_valid(self, client):
        validate_schema(client.get("/demo").json()["default_schema"])


class TestHealth:
    def test_health_reports_ok(self, client):
        body = client.get("/health").json()
        assert body["status"] == "ok"
        assert body["version"]


class TestLegacyRoutes:
    def test_legacy_extract_still_works(self, client, stub_engine):
        stub_engine.result = {"invoice_number": "LEGACY-1"}
        resp = client.post(
            "/api/v1/ocr/extract",
            params={
                "url": "https://example.com/a.pdf",
                "output_schema": json.dumps({"invoice_number": {"type": "string"}}),
                "options": json.dumps({"pages": "all"}),
            },
            headers=AUTH,
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "success"
        assert body["data"] == {"invoice_number": "LEGACY-1"}
        # The legacy response shape has no warnings field.
        assert "warnings" not in body

    def test_legacy_extract_requires_api_key(self, client, stub_engine):
        # Legacy routes spend model tokens, so they are not public.
        resp = client.post(
            "/api/v1/ocr/extract",
            params={"url": "https://example.com/a.pdf", "output_schema": "{}"},
        )
        assert resp.status_code == 401
        assert not stub_engine.calls

    def test_legacy_batch_requires_api_key(self, client, stub_engine):
        resp = client.post(
            "/api/v1/ocr/batch",
            json={"urls": ["https://example.com/a.pdf"], "output_schema": {}},
        )
        assert resp.status_code == 401
        assert not stub_engine.calls

    def test_legacy_batch_still_works(self, client, stub_engine):
        stub_engine.result = {"invoice_number": "B-1"}
        resp = client.post(
            "/api/v1/ocr/batch",
            json={
                "urls": ["https://example.com/a.pdf", "https://example.com/b.pdf"],
                "output_schema": {"invoice_number": {"type": "string"}},
            },
            headers=AUTH,
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["count"] == 2
        assert all(item["status"] == "success" for item in body["results"])
        assert body["usage"]["total_tokens"] == 30


class TestOpenApi:
    def test_schema_generates(self, client):
        spec = client.get("/openapi.json").json()
        assert spec["info"]["title"] == "Accountimate API"

    def test_documented_endpoints_are_present(self, client):
        paths = client.get("/openapi.json").json()["paths"]
        for path in ("/extract", "/demo/extract", "/demo", "/examples", "/health"):
            assert path in paths

    def test_extract_is_documented_as_multipart(self, client):
        spec = client.get("/openapi.json").json()
        content = spec["paths"]["/extract"]["post"]["requestBody"]["content"]
        assert "multipart/form-data" in content
