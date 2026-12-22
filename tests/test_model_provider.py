"""Provider selection, the model allowlist, and the OpenAI call path.

Runs offline: the OpenAI HTTP API is replaced with ``httpx.MockTransport``.
"""
from __future__ import annotations

import base64
import io
import json

import httpx
import pytest
from conftest import AUTH, MINIMAL_PDF
from PIL import Image

import config
from utils.master_ocr_utils import (
    MasterOCR,
    ModelNotAllowed,
    ModelProviderError,
    ModelTimeout,
)


def png_bytes() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (40, 20), "white").save(buffer, format="PNG")
    return buffer.getvalue()


def openai_body(content: str, finish_reason: str = "stop") -> dict:
    return {
        "choices": [{"message": {"content": content}, "finish_reason": finish_reason}],
        "usage": {"prompt_tokens": 120, "completion_tokens": 30, "total_tokens": 150},
    }


@pytest.fixture
def openai_engine(monkeypatch):
    """Build a real OpenAI-provider engine whose HTTP calls go to a handler list."""
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    config.reset_settings_cache()

    def build(handler, **env):
        for name, value in env.items():
            monkeypatch.setenv(name, value)
        config.reset_settings_cache()
        engine = MasterOCR()
        engine.client = httpx.Client(
            base_url="https://api.openai.test/v1",
            headers={"Authorization": "Bearer sk-test"},
            transport=httpx.MockTransport(handler),
        )
        return engine

    return build


class TestSettings:
    def test_defaults_to_openai_luna(self):
        settings = config.load_settings()
        assert settings.provider == "openai"
        assert settings.model_id == "gpt-6-luna"

    def test_bedrock_provider_keeps_legacy_model_variable(self, monkeypatch):
        monkeypatch.setenv("MASTER_OCR_PROVIDER", "bedrock")
        monkeypatch.setenv("BEDROCK_MODEL_ID", "some.bedrock-model")
        settings = config.load_settings()
        assert settings.provider == "bedrock"
        assert settings.model_id == "some.bedrock-model"

    def test_unknown_provider_falls_back_to_openai(self, monkeypatch):
        monkeypatch.setenv("MASTER_OCR_PROVIDER", "nope")
        assert config.load_settings().provider == "openai"

    def test_openai_without_key_fails_clearly(self):
        # conftest pins OPENAI_API_KEY to empty.
        with pytest.raises(RuntimeError, match="OPENAI_API_KEY"):
            MasterOCR()


class TestOpenAICall:
    def test_request_shape_and_parsed_result(self, openai_engine):
        seen = {}

        def handler(request: httpx.Request) -> httpx.Response:
            seen["path"] = request.url.path
            seen["auth"] = request.headers["authorization"]
            seen["body"] = json.loads(request.content)
            return httpx.Response(200, json=openai_body('{"invoice_number": "INV-7"}'))

        engine = openai_engine(handler)
        data, usage = engine.process(
            source=png_bytes(), fields=["invoice_number"], source_type="bytes",
            schema={"invoice_number": {"type": "string"}}, return_usage=True,
        )

        assert data == {"invoice_number": "INV-7"}
        assert usage == {"input_tokens": 120, "output_tokens": 30, "total_tokens": 150}
        assert seen["path"] == "/v1/chat/completions"
        assert seen["auth"] == "Bearer sk-test"
        body = seen["body"]
        assert body["model"] == "gpt-6-luna"
        assert body["response_format"] == {"type": "json_object"}
        assert body["max_completion_tokens"] > 0
        assert "max_tokens" not in body and "temperature" not in body
        image = body["messages"][0]["content"][0]["image_url"]
        assert image["detail"] == "high"
        assert image["url"].startswith("data:image/jpeg;base64,")
        base64.b64decode(image["url"].split(",", 1)[1])  # valid base64

    def test_retries_once_on_rate_limit(self, openai_engine, monkeypatch):
        monkeypatch.setattr("utils.master_ocr_utils.time.sleep", lambda _s: None)
        calls = []

        def handler(request):
            calls.append(1)
            if len(calls) == 1:
                return httpx.Response(429, json={"error": {"code": "rate_limit_exceeded"}})
            return httpx.Response(200, json=openai_body('{"a": 1}'))

        data = openai_engine(handler).process(
            source=png_bytes(), fields=["a"], source_type="bytes", schema={"a": {"type": "number"}},
        )
        assert data == {"a": 1}
        assert len(calls) == 2

    def test_provider_error_is_reported_without_secrets(self, openai_engine):
        def handler(request):
            return httpx.Response(
                401, json={"error": {"code": "invalid_api_key", "message": "Incorrect API key sk-test"}}
            )

        with pytest.raises(ModelProviderError) as exc:
            openai_engine(handler).process(source=png_bytes(), fields=[], source_type="bytes")
        assert "invalid_api_key" in str(exc.value)
        assert "sk-test" not in str(exc.value)

    def test_timeout_maps_to_model_timeout(self, openai_engine):
        def handler(request):
            raise httpx.ReadTimeout("slow", request=request)

        with pytest.raises(ModelTimeout):
            openai_engine(handler).process(source=png_bytes(), fields=[], source_type="bytes")

    def test_empty_output_from_token_limit(self, openai_engine):
        def handler(request):
            return httpx.Response(200, json=openai_body("", finish_reason="length"))

        with pytest.raises(ModelProviderError, match="output tokens"):
            openai_engine(handler).process(source=png_bytes(), fields=[], source_type="bytes")


