"""L'autorisation CORS de l'API (audit du 24 novembre 2026, point 30).

Par defaut, aucune adresse etrangere n'est autorisee : la page appelle l'API par le relais
`/api`, a la meme adresse. `ALLOWED_ORIGINS` ouvre l'API aux seules adresses de page donnees.
"""

from __future__ import annotations

import importlib

from fastapi.testclient import TestClient

from backend.app import main


def test_no_origin_by_default():
    assert main.allowed_origins("") == []


def test_origins_are_read_and_cleaned():
    assert main.allowed_origins(" https://metabolik.net/ , https://www.metabolik.net,") == [
        "https://metabolik.net",
        "https://www.metabolik.net",
    ]


def _client(monkeypatch, value):
    if value is None:
        monkeypatch.delenv("ALLOWED_ORIGINS", raising=False)
    else:
        monkeypatch.setenv("ALLOWED_ORIGINS", value)
    return TestClient(importlib.reload(main).app)


def test_without_setting_no_cors_header(monkeypatch):
    try:
        client = _client(monkeypatch, None)
        response = client.get("/health", headers={"Origin": "https://ailleurs.example"})
        assert response.status_code == 200
        assert "access-control-allow-origin" not in response.headers
    finally:
        monkeypatch.delenv("ALLOWED_ORIGINS", raising=False)
        importlib.reload(main)


def test_with_setting_only_the_page_is_allowed(monkeypatch):
    try:
        client = _client(monkeypatch, "https://metabolik.net")
        allowed = client.get("/health", headers={"Origin": "https://metabolik.net"})
        assert allowed.headers["access-control-allow-origin"] == "https://metabolik.net"
        other = client.get("/health", headers={"Origin": "https://ailleurs.example"})
        assert "access-control-allow-origin" not in other.headers
        preflight = client.options(
            "/compute",
            headers={
                "Origin": "https://metabolik.net",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "Content-Type",
            },
        )
        assert preflight.status_code == 200
    finally:
        monkeypatch.delenv("ALLOWED_ORIGINS", raising=False)
        importlib.reload(main)
