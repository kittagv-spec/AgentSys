# AgentSys Requirements Audit

- **Project:** `D:\AgentSys`
- **Generated (UTC):** 2026-11-16T07:23:45.794538+00:00
- **Source files scanned:** 497
- **Requirements:** 56
- **Candidate evidence:** 56
- **Partial evidence:** 0
- **No evidence found:** 0

> A candidate is not a pass. The scan detects code vocabulary; perform the acceptance check and run tests before claiming the feature works.

## Ollama runtime probe

- URL: `http://127.0.0.1:11434`
- Reachable: **True**
- Version: `0.40.16`
- Models: `all-minilm:latest`, `qllama/bge-small-en-v1.5:latest`, `qwen2.5:0.5b`, `nomic-embed-text:latest`, `unee:2b`, `llama3.2:3b-q6`, `qwen2.5-coder-ab:3b-q8`, `llama3.2-uncensored:3b`, `crewai-direct:latest`, `qwen2b:latest`, `r1-direct:latest`, `qwen3.5:2b-unsloth`, `r1-python:1.5b`, `crewai-r1:1.5b`, `qwen3.5:4b`, `kitta-v7-f16:latest`, `jan-v35:4b`, `qwen3:4b-thinking-2507`, `phi4-mini:4b`, `kitta-v7:latest`, `vikasit-mini:kitta32k`, `ahinsa0.6:kitta32k`, `hermes3:8b`, `kimi-k2.7-code:cloud`, `minimax-m3:cloud`, `nemotron-3-ultra:cloud`, `llama3.2:3b`, `gemma4:4b`, `qwen2.5vl:7b`, `qwen2.5-coder:7b`, `gemma3:4b`

## Findings

### BOOT-01 — Detect Ollama installation/service and compatible local models

**Area:** First run  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:2` (ollama), `agentsys_compliance_v1.py:43` (api/tags)

**How to verify:** Test with Ollama absent, stopped, and running with/without a compatible model.

**If missing/partial, incorporate:** Add a provider-discovery service (e.g. providers/ollama.py) that checks executable/service availability and calls Ollama /api/tags; expose explicit states to setup UI.

### BOOT-02 — Guide installation/configuration and model download when missing

**Area:** First run  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:2` (ollama), `agentsys_compliance_v1.py:44` (pull)

**How to verify:** On a clean machine, follow setup from missing Ollama through successful model readiness; verify errors and retry.

**If missing/partial, incorporate:** Add a first-run setup wizard with install instructions, model selection/download progress, cancellation, recovery, and provider readiness checks.

### BOOT-03 — Let user choose model storage folder

**Area:** First run  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:43` (model), `agentsys_compliance_v1.py:45` (storage)

**How to verify:** Choose a non-default model directory and verify downloads and subsequent launches use it.

**If missing/partial, incorporate:** Add a persisted model-storage setting and pass it to Ollama (OLLAMA_MODELS) or the chosen runtime; validate permissions and free space.

### BOOT-04 — Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes

**Area:** First run  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:46` (cpu), `agentsys_compliance_v1.py:46` (ram), `agentsys_compliance_v1.py:46` (gpu), `agentsys_compliance_v1.py:46` (disk), `agentsys_compliance_v1.py:46` (recommend)

**How to verify:** Run on representative CPU-only/GPU systems and verify all five measurements and recommendations; include unavailable sensor handling.

**If missing/partial, incorporate:** Create a deterministic diagnostics module using OS/hardware probes and a documented hardware-to-model rules table; show the rationale and allow override.

### BOOT-05 — Do not require a tiny 0.2B onboarding model; setup must be deterministic

**Area:** First run  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:47` (0.2b), `agentsys_compliance_v1.py:46` (diagnostic)

**How to verify:** Inspect first-run dependencies and verify setup remains useful without downloading a tiny model or relying on AI to configure AI.

**If missing/partial, incorporate:** Keep onboarding logic in deterministic code (hardware checks, provider checks, fixed wizard states); make any small model optional, never a prerequisite.

### BOOT-06 — Gate chat on configured provider and explain setup when none exists

**Area:** First run  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:43` (provider), `agentsys_compliance_v1.py:48` (chat), `agentsys_compliance_v1.py:43` (setup)

**How to verify:** Start with no provider: chat should be disabled or clearly route to setup, not present a misleading working chat.

