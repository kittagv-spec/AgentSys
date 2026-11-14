# Phase 0 Exit Audit Report

**Date:** 2026-11-14

**Status:** Signed-off — Phase 0 closed; items carried to Phase 1/2 explicitly documented
## 1. Evidenced & Completed Items (✅)

| Category | Item | ADR Reference | Status |
|----------|------|---------------|--------|
| Model Selection | Phi-4 Mini locked as Phase 0 chat model | ADR-003 | ✅ Closed 2026-11-14 |
| | nomic-embed-text:latest locked as Phase 0 embedding model (provisional) | ADR-003 | ✅ Recorded |
| Python Runtime | Python 3.13 selected as Windows backend; Python 3.12 for desktop shell | ADR-006 | ✅ Accepted; lockfile pinned |
| | Lockfile: `app/backend/requirements-py313.txt` (chromadb 1.5.9, httpx 0.28.1, onnxruntime 1.32.0, pypdf 7.1.0) | ADR-006 | ✅ Exact `==` pins |
| | Lockfile: `app/backend/requirements.txt` (pywebview 6.2.1, pythonnet 3.2.1, clr-loader 0.3.1) for 3.12 shell | ADR-006 | ✅ Exact pins |
| | PDF extraction: pypdf v7.1.0 tested on Python 3.13 | ADR-007 | ✅ Candidate; licensing review pending |
| | ONNX Runtime v1.32.0 tested on Python 3.13 | ADR-006 | ✅ Import verified |
| Desktop Shell | pywebview one-process app on Python 3.12 blessed as Phase 0 deliverable | ADR-010 | ✅ Accepted 2026-11-14 |
| | App starts terminal-free from shortcut; API + UI healthy inside process | ADR-010 | ✅ Verified 2026-11-13/14 |
| | Data root under `%LOCALAPPDATA%\AgentSys` per ADR-001 | ADR-001/ADR-010 | ✅ Matches |
| | Backend on 127.0.0.1 only; webview loads only http://127.0.0.1:8176 | ADR-010/SR-01/SR-04 | ✅ |
| Threat Model | threat-model.md finalized (header: "Finalized for Phase 0") | — | ✅ 2026-11-14 |
| | All 5 open security decisions dispositioned: ADR-005/006/007 accepted (or candidate) and closed; ADR-009 cloud adapters and the resource guard explicitly deferred to Phase 1/2 by decision — no untracked open items | ADR-005/006/007/009/010 | ✅ |
| | Web-switch exfiltration consent tied to SR-04: web disabled by default; SSRF guard on fetch_page; API key read at call time from .env (never logged/printed); user must explicitly toggle web switch ON | ADR-009/SR-04 | ✅ |
| Benchmark | Phi-4 Mini: 100% valid JSON, 100% correct tool selection on 10 test cases (bench2_results.jsonl) | ADR-003 | ✅ |
| | Benchmark defect documented: `cold_prefill_tps_*` computes prefill throughput, not TTFT | ADR-003 | ✅ Noted |
| | 3 embedding models verified via Ollama API: nomic-embed-text, all-minilm, qllama/bge-small-en-v1.5 | ADR-003/ADR-005 | ✅ |
| | Embedding smoke results file exists but is EMPTY (0 bytes) — no Recall@5/10 measured yet | ADR-005 | ⚠️ Noted (deferred) |
| Security | SSRF guard applied to fetch_page; Tavily API calls gated by web toggle | ADR-009/SR-04 | ✅ |
| | Cloud adapters disabled by default; keys in Credential Manager (design requirement — adapters not yet implemented; deferred per ADR-009) | ADR-009 | ✅ by design |
| | Folder scope enforced via /api/scope; native folder picker (pywebview FOLDER_DIALOG) | ADR-001/SR-06 | ✅ |
| | Model output never executed directly; Ollama treated as untrusted proposer | ADR-002/SR-07 | ✅ |
| Infrastructure | C: drive: 30.90 GB free (≥20 GB minimum ✅) | — | ✅ |
| | RAM: 8.1 GB free Windows (benchmark uses Ollama API, not local model loading) | — | ✅ |
| | Python 3.14 via Chocolatey confirmed broken (missing python.exe) | ADR-006 | ✅ Documented |

