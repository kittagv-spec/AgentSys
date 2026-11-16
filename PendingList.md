# AgentSys Pending List

**Updated:** 2026-11-16  
**Current state:** Host-PC acceptance items 1–6 passed against frozen 0.1.6; 0.1.7 was rebuilt and hashed. Memory wiring/review UI and Phase 8 allowlist/source attribution are now complete in source. Phase 10 backup/restore validation passed against schema v7. A subsequent release rebuild is intentionally skipped for this task and remains required before distributing these latest source changes.
**Repo:** `D:\AgentSys` (source ahead of packaged 0.1.7; schema v7; 0.1.6 and 0.1.7 artifacts preserved)

## 1. Phase 1 — Exit status (closed with deferred gates)

| # | Item | Status | Owner / Blocker | Notes |
|---|------|--------|------------------|-------|
| 1.1 | Clean-machine regression | ⏸ Deferred (external gate) | Requires elevated Windows Sandbox (`Containers-DisposableClientVM`) or a clean Windows 11 VM | Phase 1 implementation complete; regression evidence still required when environment available (cold start, offline behavior, NSIS+MSI silent install/upgrade/uninstall, SmartScreen/download prompts, user data preserved). |
| 1.2 | Record clean-machine evidence & final gate evidence | ⏸ Deferred (external gate) | Depends on 1.1 and live/signing captures | Phase 1 marked complete with deferred gates; add evidence to docs/ADRs when performed. |

## 2. Deferred by user / external (not blocking local Phase 1 code work now)

> **Owner note (2026-11-15):** Items 2.1–2.3 will be performed **by the user personally, only after all remaining phases (3–10) are complete**. Do not attempt these in any agent session; they are intentionally out of scope until the user takes them up.

| # | Item | Status | Blocker | Notes |
|---|------|--------|---------|-------|
| 2.1 | Gemini 3.8 Flash live validation | ⏸ Skipped (for now) | Network/latency in this environment; user skipped | `gemini-3.8-flash` listed for generateContent but timed out here (60–90s). Defaults prefer proven fallback `gemini-3-flash-preview`; Gemini read timeout configurable via `AGENTSYS_GEMINI_READ_TIMEOUT` (default 120s). Retry `python scripts\verify_gemini_live.py` or in-app approved call on responsive network; capture audited `used` success. |
| 2.2 | Live OpenAI capture | ⏸ Deferred | No funded/credited key | Key imported but live chat returned `429 insufficient_quota` / `credit_balance_exhausted`. When available: add funded key, re-import (`scripts\import_cloud_keys.ps1`), perform one-shot approval flow with replay denial and network-capture/zero-extra-request evidence. |
| 2.3 | Live Anthropic capture | ⏸ Deferred | No `ANTHROPIC_API_KEY` / `AgentSys-Anthropic` credential | When available: import key, perform same one-shot approval/replay/network-capture validation. |
| 2.4 | Code signing & SmartScreen/reputation | ⏸ Deferred (required before public distribution) | Certificate (OV/EV or Azure Trusted Signing) + signing flow | SignTool installed (`C:\Program Files (x86)\Windows Kits\10\bin\10.0.28000.0\x64\signtool.exe`). Sign EXE/MSI/shipped binaries with SHA-256 + RFC3161 timestamp, verify `/pa`, re-test SmartScreen/download prompts. Keep artifacts unsigned/internal-only until then. |

## 3. Phase 1 artifacts — current (unsigned, internal testing)

> **2026-11-16 update:** Host-PC functional acceptance items 1–6 passed against the installed/frozen 0.1.6 runtime: Ollama 0.40.16 discovery (28 models), chat SSE streaming, Tavily search through the installed agent loop, ingestion/indexing, retrieval with citation metadata, and Web e2e. Phase 6 memory and Phase 7 approved file actions are now in source; release 0.1.7 is the first rebuild after the queued `app\desktop\run.py` escape correction. Preserve 0.1.6 artifacts.
>
> | Artifact | SHA256 |
> |---|---|
> | `dist\AgentSys-0.1.6-setup.exe` (baseline) | `B592C46DD8FE35E02D01BBDB2A0E5DED8C5F65B934806CFFD6A6F7A6ACE18AB8` |
> | `dist\AgentSys-0.1.6-win-x64.zip` (baseline) | `762EE3777EC459AB05CD14D11D47FD7638C00D2FD498D50DF01F56EF91FB2F33` |
> | `dist\AgentSys-0.1.7-setup.exe` | `A8EA82E93D8AA5A8E75ADC079C86A52EC30CC6ABAECFDC1CC42539BDDF8F6937` |
> | `dist\AgentSys-0.1.7-win-x64.zip` | `921552C419B8B13EC964DD56C30C7728D409A5F66323CE844DF19F5352FB1680` |
> | `dist\AgentSys-0.1.1-setup.exe` / `.msi` / `-win-x64.zip` | see history (hashes verified 2026-11-15) |

