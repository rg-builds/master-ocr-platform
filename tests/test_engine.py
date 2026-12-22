"""Engine internals that do not need AWS: MIME, pages, URL normalization, prompts.

``MasterOCR.__init__`` resolves AWS credentials, so these tests build a bare
instance with ``__new__`` and exercise the pure methods directly.
"""
from __future__ import annotations

import io

import fitz
import pytest

from utils.master_ocr_utils import MasterOCR, PageLimitExceeded


@pytest.fixture
def engine() -> MasterOCR:
    """A MasterOCR with no __init__ run, so no credentials are touched."""
    return MasterOCR.__new__(MasterOCR)


def make_pdf(pages: int) -> bytes:
    pdf = fitz.open()
    for i in range(pages):
        page = pdf.new_page(width=200, height=200)
        page.insert_text((20, 40), f"page {i + 1}")
    buffer = io.BytesIO()
    pdf.save(buffer)
    pdf.close()
    return buffer.getvalue()


class TestMimeResolution:
    def test_magic_bytes_beat_a_wrong_header(self):
        # Object stores routinely serve PDFs as image/*; the bytes must win.
        mime = MasterOCR._resolve_mime("image/*", "https://x.test/doc", b"%PDF-1.7 rest")
        assert mime == "application/pdf"

    def test_magic_bytes_beat_a_wrong_extension(self):
        mime = MasterOCR._resolve_mime("", "https://x.test/thing.png", b"%PDF-1.4")
        assert mime == "application/pdf"

    def test_url_extension_used_when_bytes_are_inconclusive(self):
        mime = MasterOCR._resolve_mime("", "https://x.test/doc.pdf?sig=abc", b"\x00\x01")
        assert mime == "application/pdf"

    def test_concrete_image_header_is_honoured(self):
        assert MasterOCR._resolve_mime("image/png", "https://x.test/a", b"\x89PNG") == "image/png"

    def test_wildcard_image_header_falls_back_to_jpeg(self):
        assert MasterOCR._resolve_mime("image/*", "https://x.test/a", b"\xff\xd8") == "image/jpeg"

    def test_charset_suffix_is_stripped(self):
        mime = MasterOCR._resolve_mime("image/png; charset=binary", "https://x.test/a", b"\x89")
        assert mime == "image/png"


class TestPageParsing:
    @pytest.mark.parametrize(
        ("spec", "total", "expected"),
        [
            ("all", 3, [0, 1, 2]),
            ("", 2, [0, 1]),
            ("2", 5, [1]),
            ("1-3", 5, [0, 1, 2]),
            ("1-99", 3, [0, 1, 2]),      # clamped to the document
            ("0-2", 5, [0, 1]),          # start clamped to page 1
            ("9", 3, []),                # out of range
        ],
    )
    def test_page_specs(self, engine, spec, total, expected):
        assert engine._parse_pages(spec, total) == expected


class TestUrlNormalization:
    @pytest.mark.parametrize(
        "url",
        [
            "https://drive.google.com/file/d/ABC123xyz_-/view?usp=sharing",
            "https://drive.google.com/open?id=ABC123xyz_-",
            "https://drive.google.com/uc?export=download&id=ABC123xyz_-",
        ],
    )
    def test_drive_links_become_direct_downloads(self, url):
        out = MasterOCR._normalize_url(url)
        assert "uc?export=download" in out
        assert "id=ABC123xyz_-" in out

    def test_other_urls_are_untouched(self):
        url = "https://example.com/invoice.pdf?token=1"
        assert MasterOCR._normalize_url(url) == url

    def test_drive_url_without_an_id_is_untouched(self):
        url = "https://drive.google.com/drive/my-drive"
        assert MasterOCR._normalize_url(url) == url


class TestPdfRendering:
    def test_pages_render_to_base64_jpegs(self, engine):
        images = engine._pdf_to_images(make_pdf(3), "all")
        assert len(images) == 3
        assert all(isinstance(i, str) and i for i in images)

    def test_page_range_limits_what_is_rendered(self, engine):
        assert len(engine._pdf_to_images(make_pdf(5), "2-3")) == 2

    def test_page_cap_rejects_an_oversized_selection(self, engine):
        with pytest.raises(PageLimitExceeded, match="limit is 2"):
            engine._pdf_to_images(make_pdf(5), "all", max_pages=2)

    def test_page_cap_applies_to_selection_not_document_length(self, engine):
        # A long document is fine as long as the caller narrows the range.
        assert len(engine._pdf_to_images(make_pdf(50), "1-2", max_pages=2)) == 2

    def test_cap_of_none_means_unlimited(self, engine):
        assert len(engine._pdf_to_images(make_pdf(4), "all", max_pages=None)) == 4


class TestSourceLoading:
    def test_bytes_source_detects_pdf_from_magic_bytes(self, engine):
        raw, mime = engine._load_source(b"%PDF-1.4 body", "bytes", "application/octet-stream")
        assert mime == "application/pdf"
        assert raw == b"%PDF-1.4 body"

    def test_bytes_source_honours_an_image_hint(self, engine):
        raw, mime = engine._load_source(b"\x89PNG\r\n", "bytes", "image/png")
        assert mime == "image/png"

    def test_bytes_source_rejects_a_non_bytes_payload(self, engine):
        with pytest.raises(ValueError, match="must be bytes"):
            engine._load_source("not bytes", "bytes", None)

    def test_unknown_source_type_is_rejected(self, engine):
        with pytest.raises(ValueError, match="source_type must be"):
            engine._load_source("x", "telepathy", None)


class TestPromptBuilding:
    def test_empty_schema_uses_the_auto_prompt(self, engine):
        prompt = engine._build_prompt([], {})
        assert "YOU decide the structure" in prompt
        assert "snake_case" in prompt

    def test_auto_prompt_always_asks_for_document_type(self, engine):
        prompt = engine._build_prompt([], {})
        assert '"document_type"' in prompt
        assert '"text_found": false' in prompt

    def test_field_descriptions_and_types_appear(self, engine):
        schema = {"invoice_number": {"description": "Unique bill number", "type": "string"}}
        prompt = engine._build_prompt(["invoice_number"], schema)
        assert "invoice_number" in prompt
        assert "Unique bill number" in prompt
        assert "type: string" in prompt

    def test_enum_values_are_listed(self, engine):
        schema = {"mode": {"type": "enum", "values": ["cash", "upi"]}}
        prompt = engine._build_prompt(["mode"], schema)
        assert "one of: cash, upi" in prompt

    def test_skeleton_mirrors_nested_shape(self, engine):
        schema = {
            "vendor": {"type": "object", "properties": {"name": {"type": "string"}}},
            "items": {
                "type": "array",
                "items": {"type": "object", "properties": {"qty": {"type": "integer"}}},
            },
        }
        prompt = engine._build_prompt(["vendor", "items"], schema)
        assert '"vendor"' in prompt
        assert '"name": null' in prompt
        assert '"qty": null' in prompt
        # The array skeleton should show a bracketed example object.
        assert "[" in prompt and "]" in prompt

    def test_prompt_forbids_markdown_fences(self, engine):
        prompt = engine._build_prompt(["a"], {"a": {"type": "string"}})
        assert "no code fences" in prompt or "no markdown" in prompt
