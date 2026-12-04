"""Pydantic schemas — structured data contracts (blueprint §15 rule 5)."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

AspectRatio = Literal["16:9", "9:16", "1:1", "4:3", "21:9"]
Resolution = Literal["360p", "720p", "1080p", "4k"]
FrameRate = Literal[24, 25, 30]

ConnectionStatus = Literal[
    "connected", "disconnected", "auth_required", "rate_limited",
    "unavailable", "restricted", "error",
]


class ProjectCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = ""
    animation_style: str = ""
    target_audience: str = ""
    aspect_ratio: AspectRatio = "16:9"
    resolution: Resolution = "1080p"
    frame_rate: FrameRate = 24
    default_video_provider: str | None = None
    production_rules: dict[str, Any] = Field(default_factory=dict)


class ProjectUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    animation_style: str | None = None
    target_audience: str | None = None
    aspect_ratio: AspectRatio | None = None
    resolution: Resolution | None = None
    frame_rate: FrameRate | None = None
    default_video_provider: str | None = None
    production_rules: dict[str, Any] | None = None
    archived: bool | None = None


class Project(BaseModel):
    id: str
    title: str
    description: str
    animation_style: str
    target_audience: str
    aspect_ratio: str
    resolution: str
    frame_rate: int
    default_video_provider: str | None
    production_rules: dict[str, Any]
    created_at: str
    updated_at: str
    archived_at: str | None


class ConnectionCreate(BaseModel):
    provider_type: str = Field(min_length=1)
    display_name: str = Field(min_length=1, max_length=120)
    account_identifier: str = ""
    # Write-only: accepted here, stored only in the credential vault, never
    # returned by any endpoint and never written to SQLite.
    secret: str | None = None
    config: dict[str, Any] = Field(default_factory=dict)


class Connection(BaseModel):
    id: str
    provider_type: str
    display_name: str
    account_identifier: str
    auth_method: str
    status: ConnectionStatus
    capabilities: dict[str, Any]
    has_secret: bool
    config: dict[str, Any]
    last_connected_at: str | None
    last_usage_sync_at: str | None
    last_error: str | None
    created_at: str
    updated_at: str


class ConnectionTestResult(BaseModel):
    ok: bool
    message: str
    account_info: dict[str, Any] = Field(default_factory=dict)
    error_class: str | None = None


class UsageSnapshot(BaseModel):
    provider_type: str
    connection_id: str
    confidence: Literal["confirmed", "estimated", "unknown"]
    unit: str | None = None
    limit: float | None = None
    consumed: float | None = None
    remaining: float | None = None
    reset_at: str | None = None
    source: str
    notes: str = ""


class ActivityEvent(BaseModel):
    id: int
    ts: str
    level: str
    component: str
    event_type: str
    message: str
    details: dict[str, Any]
    project_id: str | None


class SettingUpdate(BaseModel):
    value: str | int | bool


class SystemInfo(BaseModel):
    app_version: str
    python_version: str
    platform: str
    data_dir: str
    database_path: str
    credential_backend: str
    credential_backend_is_os_vault: bool
    ffmpeg_available: bool
    desktop: bool
    token_required: bool
    migrations_applied: int
    implemented_providers: list[str]
