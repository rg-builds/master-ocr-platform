"""POST /extract and POST /demo/extract."""
from __future__ import annotations

import json

from conftest import AUTH, MINIMAL_PDF

from utils.master_ocr_utils import ModelTimeout, PageLimitExceeded, SourceFetchError

SCHEMA = {"invoice_number": {"description": "Bill number", "type": "string"}}


def post_extract(client, *, files=None, data=None, headers=AUTH, path="/extract"):
    payload = {"output_schema": json.dumps(SCHEMA), "options": json.dumps({"pages": "all"})}
    if data:
        payload.update(data)
    return client.post(path, files=files, data=payload, headers=headers)


class TestFileUpload:
    def test_uploaded_pdf_is_extracted(self, client, stub_engine):
        stub_engine.result = {"invoice_number": "INV-1"}
        resp = post_extract(
            client, files={"file": ("invoice.pdf", MINIMAL_PDF, "application/pdf")}
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "success"
        assert body["source_type"] == "upload"
        assert body["data"] == {"invoice_number": "INV-1"}
        assert body["usage"]["total_tokens"] == 15
        assert "processing_time" in body

    def test_upload_reaches_the_engine_as_raw_bytes(self, client, stub_engine):
        post_extract(client, files={"file": ("a.pdf", MINIMAL_PDF, "application/pdf")})
        call = stub_engine.last_call
        assert call["source_type"] == "bytes"
        assert call["source"] == MINIMAL_PDF
        assert call["mime"] == "application/pdf"

    def test_image_upload_is_accepted(self, client, stub_engine):
        stub_engine.result = {"invoice_number": "IMG-1"}
        resp = post_extract(client, files={"file": ("scan.png", b"\x89PNG\r\n\x1a\n", "image/png")})
        assert resp.status_code == 200
        assert resp.json()["data"]["invoice_number"] == "IMG-1"

    def test_page_option_is_forwarded(self, client, stub_engine):
        post_extract(
            client,
            files={"file": ("a.pdf", MINIMAL_PDF, "application/pdf")},
            data={"options": json.dumps({"pages": "1-3"})},
        )
        assert stub_engine.last_call["pages"] == "1-3"

    def test_empty_file_is_rejected(self, client, stub_engine):
        resp = post_extract(client, files={"file": ("empty.pdf", b"", "application/pdf")})
        assert resp.status_code == 422
        assert "empty" in resp.json()["message"].lower()


class TestUrlInput:
    def test_url_input_still_works(self, client, stub_engine):
        stub_engine.result = {"invoice_number": "URL-1"}
        resp = post_extract(client, data={"url": "https://example.com/invoice.pdf"})
        assert resp.status_code == 200
        assert resp.json()["source_type"] == "document_url"
        assert stub_engine.last_call["source_type"] == "document_url"

    def test_non_pdf_url_is_treated_as_an_image(self, client, stub_engine):
        post_extract(client, data={"url": "https://example.com/scan.jpg"})
        assert stub_engine.last_call["source_type"] == "image_url"


class TestInputValidation:
    def test_neither_file_nor_url_is_rejected(self, client, stub_engine):
        resp = post_extract(client)
        assert resp.status_code == 422
        assert "either" in resp.json()["message"].lower()
        assert stub_engine.calls == []

    def test_both_file_and_url_is_rejected(self, client, stub_engine):
        resp = post_extract(
            client,
            files={"file": ("a.pdf", MINIMAL_PDF, "application/pdf")},
            data={"url": "https://example.com/a.pdf"},
        )
        assert resp.status_code == 422
        assert "not both" in resp.json()["message"].lower()
        assert stub_engine.calls == []

    def test_malformed_schema_json_is_rejected_without_calling_the_model(self, client, stub_engine):
        resp = post_extract(
            client,
            files={"file": ("a.pdf", MINIMAL_PDF, "application/pdf")},
            data={"output_schema": "{not json"},
        )
        assert resp.status_code == 422
        assert "not valid JSON" in resp.json()["message"]
        assert stub_engine.calls == []

    def test_structurally_invalid_schema_is_rejected(self, client, stub_engine):
        resp = post_extract(
            client,
            files={"file": ("a.pdf", MINIMAL_PDF, "application/pdf")},
            data={"output_schema": json.dumps({"mode": {"type": "enum"}})},
        )
        assert resp.status_code == 422
        assert stub_engine.calls == []

    def test_schema_that_is_not_an_object_is_rejected(self, client, stub_engine):
        resp = post_extract(
            client,
            files={"file": ("a.pdf", MINIMAL_PDF, "application/pdf")},
            data={"output_schema": json.dumps(["a", "b"])},
        )
        assert resp.status_code == 422
        assert stub_engine.calls == []

    def test_malformed_options_json_is_rejected(self, client, stub_engine):
        resp = post_extract(
            client,
            files={"file": ("a.pdf", MINIMAL_PDF, "application/pdf")},
            data={"options": "{oops"},
        )
        assert resp.status_code == 422
        assert stub_engine.calls == []


class TestSizeLimits:
    def test_oversized_upload_is_rejected(self, client, stub_engine):
        # Configured cap in conftest is 1 MB for the authenticated API.
        oversized = b"%PDF-1.4" + b"x" * (2 * 1024 * 1024)
        resp = post_extract(client, files={"file": ("big.pdf", oversized, "application/pdf")})
        assert resp.status_code == 413
        assert stub_engine.calls == []

    def test_demo_cap_is_stricter_than_the_api_cap(self, client, stub_engine):
        # 128 KB passes the 1 MB API cap but exceeds the 64 KB demo cap.
        payload = b"%PDF-1.4" + b"x" * (128 * 1024)
        files = {"file": ("mid.pdf", payload, "application/pdf")}

        demo = post_extract(client, files=files, headers={}, path="/demo/extract")
        assert demo.status_code == 413

        api = post_extract(client, files=files)
        assert api.status_code == 200


class TestAutoMode:
    def test_empty_schema_returns_model_structure_untouched(self, client, stub_engine):
        stub_engine.result = {"model_chosen_key": {"nested": [1, 2]}}
        resp = post_extract(
            client,
            files={"file": ("a.pdf", MINIMAL_PDF, "application/pdf")},
            data={"output_schema": "{}"},
        )
        assert resp.status_code == 200
        assert resp.json()["data"] == {"model_chosen_key": {"nested": [1, 2]}}


class TestValidationWiring:
    def test_missing_field_is_nulled_in_the_response(self, client, stub_engine):
        stub_engine.result = {}
        resp = post_extract(client, files={"file": ("a.pdf", MINIMAL_PDF, "application/pdf")})
        assert resp.json()["data"] == {"invoice_number": None}

    def test_coercion_failure_surfaces_as_a_warning(self, client, stub_engine):
        stub_engine.result = {"amount": "not a number"}
        resp = post_extract(
            client,
            files={"file": ("a.pdf", MINIMAL_PDF, "application/pdf")},
            data={"output_schema": json.dumps({"amount": {"type": "number"}})},
        )
        body = resp.json()
        assert body["data"]["amount"] == "not a number"
        assert body["warnings"][0]["field"] == "amount"
        assert body["warnings"][0]["expected"] == "number"

    def test_clean_extraction_reports_no_warnings(self, client, stub_engine):
        stub_engine.result = {"invoice_number": "INV-9"}
        assert post_extract(
            client, files={"file": ("a.pdf", MINIMAL_PDF, "application/pdf")}
        ).json()["warnings"] == []


class TestEngineFailureMapping:
    def test_model_timeout_becomes_504(self, client, stub_engine):
        stub_engine.error = ModelTimeout("model took too long")
        resp = post_extract(client, files={"file": ("a.pdf", MINIMAL_PDF, "application/pdf")})
        assert resp.status_code == 504
        assert resp.json()["code"] == "ModelTimeout"

    def test_source_fetch_failure_becomes_502(self, client, stub_engine):
        stub_engine.error = SourceFetchError("could not fetch")
        resp = post_extract(client, data={"url": "https://example.com/a.pdf"})
        assert resp.status_code == 502
        assert resp.json()["code"] == "SourceFetchError"

    def test_page_limit_becomes_422(self, client, stub_engine):
        stub_engine.error = PageLimitExceeded("too many pages, the limit is 10")
        resp = post_extract(client, files={"file": ("a.pdf", MINIMAL_PDF, "application/pdf")})
        assert resp.status_code == 422
        assert "limit is 10" in resp.json()["message"]

    def test_unexpected_error_becomes_500_without_leaking_details(self, client, stub_engine):
        stub_engine.error = RuntimeError("secret internal detail")
        resp = post_extract(client, files={"file": ("a.pdf", MINIMAL_PDF, "application/pdf")})
        assert resp.status_code == 500
        assert "secret internal detail" not in resp.text


class TestPageLimitsPerSurface:
    def test_demo_requests_carry_the_lower_page_cap(self, client, stub_engine):
        post_extract(
            client,
            files={"file": ("a.pdf", MINIMAL_PDF, "application/pdf")},
            headers={},
            path="/demo/extract",
        )
        assert stub_engine.last_call["max_pages"] == 2

    def test_api_requests_carry_the_higher_page_cap(self, client, stub_engine):
        post_extract(client, files={"file": ("a.pdf", MINIMAL_PDF, "application/pdf")})
        assert stub_engine.last_call["max_pages"] == 10


class TestNotices:
    def test_notices_reach_the_response(self, client, stub_engine):
        stub_engine.result = {"invoice_number": None}
        stub_engine.notices = [{"code": "hard_to_read", "message": "Too blurry."}]
        resp = post_extract(client, path="/demo/extract", headers={},
                            files={"file": ("a.pdf", MINIMAL_PDF, "application/pdf")})
        assert resp.status_code == 200
        assert resp.json()["notices"] == [{"code": "hard_to_read", "message": "Too blurry."}]

    def test_no_notices_is_an_empty_list(self, client, stub_engine):
        resp = post_extract(client, files={"file": ("a.pdf", MINIMAL_PDF, "application/pdf")})
        assert resp.json()["notices"] == []
