# Phase 1 Backlog (V1 roadmap kick-off)

**Date:** 2026-11-14
**Source:** Phase 0 exit audit §3 (carried items) + ADR-008/009/010 + threat model open decisions
**Product anchor:** local-first AI agent with a polished chat UI (local Ollama first, cloud occasionally) — 2026-11-13 clarification

## Priorities

### P1 — Cloud adapter approval flow (ADR-009; last open security decision)
- Staged adapters: OpenAI first, Anthropic second; disabled by default.
- Keys in Windows Credential Manager (never in config files or .env).
- One-time approval with exact prompt/excerpt preview per request; zero cloud traffic without approval (verify by network capture).
- Model picker: label cloud models distinctly; show which adapter a request will use before approval.

### P2 — Resource guard diagnostics (T-09; Architecture v1.3.2 proposal, not yet approved)
- Diagnostics: free RAM, resident Ollama models, CPU load/clock, large memory consumers.
- Load warning at model resident size + 3 GB margin; pause indexing/OCR below threshold; one-loaded-model recommendation.
- First step: get the proposal approved or amended (owner: user), then implement read-only diagnostics in the app status area.

### P3 — Reminders (ADR-008)
- In-app reminders + Windows notifications + .ics export; no direct OS calendar integration.
- Requires a small scheduler in the backend and a reminders UI panel.

### P4 — Packaging/installer (ADR-010 carry-over)
- Installer (MSI/NSIS or equivalent), upgrade/uninstall path, cold-start measurement, SmartScreen/antivirus observations.
- Only if Phase 1 requires code signing, auto-update, or a real installer; folder+shortcut remains acceptable otherwise.

## Also deferred (lower priority)
- 100-prompt structured-output eval expansion (ADR-003) — revisit if structured-output scope grows.
- Representative-corpus embedding evaluation + Chroma integration (ADR-005) — only if document/personal-knowledge retrieval enters scope.
- Obsolete `qwen3.5:2b` tag cleanup in the Execution Plan (authorized document edit needed).
- RAM-rules reconciliation: which rule governs indexing/OCR (≥10 GB clean-run vs model+3 GB guard).

## Immediate hardening (already done in Phase 0 Step 22 verification pass)
- `app/desktop/run.py` now logs fatal native faults (faulthandler → app.log), unhandled thread/main-thread exceptions (excepthooks), and a normal-exit watchdog line — any future silent process death leaves evidence.
