"""Activity history + live WebSocket broadcast."""

from __future__ import annotations


def test_activity_recorded_for_operations(client):
    client.post("/api/projects", json={"title": "Eventful"})
    events = client.get("/api/activity").json()
    types = [event["event_type"] for event in events]
    assert "project_created" in types
    assert "backend_started" in types
    created = next(e for e in events if e["event_type"] == "project_created")
    assert created["component"] == "projects"
    assert created["project_id"] is not None
    assert created["ts"].endswith("Z")


def test_activity_limit_validation(client):
    assert client.get("/api/activity?limit=0").status_code == 422
    assert client.get("/api/activity?limit=501").status_code == 422


def test_websocket_receives_live_activity(client):
    with client.websocket_connect("/api/ws") as ws:
        assert ws.receive_json()["type"] == "hello"
        client.post("/api/projects", json={"title": "Live project"})
        message = ws.receive_json()
        assert message["type"] == "activity"
        assert message["event"]["event_type"] == "project_created"
        assert message["event"]["details"]["title"] == "Live project"


def test_log_file_written(data_dir):
    from fastapi.testclient import TestClient
    from conftest import make_settings
    from app.main import create_app

    app = create_app(make_settings(data_dir, log_level="INFO"))
    with TestClient(app) as client:
        client.post("/api/projects", json={"title": "Logged"})
    log_path = data_dir / "SYSTEM_DATA" / "LOGS" / "backend.log"
    assert log_path.is_file()
    content = log_path.read_text()
    assert "project_created" in content
    assert "backend_started" in content