**If missing/partial, incorporate:** Make provider readiness part of application state; render a clear setup call-to-action and only enable inference after a health check.

### CHAT-01 — Provide a basic chat interface for questions and tasks

**Area:** Chat  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:48` (chat), `agentsys_compliance_v1.py:49` (message)

**How to verify:** Send a question, receive a response, and verify empty/error/loading states and conversation continuity.

**If missing/partial, incorporate:** Implement a chat UI backed by a conversation service with streaming/loading/error states and accessible controls.

### CHAT-02 — Route requests through configured local model and approved tools

**Area:** Chat  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:43` (provider), `agentsys_compliance_v1.py:50` (tool), `agentsys_compliance_v1.py:48` (route)

**How to verify:** Trace one model request and one tool request; confirm only configured providers and enabled tools are reachable.

**If missing/partial, incorporate:** Add a request orchestrator that binds the selected local provider and permission-checked tool registry; deny unknown tools by default.

### CHAT-03 — Minimize first-run configuration and reach a useful answer quickly

**Area:** Chat  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:47` (onboarding), `agentsys_compliance_v1.py:45` (default)

**How to verify:** Time a clean install through the first useful answer and record required user actions; remove nonessential setup steps.

**If missing/partial, incorporate:** Provide sensible local-first defaults, a short guided setup, and defer optional integrations until needed.

### DOC-01 — Select or transfer a document-library folder

**Area:** Documents/RAG  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:52` (document), `agentsys_compliance_v1.py:45` (folder)

**How to verify:** Select/import a library folder, restart the app, and confirm its configured path persists.

**If missing/partial, incorporate:** Add a document-library settings screen with folder selection/import, validation, and persisted path.

### DOC-02 — Background indexing detects changes and re-indexes only changed/new files

**Area:** Documents/RAG  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:53` (index), `agentsys_compliance_v1.py:53` (background), `agentsys_compliance_v1.py:53` (hash)

**How to verify:** Index a folder, add/edit/delete files, and verify only affected documents update; test interruption/resume.

**If missing/partial, incorporate:** Implement a background job queue plus file watcher or scan manifest (content hash/mtime/size); track file IDs, versions, and deletions.

### DOC-03 — Answer questions using document retrieval (RAG)

**Area:** Documents/RAG  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:54` (retriev), `agentsys_compliance_v1.py:52` (document), `agentsys_compliance_v1.py:54` (llm)

**How to verify:** Ask questions answerable only from indexed documents; verify retrieved chunks are actually passed to generation.

**If missing/partial, incorporate:** Add parser → chunker → embedding/index → retriever → grounded answer pipeline; keep retrieval and generation interfaces replaceable.

### DOC-04 — Support PDF, Word, Excel, CSV, text, and Markdown

**Area:** Documents/RAG  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:55` (pdf), `agentsys_compliance_v1.py:55` (docx), `agentsys_compliance_v1.py:55` (xlsx), `agentsys_compliance_v1.py:55` (csv), `agentsys_compliance_v1.py:55` (markdown)

**How to verify:** For each listed format, import a fixture and verify readable text/tables are extracted or a clear unsupported-file error is shown.

**If missing/partial, incorporate:** Create format-specific parsers (PDF, DOCX, XLSX, CSV, TXT/Markdown) behind a common ingestion interface; report parser failures per file.

### DOC-05 — Retrieve specific passages/sections

**Area:** Documents/RAG  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:54` (retriev), `agentsys_compliance_v1.py:56` (passage)

**How to verify:** Ask for a named section or quoted passage and verify the returned text and location match the source.

**If missing/partial, incorporate:** Store page/sheet/heading metadata per chunk and expose passage-level retrieval with configurable top-k and filters.

### DOC-06 — Cite precise page/sheet/section and link/open the source

**Area:** Documents/RAG  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:57` (citation), `agentsys_compliance_v1.py:56` (page), `agentsys_compliance_v1.py:57` (open)

**How to verify:** Check citations against known PDF pages, spreadsheet sheets, and Markdown headings; click/open each cited source.

**If missing/partial, incorporate:** Preserve source URI and location metadata through retrieval; render clickable citations and implement open-file actions where the OS permits.

### DOC-07 — Pause, rescan, inspect status, and remove indexed documents

**Area:** Documents/RAG  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:53` (index), `agentsys_compliance_v1.py:58` (pause), `agentsys_compliance_v1.py:51` (remove)

