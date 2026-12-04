# AI Animation Studio — Architecture

Status: Milestone 1 implemented. This document describes the implemented
foundation **and** the target design for later milestones, so every future
change has a fixed contract to build against.

## 1. Process model

```
┌────────────────────────────── Windows desktop ──────────────────────────────┐
│                                                                             │
│  Electron main (electron/main.cjs)                                          │
│   • single-instance lock                                                    │
│   • spawns Python backend on 127.0.0.1:<free port>                          │
│   • per-launch API token (crypto random) → backend env + renderer preload   │
│   • kills backend process tree on quit (taskkill /T /F on Windows)          │
│                                                                             │
│  ┌───────────────────────┐   HTTP + WS (loopback, token)   ┌──────────────┐ │
│  │ Renderer (React + TS) │ ◄─────────────────────────────► │ FastAPI      │ │
│  │ sandboxed preload     │                                 │ uvicorn      │ │
│  │ contextIsolation      │                                 │ threadpool   │ │
│  └───────────────────────┘                                 └──────┬───────┘ │
│                                                                   │         │
│                     SQLite (WAL) + local files + OS credential vault        │
└─────────────────────────────────────────────────────────────────────────────┘
```

Dev/preview mode: Vite serves the same frontend and proxies `/api` (including
WebSocket) to FastAPI — the browser only ever talks to one origin. Desktop
mode: the preload exposes absolute loopback coordinates + the launch token.

## 2. The six layers → code map

| Layer (blueprint §4) | Implementation | Status |
|---|---|---|
| 1. UI | `frontend/src` — React 19 + TS, 8 sections, live WS feed | M1 shell; screens fill in per milestone |
| 2. AI orchestration | `backend/app/orchestrator/` (M3) — provider-independent; delegates via `ReasoningConnector` | designed below |
| 3. Specialised agents | Workflows over shared reasoning models: Story, Director, Continuity, Generation, Credit/Scheduling, Production Manager | M3–M8 |
| 4. Provider connectors | `backend/app/connectors/` — `ProviderConnector` contract, catalog, registry; mocks implemented | M1 ✅ |
| 5. Production engine | `backend/app/engine/` (M4+) — projects, planner, scenes, clips, prompts, continuity, queue, downloads, credits, retries, assembly | projects CRUD in M1 ✅ |
| 6. Storage | SQLite + migrations (`app/migrations/`), `StorageLayout`, OS vault (`app/credentials.py`) | M1 ✅ |

## 3. Connector contract (implemented)

`backend/app/connectors/base.py`:

- `ProviderConnector` — `capabilities()`, `test_connection()`, `get_usage()`.
- `ReasoningConnector` — `complete(ReasoningRequest) -> ReasoningResult`,
  `list_models()`.
- `VideoConnector` — `submit_generation(ClipSpec) -> SubmitResult`,
  `poll_generation(id) -> GenerationStatus`, `download_result(id, path) ->
  DownloadResult`.
- Errors carry a shared taxonomy: `auth`, `quota_exhausted`, `rate_limited`,
  `network`, `invalid_request`, `generation`, `download`, `verification`,
  `unsupported`, `internal` — plus a `retryable` flag. The retry manager
  (M8) branches on this, never on string matching.
- Unsupported operations raise `UnsupportedOperation` → HTTP 501 with a clear
  message. Nothing is silently faked.
- Methods are **synchronous** (ADR-005): FastAPI runs them in its threadpool;
  the M8 queue worker uses threads. Generation is always submit → poll →
  download, never one blocking call.

Mock connectors (`mock-ai`, `mock-video`) implement the same contract with
injectable latency, failures, quota and download interruption. They are
labelled `is_mock=True` everywhere (API, UI, output manifests).

## 4. Orchestration (M3 target design)

- One conversation surface (`conversations` + `messages` tables). The
  orchestrator receives a user instruction plus structured project context
  (never chat history alone — blueprint §15 rule 5).
- The orchestrator is a workflow, not a model: it calls
  `ReasoningConnector.complete()` with a JSON-schema'd task envelope, validates
  the response, and dispatches to an agent registry:
  `story → director → continuity → generation → credits → production`.
- Every agent run is persisted (`agent_runs`) with inputs, outputs, model,
  token usage and status. Failures produce correction tasks, bounded by
  policy.
- Provider independence: the orchestrator config names a *connection*, not a
  vendor. Swapping Arena ↔ Claude changes one settings row.

## 5. Production engine (M4–M8 target design)

### Episode planning (M5)
Instruction → synopsis → script → scenes → shots → clips. Clip count is
computed from the selected model's supported durations (Omni: 3–15s; Veo:
4/6/8s), not assumed. The plan is a structured, editable artifact; generation
starts only after user approval (or an explicit auto-approve rule).

