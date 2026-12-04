# External Integration Verification

**Verified: 2026-12-04** against official documentation wherever it exists.
This document is the source of truth for the provider catalog
(`backend/app/connectors/__init__.py`). Re-verify anything marked ⚠ before the
milestone that depends on it — providers change interfaces and prices often.

> Blueprint rule: a provider integration is not "complete" because a website
> opens. It must perform the actual operations the production engine needs.
> Unsupported operations are reported as unsupported — never faked.

---

## 1. Arena AI — ✅ official API exists (connector: Milestone 2)

Source: https://platform.arena.ai/docs/api (official, fetched 2026-12-04).

| Property | Verified value |
|---|---|
| OpenAI-compatible base | `https://api.arena.ai/v1` |
| Anthropic-compatible base | `https://api.arena.ai` (gateway root) |
| Auth | `Authorization: Bearer <key>`; Anthropic format also accepts `x-api-key` + `anthropic-version: 2023-06-01` |
| Endpoints | `POST /v1/chat/completions`, `POST /v1/responses`, `POST /v1/messages`, `GET /v1/models` |
| Keys | Created at platform.arena.ai dashboard → Keys (shown once) |
| Billing | Per request, charged to the workspace balance |
| Rate limits | All keys in a workspace share one limit; `429` includes `Retry-After` |
| Failure behaviour | **No automatic model fallback** — the engine must retry or switch models |
| Usage API | **Not documented.** Spend is visible in the dashboard only → our ledger records Arena usage as **ESTIMATED** |

Notes for the connector:
- `coding-router-preview` is tuned for coding tools (Claude Code, Codex,
  OpenCode). The studio should call **direct models** discovered via
  `GET /v1/models`; direct models need paid or promotional funds.
- Connection test = `GET /v1/models` with the key (also serves model discovery).
- ⚠ Verify at M2: structured-output support (`response_format` / tool calling)
  on the OpenAI-compatible route; if absent, use the Anthropic-format route
  or prompt-level JSON with strict schema validation + repair loop.
- Do **not** confuse this product with `are.na` (unrelated) or unofficial
  "LMArena bridge" projects that replay consumer session cookies and defeat
  CAPTCHAs — those violate blueprint §2.5 and are excluded.

## 2. Anthropic Claude — ✅ official API (connector: Milestone 2)

Sources: https://platform.claude.com/docs/en/api/overview,
https://platform.claude.com/docs/en/models/overview,
https://platform.claude.com/docs/en/about-claude/pricing (official, fetched 2026-12-04).

| Property | Verified value |
|---|---|
| Base | `https://api.anthropic.com` |
| Auth | `x-api-key` + `anthropic-version: 2023-06-01` |
| Endpoints | `POST /v1/messages`, `GET /v1/models`, `POST /v1/messages/count_tokens`, `POST /v1/messages/batches` (async, **50% discount**) |
| Current models | `claude-fable-5-2` ($8/$40 per MTok), `claude-opus-5-5` ($4/$20), `claude-sonnet-5-5` ($2/$10), `claude-haiku-5-5` (from $0.10/$0.50) |
| Context / output | 1M tokens in, 128K out (5.x family); adaptive thinking; tool use; vision |
| Limits | Tier-based RPM/TPM + monthly spend limits |
| Usage | Per-response token usage returned (confirmed per request). Account balance lives in the Console. ⚠ Admin API may expose org-level usage/cost reports — verify at M2 |

Notes:
- **A consumer Claude subscription is not API credit.** API keys come from the
  Claude Console with separate billing.
- Model IDs above are aliases; pin snapshot IDs in production settings once
  chosen (Models API lists them).
- Tokenizer note: Claude 4.7+ models produce ~30% more tokens for the same
  text than ≤4.6 models — relevant when estimating planning costs.
