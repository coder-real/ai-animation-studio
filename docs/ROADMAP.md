# Development Roadmap & Status

Milestone discipline (blueprint §14–15): each milestone ships working,
tested software; no milestone sacrifices existing functionality.

| Milestone | Scope | Exit criteria (summary) | Status |
|---|---|---|---|
| **M1 Foundation** | Electron shell, React/TS, FastAPI, SQLite + migrations, secure config, dashboard, navigation, projects CRUD, provider registry, mock connectors, tests | App launches (Windows verification pending user machine), FE↔BE connected, data persists across restarts, no plain-text secrets | ✅ **complete 2026-12-04** (see MILESTONE-1.md) |
| **M2 Account management** | Real Arena + Anthropic connectors, Google Cloud auth foundation, connection testing against live APIs, capability records, usage ledger migration | Authorized connections add/remove; real auth errors handled; unsupported ops clearly reported; secrets stay in OS vault | next |
| **M3 AI orchestrator** | Central chat, conversation persistence, model selection, agent registry, structured delegation, error/correction loop | One assistant interprets an animation request and delegates structured tasks; context persists | planned |
| **M4 Project manager** | Episodes, Character Bible, Environment Bible, reference-image management, script storage, scene manager | Multiple projects with independent continuity; episodes editable; all durable | planned |
| **M5 Episode planning** | Script → scenes → shots → clips, prompt generation, continuity sheets, cost preview, plan approval | One instruction yields a structured, editable plan with per-clip specs and references | planned |
| **M6 Video generation** | Gemini Omni Flash connector (primary), Veo 3.1 GA connector (secondary), submit/monitor/download, file verification | ≥1 real integration end-to-end; download failures never regenerate; records saved | planned |
| **M7 Continuity engine** | Clip inheritance, previous-frame references, bible injection, continuity validation, visual review | Correct context per clip; dependent clips get previous-frame refs; problems flagged | planned |
| **M8 Automation & credits** | Durable queue, provider-aware scheduler, credit ledger, renewal monitoring, bounded retries, pause/resume, crash recovery | Jobs survive restarts; limits respected; completed clips never regenerated; confidence-labelled usage | planned |
| **M9 Post-production** | FFmpeg assembly, audio, subtitles, preview/final renders, production reports | Correct order; originals intact; playable final; report lists missing/failed assets | planned |
| **M10 Optimisation & release** | Performance, error reporting, backup/recovery, Windows installer, docs, security review, full E2E | Installs on Windows; recovery works; test episode end-to-end; user docs | planned |

## First end-to-end test (blueprint §16 — gates scaling to long episodes)

Two characters, one environment, three scenes, 6–10 clips, one soundtrack:
request → script → scene plans → prompts → generate → download → continuity
check → assemble → save → restart → history intact. Runs on mock providers
first (M8), then on a real provider (post-M9) before any 10-minute episode.

## Standing risks (blueprint §17) — current posture

- **Flow has no API** → resolved: excluded with documented alternatives
  (INTEGRATIONS.md §3–5).
- **Provider interface churn** (Veo shutdown proved this real) → connectors
  isolated; catalog carries verification dates; re-verify flags at each
  milestone.
- **Credit accuracy** → confidence-labelled ledger; never invent balances.
- **Costs** → plan preview with per-clip cost estimates before execution
  (Omni 720p ≈ $0.07/s; a 10-min episode ≈ $42 before retries).
- **Crash/interruption** → WAL + transactional migrations today; leased job
  recovery in M8.
