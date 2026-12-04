"""Provider registry API: catalog honesty, connection lifecycle, 501s."""

from __future__ import annotations


def test_catalog_reports_integration_status(client):
    catalog = client.get("/api/providers").json()
    by_type = {entry["provider_type"]: entry for entry in catalog}
    assert by_type["mock-ai"]["integration_status"] == "available_mock"
    assert by_type["mock-video"]["integration_status"] == "available_mock"
    assert by_type["arena"]["integration_status"] == "planned"
    assert by_type["arena"]["milestone"] == "M2"
    assert by_type["anthropic"]["integration_status"] == "planned"
    assert by_type["google-gemini-omni"]["integration_status"] == "planned"
    assert by_type["google-vertex-veo"]["integration_status"] == "planned"
    assert by_type["google-flow"]["integration_status"] == "unsupported"
    # Usage capability honesty: Arena does not expose a usage API.
    assert by_type["arena"]["capabilities"]["usage_query"]["supported"] is False


def test_connection_lifecycle(client):
    created = client.post(
        "/api/connections",
        json={"provider_type": "mock-ai", "display_name": "Test reasoner", "account_identifier": "dev"},
    ).json()
    assert created["status"] == "disconnected"

    result = client.post(f"/api/connections/{created['id']}/test").json()
    assert result["ok"] is True
    assert result["account_info"]["mode"] == "simulation"

    connection = client.get("/api/connections").json()[0]
    assert connection["status"] == "connected"
    assert connection["last_connected_at"] is not None
    assert connection["capabilities"]["reasoning"]["supported"] is True

    assert client.delete(f"/api/connections/{created['id']}").status_code == 204
    assert client.get("/api/connections").json() == []


def test_auth_failure_sets_auth_required(client):
    created = client.post(
        "/api/connections",
        json={"provider_type": "mock-ai", "display_name": "Bad key", "secret": "invalid"},
    ).json()
    result = client.post(f"/api/connections/{created['id']}/test").json()
    assert result["ok"] is False
    assert result["error_class"] == "auth"
    connection = client.get("/api/connections").json()[0]
    assert connection["status"] == "auth_required"
    assert connection["last_error"]


def test_planned_provider_returns_clear_501(client):
    response = client.post(
        "/api/connections",
        json={"provider_type": "arena", "display_name": "My Arena", "secret": "sk-arena"},
    )
    assert response.status_code == 501
    assert "M2" in response.json()["detail"]
    assert client.get("/api/connections").json() == []


def test_unsupported_provider_returns_clear_501(client):
    response = client.post(
        "/api/connections",
        json={"provider_type": "google-flow", "display_name": "My Flow"},
    )
    assert response.status_code == 501
    assert "no supported integration path" in response.json()["detail"]


def test_unknown_provider_422(client):
    response = client.post(
        "/api/connections", json={"provider_type": "does-not-exist", "display_name": "X"}
    )
    assert response.status_code == 422


def test_usage_snapshot_labelled_estimated(client):
    created = client.post(
        "/api/connections",
        json={
            "provider_type": "mock-video",
            "display_name": "Sim video",
            "config": {"quota": 3, "generation_s": 0.01},
        },
    ).json()
    usage = client.get(f"/api/connections/{created['id']}/usage").json()
    assert usage["confidence"] == "estimated"
    assert usage["limit"] == 3.0
    assert usage["remaining"] == 3.0
    assert "simulated" in usage["notes"].lower()
    connection = client.get("/api/connections").json()[0]
    assert connection["last_usage_sync_at"] is not None


def test_connection_missing_404(client):
    assert client.post("/api/connections/nope/test").status_code == 404
    assert client.get("/api/connections/nope/usage").status_code == 404
    assert client.delete("/api/connections/nope").status_code == 404
