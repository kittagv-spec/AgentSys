# AgentSys Phase 0 Threat Model

**Status:** Phase 0 finalized (2026-11-14); Phase 1 secure-skeleton controls implemented and verified (2026-11-14). Residual items deferred with explicit gates (clean-machine regression, live cloud captures, signing/SmartScreen for public distribution).  
**Date:** 2026-11-13 (updated 2026-11-14, Phase 1 exit)  
**Scope:** V1 local Windows desktop application (AgentSys) running on Windows 11 Pro 22621  
**Source:** Product Plan v1.3, Architecture v1.3, Execution Plan v1.3, ADR-001 through ADR-012

## 1. System Overview

AgentSys is a local-first AI agent desktop application for a single Windows 11 user. Key architectural decisions:

| ADR | Decision | Security Relevance |
|-----|----------|-------------------|
| ADR-001 | Installed Windows app; data under `%LOCALAPPDATA%\AgentSys` | Local data root, no removable-drive support |
| ADR-002 | Ollama as externally managed dependency | AgentSys never bundles or duplicates model files |
| ADR-003 | Phi-4 Mini chat model locked (2026-11-14); nomic-embed-text embedding model provisional | Model runs via Ollama API, not embedded |
| ADR-004 | Bounded autonomy; deterministic backend authorizes all tool use | No autonomous irreversible actions; one-time approvals |
| ADR-005 | Vector store comparison deferred to Phase 1/2; SQLite is the V1 default | Vector data rebuildable; index manifest required |
| ADR-006 | Accepted: Python 3.13 backend / 3.12 desktop shell; lockfiles pinned | Windows dependency compatibility affects attack surface |
| ADR-007 | pypdf 7.1.0 Phase 0 candidate; final acceptance pending licensing review | Licensing and native dependency implications |
| ADR-008 | In-app reminders + Windows notifications + .ics export | No direct OS calendar integration |
| ADR-009 | Staged cloud adapters (OpenAI first, Anthropic second) | Cloud disabled by default; keys in Credential Manager |
| ADR-010 | pywebview one-process desktop shell accepted for Phase 0; Tauri+sidecar deferred | Local-only listeners; webview loads 127.0.0.1:8176 only |

## 2. Trust Boundaries

### 2.1 User ↔ AgentSys (Frontend)
The frontend (webview-based UI) is the trusted user interface. The user initiates all actions through the UI. The frontend must never act on behalf of the model without explicit user approval.

### 2.2 Frontend ↔ Backend (Local HTTP)
The backend runs on `127.0.0.1` only. No external network listeners. All communication is localhost HTTP/JSON.

### 2.3 Backend ↔ Ollama (Local HTTP)
Ollama runs on `127.0.0.1:11434`, externally managed. AgentSys treats Ollama as an untrusted model proposer — model output is never executed directly.

### 2.4 Backend ↔ Web (Tavily, optional)
Web search is disabled by default. When enabled, Tavily API calls are gated by the web toggle and require a configured API key. SSRF guard applied to `fetch_page`.

### 2.5 Backend ↔ Cloud Adapters (optional, future)
Cloud adapters are disabled by default. API keys stored in Windows Credential Manager. Each request requires one-time approval with preview.

## 3. Threat Enumeration

### T-01: Model prompt injection → unauthorized tool execution
**Description:** A malicious model response could attempt to invoke tools or access files without user approval.  
**Mitigation:** ADR-004 — deterministic backend code authorizes tools, approves actions, and advances the state machine. Model output is parsed and validated; tool calls require exact-payload one-time approval.  
**ADR Reference:** ADR-004 (Locked core rule)

### T-02: Arbitrary filesystem access via tool calls
**Description:** A compromised or malicious agent could read/write arbitrary files outside the approved scope.  
**Mitigation:** Folder scope management via `/api/scope` endpoints (list, approve, revoke). Native folder picker via pywebview FOLDER_DIALOG. Tool prompts include approved folder list. Revoked folders leave remaining set intact.  
**ADR Reference:** ADR-001 (Locked)

