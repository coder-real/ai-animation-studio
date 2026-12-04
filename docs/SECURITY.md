# Security Considerations

Threat model: a **local, single-user** production tool. We protect against
other local processes/websites reaching the API, accidental secret leakage
(logs, DB, git), and loss of credentials — not against a hostile OS user
(who would already own the machine).

## 1. Credentials — never plain text (M1 ✅)

- **Windows (production):** secrets live in **Windows Credential Manager**,
  DPAPI-protected per user, via the `keyring` library
  (`keyring.backends.Windows.WinVaultKeyring`). macOS Keychain / Linux
  Secret Service are used automatically on those platforms.
- SQLite stores only a `secret_ref` (e.g. `connection:<uuid>`) — a vault key
  name. API responses expose `has_secret: true/false`, never the value.
- **Development fallback (headless machines):** an encrypted Fernet file
  under `SYSTEM_DATA/KEYSTORE/` with owner-only key permissions. It exists
  **only** when no OS vault is available **and**
  `STUDIO_ALLOW_DEV_SECRETS=1` is explicitly set. It is labelled
  `dev-encrypted-file` in the API/UI and logs a warning. It is not equivalent
  to an OS vault and must not be used for valuable production keys.
- **No silent fallback:** with no vault and no flag, storing a secret fails
  with HTTP 503 and a clear message. Tests assert the secret never appears
  in the database, logs, or any API response.
- Connection deletion deletes the vault secret in the same operation.

## 2. Local API hardening (M1 ✅)

- Desktop mode binds **127.0.0.1 only** and generates a **per-launch random
  token** (Electron main → backend env → sandboxed preload → renderer).
  Every `/api` route except `/api/health` requires `X-Studio-Token`; the
  WebSocket accepts `?token=` (browsers cannot set WS headers). This blocks
  drive-by requests from websites (CSRF to localhost) and other local
  processes.
- CORS is restricted to the dev origins and Electron's `file://` origin
  (`null`); credentials mode is off.
- `X-Content-Type-Options: nosniff` on all responses.
- Dev/preview mode (this sandbox) intentionally runs without a token and
  binds 0.0.0.0 so the platform preview can reach it; that configuration is
  never used by the desktop shell.
- ⚠ M10 hardening: validate `Host` header in desktop mode (DNS-rebinding
  defence) and consider a named-pipe transport.

## 3. Electron hardening (M1 ✅)

`contextIsolation: true`, `nodeIntegration: false`, `sandbox: true`.
The preload exposes only `{apiBase, wsBase, apiToken}` — no Node APIs, no
IPC surface beyond that. Renderer loads either the dev URL or the built
`file://` bundle; no remote content is ever loaded.

## 4. Data at rest

- Production data (SQLite, media) is **not encrypted** by the app. On
  Windows, recommend BitLocker / device encryption for the data directory.
  SQLCipher is a possible M10 option if required; it adds native build
  complexity, so it is deliberately deferred.
- The data directory is gitignored; `.env*` is gitignored; the repo contains
  no secrets. Logs never include secret material (only vault key names).

## 5. Provider compliance (blueprint §2.5)

- No account rotation, no CAPTCHA solving, no consumer-session automation.
  Flow wrappers and LMArena bridges are explicitly excluded
  (docs/INTEGRATIONS.md).
- Credit scheduling pauses at capacity instead of evading limits.
- API keys are used only for their provider's official endpoints.

## 6. Dependencies & supply chain

- Pinned versions (docs/DEPENDENCIES.md); lockfiles committed
  (`package-lock.json`, frontend `package-lock.json`, requirements pins).
- Minimal dependency surface: no ORM, no migration framework, no UI kit,
  no cloud services. FFmpeg is an external binary the user installs
  (winget `Gyan.FFmpeg`); it is never downloaded silently by the app.
- ⚠ M10: `npm audit` / `pip-audit` pass, signed installer, update policy.

## 7. Known gaps (tracked, deliberate)

| Gap | When addressed |
|---|---|
| Host-header/DNS-rebinding check in desktop mode | M10 |
| Encrypted SQLite (SQLCipher) option | M10 (optional) |
| OS-vault integration test on real Windows | M1 acceptance on user machine |
| Secret redaction lint for future log statements | M2 code review checklist |
