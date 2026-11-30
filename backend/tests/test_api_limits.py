"""Les tailles maximales acceptees par l'API (audit du 24 novembre 2026, point 33)."""

from __future__ import annotations

import asyncio
import copy
import json

import pytest
from fastapi.testclient import TestClient

from backend.app.body_limit import BodySizeLimit
from backend.app.examples import examples, study_file
from backend.app.exchange.limits import LONG_TEXT, MAX_BODY_BYTES, SHORT_TEXT
from backend.app.main import app

client = TestClient(app)


@pytest.fixture(scope="module")
def study():
    return client.get("/examples/noisy_champ").json()


@pytest.mark.parametrize("example", list(examples().values()), ids=lambda e: e.code)
def test_every_example_fits_the_limits(example):
    """Aucune donnee existante n'est refusee par les limites."""
    assert len(study_file(example).model_dump_json().encode()) < MAX_BODY_BYTES / 5


def test_long_title_is_refused(study):
    too_long = copy.deepcopy(study)
    too_long["title"] = "x" * (SHORT_TEXT + 1)
    assert client.post("/compute", json=too_long).status_code == 422


def test_long_source_is_refused_and_limit_is_accepted(study):
    identifier = next(iter(study["inputs"]["values"]))
    at_limit = copy.deepcopy(study)
    at_limit["inputs"]["values"][identifier]["source"] = "s" * LONG_TEXT
    assert client.post("/compute", json=at_limit).status_code == 200
    too_long = copy.deepcopy(study)
    too_long["inputs"]["values"][identifier]["source"] = "s" * (LONG_TEXT + 1)
    assert client.post("/compute", json=too_long).status_code == 422


def test_oversized_body_is_refused_before_reading():
    response = client.post(
        "/compute",
        content=b"x" * (MAX_BODY_BYTES + 1),
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 413


def _chunks(content: bytes, size: int = 64_000):
    for start in range(0, len(content), size):
        yield content[start : start + size]


def test_oversized_body_without_announced_size_is_refused():
    """Envoi par morceaux, sans Content-Length (revue de securite du 30 novembre 2026)."""
    response = client.post(
        "/compute",
        content=_chunks(b"x" * (MAX_BODY_BYTES + 1)),
        headers={"Content-Type": "application/json"},
    )
    assert "content-length" not in response.request.headers
    assert response.status_code == 413


def test_body_sent_in_chunks_is_still_computed(study):
    content = json.dumps(study).encode()
    response = client.post(
        "/compute", content=_chunks(content, 1000), headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 200
    assert response.json() == client.post("/compute", json=study).json()


@pytest.mark.parametrize("extra, refused", [(0, False), (1, True)])
def test_limit_counts_every_chunk_received(extra, refused):
    """Message par message, comme les transmet un serveur (et le Worker Cloudflare)."""
    total = MAX_BODY_BYTES + extra
    messages = [
        {"type": "http.request", "body": b"x" * (total // 2), "more_body": True},
        {"type": "http.request", "body": b"x" * (total - total // 2), "more_body": True},
        {"type": "http.request", "body": b"", "more_body": False},
    ]
    sent, seen = [], []

    async def inner(scope, receive, send):
        seen.append(len((await receive())["body"]))

    async def receive():
        return messages.pop(0)

    async def send(message):
        sent.append(message)

    asyncio.run(BodySizeLimit(inner)({"type": "http", "headers": []}, receive, send))
    if refused:
        assert seen == [] and sent[0]["status"] == 413
    else:
        assert seen == [total] and sent == []