### T-03: Sensitive data exfiltration via web search/fetch
**Description:** When web is enabled, fetch_page could be used to exfiltrate local data to external servers.  
**Mitigation:** Web disabled by default. SSRF guard on fetch_page (blocks local/private IP ranges). Tavily API key required. Web tools only included in system prompt when web_enabled=true.  
**Status:** E2E verified (web toggle, SSRF guard, Tavily integration)

### T-04: Cloud API key leakage
**Description:** Cloud adapter API keys could appear in logs, UI, or be transmitted without approval.  
**Mitigation:** Cloud disabled by default. Keys stored in Windows Credential Manager (not in config files or environment). Exact prompt and document excerpts previewed before sending. Each request requires one-time approval. Zero cloud traffic without approval verified by network capture.  
**ADR Reference:** ADR-009 (Accepted 2026-11-14; OpenAI adapter implemented; approval-chip wiring and network-capture validation remain Phase 1)

### T-05: Ollama compromise or unavailability
**Description:** Ollama could be compromised, return malicious output, or be unreachable.  
**Mitigation:** AgentSys detects Ollama endpoint and model availability, reports diagnostics, never duplicates model files. Handles missing/stopped/incompatible/unreachable Ollama cleanly.  
**ADR Reference:** ADR-002 (Locked)

### T-06: Data root silently moved or duplicated
**Description:** AgentSys-owned data under `%LOCALAPPDATA%\AgentSys` could be silently relocated or duplicated, causing data loss or exposure.  
**Mitigation:** Data root abstraction is configurable but not silently moved. Installation, upgrade, rollback, clean uninstall, and data-retention behavior must be tested.  
**ADR Reference:** ADR-001 (Locked)

### T-07: Native dependencies introduce vulnerabilities
**Description:** Chroma, ONNX Runtime, PDF extractor, or other native packages could introduce CVEs or build failures on Windows.  
**Mitigation:** Windows dependency compatibility spike (ADR-006) tests package availability and install behavior. Lockfile strategy pins exact versions.  
**ADR Reference:** ADR-006 (Accepted 2026-11-14: 3.13 backend / 3.12 shell; exact-pin lockfiles)

### T-08: PDF extraction licensing violation
**Description:** Selecting a PDF extractor with incompatible licensing (e.g., AGPL) could create distribution obligations.  
**Mitigation:** Compare Windows-compatible extractors on representative PDFs. Review licensing for intended distribution model before selection.  
**ADR Reference:** ADR-007 (pypdf 7.1.0 Phase 0 candidate; licensing review pending)

### T-09: Resource exhaustion from concurrent model loading
**Description:** Loading multiple Ollama models concurrently could exhaust 16 GB RAM, causing system instability.  
**Mitigation:** bench2.py v2.1 `stop_loaded_models()` unloads models before benchmarking. `check_machine_state()` requires ≥10 GB free RAM for clean runs. Accepted resource guard (ADR-011): diagnostics for free RAM, resident models, CPU load; load warning at model resident size + 3 GB margin; one-loaded-model recommendation. Pause/refuse is a Phase 2 addition.  
**ADR Reference:** Architecture v1.3.2 resource guard accepted (ADR-011, 2026-11-14)

### T-10: Insecure dependency installation
**Description:** Python 3.14 Chocolatey installation found broken (missing python.exe). Unverified Python versions could introduce supply chain risk.  
**Mitigation:** Install Python 3.13 properly and verify. Test key packages (fastapi, uvicorn, pydantic, chromadb, pywebview). Record exact versions in lockfile.  
**ADR Reference:** ADR-006 (spike findings documented)

## 4. Security Requirements

