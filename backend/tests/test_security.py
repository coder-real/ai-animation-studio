"""Local API token guard (desktop mode) and transport hardening."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from conftest import make_settings
from app.main import create_app

TOKEN = "local-launch-token-123"


@pytest.fixture()
def token_client(data_dir):
    app = create_app(make_settings(data_dir, api_token=TOKEN))
    with TestClient(app) as client:
        yield client


def test_health_exempt_from_token(token_client):
    assert token_client.get("/api/health").status_code == 200


def test_api_requires_token(token_client):
    assert token_client.get("/api/projects").status_code == 401
    assert token_client.get("/api/projects", headers={"X-Studio-Token": "wrong"}).status_code == 401
    assert token_client.get("/api/projects", headers={"X-Studio-Token": TOKEN}).status_code == 200


def test_write_requires_token(token_client):
    assert token_client.post("/api/projects", json={"title": "X"}).status_code == 401
    response = token_client.post(
        "/api/projects", json={"title": "X"}, headers={"X-Studio-Token": TOKEN}
    )
    assert response.status_code == 201


def test_websocket_requires_token(token_client):
    with pytest.raises(WebSocketDisconnect) as excinfo:
        with token_client.websocket_connect("/api/ws") as ws:
            ws.receive_json()
    assert excinfo.value.code == 4401


def test_websocket_accepts_query_token(token_client):
    with token_client.websocket_connect(f"/api/ws?token={TOKEN}") as ws:
        assert ws.receive_json()["type"] == "hello"


def test_nosniff_header(client):
    assert client.get("/api/health").headers["x-content-type-options"] == "nosniff"


def test_no_token_configured_means_open_local_api(client):
    # Dev/web-preview mode: no token, API reachable same-origin via Vite proxy.
    assert client.get("/api/projects").status_code == 200