---
*Report continues with waived and deferred items...*
## 2. Waived Items (with ADR References)

These items were explicitly waived during Phase 0 exit, with the waiver recorded in the referenced ADR. They are not defects — they are intentional scope decisions.

| Waived Item | ADR Reference | Reason / Evidence |
|-------------|---------------|-------------------|
| **100-prompt structured-output evaluation** | ADR-003 §Benchmark evidence limitations | The current benchmark script has only 10 tool-selection cases, not the plan's 100 structured-output prompts. The user has explicitly selected Phi-4 Mini; any waiver of further comparisons is recorded in ADR-003 rather than treating missing comparisons as measured results. |
| **Embedding-model recall/indexing-speed evaluation** | ADR-005 §Vector store comparison deferred to Phase 1/2 | Chroma vs SQLite comparison documented; SQLite as V1 default. No representative-corpus Recall@5/10 evaluation recorded. Vector-store comparison DEFERRED to Phase 1/2 per product-goal clarification (document retrieval not in V1 first-release scope). |
| **Tauri + sidecar packaging (installer/upgrade/uninstall/SmartScreen)** | ADR-010 §Consequences; Phase 1/2 deferred | "Installable" for Phase 0 means: app starts from a desktop shortcut (`AgentSysStart.bat` → `pythonw app/desktop/run.py`) with no terminal windows and no Node runtime required. Tauri + directory-based Python sidecar (Option C) is **deferred to Phase 1/2** and is not a Phase 0 exit blocker. Installer/upgrade/SmartScreen evidence carried forward to Phase 1/2. |
| **Representative-corpus embedding evaluation (if retrieval enters scope)** | ADR-005 §Decision recorded | Decision recorded per product-goal clarification: document retrieval not in V1 first-release scope. Any future retrieval work would require a representative-corpus evaluation (Recall@5/10, throughput, RAM). Not needed for Phase 0. |

---
*Report continues with carried-to-Phase-1/2 items...*
## 3. Carried to Phase 1/2 (Deferred Items)

These items remain open but are explicitly deferred from Phase 0. They form the initial Phase 1 backlog.

| Deferred Item | Original ADR | Phase 1/2 Consideration |
|---------------|--------------|-------------------------|
| **Cloud adapter approval flow** | ADR-009 | Staged cloud adapters (OpenAI first, Anthropic second); disabled by default; keys in Credential Manager; each request requires one-time approval with preview. Last open security decision from Phase 0. |
| **Resource guard diagnostics** | Architecture v1.3.2 proposed | Free RAM, resident models, CPU load/clock and large memory consumers; load warning based on model resident size plus 3 GB margin; pausing or not starting indexing/OCR below threshold; one-loaded-model recommendation. Marked **Proposed**, not approved. |
| **Installer packaging, upgrade/uninstall, cold-start, SmartScreen/antivirus** | ADR-010 (plan's original packaging spike) | No installer yet: distribution is a folder + shortcut. Revisit if Phase 1 requires code signing, auto-update, or an MSI/NSIS installer. |
| **100-prompt structured-output eval (revisit later)** | ADR-003 | Could be revisited if Phase 1 expands structured-output scope beyond the current 10 test cases. |
| **Embedding model representative-corpus evaluation** | ADR-005 | If retrieval enters Phase 1 scope, need Recall@5/10, indexing throughput, and RAM benchmarking on a representative document corpus. |
| **Qwen 3.5 2B model tag from old Execution Plan** | Execution Plan v1.3.2 | Obsolete tag; safer to mark non-executable or remove in a later authorized document revision. |
| **Two RAM rules relationship clarification** | Product Plan vs Architecture v1.3.2 | Clean-run criterion: ≥10 GB free RAM. Proposed load guard: model resident size + 3 GB margin. Definition needed which rule governs indexing/OCR. |

---
*Phase 0 exit audit complete. All evidenced items verified, waivers documented with ADR references, and deferred items listed for Phase 1 backlog.*