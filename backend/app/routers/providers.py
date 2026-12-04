"""Provider catalog + connection registry (blueprint §5, M1 task 13).

Secrets flow: request body → credential vault → only a ``secret_ref`` is
persisted in SQLite. No endpoint ever returns secret material.
"""

from __future__ import annotations

import json
import uuid

from fastapi import APIRouter, Depends, HTTPException

from ..connectors import catalog_entry, get_catalog
from ..connectors.base import ProviderError, UnsupportedOperation, VideoConnector
from ..credentials import CredentialStoreUnavailable
from ..db import utcnow
from ..deps import get_bus, get_credentials, get_db, get_layout, get_registry
from ..events import record_activity
from ..schemas import Connection, ConnectionCreate, ConnectionTestResult, UsageSnapshot

router = APIRouter(prefix="/api", tags=["providers"])


def _to_connection(row) -> Connection:
    return Connection(
        id=row["id"],
        provider_type=row["provider_type"],
        display_name=row["display_name"],
        account_identifier=row["account_identifier"],
        auth_method=row["auth_method"],
        status=row["status"],
        capabilities=json.loads(row["capabilities"]),
        has_secret=row["secret_ref"] is not None,
        config=json.loads(row["config"]),
        last_connected_at=row["last_connected_at"],
        last_usage_sync_at=row["last_usage_sync_at"],
        last_error=row["last_error"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def _fetch(db, connection_id: str):
    row = db.execute(
        "SELECT * FROM provider_connections WHERE id = ?", (connection_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Connection not found.")
    return row


@router.get("/providers")
def providers() -> list[dict]:
    return get_catalog()


@router.get("/connections", response_model=list[Connection])
def list_connections(db=Depends(get_db)) -> list[Connection]:
    rows = db.execute(
        "SELECT * FROM provider_connections ORDER BY created_at DESC"
    ).fetchall()
    return [_to_connection(row) for row in rows]


@router.post("/connections", response_model=Connection, status_code=201)
def create_connection(
    payload: ConnectionCreate,
    db=Depends(get_db),
    layout=Depends(get_layout),
    bus=Depends(get_bus),
    credentials=Depends(get_credentials),
    registry=Depends(get_registry),
) -> Connection:
    entry = catalog_entry(payload.provider_type)
    if entry is None:
        raise HTTPException(status_code=422, detail=f"Unknown provider '{payload.provider_type}'.")
    if entry["integration_status"] == "unsupported":
        raise HTTPException(
            status_code=501,
            detail=(
                f"{entry['display_name']} has no supported integration path. "
                "See docs/INTEGRATIONS.md for verified alternatives."
            ),
        )
    if entry["integration_status"] == "planned":
        raise HTTPException(
            status_code=501,
            detail=(
                f"{entry['display_name']} is planned for {entry['milestone']} and is not "
                "implemented yet. Available today: mock-ai, mock-video (simulations)."
            ),
        )

    connection_id = uuid.uuid4().hex
    secret_ref = None
    if payload.secret:
        secret_ref = f"connection:{connection_id}"
        try:
            credentials.set(secret_ref, payload.secret)
        except CredentialStoreUnavailable as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

    capabilities = {
        key: value for key, value in entry["capabilities"].items()
    }
    now = utcnow()
    with db:
        db.execute(
            "INSERT INTO provider_connections (id, provider_type, display_name,"
            " account_identifier, auth_method, status, capabilities, secret_ref, config,"
            " created_at, updated_at) VALUES (?, ?, ?, ?, ?, 'disconnected', ?, ?, ?, ?, ?)",
            (
                connection_id, payload.provider_type, payload.display_name,
                payload.account_identifier, entry["auth_method"],
                json.dumps(capabilities), secret_ref, json.dumps(payload.config), now, now,
            ),
        )
    # Instantiate now so config errors surface immediately and mock state
    # persists for the lifetime of this connection.
    registry.get_or_create(connection_id, payload.provider_type, payload.config)
    record_activity(
        layout, bus,
        component="accounts", event_type="connection_added",
        message=f"Connection '{payload.display_name}' ({payload.provider_type}) added.",
        details={"provider_type": payload.provider_type, "connection_id": connection_id},
    )
    return _to_connection(_fetch(db, connection_id))


@router.post("/connections/{connection_id}/test", response_model=ConnectionTestResult)
def test_connection(
    connection_id: str,
    db=Depends(get_db),
    layout=Depends(get_layout),
    bus=Depends(get_bus),
    credentials=Depends(get_credentials),
    registry=Depends(get_registry),
) -> ConnectionTestResult:
    row = _fetch(db, connection_id)
    connector = registry.get_or_create(connection_id, row["provider_type"], json.loads(row["config"]))
    secret = None
    if row["secret_ref"]:
        try:
            secret = credentials.get(row["secret_ref"])
        except CredentialStoreUnavailable as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

    try:
        raw = connector.test_connection(json.loads(row["config"]), secret)
        result = ConnectionTestResult(**raw)
    except UnsupportedOperation as exc:
        raise HTTPException(status_code=501, detail=str(exc)) from exc
    except ProviderError as exc:
        result = ConnectionTestResult(ok=False, message=str(exc), error_class=exc.error_class)

    now = utcnow()
    if result.ok:
        status, last_error = "connected", None
    elif result.error_class == "auth":
        status, last_error = "auth_required", result.message
    elif result.error_class == "rate_limited":
        status, last_error = "rate_limited", result.message
    else:
        status, last_error = "error", result.message
    capabilities = {key: cap.to_dict() for key, cap in connector.capabilities().items()}
    with db:
        db.execute(
            "UPDATE provider_connections SET status = ?, last_error = ?,"
            " last_connected_at = CASE WHEN ? THEN ? ELSE last_connected_at END,"
            " capabilities = ?, updated_at = ? WHERE id = ?",
            (status, last_error, result.ok, now, json.dumps(capabilities), now, connection_id),
        )
    record_activity(
        layout, bus,
        component="accounts",
        event_type="connection_tested",
        level="info" if result.ok else "warning",
        message=f"Connection test for '{row['display_name']}': {'OK' if result.ok else 'FAILED'} — {result.message}",
        details={"connection_id": connection_id, "ok": result.ok, "error_class": result.error_class},
    )
    return result


@router.get("/connections/{connection_id}/usage", response_model=UsageSnapshot)
def connection_usage(
    connection_id: str,
    db=Depends(get_db),
    layout=Depends(get_layout),
    bus=Depends(get_bus),
    registry=Depends(get_registry),
) -> UsageSnapshot:
    row = _fetch(db, connection_id)
    connector = registry.get_or_create(connection_id, row["provider_type"], json.loads(row["config"]))
    try:
        info = connector.get_usage()
    except UnsupportedOperation as exc:
        raise HTTPException(status_code=501, detail=str(exc)) from exc
    except ProviderError as exc:
        raise HTTPException(status_code=502, detail=f"{exc.error_class}: {exc}") from exc
    with db:
        db.execute(
            "UPDATE provider_connections SET last_usage_sync_at = ?, updated_at = ? WHERE id = ?",
            (utcnow(), utcnow(), connection_id),
        )
    return UsageSnapshot(
        provider_type=row["provider_type"],
        connection_id=connection_id,
        confidence=info.confidence,
        unit=info.unit,
        limit=info.limit,
        consumed=info.consumed,
        remaining=info.remaining,
        reset_at=info.reset_at,
        source=info.source,
        notes=info.notes,
    )


@router.delete("/connections/{connection_id}", status_code=204)
def delete_connection(
    connection_id: str,
    db=Depends(get_db),
    layout=Depends(get_layout),
    bus=Depends(get_bus),
    credentials=Depends(get_credentials),
    registry=Depends(get_registry),
) -> None:
    row = _fetch(db, connection_id)
    if row["secret_ref"]:
        try:
            credentials.delete(row["secret_ref"])
        except CredentialStoreUnavailable:
            record_activity(
                layout, bus,
                component="accounts", event_type="secret_cleanup_warning", level="warning",
                message="Credential vault unavailable; secret may need manual cleanup.",
                details={"connection_id": connection_id},
            )
    with db:
        db.execute("DELETE FROM provider_connections WHERE id = ?", (connection_id,))
    registry.drop(connection_id)
    record_activity(
        layout, bus,
        component="accounts", event_type="connection_removed",
        message=f"Connection '{row['display_name']}' removed.",
        details={"connection_id": connection_id},
    )