| Artifact | Build time | SHA256 | Checks |
|----------|------------|--------|--------|
| `dist\AgentSys-0.1.1-setup.exe` (NSIS) | 2026-11-14 22:29:55 | `D0212184762971ABBD51CD5E336941959442141DB8CD01648DBD7D719F061E0D` | Silent `/S` install & uninstall verified (files/shortcut/HKCU ARP removed, user data preserved). Defender: no threats. |
| `dist\AgentSys-0.1.1.msi` | 2026-11-14 22:26:00 | `1238055C18085ACAC5203D7689F9D45585EF8B798AE932287B7D40FDAAF840C4` | Silent install/uninstall verified (install dir/shortcut/ARP removed, user data preserved). Defender: no threats. |
| `dist\AgentSys-0.1.1-win-x64.zip` | 2026-11-14 22:25:57 | `A67006A848890FCBC1C1E063451FB460FC129C5B4905E4545865C7A8D411D62B` | Integrity checked. Defender: no threats. |

**Verified automated checks:** `app/backend/test_smoke.py` 25/25 on Python 3.12 and 3.13; `scripts/verify_cloud_traffic.py` OK (offline: 0 unconfigured, 1 approved, 0 replay).

## 4. Optional / hardening follow-ups (can be scheduled)

| # | Item | Notes |
|---|------|-------|
| 4.1 | Per-user MSI ICE38/ICE64 hardening | Replace harvested file keypaths with HKCU registry keypaths (current MSI builds/installs correctly; validation warnings accepted). |
| 4.2 | Config-JSON model/secret registry | Unified config for local Ollama, Ollama cloud, and cloud providers with parameter details and secret lookup from `.env`/Credential Manager. **Deferred until after Phase 1 exit** (per direction). |
| 4.3 | Rebuild/re-scan artifacts after any code change | Frontend build → `scripts/build_release.ps1` → `scripts/build_installer.ps1` / `scripts/build_msi.ps1` → hashes + Defender scan (+ sign if available). |

## 5. Phase 2–10 roadmap (not started; per Execution Plan v1.3.2)

