"""API key authentication and rate limiting."""
from __future__ import annotations

import json

from conftest import AUTH, MINIMAL_PDF

from utils.security import RateLimiter

FILES = {"file": ("a.pdf", MINIMAL_PDF, "application/pdf")}
FORM = {"output_schema": json.dumps({"n": {"type": "string"}})}


class TestApiKeyAuth:
    def test_valid_key_is_accepted(self, client, stub_engine):
        resp = client.post("/extract", files=FILES, data=FORM, headers=AUTH)
        assert resp.status_code == 200

    def test_second_configured_key_also_works(self, client, stub_engine):
        resp = client.post(
            "/extract", files=FILES, data=FORM, headers={"X-API-Key": "test-key-secondary"}
        )
        assert resp.status_code == 200

    def test_missing_key_is_rejected(self, client, stub_engine):
        resp = client.post("/extract", files=FILES, data=FORM)
        assert resp.status_code == 401
        assert resp.json()["code"] == "Unauthorized"
        assert stub_engine.calls == []

    def test_invalid_key_is_rejected(self, client, stub_engine):
        resp = client.post("/extract", files=FILES, data=FORM, headers={"X-API-Key": "wrong"})
        assert resp.status_code == 401
        assert stub_engine.calls == []

    def test_rejection_response_does_not_echo_the_submitted_key(self, client, stub_engine):
        secret = "super-secret-guess"
        resp = client.post("/extract", files=FILES, data=FORM, headers={"X-API-Key": secret})
        assert secret not in resp.text

    def test_auth_failure_is_not_logged_with_the_key_value(self, client, stub_engine, caplog):
        secret = "another-secret-guess"
        with caplog.at_level("WARNING"):
            client.post("/extract", files=FILES, data=FORM, headers={"X-API-Key": secret})
        assert secret not in caplog.text

    def test_demo_endpoint_needs_no_key(self, client, stub_engine):
        resp = client.post("/demo/extract", files=FILES, data=FORM)
        assert resp.status_code == 200

    def test_public_endpoints_need_no_key(self, client):
        assert client.get("/health").status_code == 200
        assert client.get("/examples").status_code == 200
        assert client.get("/demo").status_code == 200


class TestDemoRateLimit:
    def test_demo_blocks_after_the_configured_number_of_requests(self, client, stub_engine):
        # conftest sets the demo limit to 3 per window.
        for _ in range(3):
            assert client.post("/demo/extract", files=FILES, data=FORM).status_code == 200

        blocked = client.post("/demo/extract", files=FILES, data=FORM)
        assert blocked.status_code == 429
        assert blocked.json()["code"] == "RateLimited"
        assert "Retry-After" in blocked.headers

    def test_authenticated_api_is_not_bound_by_the_demo_limit(self, client, stub_engine):
        for _ in range(3):
            client.post("/demo/extract", files=FILES, data=FORM)
        assert client.post("/demo/extract", files=FILES, data=FORM).status_code == 429
        # The API limit is 1000 in tests, so this must still succeed.
        assert client.post("/extract", files=FILES, data=FORM, headers=AUTH).status_code == 200


class TestRateLimiterUnit:
    def test_requests_under_the_limit_are_allowed(self):
        limiter = RateLimiter(limit=3, window_seconds=60)
        assert [limiter.check("k")[0] for _ in range(3)] == [True, True, True]

    def test_the_next_request_is_denied_with_a_retry_hint(self):
        limiter = RateLimiter(limit=2, window_seconds=60)
        limiter.check("k")
        limiter.check("k")
        allowed, retry_after = limiter.check("k")
        assert allowed is False
        assert 0 < retry_after <= 60

    def test_identities_are_tracked_separately(self):
        limiter = RateLimiter(limit=1, window_seconds=60)
        assert limiter.check("a")[0] is True
        assert limiter.check("b")[0] is True
        assert limiter.check("a")[0] is False

    def test_window_expiry_resets_the_counter(self):
        limiter = RateLimiter(limit=1, window_seconds=0)
        assert limiter.check("k")[0] is True
        assert limiter.check("k")[0] is True

    def test_reset_clears_all_counters(self):
        limiter = RateLimiter(limit=1, window_seconds=60)
        limiter.check("k")
        limiter.reset()
        assert limiter.check("k")[0] is True


class TestCors:
    def test_configured_origin_is_allowed(self, client):
        resp = client.get("/health", headers={"Origin": "http://localhost:3000"})
        assert resp.headers.get("access-control-allow-origin") == "http://localhost:3000"

    def test_unconfigured_origin_gets_no_allow_header(self, client):
        resp = client.get("/health", headers={"Origin": "https://evil.test"})
        assert "access-control-allow-origin" not in resp.headers
