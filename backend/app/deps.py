"""FastAPI dependencies — per-request access to app-scoped services."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator

from fastapi import Request

from .config import Settings
from .connectors import ConnectorRegistry
from .credentials import CredentialStore
from .db import connect
from .events import EventBus
from .storage import StorageLayout


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_layout(request: Request) -> StorageLayout:
    return request.app.state.layout


def get_credentials(request: Request) -> CredentialStore:
    return request.app.state.credentials


def get_bus(request: Request) -> EventBus:
    return request.app.state.bus


def get_registry(request: Request) -> ConnectorRegistry:
    return request.app.state.registry


def get_db(request: Request) -> Iterator[sqlite3.Connection]:
    conn = connect(get_layout(request).database_path)
    try:
        yield conn
    finally:
        conn.close()