**How to verify:** Exercise pause/resume, rescan, status/progress, and document deletion; ensure deleted content is removed from the index.

**If missing/partial, incorporate:** Expose idempotent index-job controls and document lifecycle APIs; remove embeddings and metadata transactionally.

### MKT-01 — Provide an India-focused workspace with requested market features

**Area:** India markets  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:59` (nifty), `agentsys_compliance_v1.py:59` (sensex), `agentsys_compliance_v1.py:59` (fii), `agentsys_compliance_v1.py:59` (watchlist), `agentsys_compliance_v1.py:59` (portfolio), `agentsys_compliance_v1.py:59` (sector), `agentsys_compliance_v1.py:59` (market news), `agentsys_compliance_v1.py:59` (alert)

**How to verify:** Verify NIFTY, SENSEX, sectors, FII/DII, watchlist, portfolio, news/research, and price alerts in the UI using test data.

**If missing/partial, incorporate:** Add a market workspace with separate index/sector/flow/watchlist/portfolio/news/research/alert components; define data contracts and mark simulated data conspicuously.

### MKT-02 — Refresh on configurable schedule during market hours

**Area:** India markets  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:60` (schedule), `agentsys_compliance_v1.py:60` (market hours)

**How to verify:** Set a refresh interval; verify market-hours behavior, holidays/time zone, pause, and stale-data display.

**If missing/partial, incorporate:** Create a configurable scheduler using the India exchange calendar and Asia/Kolkata timezone; show last refresh and next refresh.

### MKT-03 — Use reliable sources; never fabricate/infer live prices

**Area:** India markets  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:61` (market data), `agentsys_compliance_v1.py:9` (source), `agentsys_compliance_v1.py:61` (timestamp)

**How to verify:** Disconnect/expire provider credentials and verify no synthetic price is shown as live; validate timestamps and source attribution.

**If missing/partial, incorporate:** Use only an official NSE interface where available or an NSE-authorised vendor; store source, timestamp, delay, and status with every quote; fail closed on missing data.

### MKT-04 — Configure/test market-data source and refresh settings in app

**Area:** India markets  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:61` (market data), `agentsys_compliance_v1.py:62` (credential), `agentsys_compliance_v1.py:62` (connectivity), `agentsys_compliance_v1.py:60` (refresh)

**How to verify:** Configure a provider, test valid/invalid credentials, save refresh settings, and verify secrets are not displayed again.

**If missing/partial, incorporate:** Add a provider setup form with secure secret storage, connectivity test, source terms/licensing notice, and refresh controls.

### MKT-05 — Online market/news/research needs internet; local AI/docs work offline

**Area:** India markets  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:63` (offline), `agentsys_compliance_v1.py:59` (market), `agentsys_compliance_v1.py:43` (local)

**How to verify:** Disable network and confirm local chat/document retrieval still work while online market/news features report unavailable/stale.

**If missing/partial, incorporate:** Separate online and local capability services; implement offline state, cache policy, and explicit unavailable/stale indicators.

### NET-01 — Settings can enable/disable internet or web access

**Area:** Internet/web  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:52` (settings), `agentsys_compliance_v1.py:63` (internet), `agentsys_compliance_v1.py:48` (enable)

**How to verify:** Disable web access and verify all web-capable routes/tools are blocked; re-enable and confirm user choice persists.

**If missing/partial, incorporate:** Add a global web-access policy setting enforced by the request/tool layer, not merely hidden in the UI.

### NET-02 — Configure permitted online sources and test connectivity

**Area:** Internet/web  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:65` (allowlist), `agentsys_compliance_v1.py:62` (connectivity)

**How to verify:** Allow one domain and block another; test connectivity and confirm policy applies to every web tool.

**If missing/partial, incorporate:** Implement source allowlists and provider health checks in a shared network policy service.

### NET-03 — Online use is optional; local features remain available offline

**Area:** Internet/web  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:63` (offline), `agentsys_compliance_v1.py:43` (local), `agentsys_compliance_v1.py:52` (document)

**How to verify:** Run core local workflows without network access and verify no hidden network dependency blocks them.

**If missing/partial, incorporate:** Keep local inference, files, and indexes independent of online services; add offline integration tests.

### CLOUD-01 — Configure cloud provider API key and model