- Studio defaults (recommendation): `claude-sonnet-5-5` for story/director
  planning, `claude-haiku-5-5` for cheap classification/routing. Text planning
  is cheap relative to video: a full episode plan ≈ tens of thousands of
  tokens ≈ well under $1.
- Retired models to avoid: Sonnet 4.5 (retired 2026-11-30), Opus 4.1 (retired).

## 3. Google Flow — ❌ no official API (NOT integrated)

Sources: https://support.google.com/flow/answer/16526234 and
https://support.google.com/flow/answer/16353333 (official help), plus
independent reporting (wireflow.ai, gcn.com, toolcolumn.com, Nov–Dec 2026).

Verified facts:
- Flow is a **subscription web app**. Google publishes **no Flow endpoint,
  key or SDK**.
- Credits live on the Google account: **50/day free** for everyone; monthly
  extras: Plus +200, Pro +1,000, Ultra($100) +10,000, Ultra($200) +25,000.
  Credits are deducted when generation begins and **refunded within an hour**
  if generation fails or is filtered.
- Flow credits **cannot** pay for API usage, and API spend cannot buy Flow
  credits. There is no key a developer can plug into an app to bill Flow.
- Third-party "Flow API" services exist (e.g. useapi.net at $15/month,
  gflow-cli). They drive your signed-in browser session and **solve CAPTCHAs
  for you**. That is session automation to evade platform controls —
  explicitly forbidden by blueprint §2.5, and an account-restriction risk.
  **This studio will not integrate them.**
