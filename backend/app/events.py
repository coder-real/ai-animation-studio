"""Activity log + live event bus.

Every important operation records a timestamped row in ``activity_events``
(durable history) and broadcasts it to connected WebSocket clients (live UI).
The bus is thread-safe: sync route handlers run in FastAPI's threadpool, so
broadcasts hop onto the event loop with ``call_soon_threadsafe``.
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from .db import connect, utcnow
from .storage import StorageLayout

logger = logging.getLogger("studio.events")

_LEVELS = {"debug": logging.DEBUG, "info": logging.INFO, "warning": logging.WARNING, "error": logging.ERROR}


class EventBus:
    def __init__(self) -> None:
        self._subscribers: set[asyncio.Queue] = set()
        self._loop: asyncio.AbstractEventLoop | None = None

    def bind_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    def subscribe(self) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue(maxsize=256)
        self._subscribers.add(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue) -> None:
        self._subscribers.discard(queue)

    def broadcast(self, payload: dict[str, Any]) -> None:
        loop = self._loop
        if loop is None or loop.is_closed():
            return
        try:
            loop.call_soon_threadsafe(self._dispatch, payload)
        except RuntimeError:  # loop shutting down
            pass

    def _dispatch(self, payload: dict[str, Any]) -> None:
        for queue in list(self._subscribers):
            try:
                queue.put_nowait(payload)
            except asyncio.QueueFull:
                # Slow client: drop the event rather than block production.
                pass


def record_activity(
    layout: StorageLayout,
    bus: EventBus,
    *,
    component: str,
    event_type: str,
    message: str,
    level: str = "info",
    details: dict[str, Any] | None = None,
    project_id: str | None = None,
) -> dict[str, Any]:
    details = details or {}
    ts = utcnow()
    conn = connect(layout.database_path)
    try:
        with conn:
            cursor = conn.execute(
                "INSERT INTO activity_events (ts, level, component, event_type, message,"
                " details, project_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (ts, level, component, event_type, message, json.dumps(details), project_id),
            )
            event_id = cursor.lastrowid
    finally:
        conn.close()

    logger.log(_LEVELS.get(level, logging.INFO), "[%s] %s: %s", component, event_type, message)
    event = {
        "id": event_id,
        "ts": ts,
        "level": level,
        "component": component,
        "event_type": event_type,
        "message": message,
        "details": details,
        "project_id": project_id,
    }
    bus.broadcast({"type": "activity", "event": event})
    return event