**Area:** Cloud AI  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:67` (cloud), `agentsys_compliance_v1.py:43` (model), `agentsys_compliance_v1.py:52` (settings)

**How to verify:** Configure a supported provider/model, verify a test call, restart, and confirm the key is protected and not echoed.

**If missing/partial, incorporate:** Add provider adapters, model selection, secret-manager-backed key storage, validation, and redacted settings UI.

### CLOUD-02 — Support approximate cloud/local usage preference and manual model selection

**Area:** Cloud AI  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:67` (cloud), `agentsys_compliance_v1.py:43` (local), `agentsys_compliance_v1.py:68` (percentage), `agentsys_compliance_v1.py:68` (manual)

**How to verify:** Set a cloud/local preference, observe routing across representative tasks, then manually override and verify the override wins.

**If missing/partial, incorporate:** Implement an explicit routing policy with configurable target share and user override; document that percentages are targets, not guarantees.

### CLOUD-03 — Show usage/cost limits and provider used per request

**Area:** Cloud AI  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:4` (usage), `agentsys_compliance_v1.py:69` (cost), `agentsys_compliance_v1.py:43` (provider), `agentsys_compliance_v1.py:22` (request)

**How to verify:** Exceed a configured budget and verify routing is blocked/falls back per policy; inspect provider/model on each request.

**If missing/partial, incorporate:** Add usage metering, price tables, budget enforcement before calls, and per-request provider/model/token/cost metadata.

### CLOUD-04 — Require explicit approval before cloud transmission; show payload/privacy implications

**Area:** Cloud AI  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:70` (approval), `agentsys_compliance_v1.py:67` (cloud), `agentsys_compliance_v1.py:70` (payload)

**How to verify:** Attempt a cloud request with approval disabled; verify no payload leaves the device, and inspect the exact approval preview.

**If missing/partial, incorporate:** Add a preflight consent gate showing provider, model, prompt/context/files to be sent, purpose, and privacy notice; default deny.

### CLOUD-05 — Keep local processing as default for ordinary work

**Area:** Cloud AI  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:45` (default), `agentsys_compliance_v1.py:43` (local), `agentsys_compliance_v1.py:67` (cloud)

**How to verify:** On first run with cloud configured, verify an ordinary task stays local absent explicit policy/approval.

**If missing/partial, incorporate:** Set local provider as default and enforce routing policy centrally; require explicit opt-in for cloud paths.

### ROUTE-01 — One workspace uses local/cloud models with automatic policy routing and manual override

**Area:** Unified routing  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:43` (local), `agentsys_compliance_v1.py:67` (cloud), `agentsys_compliance_v1.py:72` (router), `agentsys_compliance_v1.py:63` (policy), `agentsys_compliance_v1.py:46` (override)

**How to verify:** Test local/cloud provider availability, task categories, policy changes, and manual override; inspect chosen model before dispatch.

**If missing/partial, incorporate:** Build a provider-neutral model router that evaluates task, availability, privacy, budget, and user override; return a visible route decision.

### ROUTE-02 — Router enforces privacy rules and cloud budget/usage limits

**Area:** Unified routing  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:70` (privacy), `agentsys_compliance_v1.py:69` (budget), `agentsys_compliance_v1.py:72` (router)

**How to verify:** Use a private task and exhausted budget; ensure cloud is not called and a useful local/unavailable response is given.

**If missing/partial, incorporate:** Enforce privacy classification and budget checks in the shared routing layer immediately before provider invocation.

### MEM-01 — Retain useful user/project/portfolio preferences and decisions across sessions

**Area:** Memory/history  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:46` (memory), `agentsys_compliance_v1.py:68` (preference), `agentsys_compliance_v1.py:74` (persist)

**How to verify:** Save a preference and project decision, restart, and verify only intended information is available in context.

**If missing/partial, incorporate:** Implement scoped, persistent memory with provenance and retention rules; keep sensitive financial data opt-in.

### MEM-02 — Inspect, correct, and delete remembered information

**Area:** Memory/history  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:46` (memory), `agentsys_compliance_v1.py:47` (inspect), `agentsys_compliance_v1.py:53` (edit), `agentsys_compliance_v1.py:53` (delete)

**How to verify:** View a memory, edit it, delete it, restart, and verify deleted data is not retrieved or present in backups per policy.

**If missing/partial, incorporate:** Add a memory-management UI/API with per-item edit/delete and deletion propagation to derived indexes/caches.

### MEM-03 — Conversation history is accessible and searchable

**Area:** Memory/history  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:49` (conversation), `agentsys_compliance_v1.py:54` (search), `agentsys_compliance_v1.py:69` (history)

