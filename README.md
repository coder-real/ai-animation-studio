# AI Animation Studio

A **local, Windows-first AI animation production platform**. One conversational
director delegates entire animated episodes: script → scenes → clips → video
generation → downloads → continuity → assembly — with all assets, records and
credentials owned locally.

> **Status: Milestone 1 (Foundation) complete — 2026-12-04.**
> Working software, not a mock-up: durable SQLite production records, secure
> credential vault, provider registry with verified integration statuses,
> live activity streaming, and mock connectors that exercise the real
> generation-queue contract. Real provider connectors land milestone by
> milestone — nothing is silently faked.

## What works today

- **Dashboard** — live production activity (WebSocket), system health,
  provider attention, roadmap.
- **Projects** — create/edit/archive/delete animation projects (style,
  audience, aspect, resolution, fps, preferred provider); survives restarts.
- **Accounts** — provider catalog verified against official docs
  (Arena ✅ API, Claude ✅ API, Gemini Omni Flash ✅ video API, Veo 3.1 GA ✅,
  Google Flow ❌ no official API), connection registry, connection tests,
  usage snapshots with honest confidence labels.
- **Mock connectors** — simulated reasoning + video generation with quota
  exhaustion, failure injection and download-retry semantics, proven by tests.
- **Security** — secrets only in the OS vault (Windows Credential Manager /
  DPAPI); per-launch local API token in desktop mode; no plain-text secrets
  anywhere.
- Honest milestone placeholders for AI Studio (M3), Queue (M6/M8),
  Credits (M8), Media Library (M4).

## Quickstart

Prerequisites: **Python ≥ 3.11**, **Node.js ≥ 22**. Optional: **FFmpeg**
(`winget install --id Gyan.FFmpeg`) — required from M9; makes mock clips real
test videos.

```bash
git clone <repo-url> && cd ai-animation-studio
npm run setup           # installs everything (Electron, frontend, Python venv)
```

**Windows desktop:**
```bash
npm run dev:desktop     # dev: Vite + Electron window (auto-spawns backend)
npm run start           # production-style: built UI in Electron
```

**Web / dev (any OS):**
```bash
npm run dev             # backend :8000, frontend :5173 (same-origin proxy)
```

**Tests:**
```bash
npm test                # backend 49 + frontend 14 + electron 7
npm run smoke           # 11 live checks against the running stack
```

Headless Linux dev without a system keyring: set `STUDIO_ALLOW_DEV_SECRETS=1`
to enable the clearly-labelled encrypted dev vault. On Windows the OS vault
is automatic.

## Architecture (six layers)

```
Electron shell ── spawns ──► FastAPI backend (loopback + launch token)
React/TS UI    ── HTTP/WS ─► routers → engine → connectors → providers
                                   └→ SQLite (WAL, migrations) + local files
                                   └→ OS credential vault (never SQLite)
```

- `backend/` — FastAPI app, provider-independent connector contract,
  transactional SQL migrations, pytest suite.
- `frontend/` — React 19 + TypeScript studio UI (Vite), vitest suite.
- `electron/` — main/preload + unit-tested backend-process management.
- `scripts/` — cross-platform setup/dev/test/smoke helpers.
- `docs/` — **read these**: [ARCHITECTURE](docs/ARCHITECTURE.md),
  [DATABASE](docs/DATABASE.md), [INTEGRATIONS](docs/INTEGRATIONS.md),
  [SECURITY](docs/SECURITY.md), [DEPENDENCIES](docs/DEPENDENCIES.md),
  [MILESTONE-1](docs/MILESTONE-1.md), [ROADMAP](docs/ROADMAP.md),
  [TESTING](docs/TESTING.md).
- `data/` (gitignored) — `PROJECTS/`, `SYSTEM_DATA/{DATABASE,LOGS,…}`.

## Integration policy

Every external service is an isolated connector with declared capabilities.
Unsupported operations return explicit errors. **No account rotation, no
CAPTCHA solving, no consumer-session automation** (which is why Google Flow —
no official API — is excluded in favour of the official Gemini Omni Flash and
Veo 3.1 APIs). Usage is always labelled **confirmed / estimated / unknown**;
balances are never invented. See [docs/INTEGRATIONS.md](docs/INTEGRATIONS.md).

## Roadmap

M1 Foundation ✅ → **M2 real Arena/Claude connectors** → M3 orchestrator →
M4 bibles/episodes → M5 planning → M6 video generation → M7 continuity →
M8 queue/credits → M9 FFmpeg post → M10 Windows release.
Details and exit criteria: [docs/ROADMAP.md](docs/ROADMAP.md).
