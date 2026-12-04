"""Migration runner: fresh apply, idempotency, restart persistence."""

from __future__ import annotations

import sqlite3

from app.db import connect
from app.migrations import apply_migrations
from app.storage import StorageLayout


def test_fresh_database_applies_all_migrations(data_dir):
    layout = StorageLayout(data_dir)
    layout.ensure()
    conn = connect(layout.database_path)
    try:
        newly = apply_migrations(conn)
        assert len(newly) >= 1
        tables = {
            row["name"]
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
        assert {"schema_migrations", "projects", "provider_connections", "activity_events", "app_settings"} <= tables
        versions = conn.execute("SELECT version FROM schema_migrations ORDER BY version").fetchall()
        assert versions[0]["version"] == "0001"
    finally:
        conn.close()


def test_migrations_idempotent_on_reopen(data_dir):
    layout = StorageLayout(data_dir)
    layout.ensure()
    conn = connect(layout.database_path)
    apply_migrations(conn)
    conn.close()

    conn = connect(layout.database_path)
    try:
        assert apply_migrations(conn) == []  # nothing new
    finally:
        conn.close()


def test_wal_and_foreign_keys_enabled(data_dir):
    layout = StorageLayout(data_dir)
    layout.ensure()
    conn = connect(layout.database_path)
    try:
        assert conn.execute("PRAGMA journal_mode").fetchone()[0].lower() == "wal"
        assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    finally:
        conn.close()


def test_failed_migration_rolls_back(data_dir, tmp_path, monkeypatch):
    from app import migrations as migrations_module

    layout = StorageLayout(data_dir)
    layout.ensure()
    conn = connect(layout.database_path)
    apply_migrations(conn)
    conn.close()

    bad_dir = tmp_path / "bad_migrations"
    bad_dir.mkdir()
    (bad_dir / "0001_foundation.sql").write_text(
        (migrations_module.MIGRATIONS_DIR / "0001_foundation.sql").read_text()
    )
    (bad_dir / "0002_broken.sql").write_text(
        "CREATE TABLE ok_table (id TEXT);\nTHIS IS NOT SQL;\n"
    )
    monkeypatch.setattr(migrations_module, "MIGRATIONS_DIR", bad_dir)

    conn = connect(layout.database_path)
    try:
        import pytest

        with pytest.raises(sqlite3.Error):
            apply_migrations(conn)
        tables = {
            row["name"]
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
        assert "ok_table" not in tables  # rolled back atomically
        versions = {row["version"] for row in conn.execute("SELECT version FROM schema_migrations")}
        assert "0002" not in versions
    finally:
        conn.close()