**How to verify:** Restart, search a distinctive phrase, open the matching conversation, and verify access controls.

**If missing/partial, incorporate:** Persist conversation metadata/messages and provide full-text search, pagination, and retention/export controls.

### TOOL-01 — Provide tools for web search, calculations, file analysis, retrieval, reminders, approved computer actions

**Area:** Tools/actions  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:77` (web search), `agentsys_compliance_v1.py:77` (calculator), `agentsys_compliance_v1.py:77` (file analysis), `agentsys_compliance_v1.py:54` (document retrieval), `agentsys_compliance_v1.py:77` (reminder), `agentsys_compliance_v1.py:77` (computer action)

**How to verify:** Exercise each promised tool; verify unavailable tools are clearly reported and all actions pass through a permission gate.

**If missing/partial, incorporate:** Implement a typed tool registry; ship only tools supported in the release, each with schemas, permissions, risk classification, and tests.

### TOOL-02 — Preview risky/modifying actions before execution

**Area:** Tools/actions  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:70` (preview), `agentsys_compliance_v1.py:53` (file), `agentsys_compliance_v1.py:77` (risk)

**How to verify:** Request a file modification; inspect exact proposed changes and verify no write occurs before confirmation.

**If missing/partial, incorporate:** Add a dry-run/preview stage for side effects; show target, diff, and risk before an execution token is granted.

### TOOL-03 — Require explicit approval for writes and elevated-risk actions

**Area:** Tools/actions  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:70` (approval), `agentsys_compliance_v1.py:78` (write), `agentsys_compliance_v1.py:77` (risk)

**How to verify:** Attempt writes/deletes and high-risk actions without approval; ensure deny-by-default and test revoked approvals.

**If missing/partial, incorporate:** Use scoped, one-action approvals with expiry; enforce checks in tool execution, not only UI.

### TOOL-04 — Audit tool calls, approvals, outcomes, and errors

**Area:** Tools/actions  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:2` (audit), `agentsys_compliance_v1.py:50` (tool call), `agentsys_compliance_v1.py:70` (approval), `agentsys_compliance_v1.py:80` (outcome)

**How to verify:** Review logs after success, denial, failure, and cancellation; confirm timestamps and secrets/prompt-sensitive data are redacted.

**If missing/partial, incorporate:** Create append-only structured audit events for intent, approval, invocation, result, and error; apply redaction and retention policy.

### TOOL-05 — No unrestricted shell/arbitrary command execution

**Area:** Tools/actions  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:81` (shell), `agentsys_compliance_v1.py:65` (allowlist)

**How to verify:** Search for shell execution paths and test policy bypasses; ensure arbitrary commands are denied or tightly sandboxed/allowlisted.

**If missing/partial, incorporate:** Do not expose a raw shell tool by default. If needed, isolate it, restrict executable/arguments/filesystem/network, require approval, and audit.

### PRINC-01 — Local-first defaults; cloud and internet optional/controlled

**Area:** Core principles  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:43` (local), `agentsys_compliance_v1.py:45` (default), `agentsys_compliance_v1.py:67` (cloud), `agentsys_compliance_v1.py:2` (optional)

**How to verify:** Run disconnected with cloud keys configured; verify ordinary workflows stay local and online features remain opt-in.

**If missing/partial, incorporate:** Centralize local-first defaults and enforce opt-in for each outbound provider/tool.

### PRINC-02 — Transparent provider selection and capability-unavailable status

**Area:** Core principles  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:43` (provider), `agentsys_compliance_v1.py:58` (status), `agentsys_compliance_v1.py:60` (display)

**How to verify:** Inspect normal, fallback, and failure states; verify provider/model and reason are visible to the user.

**If missing/partial, incorporate:** Return route/provider metadata and structured capability states to the UI; never silently switch providers.

### PRINC-03 — User-selected storage for models and document libraries

**Area:** Core principles  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:45` (storage), `agentsys_compliance_v1.py:43` (model), `agentsys_compliance_v1.py:52` (document)

