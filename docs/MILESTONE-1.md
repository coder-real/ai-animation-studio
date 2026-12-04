# Milestone 1 — Application Foundation ✅

Completed 2026-12-04. Covers blueprint §18 tasks 1–15 (the full first
development assignment) and the Milestone-1 acceptance criteria.

## Implementation checklist (blueprint §18)

| # | Task | Status | Where |
|---|---|---|---|
| 1 | Git repository | ✅ | existing repo, working branch `arena/7e11be11-ai-animation-studio` |
| 2 | Project structure | ✅ | `backend/ frontend/ electron/ scripts/ docs/` |
| 3 | Electron shell | ✅ code + unit tests; ⚠ binary/launch verified on user machine | `electron/main.cjs`, `preload.cjs`, `lib/backend.cjs` |
| 4 | React + TypeScript | ✅ | `frontend/` (React 19.3, TS 5.9, Vite 7.3) |
| 5 | Python + FastAPI | ✅ | `backend/app` (FastAPI 0.165, Python 3.11) |
| 6 | Frontend ↔ backend connection | ✅ | Vite proxy (web) / preload bridge + token (desktop); live WS |
| 7 | SQLite | ✅ | WAL, FK enforcement, `SYSTEM_DATA/DATABASE/studio.db` |
| 8 | Database migrations | ✅ | transactional runner + `0001_foundation.sql`, idempotent, rollback-tested |
| 9 | Secure local configuration | ✅ | env-driven settings; OS-vault credentials; gated encrypted dev fallback; no plain-text secrets |
| 10 | Initial dashboard | ✅ | real stats, live activity, system status, provider attention, roadmap |
| 11 | Navigation structure | ✅ | all 8 sections; unbuilt pages honestly tagged with their milestone |
| 12 | Project creation & persistence | ✅ | CRUD + archive + restart-persistence tests |
| 13 | Provider registry interface | ✅ | catalog with verified statuses/capabilities; connection CRUD, test, usage |
| 14 | Mock AI + video connectors | ✅ | full submit→poll→download, quota, failure injection, download-retry semantics |
| 15 | Basic automated tests | ✅ | 49 backend + 14 frontend + 7 electron + 11 live smoke |

## Acceptance criteria (blueprint M1)

| Criterion | Result |
|---|---|
| Application launches on Windows | ⚠ **pending user-machine verification** — sandbox cannot download the Electron binary (GitHub release CDN outside network allowlist). Shell logic unit-tested; steps below. The identical UI runs now in the live web preview. |
| Frontend communicates with backend | ✅ verified through the Vite proxy (`/api/health`, full smoke suite) and in desktop design via preload bridge |
| Database persists records | ✅ `test_projects_survive_restart` recreates the app on the same data dir |
| Close/reopen without losing data | ✅ same test + idempotent migrations on reopen |
| No credentials in plain text | ✅ `test_secret_never_touches_database_or_api` scans DB/logs/files; vault-only storage; 503 on unavailable vault |

## Tests performed & results (2026-12-04)

| Suite | Command | Result |
|---|---|---|
| Backend unit/integration | `npm run test:backend` | **49 passed** |
| Frontend unit | `npm run test:frontend` | **14 passed** |
| Electron process lib | `npm run test:electron` | **7 passed** |
| Live end-to-end smoke | `npm run smoke` (stack running) | **11 passed** |
| Frontend typecheck + prod build | `npm run build` | ✅ clean, ~96 KB gzipped |

Coverage highlights: migration atomic rollback; restart persistence; two
projects stay independent; secret never in DB/API/logs; vault-unavailable
fails loudly; planned providers return clear 501; unsupported Flow returns
clear 501; quota exhaustion is non-retryable; failed download retries as
download (generation_attempts stays 1); token guard on HTTP + WS; live WS
activity broadcast; concurrent submits respect quota.

## How to run

**Windows (desktop):**
```powershell
git clone <repo> && cd ai-animation-studio
npm run setup            # npm installs (incl. Electron binary) + Python venv + pip
npm run dev:desktop      # Vite + Electron window (spawns its own token-protected backend)
# production-style local run:
npm run start            # builds frontend, launches Electron with file:// bundle
```
Requires Python ≥3.11 and Node ≥22 on PATH (or set `STUDIO_PYTHON`).

**Web/dev (any OS):**
```bash
npm run setup
npm run dev              # backend :8000 + frontend :5173 (proxied)
npm test                 # all suites
npm run smoke            # against the running stack
```

**Headless dev note:** with no OS keyring, set `STUDIO_ALLOW_DEV_SECRETS=1`
to enable the labelled encrypted dev vault (the sandbox preview does this).
On Windows the OS vault is used automatically — no flag needed.

## Known limitations (honest list)

1. **Electron launch unverified in sandbox** (binary download blocked by
   network allowlist). All shell logic is unit-tested; first launch on the
   user's Windows machine is the remaining acceptance step.
2. Mock connector job state is **in-memory per connection** — deliberate;
   the durable SQLite queue arrives in M8. Projects/connections/activity
   are fully durable today.
3. Real provider connectors (Arena, Claude, Google) are **researched and
   catalogued, not implemented** — M2/M6. Attempts to connect them return
   clear 501s; nothing is faked.
4. ffmpeg absent in sandbox → mock downloads are labelled placeholders
   (`is_real_video=false`); with ffmpeg installed they are real test clips.
5. AI Studio / Queue / Credits / Media screens are honest milestone
   placeholders, not simulations.

## Next: Milestone 2 — Account Management

Scope: real Arena connector (OpenAI-compatible route, `GET /v1/models`
connection test + model discovery), real Anthropic connector (Messages API,
models list), Google Cloud auth foundation for the M6 video connectors,
per-request usage recording into the (new) usage ledger migration, and
connection-test UX polish. Exit criteria: at least one real reasoning
provider authenticates, completes a structured task, and reports errors
correctly — with credentials proven to stay in the OS vault.