### Generation queue (M6/M8)
- One `generation_jobs` row per clip attempt-chain; states: `draft, approved,
  queued, submitted, generating, completed, downloading, verified, failed,
  needs_review, paused`.
- SQLite-backed, leased by a single worker loop with configurable concurrency
  (default 2, max 8). Lease + heartbeat columns make crash recovery
  deterministic: on startup, `submitted/generating` jobs are re-polled by
  provider task id; `downloading` jobs resume download; nothing is
  resubmitted blindly.
- Dependencies: a clip that needs the previous clip's final frame cannot
  start until that frame exists (`depends_on_clip_id`).

### Retry policy (bounded, classified)
| Error class | Action |
|---|---|
| `network` | retry same step, exponential backoff, max 5 |
| `rate_limited` | wait `Retry-After` (or backoff), then retry |
| `auth` | pause connection, mark `auth_required`, notify user |
| `quota_exhausted` | **pause provider queue**, preserve state, watch renewal |
| `invalid_request` | no auto-retry; return to planning for correction |
| `generation` | retry generation up to N (default 2), then `needs_review` |
| `download` | **retry download only** (max 5) — never regenerate |
| `verification` | re-download once, then `needs_review` |

### Credit-aware scheduling (M8)
`usage_ledger` + `quota_snapshots` with `confidence ∈ {confirmed, estimated,
unknown}`. Scheduler checks capacity before submit; on exhaustion it pauses
that provider's queue, records the reason, and resumes when a verified
snapshot (or known reset time) shows capacity. No account rotation, ever.

### Continuity (M7)
Character/Environment bibles (M4) → scene continuity sheets (M5) → clip
inheritance: project bible + scene sheet + previous clip final frame + next
action. Reference images are injected where the provider supports them
(Omni: 6 images; Veo: asset images). First/last-frame references used where
supported. Text alone is never assumed sufficient; visual review flags go to
`needs_review`.

### Post-production (M9)
FFmpeg concat of verified clips in scene order, audio mix, subtitles,
transitions. Originals immutable; intermediates and finals in separate
folders; human review gate before "final".

## 6. Events & logging (implemented)

Every important operation → `activity_events` row (durable) + WebSocket
broadcast (live) + rotating file log `SYSTEM_DATA/LOGS/backend.log`.
The bus is thread-safe (`call_soon_threadsafe`), drops events for slow
clients instead of blocking production, and the WS endpoint sends heartbeats
so proxies keep the connection open.

## 7. Architecture decision records (ADRs)

- **ADR-001 — Electron + local FastAPI, no cloud.** Matches blueprint; all
  state local; the desktop shell owns backend lifecycle.
- **ADR-002 — stdlib `sqlite3`, no ORM.** Single-user local app; explicit SQL
  makes transactional queue recovery auditable; WAL + foreign keys + busy
  timeout enforced on every connection.
- **ADR-003 — tiny versioned-SQL migration runner, no Alembic.** Forward-only
  `NNNN_*.sql` files applied transactionally and recorded in
  `schema_migrations`. Fewer dependencies on the Windows install path.
- **ADR-004 — keyring for secrets, explicit dev fallback.** Windows
  Credential Manager (DPAPI) via keyring; headless dev fallback is an
  encrypted Fernet file, gated behind `STUDIO_ALLOW_DEV_SECRETS=1`, always
  labelled; no silent plain-text fallback exists.
- **ADR-005 — synchronous connector interface.** Threadpool execution keeps
  the engine free of async-colour complexity; long work is submit/poll.
- **ADR-006 — no Flow automation.** No official API; wrappers evade platform
  controls (blueprint §2.5). Official video routes: Gemini Omni Flash
  (primary), Veo 3.1 GA on Agent Platform (secondary). See INTEGRATIONS.md.
- **ADR-007 — Vite + React 19 + TS 5.9, HashRouter.** Hash routing works
  identically under the dev proxy and Electron `file://`. Pin conservative
  majors (Vite 7, not 8; TS 5.9, not 7) for toolchain stability.
- **ADR-008 — mock-first, labelled everywhere.** Mocks exercise the real
  contracts (quota, failures, download-retry) so the engine is proven before
  spending credits; mocks never masquerade as real output.

## 8. Repository layout

```
backend/    FastAPI app, connectors, migrations, pytest suite
frontend/   React + TypeScript studio UI (Vite), vitest suite
electron/   main/preload + unit-tested backend-process library
scripts/    cross-platform setup/dev/test/smoke helpers (Node)
docs/       this documentation set
data/       runtime data (gitignored): PROJECTS/, SYSTEM_DATA/
```