class TestModelAllowlist:
    def test_unlisted_model_is_rejected_before_any_call(self, openai_engine):
        def handler(request):  # pragma: no cover - must not be reached
            raise AssertionError("model provider was called")

        with pytest.raises(ModelNotAllowed):
            openai_engine(handler).process(
                source=png_bytes(), fields=[], source_type="bytes", model="gpt-6.2-sol"
            )

    def test_listed_model_is_used(self, openai_engine):
        seen = {}

        def handler(request):
            seen["model"] = json.loads(request.content)["model"]
            return httpx.Response(200, json=openai_body("{}"))

        engine = openai_engine(handler, MASTER_OCR_ALLOWED_MODELS="gpt-5.4-mini")
        engine.process(source=png_bytes(), fields=[], source_type="bytes", model="gpt-5.4-mini")
        assert seen["model"] == "gpt-5.4-mini"

    def test_endpoint_returns_422_for_unlisted_model(self, client, stub_engine):
        stub_engine.error = ModelNotAllowed("Model 'x' is not allowed.")
        resp = client.post(
            "/extract",
            files={"file": ("a.pdf", MINIMAL_PDF, "application/pdf")},
            data={"options": json.dumps({"model": "x"})},
            headers=AUTH,
        )
        assert resp.status_code == 422

    def test_endpoint_returns_502_for_provider_error(self, client, stub_engine):
        stub_engine.error = ModelProviderError("The model provider returned HTTP 429 (insufficient_quota).")
        resp = client.post(
            "/extract",
            files={"file": ("a.pdf", MINIMAL_PDF, "application/pdf")},
            headers=AUTH,
        )
        assert resp.status_code == 502
        assert "insufficient_quota" in resp.text


def sized_png(width: int, height: int) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (width, height), "white").save(buffer, format="PNG")
    return buffer.getvalue()


class TestReadingNotices:
    """Small images and the model's own hard-to-read flag become notices."""

    def run(self, openai_engine, content: str, image: bytes):
        engine = openai_engine(lambda _request: httpx.Response(200, json=openai_body(content)))
        notices: list[dict] = []
        data = engine.process(
            source=image, fields=["a"], source_type="bytes",
            schema={"a": {"type": "string"}}, notices=notices,
        )
        return data, notices

    def test_clear_large_image_has_no_notices(self, openai_engine):
        data, notices = self.run(openai_engine, '{"a": "x", "_hard_to_read": false}', sized_png(1200, 1600))
        assert data == {"a": "x"}
        assert notices == []

    def test_small_image_is_flagged(self, openai_engine):
        _data, notices = self.run(openai_engine, '{"a": "x", "_hard_to_read": false}', sized_png(422, 560))
        assert [n["code"] for n in notices] == ["low_resolution"]
        assert "422\u00d7560" in notices[0]["message"]

    def test_model_flag_becomes_notice_and_leaves_the_data(self, openai_engine):
        data, notices = self.run(openai_engine, '{"a": null, "_hard_to_read": true}', sized_png(1200, 1600))
        assert data == {"a": None}
        assert [n["code"] for n in notices] == ["hard_to_read"]

    def test_flag_given_as_string_still_counts(self, openai_engine):
        _data, notices = self.run(openai_engine, '{"a": "x", "_hard_to_read": "true"}', sized_png(1200, 1600))
        assert [n["code"] for n in notices] == ["hard_to_read"]

    def test_flag_is_removed_even_without_a_notices_list(self, openai_engine):
        engine = openai_engine(lambda _r: httpx.Response(200, json=openai_body('{"_hard_to_read": true}')))
        assert engine.process(source=sized_png(422, 560), fields=[], source_type="bytes") == {}

    def test_both_prompts_ask_for_the_flag(self, openai_engine):
        engine = openai_engine(lambda _r: httpx.Response(200, json=openai_body("{}")))
        for prompt in (engine._build_prompt(["a"], {"a": {"type": "string"}}), engine._build_auto_prompt()):
            assert '"_hard_to_read"' in prompt
            assert "rather than a best guess" in prompt
