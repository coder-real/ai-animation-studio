"""Shared fixtures. Each test gets an isolated data directory; the dev
credential fallback is explicitly enabled (headless CI has no OS vault)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402


def make_settings(data_dir: Path, **overrides) -> Settings:
    base = dict(
        data_dir=data_dir,
        allow_dev_secrets=True,
        api_token=None,
        log_level="WARNING",
    )
    base.update(overrides)
    return Settings(**base)


@pytest.fixture()
def data_dir(tmp_path: Path) -> Path:
    return tmp_path / "studio-data"


@pytest.fixture()
def app(data_dir: Path):
    return create_app(make_settings(data_dir))


@pytest.fixture()
def client(app):
    with TestClient(app) as test_client:
        yield test_client
