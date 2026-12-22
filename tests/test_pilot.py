"""Pilot application endpoint."""
from __future__ import annotations

import json

import pytest

from routes.pilot_routes import reset_pilot_limiter

VALID = {
    "name": "Asha Mehta",
    "firm": "Mehta & Co, Chartered Accountants",
    "city": "Pune",
    "phone": "+91 98765 43210",
    "clients": "21-50",
    "software": "TallyPrime",
}


@pytest.fixture(autouse=True)
def _isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("MASTER_OCR_DATA_DIR", str(tmp_path))
    reset_pilot_limiter()
    yield
    reset_pilot_limiter()


def _stored(tmp_path):
    path = tmp_path / "pilot_requests.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines()]


def test_pilot_request_is_stored(client, tmp_path):
    response = client.post("/pilot-requests", json={**VALID, "ref": "li-pune"})
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "received" and body["id"]

    [record] = _stored(tmp_path)
    assert record["firm"] == VALID["firm"]
    assert record["phone"] == "919876543210"
    assert record["ref"] == "li-pune"
    assert record["id"] == body["id"]
    assert "website" not in record


def test_pilot_honeypot_is_not_stored(client, tmp_path):
    response = client.post("/pilot-requests", json={**VALID, "website": "http://spam.example"})
    assert response.status_code == 201
    assert _stored(tmp_path) == []


@pytest.mark.parametrize(
    "override",
    [{"phone": "12345"}, {"clients": "lots"}, {"software": "Excel"}, {"name": ""},
     {"email": "not-an-email"}],
)
def test_pilot_rejects_bad_input(client, tmp_path, override):
    response = client.post("/pilot-requests", json={**VALID, **override})
    assert response.status_code == 422
    assert _stored(tmp_path) == []


def test_pilot_is_rate_limited(client):
    for _ in range(5):
        assert client.post("/pilot-requests", json=VALID).status_code == 201
    limited = client.post("/pilot-requests", json=VALID)
    assert limited.status_code == 429
    assert "Retry-After" in limited.headers
