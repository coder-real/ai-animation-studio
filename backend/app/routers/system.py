"""Health, system info, activity history and the live WebSocket feed."""

from __future__ import annotations

import asyncio
import json
import platform
import shutil
import sys

from fastapi import APIRouter, Depends, Query, Request, WebSocket, WebSocketDisconnect

from .. import __version__
from ..connectors import IMPLEMENTED
from ..db import utcnow
from ..deps import get_db
from ..schemas import ActivityEvent, SystemInfo

router = APIRouter(prefix="/api", tags=["system"])


@router.get("/health")
def health() -> dict:
    # Deliberately unauthenticated so the Electron shell can probe startup.
    return {"status": "ok", "app": "ai-animation-studio", "version": __version__, "time": utcnow()}


@router.get("/system/info", response_model=SystemInfo)
def system_info(request: Request, db=Depends(get_db)) -> SystemInfo:
    settings = request.app.state.settings
    layout = request.app.state.layout
    credentials = request.app.state.credentials
    migrations = db.execute("SELECT COUNT(*) AS n FROM schema_migrations").fetchone()["n"]
    return SystemInfo(
        app_version=__version__,
        python_version=sys.version.split()[0],
        platform=f"{platform.system()} {platform.release()}",
        data_dir=str(layout.data_dir),
        database_path=str(layout.database_path),
        credential_backend=credentials.backend_name,
        credential_backend_is_os_vault=credentials.is_os_vault,
        ffmpeg_available=shutil.which("ffmpeg") is not None,
        desktop=settings.desktop,
        token_required=settings.api_token is not None,
        migrations_applied=migrations,
        implemented_providers=sorted(IMPLEMENTED.keys()),
    )


@router.get("/activity", response_model=list[ActivityEvent])
def activity(
    limit: int = Query(default=50, ge=1, le=500),
    db=Depends(get_db),
) -> list[ActivityEvent]:
    rows = db.execute(
        "SELECT * FROM activity_events ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()
    return [
        ActivityEvent(
            id=row["id"],
            ts=row["ts"],
            level=row["level"],
            component=row["component"],
            event_type=row["event_type"],
            message=row["message"],
            details=json.loads(row["details"]),
            project_id=row["project_id"],
        )
        for row in rows
    ]


@router.websocket("/ws")
async def websocket_feed(websocket: WebSocket) -> None:
    settings = websocket.app.state.settings
    if settings.api_token and websocket.query_params.get("token") != settings.api_token:
        await websocket.close(code=4401)
        return
    await websocket.accept()
    bus = websocket.app.state.bus
    queue = bus.subscribe()
    try:
        await websocket.send_json({"type": "hello", "version": __version__})
        while True:
            try:
                payload = await asyncio.wait_for(queue.get(), timeout=25)
            except asyncio.TimeoutError:
                payload = {"type": "ping"}
            await websocket.send_json(payload)
    except WebSocketDisconnect:
        pass
    finally:
        bus.unsubscribe(queue)
