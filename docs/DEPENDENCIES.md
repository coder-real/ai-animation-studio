# Dependencies & Versions

Chosen and verified 2026-12-04. Principle: stable, conservative majors; no
unnecessary infrastructure; everything runs locally.

## Runtime requirements (user machine)

| Requirement | Version | Notes |
|---|---|---|
| Windows | 10/11 x64 | primary target; dev also works on macOS/Linux |
| Python | ≥ 3.11 | 3.11.2 used in development |
| Node.js | ≥ 22 LTS | 22.22.3 used; needed for dev + Electron build |
| FFmpeg | any recent | **external install** — `winget install --id Gyan.FFmpeg` (or choco). Needed from M9 (assembly); mock clips become real test videos when present. Not bundled yet. |

## Backend (Python, pinned in `backend/requirements.txt`)

| Package | Pinned | Role |
|---|---|---|
| fastapi | 0.165.1 | API framework |
| uvicorn[standard] | 0.55.0 | ASGI server (websockets 17.4, uvloop 0.23.0, httptools 0.9.0, watchfiles 1.3.0) |
| pydantic | 2.14.4 | structured data contracts |
| pydantic-settings | 2.16.4 | env-driven settings |
| keyring | 25.7.0 | OS credential vault (Windows Credential Manager / DPAPI) |
| cryptography | 51.0.1 | Fernet dev-fallback vault |
| httpx | 0.29.0 | HTTP client (tests now; real connectors M2/M6) |
| starlette | 1.10.0 | transitively via FastAPI |
| pytest (dev) | 9.2.0 | test suite |

Resolved transitive pins of note: anyio 4.16.0, pydantic_core 2.50.5.

Notes:
- Starlette 1.10 emits a deprecation nudge toward `httpx2` for its
  TestClient. httpx 0.29 is the supported client for this milestone; the
  warning is filtered in pytest config. Revisit at M10.
- Deliberately **not** used: SQLAlchemy/Alembic (ADR-002/003), Celery/Redis
  (SQLite-backed queue is sufficient locally), any cloud SDK until its
  milestone (google-genai / google-auth arrive at M6).

## Frontend (`frontend/package.json`, lockfile committed)

| Package | Pinned | Role |
|---|---|---|
| react / react-dom | 19.3.1 | UI |
| react-router-dom | 7.18.7 | HashRouter (works under file:// and proxy) |
| typescript | 5.9.3 | conservative major (7.x exists; deferred) |
| vite | 7.3.8 | dev server + build (8.x exists; deferred) |
| @vitejs/plugin-react | 5.2.0 | React transform |
| vitest | 3.2.7 | unit tests |
| @types/react / @types/react-dom | 19.3.x | types |

No UI kit, no state library, no CSS framework — hand-rolled design system
keeps the bundle at ~96 KB gzipped and the supply chain small.

## Desktop shell (root `package.json`)

| Package | Pinned | Role |
|---|---|---|
| electron | 45.6.1 | Windows desktop shell |
| concurrently | 10.1.0 | dev orchestration |

## Environment constraints observed in this sandbox

- **Electron binary cannot download here.** `@electron/get` fetches from
  GitHub release assets, which redirect to a CDN outside the sandbox's
  network allowlist. The shell code is complete and unit-tested
  (`electron/lib/backend.test.cjs`, 7 tests); the binary installs normally
  on a user machine via `npm install`. Desktop launch verification is
  therefore a user-machine step (see MILESTONE-1.md).
- PyPI and registry.npmjs.org are reachable, so all Python/JS packages above
  installed and are fully tested here.
- ffmpeg is not installed in the sandbox → mock video downloads produce
  labelled placeholder files (`is_real_video=false`); with ffmpeg present
  the same code path renders real test clips.

## Cost-relevant provider facts (planning inputs, not app dependencies)

- Gemini Omni Flash video: ≈ $0.07/s at 720p → 10-min episode ≈ $42 before
  retries. No free tier.
- Veo 3.1 (Agent Platform): $0.40/s standard with audio; Fast $0.10/s (720p).
- Claude Sonnet 5.5: $2/$10 per MTok — episode planning is well under $1.
- Arena: per-request workspace billing; direct models need funded balance.
- Flow: subscription credits; **not usable via API** (excluded).
Details and sources: docs/INTEGRATIONS.md.
