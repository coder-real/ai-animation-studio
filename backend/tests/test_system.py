"""Health, system info and settings endpoints."""

from __future__ import annotations


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["version"]


def test_system_info(client, data_dir):
    response = client.get("/api/system/info")
    assert response.status_code == 200
    body = response.json()
    assert body["data_dir"] == str(data_dir.resolve())
    assert body["credential_backend"] == "dev-encrypted-file"
    assert body["credential_backend_is_os_vault"] is False
    assert body["migrations_applied"] >= 1
    assert set(body["implemented_providers"]) == {"mock-ai", "mock-video"}
    assert isinstance(body["ffmpeg_available"], bool)


def test_storage_layout_created(client, data_dir):
    assert (data_dir / "PROJECTS").is_dir()
    assert (data_dir / "SYSTEM_DATA" / "DATABASE" / "studio.db").is_file()
    assert (data_dir / "SYSTEM_DATA" / "LOGS").is_dir()
    assert (data_dir / "SYSTEM_DATA" / "PRODUCTION_QUEUE").is_dir()


def test_settings_roundtrip(client):
    defaults = client.get("/api/settings").json()
    assert defaults["ui.theme"] == "dark"
    assert client.put("/api/settings/ui.theme", json={"value": "light"}).status_code == 200
    assert client.get("/api/settings").json()["ui.theme"] == "light"


def test_settings_validation(client):
    assert client.put("/api/settings/ui.theme", json={"value": "neon"}).status_code == 422
    assert client.put("/api/settings/production.default_concurrency", json={"value": 99}).status_code == 422
    assert client.put("/api/settings/unknown.key", json={"value": "x"}).status_code == 404
