"""FastAPI application factory.

Run with:  uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000
(the Electron shell and dev scripts pass host/port/token via environment).
"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from . import __version__
from .config import Settings
from .connectors import ConnectorRegistry
from .credentials import CredentialStore
from .db import connect
from .events import EventBus, record_activity
from .logging_setup import configure as configure_logging
from .migrations import apply_migrations
from .routers import projects, providers, settings as settings_router, system
from .storage import StorageLayout

# Routes that never require the local API token.
_TOKEN_EXEMPT = {"/api/health", "/api/ws"}


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    layout = StorageLayout(settings.data_dir)
    layout.ensure()
    configure_logging(layout.logs_dir, settings.log_level)

    conn = connect(layout.database_path)
    try:
        newly = apply_migrations(conn)
    finally:
        conn.close()

    credentials = CredentialStore(layout, allow_dev_fallback=settings.allow_dev_secrets)
    bus = EventBus()
    registry = ConnectorRegistry()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        bus.bind_loop(asyncio.get_running_loop())
        yield

    app = FastAPI(
        title="AI Animation Studio",
        version=__version__,
        description="Local AI animation production engine — Milestone 1 foundation.",
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.layout = layout
    app.state.credentials = credentials
    app.state.bus = bus
    app.state.registry = registry

    @app.middleware("http")
    async def local_token_guard(request, call_next):
        token = settings.api_token
        path = request.url.path
        if token and path.startswith("/api") and path not in _TOKEN_EXEMPT:
            if request.headers.get("x-studio-token") != token:
                return JSONResponse(
                    status_code=401,
                    content={"detail": "Missing or invalid X-Studio-Token."},
                )
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
        allow_credentials=False,
    )

    app.include_router(system.router)
    app.include_router(projects.router)
    app.include_router(providers.router)
    app.include_router(settings_router.router)

    record_activity(
        layout, bus,
        component="backend", event_type="backend_started",
        message=f"Backend v{__version__} started (data dir: {layout.data_dir}).",
        details={
            "version": __version__,
            "migrations_applied_now": newly,
            "credential_backend": credentials.backend_name,
            "desktop": settings.desktop,
        },
    )
    return app
