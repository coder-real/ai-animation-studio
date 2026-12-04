"""Local storage layout.

Implements the directory contract from the blueprint (§11):

    <data_dir>/
      PROJECTS/                     per-project production assets
      SYSTEM_DATA/
        DATABASE/                   studio.db (SQLite, WAL)
        ACCOUNTS/                   non-secret account metadata exports
        USAGE_HISTORY/              usage ledger exports
        PRODUCTION_QUEUE/           queue snapshots / recovery artefacts
        LOGS/                       rotating backend logs
        KEYSTORE/                   dev-only encrypted credential fallback

Secrets never live in PROJECTS or in the database. On Windows they live in
Windows Credential Manager; the KEYSTORE directory is only populated when the
explicitly-enabled development fallback is in use.
"""

from __future__ import annotations

from pathlib import Path


class StorageLayout:
    def __init__(self, data_dir: Path) -> None:
        self.data_dir = Path(data_dir).resolve()
        self.projects_dir = self.data_dir / "PROJECTS"
        self.system_dir = self.data_dir / "SYSTEM_DATA"
        self.database_dir = self.system_dir / "DATABASE"
        self.accounts_dir = self.system_dir / "ACCOUNTS"
        self.usage_history_dir = self.system_dir / "USAGE_HISTORY"
        self.queue_dir = self.system_dir / "PRODUCTION_QUEUE"
        self.logs_dir = self.system_dir / "LOGS"
        self.keystore_dir = self.system_dir / "KEYSTORE"

    @property
    def database_path(self) -> Path:
        return self.database_dir / "studio.db"

    def ensure(self) -> None:
        for path in (
            self.projects_dir,
            self.database_dir,
            self.accounts_dir,
            self.usage_history_dir,
            self.queue_dir,
            self.logs_dir,
        ):
            path.mkdir(parents=True, exist_ok=True)

    def project_dir(self, project_id: str, slug: str) -> Path:
        """Folder for one project. Created lazily when assets are produced."""
        safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in slug)[:60]
        return self.projects_dir / f"{safe}_{project_id[:8]}"