**How to verify:** Configure separate model and library paths; restart and confirm both remain in effect.

**If missing/partial, incorporate:** Persist separate validated model and library paths; show disk usage, permissions, and migration behavior.

### PRINC-04 — Grounded answers distinguish live, delayed, and estimated data

**Area:** Core principles  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:57` (citation), `agentsys_compliance_v1.py:61` (live), `agentsys_compliance_v1.py:61` (timestamp)

**How to verify:** Test live, delayed, cached, and missing data; ensure timestamps/status labels and estimates are explicit.

**If missing/partial, incorporate:** Attach provenance, timestamp, delay status, and estimation flag to data; render those fields beside answers and charts.

### PRINC-05 — Clear setup, diagnostics, progress, errors, and recovery

**Area:** Core principles  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:43` (setup), `agentsys_compliance_v1.py:46` (diagnostic), `agentsys_compliance_v1.py:44` (progress), `agentsys_compliance_v1.py:21` (error), `agentsys_compliance_v1.py:44` (retry)

**How to verify:** Cause setup/download/index/provider errors and verify actionable messages, progress, retry, cancellation, and recovery.

**If missing/partial, incorporate:** Use explicit state machines and structured user-facing errors across setup, downloads, indexing, providers, and backup/restore.

### ADD-01 — Coding workspace: write, debug, review, and test code

**Area:** Additional capabilities  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:87` (code editor), `agentsys_compliance_v1.py:87` (debug), `agentsys_compliance_v1.py:11` (review), `agentsys_compliance_v1.py:12` (test)

**How to verify:** Create/edit a sample project, run tests safely, inspect diffs, and verify risky changes require approval.

**If missing/partial, incorporate:** Add an isolated coding workspace with project file access controls, diff preview, test runner sandbox, and optional git integration.

### ADD-02 — Schedule recurring jobs and workflows

**Area:** Additional capabilities  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:60` (schedule), `agentsys_compliance_v1.py:88` (recurring)

**How to verify:** Create/edit/pause/delete a recurring job; verify timezone, missed-run behavior, and execution logs.

**If missing/partial, incorporate:** Add a scheduler service with explicit timezone, safe task permissions, pause controls, idempotency, and run history.

### ADD-03 — Email/calendar read and management; approval for consequential actions

**Area:** Additional capabilities  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:89` (email), `agentsys_compliance_v1.py:60` (calendar), `agentsys_compliance_v1.py:70` (approval), `agentsys_compliance_v1.py:49` (send)

**How to verify:** Read permitted data, then attempt sending/changing/deleting without approval and verify the action is blocked.

**If missing/partial, incorporate:** Add least-privilege email/calendar connectors; separate read/write scopes and require per-action approval for sends and event changes.

### ADD-04 — Image/scanned-document/diagram analysis and OCR

**Area:** Additional capabilities  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:90` (image), `agentsys_compliance_v1.py:90` (ocr), `agentsys_compliance_v1.py:53` (scan)

**How to verify:** Test a photo, scanned PDF, and diagram; compare extracted text and ensure OCR failures are surfaced.

**If missing/partial, incorporate:** Add image/PDF page extraction plus OCR/vision adapters; preserve page/image coordinates and keep OCR text linked to its source.

### ADD-05 — Personal finance workspace for expenses, investments, bonds, taxes, retirement

**Area:** Additional capabilities  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:91` (finance), `agentsys_compliance_v1.py:91` (expense), `agentsys_compliance_v1.py:91` (investment), `agentsys_compliance_v1.py:91` (bond), `agentsys_compliance_v1.py:91` (tax), `agentsys_compliance_v1.py:91` (retirement)

**How to verify:** Verify each listed area, data import/export, calculations, and explicit disclaimers; test that financial actions are not silently executed.

**If missing/partial, incorporate:** Add a finance module with separate ledgers/planning tools and audited formulas; keep user data local/private by default and distinguish estimates from advice.

### ADD-06 — Backup/restore settings, memory, conversations, and document/vector indexes with integrity checks

**Area:** Additional capabilities  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:86` (backup), `agentsys_compliance_v1.py:86` (restore), `agentsys_compliance_v1.py:52` (settings), `agentsys_compliance_v1.py:46` (memory), `agentsys_compliance_v1.py:49` (conversation), `agentsys_compliance_v1.py:53` (index), `agentsys_compliance_v1.py:92` (integrity)