- ⚠ Secondary sources report Flow retires Veo 3.1 Fast/Quality in-app on
  2026-12-05, moving to Omni Flash. Immaterial to us (we don't automate Flow)
  but relevant if the user also works in Flow manually.

**Closest supported alternative (what we build instead):** the same underlying
video capability via official developer APIs — sections 4 and 5 below. The
user can still use Flow manually for experiments; the studio's automated
pipeline runs on supported APIs.

## 4. Google Gemini Omni Flash — ✅ official video API (connector: Milestone 6, primary)

Sources: https://aistudio.google.com/docs/video,
https://aistudio.google.com/docs/omni,
https://aistudio.google.com/docs/pricing (official, fetched 2026-12-04).

**Critical change:** Veo 3.1 Preview models on the Gemini API
(`veo-3.1-generate-preview`, `-fast-`, `-lite-`) were **shut down on
2026-10-22**. The supported Gemini API video model is now
**`gemini-omni-1.2-flash`** via the **Interactions API**.
(`gemini-omni-1.1-flash` auto-routes to 1.2 since 2026-12-03.)

| Property | Verified value |
|---|---|
| Auth | Google AI Studio API key (`GEMINI_API_KEY`), paid tier only — **no free tier for video** |
| SDK / REST | `google-genai` SDK: `client.interactions.create(model=..., input=..., response_format={...})`; REST returns a `steps` array with base64 `video/mp4` (`output_video` convenience is SDK-only) |
| Duration | Whole seconds **3–15** (default 10) |
| Audio | Native, always generated |
| Aspect ratios | 16:9, 9:16 |
| Resolution | 360p, 720p (default), 1080p (upscaled), 4K (upscaled) |
| Reference images | **Up to 6** — character/object consistency across shots |
| First/last frame | Interpolation supported, durations 3–10s |
| Extension | Multi-turn conversational extension up to **30s total** (3–10s per turn) |
| Reference videos | 3–10s clips: up to 3 reference videos; 11–15s clips: 1 (≤3s) |
| Editing | Conversational video editing across turns |

Pricing (official pricing page, paid tier, per 1M tokens):
- Input: **$1.50** (text/image/video). Output: $9.00 text, **$12.00 video**.
- Video tokens: 5,792/s at 720p → **≈ $0.07/s** (~$0.70 per 10s clip,
  ~$1.04 per 15s). 360p ≈ $0.023/s; 1080p ≈ $0.104/s; 4K ≈ $0.209/s.
- **Episode budget example:** a 10-minute episode ≈ 600s of video ≈
  **$42 at 720p** / **$14 at 360p** (draft pass), before retries and edits.
  The planning engine must preview this cost before execution (blueprint §17).

⚠ Verify at M6: async/long-running semantics of the Interactions API for
15s clips (the docs show a synchronous create; our worker will use generous
timeouts and treat it as submit→await→fetch), retry behaviour on safety
filters, and whether failed generations are billed (Veo billed only success;
Omni billing on failure needs confirmation).

## 5. Google Veo 3.1 GA — ✅ official, on Gemini Enterprise Agent Platform (connector: Milestone 6, secondary)

Source: https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/veo/3-1-generate
(official model card, fetched 2026-12-04). Formerly Vertex AI.

| Property | Verified value |
|---|---|
| Models | `veo-3.1-generate-001`, `veo-3.1-fast-generate-001` (GA 2025-11-17, retirement ≥ 2027-05-04); `veo-3.1-lite-generate-001` (preview) |
| Auth | Google Cloud service account / ADC — **not** a consumer Google login, **not** an AI Studio key |
| Duration | **4, 6 or 8s** (reference-image→video: 8s only) |
| Output | Up to 4 videos per prompt; 720p/1080p/4K; 24fps; `video/mp4`; 16:9 / 9:16 |
| Features | Text→video, image→video, first+last frame, **extend**, **reference (asset) images**, sound generation, C2PA content credentials |
| Input limits | Image ≤ 20MB; English prompts |
| Region | e.g. `us-central1` (check model availability page) |
| Pattern | Long-running operation: submit → poll operation → fetch result (fits our queue contract exactly) |

Pricing (per second, with audio; from Google Cloud rate card as reported by
multiple trackers — ⚠ re-verify on cloud.google.com pricing at M6):
- Veo 3.1: **$0.40/s** (720p/1080p), $0.60/s (4K); video-only $0.20/$0.40.
- Fast: $0.10–0.30/s with audio. Lite: $0.05–0.08/s with audio.
- 8s 1080p clip = **$3.20** standard / **$0.96** Fast.

⚠ **Consumption-mode flag:** the model card lists *Fixed quota* and
*Provisioned Throughput* as supported, and marks *Pay-as-you-go* and *Batch*
as **not supported**. Before committing to this connector, verify in the
Cloud console which consumption mode a new project actually gets — this
affects cost structure and is a gating question for M6.

## 6. Google account authentication (foundation: Milestone 2)

- For Cloud APIs (section 5) the correct credential is a **service account
  key or Application Default Credentials**, stored in the OS vault.
- If user-consented OAuth is preferred, use the OAuth 2.0 *installed
  application* flow with PKCE; refresh tokens go to the OS vault, never
  SQLite. Consumer Google sign-in has no purpose in the studio now that Flow
  is excluded.

---

## Usage visibility summary (drives the credit ledger)

| Provider | Balance/quota API | Ledger confidence |
|---|---|---|
| Arena | None documented (dashboard only) | **Estimated** from recorded requests |
| Anthropic | Per-request tokens confirmed; balance in Console; ⚠ Admin API TBD | Per-request **confirmed**, balance **estimated/unknown** |
| Gemini API (Omni) | Per-response tokens; spend in AI Studio/Cloud billing | **Estimated** |
| Agent Platform (Veo) | Cloud Quotas / Billing APIs | **Confirmed** where permitted |
| Flow | In-app only | **Unknown** (not integrated) |

## Explicitly excluded approaches

1. Unofficial LMArena session-cookie bridges (CAPTCHA/Cloudflare evasion).
2. Third-party Flow wrappers (useapi.net, gflow-cli) — browser-session
   automation + CAPTCHA solving against provider controls.
3. Rotating accounts to dodge free-tier limits (blueprint §2.5/§10).
4. Assuming consumer subscriptions (Claude Pro, Google AI Pro/Ultra) are API
   balances. They are not.
