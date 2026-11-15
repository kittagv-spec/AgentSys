# Phase 1 Backlog (V1 roadmap kick-off)

**Date:** 2026-11-14 (status updated 2026-11-14)
**Source:** Phase 0 exit audit §3 (carried items) + ADR-008/009/010 + threat model open decisions
**Product anchor:** local-first AI agent with a polished chat UI (local Ollama first, cloud occasionally) — 2026-11-13 clarification

## Status at a glance

- **Formal Execution Plan Phase 1 (secure skeleton): COMPLETE (2026-11-14), with deferred external validation.** Stage A+B+C+D delivered and verified: migrations (v1–v4), settings/switches, token auth + Host/Origin guard, correlation IDs/logs, WAL checkpoint, sidecar + Windows Job Object, graceful shutdown, first-run wizard, tool-loop cloud approval (hash/expiry/one-time/rate-limit/audit, expiry countdown, audit UI/history), OpenAI/Anthropic/Gemini adapters and picker routing, install/uninstall + Add/Remove Programs, settings/token UX, portable release, NSIS+MSI installers, offline traffic harness, automated tests (25/25 on Python 3.12 and 3.13), CI. **Deferred (non-blocking to implementation, required for specific release/capture gates):** clean-machine regression (Sandbox elevation / clean Win11 VM), Gemini 3.8 live validation (skipped), OpenAI/Anthropic live captures (keys/credits), and code signing + SmartScreen/reputation (**required before public distribution**).
- **P1 cloud approval flow: DONE (implementation/policy verified; live provider captures deferred).** Adapters (OpenAI, Anthropic, Gemini), picker groups, exact-payload approval, tool-loop pause/claim for `openai_chat`/`gemini_chat`, persistence, rate limit, audit logs + Settings history, expiry countdown, and offline zero-traffic/one-shot/replay verification all implemented. Gemini: keys imported from `D:\Keys\.env` (2026-11-14); `gemini-3-flash-preview` proven via live `/api/cloud/approved` → `OK` (audit `used`). `gemini-3.8-flash` listed but timed out in this environment; read timeout configurable (`AGENTSYS_GEMINI_READ_TIMEOUT`, default 120s), defaults `gemini-3-flash-preview,gemini-3.8-flash,gemini-2.5-flash-lite`. **Gemini 3.8 live validation skipped.** OpenAI key returns `429 insufficient_quota/credit_balance_exhausted`; Anthropic key absent. **OpenAI/Anthropic live captures deferred.**
- **P2 resource guard: DONE (read-only).** `/api/diagnostics` + UI banner; pause/refuse deferred to Phase 2 (ADR-011).
- **P3 reminders: DONE.** Scheduler, notifications, CRUD, `.ics`; ADR-008 accepted.
- **P4 installer/packaging: DONE for internal/unsigned release; signing/public-distribution gate deferred.** Per-user NSIS (`dist\AgentSys-0.1.1-setup.exe`, rebuilt 2026-11-14 22:29:55, SHA256 `D0212184762971ABBD51CD5E336941959442141DB8CD01648DBD7D719F061E0D`) and MSI (`dist\AgentSys-0.1.1.msi`, rebuilt 22:26:00, SHA256 `1238055C18085ACAC5203D7689F9D45585EF8B798AE932287B7D40FDAAF840C4`) built from current source; ZIP `dist\AgentSys-0.1.1-win-x64.zip` (22:25:57, SHA256 `A67006A848890FCBC1C1E063451FB460FC129C5B4905E4545865C7A8D411D62B`). Defender custom scans: no threats. Silent NSIS install/uninstall and MSI install/uninstall verified (files/shortcuts/ARP removed as applicable, `%LOCALAPPDATA%\AgentSys\prototype` data preserved). **Code signing + SmartScreen deferred (required before public distribution).** Clean-machine regression pending (Sandbox elevation / clean Win11 VM). Backup/restore scripts exist; rollback = reinstall previous release (data untouched).

## Phase 1 exit — 2026-11-14

**Acceptance (met):** secure skeleton foundations, sidecar/Job Object lifecycle, token/host/origin/correlation-id safeguards, cloud approval policy and tool-loop wiring with offline zero-traffic proof, adapters/UI/audit, reminders, diagnostics, per-user installers with verified uninstall-data safety, backup/restore, and automated tests (25/25 on 3.12 & 3.13) + offline cloud traffic verification.

**Exit evidence:** unsigned NSIS/MSI/ZIP artifacts rebuilt and hash-recorded (above); Defender scans clean; NSIS+MSI silent install/uninstall verified with user data preserved.

**Explicitly deferred (carried, with gates):** clean-machine/Sandbox regression (needs elevation/clean VM); Gemini 3.8 live validation (skipped); OpenAI/Anthropic live network captures (funded/valid keys); code signing + SmartScreen/reputation **required before any public/customer distribution**. Live-capture and signing evidence must be added when performed.

**Handoff:** Phase 2 (Local chat) and Phase 3 (Bounded agent runtime) implementation proceeded on 2026-11-14/15 per Execution Plan v1.3.2 while honoring deferred gates above. Phase 2: `ModelProvider`/`OllamaProvider`, refactored streaming, local+UTC timestamps, TTFT/token metrics, cancel/timeout/offline handling, chat UI updates, stable prefix + keep-alive. Phase 3: run state machine + durable journal (`run_store.py`, schema v5), typed tool registry + contracts, deterministic policy engine, payload-bound one-time approvals, planner + recipes, run manager/executor with budgets/cancellation/retry/deadline, crash recovery, `/api/runtime/*` + activity timeline UI. Backend tests 65/65 (25 smoke + 40 Phase 3) and frontend build pass; offline cloud traffic verifier unchanged. Phase 3 exit record: `docs/phase0/phase3-exit.md`. Config-JSON model/secret registry and MSI ICE38/ICE64 hardening remain optional follow-ups.

## Priorities

### P1 — Cloud adapter approval flow (ADR-009; last open security decision)
- Staged adapters: OpenAI first, Anthropic second; disabled by default.
- Keys in Windows Credential Manager (never in config files or .env).
- One-time approval with exact prompt/excerpt preview per request; zero cloud traffic without approval (verify by network capture).
- Model picker: label cloud models distinctly; show which adapter a request will use before approval.
- Gemini adapter: native `generativelanguage.googleapis.com/v1beta`, key from Credential Manager target `AgentSys-Gemini`, models `gemini-2.0-flash`/`gemini-2.5-flash` (configurable). Key import: `scripts/import_cloud_keys.ps1 -EnvFile D:\Keys\.env`. Live check: `scripts/verify_gemini_live.py`.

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
