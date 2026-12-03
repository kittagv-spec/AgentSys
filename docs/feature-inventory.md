# AgentSys — Source-Based Feature Inventory

**Date:** 2026-11-15 · **Version:** 0.1.1 (schema v6) · **Source:** actual code in `D:\AgentSys`, verified this session (Phase 3–5 local test suites, frontend build, cloud-traffic verifier).

Purpose: an accurate distinction between implemented, partially implemented, planned, and untested features before any release-readiness claim.

> **2026-11-16 update (supersedes the phase-status lines below, not the per-feature evidence rows):**
> Current source is **0.1.8-pre (schema v8)**. Phases 6 (memory), 7 (approved file actions), 8
> (allowlist/source attribution), 9 (cloud escalation), and 10 (backup/restore validation) are all
> **implemented in source and test-verified**: full suite **173 passed / 22 named-gap skips** on
> Python 3.12 and 3.13. Phase 9 adds: unified `ModelRouter` (`app/backend/router.py`; local-first
> default, manual override wins, monthly-budget gate, cloud target-share policy), per-request usage
> metering (`usage_events` table, migration v8; cost figures are labelled ESTIMATES), the key
> facility (`/api/keys` GET/POST/DELETE via Windows Credential Manager CredWriteW/CredDeleteW —
> secrets never echoed), and the India-market scaffold (`app/backend/market.py` +
> `/api/markets/status|quotes`: reports NOT CONFIGURED, fails closed, never fabricates prices —
> blocked on the user's NSE-vs-vendor decision). Settings UI gained Cloud keys, Cloud routing, and
> Markets sections. A 56-requirement acceptance suite (`app/backend/test_need1_acceptance.py`,
> requirement-ID-mapped) plus an honest coverage matrix (`docs/phase0/needs1-coverage-matrix.md`)
> now document ground truth: ✅30 🟡14 ❌12 of 56. Release 0.1.8 (first with the app icon set,
> `assets/`) is being rebuilt from this state.

## 1. Implemented and tested

| Feature | Source | Evidence |
|---|---|---|
| Chat backend (SSE streaming, TTFT/tok-s metrics, cancel persistence, keep-alive + prompt prefix, Ollama error handling) | `app/backend/main.py`, `model_provider.py`, `ollama_client.py` | Live validation 2026-11-15 (multi-turn, prefix reuse, cancel, restart) |
| Persistence (SQLite WAL, migrations v1–v5, local+UTC timestamps, rename/truncate) | `store.py` | 65/65 tests; history-survives-restart check |
| Chat agent loop, read-only tools (`get_datetime`, `list_directory`, `read_text_file`) with approved-folder scope | `main.py`, `tools.py` | 65/65 tests; live e2e (earlier phases) |
| Web tools (`web_search` Tavily, `fetch_page` + SSRF guard), Web switch default OFF | `web_tools.py` | 65/65 tests; live Tavily call |
| Cloud adapters (OpenAI / Anthropic / Gemini), Credential Manager key storage (CredReadW, non-interactive) | `ollama_client.py` | Offline traffic verifier: 0 unconfigured / 1 approved / 0 replay |
| Cloud approval flow (payload hash + nonce + expiry, one-time consume, rate limits, audit) + tool-loop proposals (`openai_chat`, `gemini_chat`) | `approvals.py`, `main.py` | 65/65 tests incl. replay/expiry/rate-limit |
| Reminders (scheduler, CRUD, `.ics`, notification) | `main.py`, ADR-008 | 65/65 tests; live due-reminder check |
| Diagnostics + resource guard (free RAM, CPU, loaded models, +3 GB margin warning) | `main.py` | 65/65 tests; live check |
| Security skeleton (API token auth, Host/Origin guard, correlation IDs, WAL checkpoint shutdown, sidecar + Job Object supervision, first-run wizard) | `main.py`, `desktop/sidecar.py`, `desktop/jobserver.py`, `desktop/run.py` | 65/65 tests; live 401/200 checks |
| Phase 3 bounded runtime (14-state machine, durable journal, typed versioned contracts incl. AST `calculate`, deterministic policy, payload-bound approvals, recipe-first planner with 3-step free-form cap, run manager: per-tool timeout/deadline/retry/cancel/crash recovery, `/api/runtime/*` REST+SSE, ActivityTimeline UI) | `run_state.py`, `run_store.py`, `contracts.py`, `tool_registry.py`, `policy.py`, `planner.py`, `run_manager.py`, `runtime_service.py`, `components/ActivityTimeline.tsx` | 40/40 Phase 3 tests; exit record `docs/phase0/phase3-exit.md` |
| Phase 3.5 model-as-planner | `model_planner.py`, `runtime_service.py`, `main.py`, `tool_registry.py` | 11 Phase 3.5 tests; exit record `docs/phase0/phase35-exit.md` |
| Phase 4 document knowledge base | `scanner.py`, `extractors.py`, `ingestion.py`, `ingestion_store.py`, `main.py`, frontend Knowledge Base modal | 22 Phase 4/5 tests; frontend build; exit record `docs/phase0/phase45-exit.md` |
| Phase 5 grounded retrieval | `retrieval.py`, `doc_tools.py`, `ingestion.py`, `ingestion_store.py` | Router, RRF, filters, abstention, SQLite vectors, and lexical fallback tested; exit record `docs/phase0/phase45-exit.md` |
| Chat UI (markdown/GFM/code highlight/copy, regenerate, rename, export, model picker groups local/Ollama-cloud/OpenAI/Anthropic/Gemini, folders modal + native picker, web toggle, settings modal, diagnostics banner, timestamps, Phase 3 colors) | `app/frontend/src/*` | `npm run build` passes; browser-verified |
| Packaging (portable ZIP, NSIS installer, MSI/WiX, install/uninstall scripts, backup/restore scripts) | `dist/`, `installer/`, `scripts/` | Silent install/upgrade/uninstall verified; hashes recorded in PendingList §3 |
| CI (backend pytest 3.12+3.13, frontend build) | `.github/workflows/ci.yml` | Workflow committed |

## 2. Partially implemented

| Feature | State | Gap |
|---|---|---|
| Cloud adapters (live path) | Code complete; prior Gemini live capture succeeded (`gemini-3-flash-preview`) | Live OpenAI (429 quota), Anthropic (no key), `gemini-3.8-flash` (key restriction) — **user-owned, deferred until all phases complete** |
| MSI quality | Builds/installs correctly | ICE38/ICE64 per-user warnings accepted (HKCU keypath hardening pending) |
| Config-JSON model/secret registry | Deferred by direction | Not started |

## 3. Untested (external gates)

| Gate | Blocker |
|---|---|
| Clean-machine regression (cold start, offline, install/upgrade/uninstall, SmartScreen, data preservation) | Windows Sandbox now enabled + launched (user-confirmed) — test execution pending |
| SmartScreen / download-prompt behavior | Requires code signing + reputation, or controlled unsigned test |
| Code signing | No OV/EV certificate or Azure Trusted Signing; SignTool installed and verified |
| PDF/OCR ingestion quality | `pypdf` 7.1.0 candidate locked; representative-document comparison pending (Phase 4) |
| Retrieval/grounding acceptance evidence | Phase 0 evaluation deferred with corpus caveats (ADR-003/005); Phase 5 scope |

## 4. Planned (not started)

Phases 6–10 per Execution Plan v1.3.2: memory, approved file actions, elevated integrations, cloud escalation, packaging & hardening.

## 5. Known benchmark-evidence caveats (recorded, not blockers)

- `cold_prefill_tps_*` in `bench2.py` computes prefill throughput, not TTFT (documented defect).
- Recorded Ollama RAM (~0.07 GB) not credible; validate with proper measurement before decisions.
- Phase 0 embedding corpus was plan-document-only smoke test (ADR-005 deferral).
- Round-2 chat speeds invalid (machine contention) per plan v1.3.2; Round 3 clean-run protocol exists in `bench2.py` v2.1.
