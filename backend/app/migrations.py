"""Forward-only SQL migrations.

Design choice (ADR-003): a tiny versioned-SQL runner instead of Alembic. Files
in ``app/migrations`` named ``NNNN_description.sql`` are applied in order inside
a single transaction each, and recorded in ``schema_migrations``. Re-opening an
existing database is a no-op. This keeps the Windows install path dependency-
light and makes every schema change reviewable as plain SQL.
"""

from __future__ import annotations

import logging
import sqlite3
from pathlib import Path

from .db import utcnow

logger = logging.getLogger("studio.migrations")

MIGRATIONS_DIR = Path(__file__).parent / "migrations"


def _split_sql(script: str) -> list[str]:
    """Split a SQL script into complete statements (comments stay attached)."""
    statements: list[str] = []
    buffer = ""
    for line in script.splitlines(keepends=True):
        buffer += line
        if sqlite3.complete_statement(buffer):
            stripped = buffer.strip()
            if stripped and not all(
                ln.strip().startswith("--") or not ln.strip()
                for ln in stripped.splitlines()
            ):
                statements.append(stripped)
            buffer = ""
    if buffer.strip():
        statements.append(buffer.strip())
    return statements


def apply_migrations(conn: sqlite3.Connection) -> list[str]:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version    TEXT PRIMARY KEY,
            name       TEXT NOT NULL,
            applied_at TEXT NOT NULL
        )
        """
    )
    applied = {row["version"] for row in conn.execute("SELECT version FROM schema_migrations")}
    newly: list[str] = []
    for path in sorted(MIGRATIONS_DIR.glob("*.sql")):
        version = path.name.split("_", 1)[0]
        if version in applied:
            continue
        statements = _split_sql(path.read_text(encoding="utf-8"))
        try:
            conn.execute("BEGIN")
            for statement in statements:
                conn.execute(statement)
            conn.execute(
                "INSERT INTO schema_migrations (version, name, applied_at) VALUES (?, ?, ?)",
                (version, path.name, utcnow()),
            )
            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            logger.exception("Migration %s failed; rolled back", path.name)
            raise
        newly.append(path.name)
        logger.info("Applied migration %s", path.name)
    return newly
