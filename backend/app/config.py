"""Application settings.

All settings are environment-driven (prefix ``STUDIO_``) so the Electron shell
can configure the backend per launch without writing config files that might
accidentally capture secrets. No credential material is ever stored here.
"""

from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="STUDIO_", extra="ignore")

    # Where all local production data lives (database, media, logs).
    data_dir: Path = REPO_ROOT / "data"

    # Network. Desktop mode binds loopback only; the dev/preview environment
    # may override STUDIO_HOST=0.0.0.0.
    host: str = "127.0.0.1"
    port: int = 8000

    # Optional per-launch local API token. When set, every /api route except
    # /api/health and /api/ws requires the X-Studio-Token header. The WebSocket
    # route accepts ?token= instead (browsers cannot set WS headers).
    api_token: str | None = None

    # Development-only encrypted-file credential fallback. Only used when no
    # OS credential vault is available AND this flag is explicitly enabled.
    # On Windows the OS vault (Windows Credential Manager / DPAPI) always wins.
    allow_dev_secrets: bool = False

    # Set by the Electron shell; adjusts defaults for desktop packaging.
    desktop: bool = False

    # Origins allowed to call the API cross-origin (the Vite dev server proxies
    # same-origin, so this is mainly for Electron's file:// origin "null").
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "null",
    ]

    log_level: str = "INFO"


def get_settings() -> Settings:
    return Settings()