**How to verify:** Back up all listed data, corrupt a copy, verify integrity failure is detected, and restore into a clean profile.

**If missing/partial, incorporate:** Implement versioned encrypted backup manifests with checksums, atomic restore, schema migrations, and a documented recovery test.

### ADD-07 — Security centre: permissions, protected API keys, audit, privacy; secrets excluded from prompts/logs/memory

**Area:** Additional capabilities  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:10` (security), `agentsys_compliance_v1.py:62` (api key), `agentsys_compliance_v1.py:2` (audit), `agentsys_compliance_v1.py:70` (privacy), `agentsys_compliance_v1.py:93` (redact)

**How to verify:** Inspect UI permissions and logs; use a canary secret to verify it never appears in prompts, logs, memory, or error reports.

**If missing/partial, incorporate:** Add a security centre, OS-backed secret storage, central redaction, least privilege, and automated secret-leak tests.

### ADD-08 — Desktop notifications for market events, scheduled tasks, pending approvals

**Area:** Additional capabilities  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:94` (notification), `agentsys_compliance_v1.py:59` (market), `agentsys_compliance_v1.py:94` (scheduled task), `agentsys_compliance_v1.py:70` (approval)

**How to verify:** Trigger each notification class and verify permission request, delivery, quiet mode, and privacy-safe content.

**If missing/partial, incorporate:** Add a notification adapter and user controls; do not include sensitive content in OS notifications by default.

### ADD-09 — Secure opt-in multi-device access; no public exposure of local backend

**Area:** Additional capabilities  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:95` (multi-device), `agentsys_compliance_v1.py:95` (authentication), `agentsys_compliance_v1.py:71` (opt-in), `agentsys_compliance_v1.py:95` (tls), `agentsys_compliance_v1.py:95` (localhost)

**How to verify:** Verify remote access is off by default, authenticated/encrypted when enabled, and backend is not bound publicly without explicit secure configuration.

**If missing/partial, incorporate:** Keep backend loopback-only by default; offer authenticated VPN/tunnel access, TLS, device enrollment/revocation, and threat-modelled configuration.

### ADD-10 — Extensible plugin system with declared permissions, schemas, risk, and enable/disable controls

**Area:** Additional capabilities  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:96` (plugin), `agentsys_compliance_v1.py:50` (permission), `agentsys_compliance_v1.py:96` (input), `agentsys_compliance_v1.py:7` (output), `agentsys_compliance_v1.py:77` (risk), `agentsys_compliance_v1.py:48` (enable)

**How to verify:** Install a test plugin, inspect declared permissions/risk, deny a permission, disable/uninstall, and verify it cannot retain access.

**If missing/partial, incorporate:** Define a versioned plugin manifest and capability sandbox; require explicit enablement and validate input/output schemas and risk levels.

### ADD-11 — Export reports to PDF, Excel, Word, and Markdown

**Area:** Additional capabilities  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:55` (report), `agentsys_compliance_v1.py:55` (pdf), `agentsys_compliance_v1.py:55` (excel), `agentsys_compliance_v1.py:55` (word), `agentsys_compliance_v1.py:55` (markdown)

**How to verify:** Export a representative report in each format and check content, citations, formatting, and error handling.

**If missing/partial, incorporate:** Add format-specific exporters behind one report model; test round-trip readability and source citations.

### ADD-12 — Voice input and spoken responses with enable/disable controls

**Area:** Additional capabilities  
**Status:** CANDIDATE — verify at runtime
**Evidence:** `agentsys_compliance_v1.py:98` (speech input), `agentsys_compliance_v1.py:98` (spoken response), `agentsys_compliance_v1.py:98` (voice), `agentsys_compliance_v1.py:48` (enable)

**How to verify:** Test microphone permission, transcription, spoken reply, mute/disable, and offline/privacy behavior.

**If missing/partial, incorporate:** Add opt-in speech-to-text and text-to-speech adapters, device permission handling, and a global voice toggle.

## Limitations

- This is a heuristic source scan, not proof of working behavior or security.
- CANDIDATE means all configured evidence groups were found; run the acceptance check before marking compliant.
- NO IMPLEMENTATION EVIDENCE may be a false negative if the feature is implemented in another repository/service or uses different names.
- Market-data licensing/source authorization, privacy guarantees, and safe action approvals require human review and integration tests.
