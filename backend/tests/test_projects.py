"""Project CRUD + durability across application restarts (M1 acceptance)."""

from __future__ import annotations

from fastapi.testclient import TestClient
from conftest import make_settings

from app.main import create_app

PAYLOAD = {
    "title": "Village Tales",
    "description": "A 3D animated series set in a small village.",
    "animation_style": "stylized 3D",
    "target_audience": "family",
    "aspect_ratio": "16:9",
    "resolution": "1080p",
    "frame_rate": 24,
    "default_video_provider": "mock-video",
    "production_rules": {"max_clip_seconds": 8},
}


def test_create_and_get_project(client):
    response = client.post("/api/projects", json=PAYLOAD)
    assert response.status_code == 201
    project = response.json()
    assert project["title"] == "Village Tales"
    assert project["production_rules"] == {"max_clip_seconds": 8}
    assert project["id"]

    fetched = client.get(f"/api/projects/{project['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == project


def test_list_update_archive_delete(client):
    project = client.post("/api/projects", json=PAYLOAD).json()
    assert len(client.get("/api/projects").json()) == 1

    updated = client.patch(
        f"/api/projects/{project['id']}", json={"resolution": "720p", "title": "Village Tales II"}
    ).json()
    assert updated["resolution"] == "720p"
    assert updated["title"] == "Village Tales II"

    client.patch(f"/api/projects/{project['id']}", json={"archived": True})
    assert client.get("/api/projects").json() == []
    assert len(client.get("/api/projects?include_archived=true").json()) == 1

    assert client.delete(f"/api/projects/{project['id']}").status_code == 204
    assert client.get(f"/api/projects/{project['id']}").status_code == 404


def test_project_validation(client):
    assert client.post("/api/projects", json={"title": ""}).status_code == 422
    assert client.post("/api/projects", json={"title": "X", "aspect_ratio": "3:2"}).status_code == 422
    assert client.post("/api/projects", json={"title": "X", "frame_rate": 12}).status_code == 422
    assert (
        client.post("/api/projects", json={"title": "X", "default_video_provider": "not-a-provider"}).status_code
        == 422
    )
    # A planned (not yet implemented) provider is still a valid *preference*.
    assert (
        client.post("/api/projects", json={"title": "X", "default_video_provider": "google-gemini-omni"}).status_code
        == 201
    )


def test_projects_survive_restart(data_dir):
    app1 = create_app(make_settings(data_dir))
    with TestClient(app1) as client1:
        created = client1.post("/api/projects", json=PAYLOAD).json()

    # Simulate closing the application and reopening it on the same data dir.
    app2 = create_app(make_settings(data_dir))
    with TestClient(app2) as client2:
        fetched = client2.get(f"/api/projects/{created['id']}")
        assert fetched.status_code == 200
        assert fetched.json()["title"] == PAYLOAD["title"]
        assert fetched.json()["production_rules"] == PAYLOAD["production_rules"]


def test_two_projects_are_independent(client):
    a = client.post("/api/projects", json=PAYLOAD).json()
    b = client.post("/api/projects", json={**PAYLOAD, "title": "Space Racers"}).json()
    assert a["id"] != b["id"]
    client.patch(f"/api/projects/{a['id']}", json={"animation_style": "watercolor 2D"})
    assert client.get(f"/api/projects/{b['id']}").json()["animation_style"] == "stylized 3D"