| Phase | Focus | High-level tasks (plan) | Est. |
|-------|-------|--------------------------|------|
| 2 | Local chat | ✅ **Complete — implementation + runtime validation (2026-11-15):** Ollama adapter behind `ModelProvider` (`app/backend/model_provider.py`, `OllamaProvider`), SSE streaming refactored to provider in `/api/chat` and `/api/agent`, conversation/message persistence with local + UTC timestamps, stop/cancel persistence, timeout/offline/connect error handling, token/latency metrics (TTFT/elapsed/tokens/s/prompt/output), chat UI updates (markdown/code highlight/copy/regenerate/export/sidebar/rename), stable prompt prefix and keep-alive settings. Backend tests 25/25 (Python 3.12 and 3.13) and frontend build pass. **Runtime validation (live Ollama 0.40.16, 2026-11-15, `scripts/verify_phase2_runtime.py`, results in `.work/phase2_runtime_results.jsonl`):** multi-turn offline chat passes (context marker carried across turns; cold-load TTFT 22.99 s, warm 0.44–0.97 s); second-call TTFT/prefix-reuse observed on identical 8-token prompt (cold-run prompt-eval 376 ms → 131 ms, TTFT 0.757 s → 0.490 s; warm-run flat at ~130 ms as already cached); cancel-within-seconds abort at 2.07 s captured partial text with no exception; history survives restart (Store close/reopen round-trip, 2/2 messages, schema v4). | 1–2 weeks |
| 3 | Bounded agent runtime | ✅ **Complete — implementation + tests (2026-11-15):** run state machine (`run_state.py`) + durable journal (`run_store.py`, store migration v5: runs/run_steps/audit_events/step_approvals), typed versioned tool registry + contracts (`contracts.py`, `tool_registry.py` with AST calculator + echo), deterministic policy engine (`policy.py`, allow/deny/require-approval with a Fixed-On invariant), payload-bound one-time expiring approvals with nonce (`approvals.py`), planner + recipe framework (`planner.py`, recipe-first routing, 3-step free-form cap), run manager/executor with per-tool timeout, run deadline, retry-on-transient, one-repair, and cancellation (`run_manager.py`), crash-recovery rules (`recover_interrupted`), REST + SSE API (`/api/runtime/*` in `main.py`), activity timeline UI (`components/ActivityTimeline.tsx`). Tests: `test_phase3.py` 40/40 (state machine, policy incl. 500-case invariant, contracts, approvals, planner/recipes, budgets/retries/deadline/cancellation, crash recovery, restart durability) + smoke 25/25 = 65/65; frontend build passes; offline cloud traffic verifier unchanged. Exit record: `docs/phase0/phase3-exit.md`. | 2–3 weeks |
| 4 | Document knowledge base | ✅ **Complete — implementation + local regression tests (2026-11-15):** native folder picker and Knowledge Base UI; approved-scope enforcement; scanner ignore/size/reparse safeguards; incremental extraction, chunking, source/document persistence, and cooperative indexing. Exit record: `docs/phase0/phase45-exit.md`. | 2–3 weeks |
| 5 | Grounded retrieval | ✅ **Complete — implementation + local regression tests (2026-11-15):** Off/Smart/Always router, SQLite FTS5, optional local Ollama dense embeddings, RRF, filters, abstention, and `search_documents` runtime contract. SQLite accepted in ADR-005. Exit record: `docs/phase0/phase45-exit.md`. | 2–3 weeks |
| 6 | Memory | ✅ **Complete — implementation + focused tests (2026-11-16):** rolling per-session user-context summary, candidate extraction from user messages only, and conservative sensitive-data redaction/flagging. | 1–2 weeks |
| 7 | Approved file actions | ✅ **Complete — implementation + focused tests (2026-11-16):** approved-scope UTF-8 writes, unified-diff preview endpoint, backup-on-replace, atomic replacement, and exact-payload one-time approval through the existing runtime journal. | 2 weeks |
| 8 | Optional elevated integrations | ✅ **Complete in source — 2026-11-16:** web-search domain allowlist, public-page allowlist enforcement, and numbered source attribution in Tavily results; existing knowledge-base search and reminders remain approved in-app integrations. | 2 weeks |
| 9 | Cloud escalation | OpenAI-compatible adapter then Anthropic (ADR-009 staged path); Windows Credential Manager storage; approval/preview/network-capture gates | 1–2 weeks |
| 10 | Packaging and hardening | ✅ **Validation complete for 0.1.7 data safety path — 2026-11-16:** backup/restore integrity and data preservation verified; upgrade is in-place install over the prior release; rollback is reinstall of the preserved previous artifact. Final source changes remain pending the next release rebuild. | 2 weeks |

> Note: Task details above are summarized from the plan; authoritative scope/acceptance criteria remain in `AgentSys_Execution_Plan_v1_3_2.docx`, `AgentSys_Product_Plan_v1_3_2.docx`, `AgentSys_Architecture_v1_3_2.docx`, and ADRs.

## 6. Key decisions / notes
- **Signing deferred:** unsigned installers acceptable for controlled internal testing only; code signing required before public/customer distribution.
- **Cloud live captures deferred:** OpenAI/Anthropic (and Gemini 3.8 revalidation) deferred by user; offline zero-traffic/approval contract is verified.
- **Tauri:** deferred (ADR-012) while pywebview + sidecar/Job Object meets current goals.
- **Data safety:** uninstall keeps `%LOCALAPPDATA%\AgentSys\prototype`; rollback via reinstall previous release; backups via `scripts/backup_data.py` / `scripts/restore_data.py`.
- **Secrets:** keys stored in Windows Credential Manager; never logged, printed, or committed.