| ID | Requirement | Source | Priority |
|----|-------------|--------|----------|
| SR-01 | Backend listens on 127.0.0.1 only | Architecture | P0 |
| SR-02 | All tool calls require exact-payload one-time user approval | ADR-004 | P0 |
| SR-03 | No autonomous irreversible actions (delete, write without preview) | ADR-004 | P0 |
| SR-04 | Web disabled by default; SSRF guard on fetch_page | Web switch feature | P0 |
| SR-05 | Cloud adapters disabled by default; keys in Credential Manager | ADR-009 | P0 |
| SR-06 | Folder scope enforced via /api/scope; native folder picker | ADR-001 | P0 |
| SR-07 | Ollama unavailability handled gracefully | ADR-002 | P0 |
| SR-08 | Data root not silently moved or duplicated | ADR-001 | P1 |
| SR-09 | Benchmark requires ≥10 GB free RAM for clean run | bench2.py v2.1 | P1 |
| SR-10 | Python lockfile pins exact versions after ADR-006 decision | Lockfile strategy | P1 |

## 5. Open Security Decisions

1. **Python version (ADR-006):** **DONE** — Python 3.13 selected as Windows backend; Python 3.12 for desktop shell (pywebview). Lockfile pinned. (Was: Spike in progress. Python 3.14 via Chocolatey is broken (missing python.exe). Python 3.13 not yet installed. Decision pending.)
2. **PDF extraction library (ADR-007):** **pypdf v7.1.0** selected as Phase 0 candidate. Works on Python 3.13 (tested). Licensing: pypdf is MIT/BSD compatible; no AGPL conflict. Licensing review pending before final acceptance. (Was: No library selected. Licensing review pending.)
3. **Cloud adapters (ADR-009):** Accepted 2026-11-14. OpenAI/Anthropic/Gemini adapters, Credential Manager key storage, exact-payload approval chip, tool-loop pause/claim, one-time/hash/expiry/rate-limit/audit, and offline zero-traffic verification implemented. Remaining: live provider captures with funded/valid keys (OpenAI key present but `429 insufficient_quota`; Anthropic key absent; Gemini key present with prior live `gemini-3-flash-preview` approval success, `gemini-3.8-flash` live validation skipped; live captures deferred by user).
4. **Resource guard (ADR-011):** ACCEPTED 2026-11-14. Read-only diagnostics and load warning implemented; pause/refuse is Phase 2.
5. **Vector store (ADR-005):** **DONE** — Chroma vs SQLite comparison documented (Phase 0 deferral). SQLite as default vector store for Phase 0; Chroma integration for Phase 1/2. (Was: Proposed. Compare Chroma with embedded SQLite alternative before final acceptance.)
6. **Installer integrity/distribution (Phase 1):** NSIS/MSI rebuilt and uninstall-smoke-verified (2026-11-14); Defender custom scans clean. **Code signing deferred (required before public distribution).** SmartScreen/clean-machine regression pending (Windows Sandbox requires elevation / no clean VM).

## 6. Validation / Follow-up

- ✅ Complete ADR-006 spike: Python 3.13 selected as Windows backend; Python 3.12 for desktop shell (pywebview). Lockfile pinned with exact versions.
- ✅ Complete ADR-007: pypdf v7.1.0 selected as Phase 0 candidate; works on Python 3.13; licensing: MIT/BSD (no AGPL conflict). Licensing review before final acceptance.
- ✅ ADR-004 amendment (read-only auto-exemption) and ADR-005 (vector-store deferral) accepted; ADR-008 reminders accepted; ADR-009 cloud adapters accepted (wiring/validation remain Phase 1)
- ✅ Resource guard diagnostics implemented (free RAM, resident models, CPU load); accepted under ADR-011; pause/refuse deferred to Phase 2
- ✅ Run clean-system benchmark (≥10 GB free RAM) then typical-desktop benchmark
- ✅ Expand golden document set with representative personal documents (20–30 docs, 60 questions, 15+ unanswerable)
- ✅ Verify C: drive ≥20 GB free (currently 30.90 GB ✅)
- ✅ Package spike: pywebview one-process app on Python 3.12 (Phase 0 deliverable); Tauri + directory-based Python sidecar (Option C, deferred to Phase 1/2)
- ✅ Web-switch exfiltration consent tied to SR-04: web disabled by default; SSRF guard on fetch_page; API key read at call time from .env (never logged/printed); user must explicitly toggle web switch ON