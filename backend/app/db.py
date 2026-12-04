"""SQLite access helpers.

Design choice (see docs/ARCHITECTURE.md, ADR-002): the stdlib ``sqlite3``
module with short-lived per-request connections, WAL journalling and enforced
foreign keys. A local single-user production app does not need an ORM; keeping
the data layer explicit makes transactional queue recovery (Milestone 8)
auditable.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path


def connect(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=5000")
    return conn


def utcnow() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
