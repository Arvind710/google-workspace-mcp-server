import pytest
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Route
from starlette.testclient import TestClient

from google_workspace_mcp.server import APIKeyMiddleware


def _make_app():
    async def ok(request):
        return JSONResponse({"ok": True})

    app = Starlette(routes=[Route("/", ok)])
    app.add_middleware(APIKeyMiddleware)
    return app


def test_missing_mcp_api_key_returns_500(monkeypatch):
    monkeypatch.delenv("MCP_API_KEY", raising=False)
    client = TestClient(_make_app())
    resp = client.get("/")
    assert resp.status_code == 500
    assert "MCP_API_KEY not set" in resp.json()["error"]


def test_missing_authorization_header_returns_401(monkeypatch):
    monkeypatch.setenv("MCP_API_KEY", "correct-key")
    client = TestClient(_make_app())
    resp = client.get("/")
    assert resp.status_code == 401


def test_wrong_bearer_token_returns_401(monkeypatch):
    monkeypatch.setenv("MCP_API_KEY", "correct-key")
    client = TestClient(_make_app())
    resp = client.get("/", headers={"Authorization": "Bearer wrong-key"})
    assert resp.status_code == 401


def test_correct_bearer_token_passes_through(monkeypatch):
    monkeypatch.setenv("MCP_API_KEY", "correct-key")
    client = TestClient(_make_app())
    resp = client.get("/", headers={"Authorization": "Bearer correct-key"})
    assert resp.status_code == 200
    assert resp.json() == {"ok": True}


def test_non_bearer_scheme_rejected(monkeypatch):
    monkeypatch.setenv("MCP_API_KEY", "correct-key")
    client = TestClient(_make_app())
    # Right key value, wrong scheme/format — must not accidentally match
    resp = client.get("/", headers={"Authorization": "correct-key"})
    assert resp.status_code == 401
