# Database Design

SQLite, WAL journalling, foreign keys enforced, short-lived per-request
connections. Migrations are forward-only SQL files in
`backend/app/migrations/`, applied transactionally by `app/migrations.py`
and recorded in `schema_migrations`.

Conventions:
- **IDs**: UUID4 hex strings for domain entities; INTEGER autoincrement for
  append-only logs. Human-facing codes (EP001_SC003_CL002) are derived from
  episode/scene/clip numbers, never used as primary keys.
- **Timestamps**: UTC ISO-8601 with milliseconds, `YYYY-MM-DDTHH:MM:SS.mmmZ`.
- **JSON columns**: structured sub-documents (bibles, continuity sheets,
  prompt specs) stored as TEXT containing JSON, validated by Pydantic at the
  API boundary. Queryable facts get real columns.
- **Soft delete** where history matters (`archived_at`); hard delete for
  connection records (secrets removed from the vault at the same time).

---

## Milestone 1 schema (implemented — `0001_foundation.sql`)

### schema_migrations
| column | type | notes |
|---|---|---|
| version | TEXT PK | `0001`, `0002`, … |
| name | TEXT | file name |
| applied_at | TEXT | UTC |

### app_settings
Non-secret preferences only (whitelisted keys). **Never credentials.**
| column | type |
|---|---|
| key | TEXT PK |
| value | TEXT |
| updated_at | TEXT |

### projects
| column | type | notes |
|---|---|---|
| id | TEXT PK | uuid4 hex |
| title | TEXT | required, 1–200 chars |
| description, animation_style, target_audience | TEXT | |
| aspect_ratio | TEXT | 16:9 / 9:16 / 1:1 / 4:3 / 21:9 |
| resolution | TEXT | 360p / 720p / 1080p / 4k |
| frame_rate | INTEGER | 24 / 25 / 30 (providers are 24fps native) |
| default_video_provider | TEXT NULL | catalog provider_type; a preference only |
| production_rules | TEXT(JSON) | e.g. max clip seconds, approval rules |
| created_at / updated_at | TEXT | |
| archived_at | TEXT NULL | soft delete |

### provider_connections
| column | type | notes |
|---|---|---|
| id | TEXT PK | |
| provider_type | TEXT | catalog key (`mock-ai`, `arena`, …) |
| display_name / account_identifier | TEXT | |
| auth_method | TEXT | none / optional_api_key / api_key / google_cloud_adc |
| status | TEXT CHECK | connected, disconnected, auth_required, rate_limited, unavailable, restricted, error |
| capabilities | TEXT(JSON) | `{name: {supported, note}}` — refreshed on test |
| **secret_ref** | TEXT NULL | **vault key name only — never the secret** |
| config | TEXT(JSON) | non-secret connector config (e.g. mock quota) |
| last_connected_at / last_usage_sync_at / last_error | TEXT NULL | |
| created_at / updated_at | TEXT | |

### activity_events
Durable production history (also broadcast live over WebSocket).
| column | type | notes |
|---|---|---|
| id | INTEGER PK | |
| ts | TEXT | indexed DESC |
| level | TEXT CHECK | debug / info / warning / error |
| component / event_type / message | TEXT | |
| details | TEXT(JSON) | |
| project_id | TEXT FK NULL | ON DELETE SET NULL |

---

## Target schema (later milestones — each arrives as its own migration)

### M4 — series bibles & episodes
- **episodes**(id, project_id FK, number, title, synopsis, target_duration_s,
  status `[draft, planning, planned, approved, producing, paused, assembled,
  complete]`, created_at, updated_at) — UNIQUE(project_id, number).
- **scripts**(id, episode_id FK, version, content JSON — scenes/dialogue/
  beats, created_at) — scripts are versioned, never overwritten.
- **characters**(id, project_id FK, name, bible JSON — appearance, face,
  body, hair, clothing, accessories, voice description, personality,
  approved variations, change restrictions; created_at, updated_at).
- **environments**(id, project_id FK, name, bible JSON — architecture,
  interior/exterior, lighting, palette, props, spatial layout, camera
  restrictions).
- **voices**(id, project_id FK, name, description, provider, sample_path).
- **reference_images**(id, owner_type `[character|environment|scene|clip]`,
  owner_id, file_path, sha256, kind `[turnaround|expression|costume|location|
  frame]`, approved INTEGER, created_at).

### M5 — scenes, clips, continuity
- **scenes**(id, episode_id FK, number, title, environment_id FK NULL,
  continuity JSON — positions, orientations, props, lighting, camera,
  screen direction, expressions, prev/next context; status).
- **clips**(id, scene_id FK, number, duration_s, prompt JSON — final prompt
  text + model settings, spec JSON — references/frames/seed, status
  (job lifecycle), depends_on_clip_id FK NULL, first_frame_path,
  last_frame_path, created_at, updated_at) — UNIQUE(scene_id, number).

### M6/M8 — generation & usage
- **generation_jobs**(id, clip_id FK, connection_id FK, provider_task_id,
  status `[draft, approved, queued, submitted, generating, completed,
  downloading, verified, failed, needs_review, paused]`, generation_attempts,
  download_attempts, error_class, error_message, lease_owner, lease_expires_at,
  estimated_cost, cost_currency, submitted_at, completed_at) — the queue is
  this table; recovery re-polls by provider_task_id, never blind resubmits.
- **media_assets**(id, project_id, episode_id, clip_id FK NULL, job_id FK
  NULL, kind `[clip|frame|audio|subtitle|render|reference]`, file_path,
  sha256, size_bytes, width, height, duration_s, fps, is_mock INTEGER,
  verified_at, created_at) — generation-to-file mapping; UNIQUE(sha256,
  file_path) for duplicate detection.
- **usage_ledger**(id, connection_id FK, ts, usage_type, amount, unit,
  confidence `[confirmed|estimated|unknown]`, source, job_id FK NULL,
  notes) — append-only.
- **quota_snapshots**(id, connection_id FK, ts, quota JSON, confidence,
  source, reset_at NULL) — balances/renewals exactly as verified; never
  invented.

### M3 — conversations & agents
- **conversations**(id, project_id FK NULL, title, created_at).
- **messages**(id, conversation_id FK, role, content JSON, model,
  input_tokens, output_tokens, ts).
- **agent_runs**(id, conversation_id FK NULL, agent, task JSON, status,
  result JSON, error, started_at, finished_at).

### M9 — post-production
- **renders**(id, episode_id FK, kind `[preview|final]`, file_path,
  settings JSON, status, created_at).
- **production_reports**(id, episode_id FK, file_path, summary JSON —
  missing/failed assets, costs, durations; created_at).

---

## File naming & traceability (blueprint §11)

```
EP001_SC003_CL002_V001.mp4        original generated clip (versioned)
EP001_SC003_CL002_V001.mp4.json   sidecar manifest (prompt, job, hash, mock flag)
EP001_SC003_CL002_lastframe.png   extracted continuity frame
EP001_preview_v001.mp4            intermediate render (never overwrites clips)
EP001_final_v001.mp4              final export
```

Every media file maps to `media_assets` → `generation_jobs` → `clips` →
`scenes` → `episodes` → `projects`, and to the exact prompt + provider +
connection that produced it. Originals are immutable; edits create new
versioned files.
