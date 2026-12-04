# Testing Strategy & Current Results

Blueprint §16 categories, mapped to what exists today and what arrives later.

## Commands

```bash
npm test                 # everything: backend + frontend + electron
npm run test:backend     # pytest (49 tests)
npm run test:frontend    # vitest (14 tests)
npm run test:electron    # node:test (7 tests)
npm run smoke            # live E2E smoke vs running stack (11 checks)
npm run build            # typecheck + production build
```

## Category coverage

| Category | Today (M1) | Later |
|---|---|---|
| **Unit** | migrations splitter/runner, credential vaults, format/nav/api-base helpers, Electron process lib | engines per milestone |
| **Integration** | FE↔BE via TestClient + live proxy smoke; DB persistence; WS broadcast; token guard HTTP+WS | real connector auth tests (M2) |
| **Mock generation** | full submit→poll→download; quota exhaustion; FORCE_FAIL generation; download-once failure; concurrent submits vs quota; deterministic manifests | queue-level chaos (M8) |
| **Recovery** | restart persistence (new app instance, same data dir); idempotent migrations; atomic rollback of a broken migration | mid-production kill/resume with leased jobs (M8) |
| **Continuity** | spec inheritance is schema-designed; mock records references/frames in manifests | real inheritance + frame extraction tests (M7) |
| **Credit** | estimated-confidence snapshots; quota pause semantics; 501 for providers without usage APIs | renewal events, confirmed snapshots (M8) |
| **End-to-end** | live smoke: project → connection → test → usage → activity → cleanup | short episode pipeline (M8 mocks, post-M9 real) |

## Results — 2026-12-04

- Backend: **49 passed** (pytest 9.2, Python 3.11.2)
- Frontend: **14 passed** (vitest 3.2.7)
- Electron lib: **7 passed** (node:test, Node 22.22.3)
- Live smoke: **11 passed** against uvicorn 0.55 + Vite 7.3 proxy
- Build: clean typecheck; bundle ≈ 96.5 KB gzipped

## Security assertions (must never regress)

1. Secret absent from every persisted file outside the encrypted keystore.
2. Secret absent from all API responses (create/list/test).
3. Vault unavailable + no dev flag → 503, nothing half-created.
4. Token mode: 401 without header on all /api routes except health; WS
   closes 4401 without query token.
5. Planned/unsupported providers → explicit 501 (never a fake success).
6. Download failure keeps generation `succeeded`; retry increments
   `download_attempts` only.

## Environment notes

- Tests force the dev credential vault explicitly (headless CI); OS-vault
  path is selected automatically on Windows and is part of user-machine
  acceptance.
- ffmpeg-dependent assertions adapt to ffmpeg presence (placeholder vs real
  clip) so the suite passes on any machine.
