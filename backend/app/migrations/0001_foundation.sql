-- 0001_foundation.sql — Milestone 1 core records.
-- Later milestones add episodes, bibles, scenes, clips, jobs, usage ledger,
-- conversations and renders (see docs/DATABASE.md for the target schema).

CREATE TABLE app_settings (
    key        TEXT PRIMARY KEY,
    value      TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE projects (
    id                     TEXT PRIMARY KEY,
    title                  TEXT NOT NULL,
    description            TEXT NOT NULL DEFAULT '',
    animation_style        TEXT NOT NULL DEFAULT '',
    target_audience        TEXT NOT NULL DEFAULT '',
    aspect_ratio           TEXT NOT NULL DEFAULT '16:9',
    resolution             TEXT NOT NULL DEFAULT '1080p',
    frame_rate             INTEGER NOT NULL DEFAULT 24,
    default_video_provider TEXT,
    production_rules       TEXT NOT NULL DEFAULT '{}',
    created_at             TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at             TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    archived_at            TEXT
);

CREATE INDEX idx_projects_created ON projects (created_at DESC);

CREATE TABLE provider_connections (
    id                  TEXT PRIMARY KEY,
    provider_type       TEXT NOT NULL,
    display_name        TEXT NOT NULL,
    account_identifier  TEXT NOT NULL DEFAULT '',
    auth_method         TEXT NOT NULL DEFAULT 'none',
    status              TEXT NOT NULL DEFAULT 'disconnected'
        CHECK (status IN ('connected', 'disconnected', 'auth_required',
                          'rate_limited', 'unavailable', 'restricted', 'error')),
    capabilities        TEXT NOT NULL DEFAULT '{}',
    -- Reference into the OS credential vault only. NEVER the secret itself.
    secret_ref          TEXT,
    config              TEXT NOT NULL DEFAULT '{}',
    last_connected_at   TEXT,
    last_usage_sync_at  TEXT,
    last_error          TEXT,
    created_at          TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at          TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE INDEX idx_connections_provider ON provider_connections (provider_type);

CREATE TABLE activity_events (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    ts         TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    level      TEXT NOT NULL DEFAULT 'info'
        CHECK (level IN ('debug', 'info', 'warning', 'error')),
    component  TEXT NOT NULL,
    event_type TEXT NOT NULL,
    message    TEXT NOT NULL,
    details    TEXT NOT NULL DEFAULT '{}',
    project_id TEXT REFERENCES projects (id) ON DELETE SET NULL
);

CREATE INDEX idx_activity_ts ON activity_events (ts DESC);
