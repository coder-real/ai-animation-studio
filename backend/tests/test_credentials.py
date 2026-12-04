"""Credential storage security (M1 acceptance: no plain-text secrets)."""

from __future__ import annotations

import pytest

from app import credentials as credentials_module
from app.credentials import CredentialStore, CredentialStoreUnavailable
from app.storage import StorageLayout

SECRET = "sk-test-SUPER-SECRET-9f8e7d6c"


@pytest.fixture()
def layout(data_dir):
    layout = StorageLayout(data_dir)
    layout.ensure()
    return layout


def test_dev_vault_roundtrip(layout):
    store = CredentialStore(layout, force_backend="dev-file")
    assert store.backend_name == "dev-encrypted-file"
    assert not store.is_os_vault
    store.set("connection:abc", SECRET)
    assert store.get("connection:abc") == SECRET
    store.delete("connection:abc")
    assert store.get("connection:abc") is None


def test_dev_vault_file_is_encrypted(layout):
    store = CredentialStore(layout, force_backend="dev-file")
    store.set("connection:abc", SECRET)
    encrypted = (layout.keystore_dir / "secrets.enc").read_bytes()
    assert SECRET.encode() not in encrypted


def test_unavailable_vault_fails_loudly(layout):
    store = CredentialStore(layout, force_backend="unavailable")
    assert store.backend_name == "unavailable"
    with pytest.raises(CredentialStoreUnavailable) as excinfo:
        store.set("connection:abc", SECRET)
    assert "STUDIO_ALLOW_DEV_SECRETS" in str(excinfo.value)
    assert "plain text" in str(excinfo.value)


def test_no_silent_fallback_without_flag(layout, monkeypatch):
    monkeypatch.setattr(credentials_module, "_detect_os_vault", lambda: (False, "unavailable"))
    store = CredentialStore(layout, allow_dev_fallback=False)
    assert store.backend_name == "unavailable"


def test_os_vault_preferred_over_dev_fallback(layout, monkeypatch):
    monkeypatch.setattr(
        credentials_module, "_detect_os_vault", lambda: (True, "windows-credential-manager")
    )
    store = CredentialStore(layout, allow_dev_fallback=True)
    assert store.backend_name == "windows-credential-manager"
    assert store.is_os_vault


def test_secret_never_touches_database_or_api(client, data_dir):
    response = client.post(
        "/api/connections",
        json={
            "provider_type": "mock-ai",
            "display_name": "Mock with key",
            "secret": SECRET,
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["has_secret"] is True
    assert SECRET not in response.text
    assert "secret" not in {k.lower() for k in body} - {"has_secret"}

    # Scan every persisted file outside the encrypted keystore for the secret.
    for path in data_dir.rglob("*"):
        if not path.is_file():
            continue
        if "KEYSTORE" in path.parts:
            continue
        if path.suffix in {".db", ".db-wal", ".db-shm", ".log", ".json"} or path.name.startswith("studio.db"):
            assert SECRET.encode() not in path.read_bytes(), f"Secret leaked into {path}"

    # The connections list must not leak it either.
    assert SECRET not in client.get("/api/connections").text


def test_secret_removed_on_connection_delete(client):
    created = client.post(
        "/api/connections",
        json={"provider_type": "mock-video", "display_name": "Vid", "secret": SECRET},
    ).json()
    credentials = client.app.state.credentials
    assert credentials.get(f"connection:{created['id']}") == SECRET
    client.delete(f"/api/connections/{created['id']}")
    assert credentials.get(f"connection:{created['id']}") is None


def test_connection_with_secret_rejected_when_vault_unavailable(data_dir, monkeypatch):
    from fastapi.testclient import TestClient
    from conftest import make_settings
    from app.main import create_app

    monkeypatch.setattr(credentials_module, "_detect_os_vault", lambda: (False, "unavailable"))
    app = create_app(make_settings(data_dir, allow_dev_secrets=False))
    with TestClient(app) as client:
        response = client.post(
            "/api/connections",
            json={"provider_type": "mock-ai", "display_name": "X", "secret": SECRET},
        )
        assert response.status_code == 503
        assert "vault" in response.json()["detail"].lower()
        # And nothing was half-created.
        assert client.get("/api/connections").json() == []
