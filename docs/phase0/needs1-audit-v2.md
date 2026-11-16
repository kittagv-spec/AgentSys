# AgentSys Requirements Compliance Audit

- **Auditor:** 2.0.0
- **Project:** `D:\AgentSys`
- **Generated (UTC):** 2026-11-16T07:25:45.215893+00:00
- **Implementation files scanned:** 506
- **Requirements assessed:** 56

## Executive result

- Evidence found (unverified): **56**
- Partial evidence: **0**
- No implementation evidence: **0**
- Functional tests passed: **0**
- Functional tests failed: **0**
- Functional tests not run: **56**

**Overall:** NOT CERTIFIED — functional acceptance tests are required

> IMPORTANT: This audit does not certify compliance from keywords. Each requirement needs its acceptance test.

## Ollama runtime probe

- URL: `http://127.0.0.1:11434`
- Reachable: **True**
- Version: `0.40.16`
- Models: `all-minilm:latest`, `qllama/bge-small-en-v1.5:latest`, `qwen2.5:0.5b`, `nomic-embed-text:latest`, `unee:2b`, `llama3.2:3b-q6`, `qwen2.5-coder-ab:3b-q8`, `llama3.2-uncensored:3b`, `crewai-direct:latest`, `qwen2b:latest`, `r1-direct:latest`, `qwen3.5:2b-unsloth`, `r1-python:1.5b`, `crewai-r1:1.5b`, `qwen3.5:4b`, `kitta-v7-f16:latest`, `jan-v35:4b`, `qwen3:4b-thinking-2507`, `phi4-mini:4b`, `kitta-v7:latest`, `vikasit-mini:kitta32k`, `ahinsa0.6:kitta32k`, `hermes3:8b`, `kimi-k2.7-code:cloud`, `minimax-m3:cloud`, `nemotron-3-ultra:cloud`, `llama3.2:3b`, `gemma4:4b`, `qwen2.5vl:7b`, `qwen2.5-coder:7b`, `gemma3:4b`

## Project test-suite execution

- Status: **PASS**
- Command: `['C:\\Program Files\\Python312\\python.exe', '-m', 'pytest', '-q']`
- Return code: `0`

```text
........................................................................ [ 67%]
..................................                                       [100%]
============================== warnings summary ===============================
C:\Users\NXTGN\AppData\Roaming\Python\Python312\site-packages\starlette\testclient.py:37
  C:\Users\NXTGN\AppData\Roaming\Python\Python312\site-packages\starlette\testclient.py:37: DeprecationWarning: The anyio.abc.BlockingPortal alias is deprecated, use anyio.from_thread.BlockingPortal instead.
    _PortalFactoryType = typing.Callable[[], typing.ContextManager[anyio.abc.BlockingPortal]]

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
106 passed, 1 warning in 11.95s

```

## Requirement-by-requirement findings

### BOOT-01 — Detect Ollama installation/service and compatible local models

- **Area:** First run
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 2/2
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:2` — `ollama` — """AgentSys requirements audit (static evidence + optional Ollama runtime probe).
  - `agentsys_compliance_v1.py:6` — `ollama` — python agentsys_compliance.py /path/to/AgentSys --ollama-probe
  - `agentsys_compliance_v1.py:43` — `ollama` — R("BOOT-01", "First run", "Detect Ollama installation/service and compatible local models", (("ollama",), ("api/tags", "list_models", "show", "model list", "ollama list")), "Test with Ollama absent, stopped, and running with/without a compa
  - `agentsys_compliance_v1.py:43` — `api/tags` — R("BOOT-01", "First run", "Detect Ollama installation/service and compatible local models", (("ollama",), ("api/tags", "list_models", "show", "model list", "ollama list")), "Test with Ollama absent, stopped, and running with/without a compa
  - `agentsys_compliance_v1.py:191` — `api/tags` — req = urllib.request.Request(base_url + "/api/tags", headers={"Accept": "application/json"})
  - `agentsys_compliance_v2.py:50` — `api/tags` — "api/tags",
- **Acceptance test:** Test with Ollama absent, stopped, and running with/without a compatible model.
- **Module to incorporate / strengthen:** Add a provider-discovery service (e.g. providers/ollama.py) that checks executable/service availability and calls Ollama /api/tags; expose explicit states to setup UI.

### BOOT-02 — Guide installation/configuration and model download when missing

- **Area:** First run
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 2/2
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:2` — `ollama` — """AgentSys requirements audit (static evidence + optional Ollama runtime probe).
  - `agentsys_compliance_v1.py:6` — `ollama` — python agentsys_compliance.py /path/to/AgentSys --ollama-probe
  - `agentsys_compliance_v1.py:43` — `ollama` — R("BOOT-01", "First run", "Detect Ollama installation/service and compatible local models", (("ollama",), ("api/tags", "list_models", "show", "model list", "ollama list")), "Test with Ollama absent, stopped, and running with/without a compa
  - `agentsys_compliance_v1.py:44` — `pull` — R("BOOT-02", "First run", "Guide installation/configuration and model download when missing", (("ollama",), ("pull", "download", "install", "setup wizard", "setup flow")), "On a clean machine, follow setup from missing Ollama through succes
  - `agentsys_compliance_v2.py:69` — `pull` — "pull",
  - `agentsys_compliance_v3.py:87` — `pull` — "pull",
- **Acceptance test:** On a clean machine, follow setup from missing Ollama through successful model readiness; verify errors and retry.
- **Module to incorporate / strengthen:** Add a first-run setup wizard with install instructions, model selection/download progress, cancellation, recovery, and provider readiness checks.

### BOOT-03 — Let user choose model storage folder

- **Area:** First run
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 2/2
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:43` — `model` — R("BOOT-01", "First run", "Detect Ollama installation/service and compatible local models", (("ollama",), ("api/tags", "list_models", "show", "model list", "ollama list")), "Test with Ollama absent, stopped, and running with/without a compa
  - `agentsys_compliance_v1.py:44` — `model` — R("BOOT-02", "First run", "Guide installation/configuration and model download when missing", (("ollama",), ("pull", "download", "install", "setup wizard", "setup flow")), "On a clean machine, follow setup from missing Ollama through succes
  - `agentsys_compliance_v1.py:45` — `model` — R("BOOT-03", "First run", "Let user choose model storage folder", (("model",), ("storage", "model_dir", "models_dir", "directory picker", "folder picker", "path")), "Choose a non-default model directory and verify downloads and subsequent l
  - `agentsys_compliance_v1.py:45` — `storage` — R("BOOT-03", "First run", "Let user choose model storage folder", (("model",), ("storage", "model_dir", "models_dir", "directory picker", "folder picker", "path")), "Choose a non-default model directory and verify downloads and subsequent l
  - `agentsys_compliance_v1.py:46` — `storage` — R("BOOT-04", "First run", "Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes", (("cpu",), ("ram", "memory"), ("gpu",), ("disk", "free_space", "storage"), ("recommend", "diagnostic", "hardware")), "Run on representative CPU-only/GP
  - `agentsys_compliance_v1.py:62` — `storage` — R("MKT-04", "India markets", "Configure/test market-data source and refresh settings in app", (("market data", "nse", "vendor"), ("credential", "api key", "token"), ("connectivity", "test connection", "health check"), ("refresh", "interval"
- **Acceptance test:** Choose a non-default model directory and verify downloads and subsequent launches use it.
- **Module to incorporate / strengthen:** Add a persisted model-storage setting and pass it to Ollama (OLLAMA_MODELS) or the chosen runtime; validate permissions and free space.

### BOOT-04 — Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes

- **Area:** First run
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 5/5
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:46` — `cpu` — R("BOOT-04", "First run", "Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes", (("cpu",), ("ram", "memory"), ("gpu",), ("disk", "free_space", "storage"), ("recommend", "diagnostic", "hardware")), "Run on representative CPU-only/GP
  - `agentsys_compliance_v2.py:102` — `cpu` — "title": "Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes",
  - `agentsys_compliance_v2.py:105` — `cpu` — "cpu"
  - `agentsys_compliance_v1.py:46` — `ram` — R("BOOT-04", "First run", "Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes", (("cpu",), ("ram", "memory"), ("gpu",), ("disk", "free_space", "storage"), ("recommend", "diagnostic", "hardware")), "Run on representative CPU-only/GP
  - `agentsys_compliance_v2.py:102` — `ram` — "title": "Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes",
  - `agentsys_compliance_v2.py:108` — `ram` — "ram",
  - `agentsys_compliance_v1.py:46` — `gpu` — R("BOOT-04", "First run", "Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes", (("cpu",), ("ram", "memory"), ("gpu",), ("disk", "free_space", "storage"), ("recommend", "diagnostic", "hardware")), "Run on representative CPU-only/GP
  - `agentsys_compliance_v2.py:102` — `gpu` — "title": "Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes",
  - `agentsys_compliance_v2.py:112` — `gpu` — "gpu"
  - `agentsys_compliance_v1.py:46` — `disk` — R("BOOT-04", "First run", "Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes", (("cpu",), ("ram", "memory"), ("gpu",), ("disk", "free_space", "storage"), ("recommend", "diagnostic", "hardware")), "Run on representative CPU-only/GP
  - `agentsys_compliance_v1.py:84` — `disk` — R("PRINC-03", "Core principles", "User-selected storage for models and document libraries", (("storage", "directory", "folder", "path"), ("model",), ("document", "library")), "Configure separate model and library paths; restart and confirm 
  - `agentsys_compliance_v2.py:102` — `disk` — "title": "Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes",
- **Acceptance test:** Run on representative CPU-only/GPU systems and verify all five measurements and recommendations; include unavailable sensor handling.
- **Module to incorporate / strengthen:** Create a deterministic diagnostics module using OS/hardware probes and a documented hardware-to-model rules table; show the rationale and allow override.

### BOOT-05 — Do not require a tiny 0.2B onboarding model; setup must be deterministic

- **Area:** First run
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 2/2
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:47` — `0.2b` — R("BOOT-05", "First run", "Do not require a tiny 0.2B onboarding model; setup must be deterministic", (("0.2b", "0.2 b", "200m"), ("diagnostic", "setup", "hardware")), "Inspect first-run dependencies and verify setup remains useful without 
  - `agentsys_compliance_v2.py:131` — `0.2b` — "title": "Do not require a tiny 0.2B onboarding model; setup must be deterministic",
  - `agentsys_compliance_v2.py:134` — `0.2b` — "0.2b",
  - `agentsys_compliance_v1.py:46` — `diagnostic` — R("BOOT-04", "First run", "Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes", (("cpu",), ("ram", "memory"), ("gpu",), ("disk", "free_space", "storage"), ("recommend", "diagnostic", "hardware")), "Run on representative CPU-only/GP
  - `agentsys_compliance_v1.py:47` — `diagnostic` — R("BOOT-05", "First run", "Do not require a tiny 0.2B onboarding model; setup must be deterministic", (("0.2b", "0.2 b", "200m"), ("diagnostic", "setup", "hardware")), "Inspect first-run dependencies and verify setup remains useful without 
  - `agentsys_compliance_v1.py:86` — `diagnostic` — R("PRINC-05", "Core principles", "Clear setup, diagnostics, progress, errors, and recovery", (("setup", "onboarding"), ("diagnostic", "health check"), ("progress",), ("error",), ("retry", "recovery", "resume")), "Cause setup/download/index/
- **Acceptance test:** Inspect first-run dependencies and verify setup remains useful without downloading a tiny model or relying on AI to configure AI.
- **Module to incorporate / strengthen:** Keep onboarding logic in deterministic code (hardware checks, provider checks, fixed wizard states); make any small model optional, never a prerequisite.

### BOOT-06 — Gate chat on configured provider and explain setup when none exists

- **Area:** First run
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:43` — `provider` — R("BOOT-01", "First run", "Detect Ollama installation/service and compatible local models", (("ollama",), ("api/tags", "list_models", "show", "model list", "ollama list")), "Test with Ollama absent, stopped, and running with/without a compa
  - `agentsys_compliance_v1.py:44` — `provider` — R("BOOT-02", "First run", "Guide installation/configuration and model download when missing", (("ollama",), ("pull", "download", "install", "setup wizard", "setup flow")), "On a clean machine, follow setup from missing Ollama through succes
  - `agentsys_compliance_v1.py:47` — `provider` — R("BOOT-05", "First run", "Do not require a tiny 0.2B onboarding model; setup must be deterministic", (("0.2b", "0.2 b", "200m"), ("diagnostic", "setup", "hardware")), "Inspect first-run dependencies and verify setup remains useful without 
  - `agentsys_compliance_v1.py:48` — `chat` — R("BOOT-06", "First run", "Gate chat on configured provider and explain setup when none exists", (("provider", "ollama", "model"), ("chat",), ("setup", "not configured", "unavailable", "configure")), "Start with no provider: chat should be 
  - `agentsys_compliance_v1.py:49` — `chat` — R("CHAT-01", "Chat", "Provide a basic chat interface for questions and tasks", (("chat", "conversation"), ("message", "prompt", "send")), "Send a question, receive a response, and verify empty/error/loading states and conversation continuit
  - `agentsys_compliance_v1.py:50` — `chat` — R("CHAT-02", "Chat", "Route requests through configured local model and approved tools", (("provider", "ollama", "local model"), ("tool", "tool_call", "approved tool"), ("route", "dispatch", "invoke")), "Trace one model request and one tool
  - `agentsys_compliance_v1.py:43` — `setup` — R("BOOT-01", "First run", "Detect Ollama installation/service and compatible local models", (("ollama",), ("api/tags", "list_models", "show", "model list", "ollama list")), "Test with Ollama absent, stopped, and running with/without a compa
  - `agentsys_compliance_v1.py:44` — `setup` — R("BOOT-02", "First run", "Guide installation/configuration and model download when missing", (("ollama",), ("pull", "download", "install", "setup wizard", "setup flow")), "On a clean machine, follow setup from missing Ollama through succes
  - `agentsys_compliance_v1.py:47` — `setup` — R("BOOT-05", "First run", "Do not require a tiny 0.2B onboarding model; setup must be deterministic", (("0.2b", "0.2 b", "200m"), ("diagnostic", "setup", "hardware")), "Inspect first-run dependencies and verify setup remains useful without 
- **Acceptance test:** Start with no provider: chat should be disabled or clearly route to setup, not present a misleading working chat.
- **Module to incorporate / strengthen:** Make provider readiness part of application state; render a clear setup call-to-action and only enable inference after a health check.

### CHAT-01 — Provide a basic chat interface for questions and tasks

- **Area:** Chat
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 2/2
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:48` — `chat` — R("BOOT-06", "First run", "Gate chat on configured provider and explain setup when none exists", (("provider", "ollama", "model"), ("chat",), ("setup", "not configured", "unavailable", "configure")), "Start with no provider: chat should be 
  - `agentsys_compliance_v1.py:49` — `chat` — R("CHAT-01", "Chat", "Provide a basic chat interface for questions and tasks", (("chat", "conversation"), ("message", "prompt", "send")), "Send a question, receive a response, and verify empty/error/loading states and conversation continuit
  - `agentsys_compliance_v1.py:50` — `chat` — R("CHAT-02", "Chat", "Route requests through configured local model and approved tools", (("provider", "ollama", "local model"), ("tool", "tool_call", "approved tool"), ("route", "dispatch", "invoke")), "Trace one model request and one tool
  - `agentsys_compliance_v1.py:49` — `message` — R("CHAT-01", "Chat", "Provide a basic chat interface for questions and tasks", (("chat", "conversation"), ("message", "prompt", "send")), "Send a question, receive a response, and verify empty/error/loading states and conversation continuit
  - `agentsys_compliance_v2.py:180` — `message` — "message",
  - `agentsys_compliance_v3.py:198` — `message` — "message",
- **Acceptance test:** Send a question, receive a response, and verify empty/error/loading states and conversation continuity.
- **Module to incorporate / strengthen:** Implement a chat UI backed by a conversation service with streaming/loading/error states and accessible controls.

### CHAT-02 — Route requests through configured local model and approved tools

- **Area:** Chat
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:43` — `provider` — R("BOOT-01", "First run", "Detect Ollama installation/service and compatible local models", (("ollama",), ("api/tags", "list_models", "show", "model list", "ollama list")), "Test with Ollama absent, stopped, and running with/without a compa
  - `agentsys_compliance_v1.py:44` — `provider` — R("BOOT-02", "First run", "Guide installation/configuration and model download when missing", (("ollama",), ("pull", "download", "install", "setup wizard", "setup flow")), "On a clean machine, follow setup from missing Ollama through succes
  - `agentsys_compliance_v1.py:47` — `provider` — R("BOOT-05", "First run", "Do not require a tiny 0.2B onboarding model; setup must be deterministic", (("0.2b", "0.2 b", "200m"), ("diagnostic", "setup", "hardware")), "Inspect first-run dependencies and verify setup remains useful without 
  - `agentsys_compliance_v1.py:50` — `tool` — R("CHAT-02", "Chat", "Route requests through configured local model and approved tools", (("provider", "ollama", "local model"), ("tool", "tool_call", "approved tool"), ("route", "dispatch", "invoke")), "Trace one model request and one tool
  - `agentsys_compliance_v1.py:64` — `tool` — R("NET-01", "Internet/web", "Settings can enable/disable internet or web access", (("settings",), ("internet", "web access", "network access"), ("enable", "disable", "toggle")), "Disable web access and verify all web-capable routes/tools ar
  - `agentsys_compliance_v1.py:65` — `tool` — R("NET-02", "Internet/web", "Configure permitted online sources and test connectivity", (("allowlist", "permitted sources", "allowed domains", "data sources"), ("connectivity", "test connection", "health check")), "Allow one domain and bloc
  - `agentsys_compliance_v1.py:48` — `route` — R("BOOT-06", "First run", "Gate chat on configured provider and explain setup when none exists", (("provider", "ollama", "model"), ("chat",), ("setup", "not configured", "unavailable", "configure")), "Start with no provider: chat should be 
  - `agentsys_compliance_v1.py:50` — `route` — R("CHAT-02", "Chat", "Route requests through configured local model and approved tools", (("provider", "ollama", "local model"), ("tool", "tool_call", "approved tool"), ("route", "dispatch", "invoke")), "Trace one model request and one tool
  - `agentsys_compliance_v1.py:72` — `route` — R("ROUTE-01", "Unified routing", "One workspace uses local/cloud models with automatic policy routing and manual override", (("local",), ("cloud",), ("router", "routing", "dispatch"), ("policy", "task needs", "availability"), ("override", "
- **Acceptance test:** Trace one model request and one tool request; confirm only configured providers and enabled tools are reachable.
- **Module to incorporate / strengthen:** Add a request orchestrator that binds the selected local provider and permission-checked tool registry; deny unknown tools by default.

### CHAT-03 — Minimize first-run configuration and reach a useful answer quickly

- **Area:** Chat
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 2/2
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:47` — `onboarding` — R("BOOT-05", "First run", "Do not require a tiny 0.2B onboarding model; setup must be deterministic", (("0.2b", "0.2 b", "200m"), ("diagnostic", "setup", "hardware")), "Inspect first-run dependencies and verify setup remains useful without 
  - `agentsys_compliance_v1.py:51` — `onboarding` — R("CHAT-03", "Chat", "Minimize first-run configuration and reach a useful answer quickly", (("onboarding", "first run", "setup wizard"), ("default", "quick start", "one-click", "first answer")), "Time a clean install through the first usefu
  - `agentsys_compliance_v1.py:86` — `onboarding` — R("PRINC-05", "Core principles", "Clear setup, diagnostics, progress, errors, and recovery", (("setup", "onboarding"), ("diagnostic", "health check"), ("progress",), ("error",), ("retry", "recovery", "resume")), "Cause setup/download/index/
  - `agentsys_compliance_v1.py:45` — `default` — R("BOOT-03", "First run", "Let user choose model storage folder", (("model",), ("storage", "model_dir", "models_dir", "directory picker", "folder picker", "path")), "Choose a non-default model directory and verify downloads and subsequent l
  - `agentsys_compliance_v1.py:50` — `default` — R("CHAT-02", "Chat", "Route requests through configured local model and approved tools", (("provider", "ollama", "local model"), ("tool", "tool_call", "approved tool"), ("route", "dispatch", "invoke")), "Trace one model request and one tool
  - `agentsys_compliance_v1.py:51` — `default` — R("CHAT-03", "Chat", "Minimize first-run configuration and reach a useful answer quickly", (("onboarding", "first run", "setup wizard"), ("default", "quick start", "one-click", "first answer")), "Time a clean install through the first usefu
- **Acceptance test:** Time a clean install through the first useful answer and record required user actions; remove nonessential setup steps.
- **Module to incorporate / strengthen:** Provide sensible local-first defaults, a short guided setup, and defer optional integrations until needed.

### DOC-01 — Select or transfer a document-library folder

- **Area:** Documents/RAG
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 2/2
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:52` — `document` — R("DOC-01", "Documents/RAG", "Select or transfer a document-library folder", (("document", "library"), ("folder", "directory", "import", "select")), "Select/import a library folder, restart the app, and confirm its configured path persists.
  - `agentsys_compliance_v1.py:54` — `document` — R("DOC-03", "Documents/RAG", "Answer questions using document retrieval (RAG)", (("retriev", "vector", "embedding", "similarity search"), ("document", "chunk"), ("llm", "model", "generate")), "Ask questions answerable only from indexed docu
  - `agentsys_compliance_v1.py:58` — `document` — R("DOC-07", "Documents/RAG", "Pause, rescan, inspect status, and remove indexed documents", (("index", "indexing"), ("pause", "rescan", "reindex", "status", "progress"), ("remove", "delete", "unindex")), "Exercise pause/resume, rescan, stat
  - `agentsys_compliance_v1.py:45` — `folder` — R("BOOT-03", "First run", "Let user choose model storage folder", (("model",), ("storage", "model_dir", "models_dir", "directory picker", "folder picker", "path")), "Choose a non-default model directory and verify downloads and subsequent l
  - `agentsys_compliance_v1.py:52` — `folder` — R("DOC-01", "Documents/RAG", "Select or transfer a document-library folder", (("document", "library"), ("folder", "directory", "import", "select")), "Select/import a library folder, restart the app, and confirm its configured path persists.
  - `agentsys_compliance_v1.py:53` — `folder` — R("DOC-02", "Documents/RAG", "Background indexing detects changes and re-indexes only changed/new files", (("index", "indexing"), ("background", "worker", "queue", "watcher"), ("hash", "mtime", "modified", "change detection", "incremental")
- **Acceptance test:** Select/import a library folder, restart the app, and confirm its configured path persists.
- **Module to incorporate / strengthen:** Add a document-library settings screen with folder selection/import, validation, and persisted path.

### DOC-02 — Background indexing detects changes and re-indexes only changed/new files

- **Area:** Documents/RAG
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:53` — `index` — R("DOC-02", "Documents/RAG", "Background indexing detects changes and re-indexes only changed/new files", (("index", "indexing"), ("background", "worker", "queue", "watcher"), ("hash", "mtime", "modified", "change detection", "incremental")
  - `agentsys_compliance_v1.py:54` — `index` — R("DOC-03", "Documents/RAG", "Answer questions using document retrieval (RAG)", (("retriev", "vector", "embedding", "similarity search"), ("document", "chunk"), ("llm", "model", "generate")), "Ask questions answerable only from indexed docu
  - `agentsys_compliance_v1.py:58` — `index` — R("DOC-07", "Documents/RAG", "Pause, rescan, inspect status, and remove indexed documents", (("index", "indexing"), ("pause", "rescan", "reindex", "status", "progress"), ("remove", "delete", "unindex")), "Exercise pause/resume, rescan, stat
  - `agentsys_compliance_v1.py:53` — `background` — R("DOC-02", "Documents/RAG", "Background indexing detects changes and re-indexes only changed/new files", (("index", "indexing"), ("background", "worker", "queue", "watcher"), ("hash", "mtime", "modified", "change detection", "incremental")
  - `agentsys_compliance_v2.py:254` — `background` — "title": "Background indexing detects changes and re-indexes only changed/new files",
  - `agentsys_compliance_v2.py:261` — `background` — "background",
  - `agentsys_compliance_v1.py:53` — `hash` — R("DOC-02", "Documents/RAG", "Background indexing detects changes and re-indexes only changed/new files", (("index", "indexing"), ("background", "worker", "queue", "watcher"), ("hash", "mtime", "modified", "change detection", "incremental")
  - `agentsys_compliance_v1.py:92` — `hash` — R("ADD-06", "Additional capabilities", "Backup/restore settings, memory, conversations, and document/vector indexes with integrity checks", (("backup",), ("restore", "recovery"), ("settings",), ("memory",), ("conversation", "history"), ("in
  - `agentsys_compliance_v2.py:267` — `hash` — "hash",
- **Acceptance test:** Index a folder, add/edit/delete files, and verify only affected documents update; test interruption/resume.
- **Module to incorporate / strengthen:** Implement a background job queue plus file watcher or scan manifest (content hash/mtime/size); track file IDs, versions, and deletions.

### DOC-03 — Answer questions using document retrieval (RAG)

- **Area:** Documents/RAG
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:54` — `retriev` — R("DOC-03", "Documents/RAG", "Answer questions using document retrieval (RAG)", (("retriev", "vector", "embedding", "similarity search"), ("document", "chunk"), ("llm", "model", "generate")), "Ask questions answerable only from indexed docu
  - `agentsys_compliance_v1.py:56` — `retriev` — R("DOC-05", "Documents/RAG", "Retrieve specific passages/sections", (("retriev", "search"), ("passage", "section", "chunk", "page")), "Ask for a named section or quoted passage and verify the returned text and location match the source.", "
  - `agentsys_compliance_v2.py:283` — `retriev` — "retriev",
  - `agentsys_compliance_v1.py:52` — `document` — R("DOC-01", "Documents/RAG", "Select or transfer a document-library folder", (("document", "library"), ("folder", "directory", "import", "select")), "Select/import a library folder, restart the app, and confirm its configured path persists.
  - `agentsys_compliance_v1.py:54` — `document` — R("DOC-03", "Documents/RAG", "Answer questions using document retrieval (RAG)", (("retriev", "vector", "embedding", "similarity search"), ("document", "chunk"), ("llm", "model", "generate")), "Ask questions answerable only from indexed docu
  - `agentsys_compliance_v1.py:58` — `document` — R("DOC-07", "Documents/RAG", "Pause, rescan, inspect status, and remove indexed documents", (("index", "indexing"), ("pause", "rescan", "reindex", "status", "progress"), ("remove", "delete", "unindex")), "Exercise pause/resume, rescan, stat
  - `agentsys_compliance_v1.py:54` — `llm` — R("DOC-03", "Documents/RAG", "Answer questions using document retrieval (RAG)", (("retriev", "vector", "embedding", "similarity search"), ("document", "chunk"), ("llm", "model", "generate")), "Ask questions answerable only from indexed docu
  - `agentsys_compliance_v2.py:293` — `llm` — "llm",
  - `agentsys_compliance_v3.py:311` — `llm` — "llm",
- **Acceptance test:** Ask questions answerable only from indexed documents; verify retrieved chunks are actually passed to generation.
- **Module to incorporate / strengthen:** Add parser → chunker → embedding/index → retriever → grounded answer pipeline; keep retrieval and generation interfaces replaceable.

### DOC-04 — Support PDF, Word, Excel, CSV, text, and Markdown

- **Area:** Documents/RAG
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 5/5
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:55` — `pdf` — R("DOC-04", "Documents/RAG", "Support PDF, Word, Excel, CSV, text, and Markdown", (("pdf",), ("docx", "word"), ("xlsx", "excel"), ("csv",), ("markdown", r"\.md", "text/plain", r"\.txt")), "For each listed format, import a fixture and verify
  - `agentsys_compliance_v1.py:57` — `pdf` — R("DOC-06", "Documents/RAG", "Cite precise page/sheet/section and link/open the source", (("citation", "cite", "source reference"), ("page", "sheet", "section", "heading"), ("open", "deep link", "file link")), "Check citations against known
  - `agentsys_compliance_v1.py:90` — `pdf` — R("ADD-04", "Additional capabilities", "Image/scanned-document/diagram analysis and OCR", (("image", "diagram", "vision"), ("ocr", "optical character recognition", "tesseract"), ("scan", "scanned document")), "Test a photo, scanned PDF, and
  - `agentsys_compliance_v1.py:55` — `docx` — R("DOC-04", "Documents/RAG", "Support PDF, Word, Excel, CSV, text, and Markdown", (("pdf",), ("docx", "word"), ("xlsx", "excel"), ("csv",), ("markdown", r"\.md", "text/plain", r"\.txt")), "For each listed format, import a fixture and verify
  - `agentsys_compliance_v1.py:97` — `docx` — R("ADD-11", "Additional capabilities", "Export reports to PDF, Excel, Word, and Markdown", (("report", "export"), ("pdf",), ("excel", "xlsx"), ("word", "docx"), ("markdown", r"\.md")), "Export a representative report in each format and chec
  - `agentsys_compliance_v2.py:310` — `docx` — "docx",
  - `agentsys_compliance_v1.py:55` — `xlsx` — R("DOC-04", "Documents/RAG", "Support PDF, Word, Excel, CSV, text, and Markdown", (("pdf",), ("docx", "word"), ("xlsx", "excel"), ("csv",), ("markdown", r"\.md", "text/plain", r"\.txt")), "For each listed format, import a fixture and verify
  - `agentsys_compliance_v1.py:97` — `xlsx` — R("ADD-11", "Additional capabilities", "Export reports to PDF, Excel, Word, and Markdown", (("report", "export"), ("pdf",), ("excel", "xlsx"), ("word", "docx"), ("markdown", r"\.md")), "Export a representative report in each format and chec
  - `agentsys_compliance_v2.py:314` — `xlsx` — "xlsx",
  - `agentsys_compliance_v1.py:55` — `csv` — R("DOC-04", "Documents/RAG", "Support PDF, Word, Excel, CSV, text, and Markdown", (("pdf",), ("docx", "word"), ("xlsx", "excel"), ("csv",), ("markdown", r"\.md", "text/plain", r"\.txt")), "For each listed format, import a fixture and verify
  - `agentsys_compliance_v2.py:304` — `csv` — "title": "Support PDF, Word, Excel, CSV, text, and Markdown",
  - `agentsys_compliance_v2.py:318` — `csv` — "csv"
- **Acceptance test:** For each listed format, import a fixture and verify readable text/tables are extracted or a clear unsupported-file error is shown.
- **Module to incorporate / strengthen:** Create format-specific parsers (PDF, DOCX, XLSX, CSV, TXT/Markdown) behind a common ingestion interface; report parser failures per file.

### DOC-05 — Retrieve specific passages/sections

- **Area:** Documents/RAG
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 2/2
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:54` — `retriev` — R("DOC-03", "Documents/RAG", "Answer questions using document retrieval (RAG)", (("retriev", "vector", "embedding", "similarity search"), ("document", "chunk"), ("llm", "model", "generate")), "Ask questions answerable only from indexed docu
  - `agentsys_compliance_v1.py:56` — `retriev` — R("DOC-05", "Documents/RAG", "Retrieve specific passages/sections", (("retriev", "search"), ("passage", "section", "chunk", "page")), "Ask for a named section or quoted passage and verify the returned text and location match the source.", "
  - `agentsys_compliance_v2.py:283` — `retriev` — "retriev",
  - `agentsys_compliance_v1.py:56` — `passage` — R("DOC-05", "Documents/RAG", "Retrieve specific passages/sections", (("retriev", "search"), ("passage", "section", "chunk", "page")), "Ask for a named section or quoted passage and verify the returned text and location match the source.", "
  - `agentsys_compliance_v2.py:340` — `passage` — "passage",
  - `agentsys_compliance_v2.py:346` — `passage` — "acceptance_check": "Ask for a named section or quoted passage and verify the returned text and location match the source.",
- **Acceptance test:** Ask for a named section or quoted passage and verify the returned text and location match the source.
- **Module to incorporate / strengthen:** Store page/sheet/heading metadata per chunk and expose passage-level retrieval with configurable top-k and filters.

### DOC-06 — Cite precise page/sheet/section and link/open the source

- **Area:** Documents/RAG
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:57` — `citation` — R("DOC-06", "Documents/RAG", "Cite precise page/sheet/section and link/open the source", (("citation", "cite", "source reference"), ("page", "sheet", "section", "heading"), ("open", "deep link", "file link")), "Check citations against known
  - `agentsys_compliance_v1.py:85` — `citation` — R("PRINC-04", "Core principles", "Grounded answers distinguish live, delayed, and estimated data", (("citation", "source"), ("live", "delayed", "estimate", "estimated"), ("timestamp", "as of")), "Test live, delayed, cached, and missing data
  - `agentsys_compliance_v2.py:355` — `citation` — "citation",
  - `agentsys_compliance_v1.py:56` — `page` — R("DOC-05", "Documents/RAG", "Retrieve specific passages/sections", (("retriev", "search"), ("passage", "section", "chunk", "page")), "Ask for a named section or quoted passage and verify the returned text and location match the source.", "
  - `agentsys_compliance_v1.py:57` — `page` — R("DOC-06", "Documents/RAG", "Cite precise page/sheet/section and link/open the source", (("citation", "cite", "source reference"), ("page", "sheet", "section", "heading"), ("open", "deep link", "file link")), "Check citations against known
  - `agentsys_compliance_v1.py:90` — `page` — R("ADD-04", "Additional capabilities", "Image/scanned-document/diagram analysis and OCR", (("image", "diagram", "vision"), ("ocr", "optical character recognition", "tesseract"), ("scan", "scanned document")), "Test a photo, scanned PDF, and
  - `agentsys_compliance_v1.py:57` — `open` — R("DOC-06", "Documents/RAG", "Cite precise page/sheet/section and link/open the source", (("citation", "cite", "source reference"), ("page", "sheet", "section", "heading"), ("open", "deep link", "file link")), "Check citations against known
  - `agentsys_compliance_v1.py:76` — `open` — R("MEM-03", "Memory/history", "Conversation history is accessible and searchable", (("conversation", "chat history"), ("search",), ("history", "persist", "database")), "Restart, search a distinctive phrase, open the matching conversation, a
  - `agentsys_compliance_v2.py:352` — `open` — "title": "Cite precise page/sheet/section and link/open the source",
- **Acceptance test:** Check citations against known PDF pages, spreadsheet sheets, and Markdown headings; click/open each cited source.
- **Module to incorporate / strengthen:** Preserve source URI and location metadata through retrieval; render clickable citations and implement open-file actions where the OS permits.

### DOC-07 — Pause, rescan, inspect status, and remove indexed documents

- **Area:** Documents/RAG
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:53` — `index` — R("DOC-02", "Documents/RAG", "Background indexing detects changes and re-indexes only changed/new files", (("index", "indexing"), ("background", "worker", "queue", "watcher"), ("hash", "mtime", "modified", "change detection", "incremental")
  - `agentsys_compliance_v1.py:54` — `index` — R("DOC-03", "Documents/RAG", "Answer questions using document retrieval (RAG)", (("retriev", "vector", "embedding", "similarity search"), ("document", "chunk"), ("llm", "model", "generate")), "Ask questions answerable only from indexed docu
  - `agentsys_compliance_v1.py:58` — `index` — R("DOC-07", "Documents/RAG", "Pause, rescan, inspect status, and remove indexed documents", (("index", "indexing"), ("pause", "rescan", "reindex", "status", "progress"), ("remove", "delete", "unindex")), "Exercise pause/resume, rescan, stat
  - `AgentSysStart.bat:13` — `pause` — pause
  - `agentsys_compliance_v1.py:58` — `pause` — R("DOC-07", "Documents/RAG", "Pause, rescan, inspect status, and remove indexed documents", (("index", "indexing"), ("pause", "rescan", "reindex", "status", "progress"), ("remove", "delete", "unindex")), "Exercise pause/resume, rescan, stat
  - `agentsys_compliance_v1.py:60` — `pause` — R("MKT-02", "India markets", "Refresh on configurable schedule during market hours", (("schedule", "interval", "refresh"), ("market hours", "trading hours", "timezone", "Asia/Kolkata")), "Set a refresh interval; verify market-hours behavior
  - `agentsys_compliance_v1.py:51` — `remove` — R("CHAT-03", "Chat", "Minimize first-run configuration and reach a useful answer quickly", (("onboarding", "first run", "setup wizard"), ("default", "quick start", "one-click", "first answer")), "Time a clean install through the first usefu
  - `agentsys_compliance_v1.py:58` — `remove` — R("DOC-07", "Documents/RAG", "Pause, rescan, inspect status, and remove indexed documents", (("index", "indexing"), ("pause", "rescan", "reindex", "status", "progress"), ("remove", "delete", "unindex")), "Exercise pause/resume, rescan, stat
  - `agentsys_compliance_v1.py:75` — `remove` — R("MEM-02", "Memory/history", "Inspect, correct, and delete remembered information", (("memory",), ("inspect", "view", "list"), ("edit", "correct", "update"), ("delete", "forget", "remove")), "View a memory, edit it, delete it, restart, and
- **Acceptance test:** Exercise pause/resume, rescan, status/progress, and document deletion; ensure deleted content is removed from the index.
- **Module to incorporate / strengthen:** Expose idempotent index-job controls and document lifecycle APIs; remove embeddings and metadata transactionally.

### MKT-01 — Provide an India-focused workspace with requested market features

- **Area:** India markets
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 8/8
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:59` — `nifty` — R("MKT-01", "India markets", "Provide an India-focused workspace with requested market features", (("nifty",), ("sensex",), ("fii", "dii"), ("watchlist",), ("portfolio",), ("sector",), ("market news", "news"), ("alert",)), "Verify NIFTY, SE
  - `agentsys_compliance_v2.py:405` — `nifty` — "nifty"
  - `agentsys_compliance_v2.py:431` — `nifty` — "acceptance_check": "Verify NIFTY, SENSEX, sectors, FII/DII, watchlist, portfolio, news/research, and price alerts in the UI using test data.",
  - `agentsys_compliance_v1.py:59` — `sensex` — R("MKT-01", "India markets", "Provide an India-focused workspace with requested market features", (("nifty",), ("sensex",), ("fii", "dii"), ("watchlist",), ("portfolio",), ("sector",), ("market news", "news"), ("alert",)), "Verify NIFTY, SE
  - `agentsys_compliance_v2.py:408` — `sensex` — "sensex"
  - `agentsys_compliance_v2.py:431` — `sensex` — "acceptance_check": "Verify NIFTY, SENSEX, sectors, FII/DII, watchlist, portfolio, news/research, and price alerts in the UI using test data.",
  - `agentsys_compliance_v1.py:59` — `fii` — R("MKT-01", "India markets", "Provide an India-focused workspace with requested market features", (("nifty",), ("sensex",), ("fii", "dii"), ("watchlist",), ("portfolio",), ("sector",), ("market news", "news"), ("alert",)), "Verify NIFTY, SE
  - `agentsys_compliance_v2.py:411` — `fii` — "fii",
  - `agentsys_compliance_v2.py:431` — `fii` — "acceptance_check": "Verify NIFTY, SENSEX, sectors, FII/DII, watchlist, portfolio, news/research, and price alerts in the UI using test data.",
  - `agentsys_compliance_v1.py:59` — `watchlist` — R("MKT-01", "India markets", "Provide an India-focused workspace with requested market features", (("nifty",), ("sensex",), ("fii", "dii"), ("watchlist",), ("portfolio",), ("sector",), ("market news", "news"), ("alert",)), "Verify NIFTY, SE
  - `agentsys_compliance_v2.py:415` — `watchlist` — "watchlist"
  - `agentsys_compliance_v2.py:431` — `watchlist` — "acceptance_check": "Verify NIFTY, SENSEX, sectors, FII/DII, watchlist, portfolio, news/research, and price alerts in the UI using test data.",
- **Acceptance test:** Verify NIFTY, SENSEX, sectors, FII/DII, watchlist, portfolio, news/research, and price alerts in the UI using test data.
- **Module to incorporate / strengthen:** Add a market workspace with separate index/sector/flow/watchlist/portfolio/news/research/alert components; define data contracts and mark simulated data conspicuously.

### MKT-02 — Refresh on configurable schedule during market hours

- **Area:** India markets
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 2/2
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:60` — `schedule` — R("MKT-02", "India markets", "Refresh on configurable schedule during market hours", (("schedule", "interval", "refresh"), ("market hours", "trading hours", "timezone", "Asia/Kolkata")), "Set a refresh interval; verify market-hours behavior
  - `agentsys_compliance_v1.py:77` — `schedule` — R("TOOL-01", "Tools/actions", "Provide tools for web search, calculations, file analysis, retrieval, reminders, approved computer actions", (("web search", "search tool"), ("calculator", "calculation"), ("file analysis", "file tool"), ("doc
  - `agentsys_compliance_v1.py:88` — `schedule` — R("ADD-02", "Additional capabilities", "Schedule recurring jobs and workflows", (("schedule", "scheduler", "cron"), ("recurring", "interval", "workflow")), "Create/edit/pause/delete a recurring job; verify timezone, missed-run behavior, and
  - `agentsys_compliance_v1.py:60` — `market hours` — R("MKT-02", "India markets", "Refresh on configurable schedule during market hours", (("schedule", "interval", "refresh"), ("market hours", "trading hours", "timezone", "Asia/Kolkata")), "Set a refresh interval; verify market-hours behavior
  - `agentsys_compliance_v2.py:437` — `market hours` — "title": "Refresh on configurable schedule during market hours",
  - `agentsys_compliance_v2.py:445` — `market hours` — "market hours",
- **Acceptance test:** Set a refresh interval; verify market-hours behavior, holidays/time zone, pause, and stale-data display.
- **Module to incorporate / strengthen:** Create a configurable scheduler using the India exchange calendar and Asia/Kolkata timezone; show last refresh and next refresh.

### MKT-03 — Use reliable sources; never fabricate/infer live prices

- **Area:** India markets
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:61` — `market data` — R("MKT-03", "India markets", "Use reliable sources; never fabricate/infer live prices", (("market data", "price feed", "quote"), ("source", "provider", "nse", "vendor"), ("timestamp", "delayed", "stale", "live")), "Disconnect/expire provide
  - `agentsys_compliance_v1.py:62` — `market data` — R("MKT-04", "India markets", "Configure/test market-data source and refresh settings in app", (("market data", "nse", "vendor"), ("credential", "api key", "token"), ("connectivity", "test connection", "health check"), ("refresh", "interval"
  - `agentsys_compliance_v1.py:221` — `market data` — "Market-data licensing/source authorization, privacy guarantees, and safe action approvals require human review and integration tests.",
  - `agentsys_compliance_v1.py:9` — `source` — IMPORTANT: Source-code keywords are only evidence that an implementation may exist.
  - `agentsys_compliance_v1.py:10` — `source` — They are not proof that a UI, security control, data source, or workflow works.
  - `agentsys_compliance_v1.py:56` — `source` — R("DOC-05", "Documents/RAG", "Retrieve specific passages/sections", (("retriev", "search"), ("passage", "section", "chunk", "page")), "Ask for a named section or quoted passage and verify the returned text and location match the source.", "
  - `agentsys_compliance_v1.py:61` — `timestamp` — R("MKT-03", "India markets", "Use reliable sources; never fabricate/infer live prices", (("market data", "price feed", "quote"), ("source", "provider", "nse", "vendor"), ("timestamp", "delayed", "stale", "live")), "Disconnect/expire provide
  - `agentsys_compliance_v1.py:85` — `timestamp` — R("PRINC-04", "Core principles", "Grounded answers distinguish live, delayed, and estimated data", (("citation", "source"), ("live", "delayed", "estimate", "estimated"), ("timestamp", "as of")), "Test live, delayed, cached, and missing data
  - `agentsys_compliance_v2.py:471` — `timestamp` — "timestamp",
- **Acceptance test:** Disconnect/expire provider credentials and verify no synthetic price is shown as live; validate timestamps and source attribution.
- **Module to incorporate / strengthen:** Use only an official NSE interface where available or an NSE-authorised vendor; store source, timestamp, delay, and status with every quote; fail closed on missing data.

### MKT-04 — Configure/test market-data source and refresh settings in app

- **Area:** India markets
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 4/4
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:61` — `market data` — R("MKT-03", "India markets", "Use reliable sources; never fabricate/infer live prices", (("market data", "price feed", "quote"), ("source", "provider", "nse", "vendor"), ("timestamp", "delayed", "stale", "live")), "Disconnect/expire provide
  - `agentsys_compliance_v1.py:62` — `market data` — R("MKT-04", "India markets", "Configure/test market-data source and refresh settings in app", (("market data", "nse", "vendor"), ("credential", "api key", "token"), ("connectivity", "test connection", "health check"), ("refresh", "interval"
  - `agentsys_compliance_v1.py:221` — `market data` — "Market-data licensing/source authorization, privacy guarantees, and safe action approvals require human review and integration tests.",
  - `agentsys_compliance_v1.py:62` — `credential` — R("MKT-04", "India markets", "Configure/test market-data source and refresh settings in app", (("market data", "nse", "vendor"), ("credential", "api key", "token"), ("connectivity", "test connection", "health check"), ("refresh", "interval"
  - `agentsys_compliance_v1.py:93` — `credential` — R("ADD-07", "Additional capabilities", "Security centre: permissions, protected API keys, audit, privacy; secrets excluded from prompts/logs/memory", (("security", "permissions"), ("api key", "secret", "credential"), ("audit",), ("privacy",
  - `agentsys_compliance_v2.py:491` — `credential` — "credential",
  - `agentsys_compliance_v1.py:62` — `connectivity` — R("MKT-04", "India markets", "Configure/test market-data source and refresh settings in app", (("market data", "nse", "vendor"), ("credential", "api key", "token"), ("connectivity", "test connection", "health check"), ("refresh", "interval"
  - `agentsys_compliance_v1.py:65` — `connectivity` — R("NET-02", "Internet/web", "Configure permitted online sources and test connectivity", (("allowlist", "permitted sources", "allowed domains", "data sources"), ("connectivity", "test connection", "health check")), "Allow one domain and bloc
  - `agentsys_compliance_v2.py:496` — `connectivity` — "connectivity",
  - `agentsys_compliance_v1.py:60` — `refresh` — R("MKT-02", "India markets", "Refresh on configurable schedule during market hours", (("schedule", "interval", "refresh"), ("market hours", "trading hours", "timezone", "Asia/Kolkata")), "Set a refresh interval; verify market-hours behavior
  - `agentsys_compliance_v1.py:62` — `refresh` — R("MKT-04", "India markets", "Configure/test market-data source and refresh settings in app", (("market data", "nse", "vendor"), ("credential", "api key", "token"), ("connectivity", "test connection", "health check"), ("refresh", "interval"
  - `agentsys_compliance_v2.py:437` — `refresh` — "title": "Refresh on configurable schedule during market hours",
- **Acceptance test:** Configure a provider, test valid/invalid credentials, save refresh settings, and verify secrets are not displayed again.
- **Module to incorporate / strengthen:** Add a provider setup form with secure secret storage, connectivity test, source terms/licensing notice, and refresh controls.

### MKT-05 — Online market/news/research needs internet; local AI/docs work offline

- **Area:** India markets
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:63` — `offline` — R("MKT-05", "India markets", "Online market/news/research needs internet; local AI/docs work offline", (("offline", "internet"), ("market", "news", "web research"), ("local", "document", "rag")), "Disable network and confirm local chat/docu
  - `agentsys_compliance_v1.py:66` — `offline` — R("NET-03", "Internet/web", "Online use is optional; local features remain available offline", (("offline", "network unavailable"), ("local", "offline mode"), ("document", "chat", "rag")), "Run core local workflows without network access an
  - `agentsys_compliance_v1.py:98` — `offline` — R("ADD-12", "Additional capabilities", "Voice input and spoken responses with enable/disable controls", (("speech input", "voice input", "speech-to-text", "transcription"), ("spoken response", "text-to-speech", "tts"), ("voice",), ("enable"
  - `agentsys_compliance_v1.py:59` — `market` — R("MKT-01", "India markets", "Provide an India-focused workspace with requested market features", (("nifty",), ("sensex",), ("fii", "dii"), ("watchlist",), ("portfolio",), ("sector",), ("market news", "news"), ("alert",)), "Verify NIFTY, SE
  - `agentsys_compliance_v1.py:60` — `market` — R("MKT-02", "India markets", "Refresh on configurable schedule during market hours", (("schedule", "interval", "refresh"), ("market hours", "trading hours", "timezone", "Asia/Kolkata")), "Set a refresh interval; verify market-hours behavior
  - `agentsys_compliance_v1.py:61` — `market` — R("MKT-03", "India markets", "Use reliable sources; never fabricate/infer live prices", (("market data", "price feed", "quote"), ("source", "provider", "nse", "vendor"), ("timestamp", "delayed", "stale", "live")), "Disconnect/expire provide
  - `agentsys_compliance_v1.py:43` — `local` — R("BOOT-01", "First run", "Detect Ollama installation/service and compatible local models", (("ollama",), ("api/tags", "list_models", "show", "model list", "ollama list")), "Test with Ollama absent, stopped, and running with/without a compa
  - `agentsys_compliance_v1.py:50` — `local` — R("CHAT-02", "Chat", "Route requests through configured local model and approved tools", (("provider", "ollama", "local model"), ("tool", "tool_call", "approved tool"), ("route", "dispatch", "invoke")), "Trace one model request and one tool
  - `agentsys_compliance_v1.py:51` — `local` — R("CHAT-03", "Chat", "Minimize first-run configuration and reach a useful answer quickly", (("onboarding", "first run", "setup wizard"), ("default", "quick start", "one-click", "first answer")), "Time a clean install through the first usefu
- **Acceptance test:** Disable network and confirm local chat/document retrieval still work while online market/news features report unavailable/stale.
- **Module to incorporate / strengthen:** Separate online and local capability services; implement offline state, cache policy, and explicit unavailable/stale indicators.

### NET-01 — Settings can enable/disable internet or web access

- **Area:** Internet/web
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:52` — `settings` — R("DOC-01", "Documents/RAG", "Select or transfer a document-library folder", (("document", "library"), ("folder", "directory", "import", "select")), "Select/import a library folder, restart the app, and confirm its configured path persists.
  - `agentsys_compliance_v1.py:62` — `settings` — R("MKT-04", "India markets", "Configure/test market-data source and refresh settings in app", (("market data", "nse", "vendor"), ("credential", "api key", "token"), ("connectivity", "test connection", "health check"), ("refresh", "interval"
  - `agentsys_compliance_v1.py:64` — `settings` — R("NET-01", "Internet/web", "Settings can enable/disable internet or web access", (("settings",), ("internet", "web access", "network access"), ("enable", "disable", "toggle")), "Disable web access and verify all web-capable routes/tools ar
  - `agentsys_compliance_v1.py:63` — `internet` — R("MKT-05", "India markets", "Online market/news/research needs internet; local AI/docs work offline", (("offline", "internet"), ("market", "news", "web research"), ("local", "document", "rag")), "Disable network and confirm local chat/docu
  - `agentsys_compliance_v1.py:64` — `internet` — R("NET-01", "Internet/web", "Settings can enable/disable internet or web access", (("settings",), ("internet", "web access", "network access"), ("enable", "disable", "toggle")), "Disable web access and verify all web-capable routes/tools ar
  - `agentsys_compliance_v1.py:65` — `internet` — R("NET-02", "Internet/web", "Configure permitted online sources and test connectivity", (("allowlist", "permitted sources", "allowed domains", "data sources"), ("connectivity", "test connection", "health check")), "Allow one domain and bloc
  - `agentsys_compliance_v1.py:48` — `enable` — R("BOOT-06", "First run", "Gate chat on configured provider and explain setup when none exists", (("provider", "ollama", "model"), ("chat",), ("setup", "not configured", "unavailable", "configure")), "Start with no provider: chat should be 
  - `agentsys_compliance_v1.py:64` — `enable` — R("NET-01", "Internet/web", "Settings can enable/disable internet or web access", (("settings",), ("internet", "web access", "network access"), ("enable", "disable", "toggle")), "Disable web access and verify all web-capable routes/tools ar
  - `agentsys_compliance_v1.py:95` — `enable` — R("ADD-09", "Additional capabilities", "Secure opt-in multi-device access; no public exposure of local backend", (("multi-device", "remote access", "phone"), ("authentication", "auth"), ("opt-in", "enable"), ("tls", "secure network", "tails
- **Acceptance test:** Disable web access and verify all web-capable routes/tools are blocked; re-enable and confirm user choice persists.
- **Module to incorporate / strengthen:** Add a global web-access policy setting enforced by the request/tool layer, not merely hidden in the UI.

### NET-02 — Configure permitted online sources and test connectivity

- **Area:** Internet/web
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 2/2
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:65` — `allowlist` — R("NET-02", "Internet/web", "Configure permitted online sources and test connectivity", (("allowlist", "permitted sources", "allowed domains", "data sources"), ("connectivity", "test connection", "health check")), "Allow one domain and bloc
  - `agentsys_compliance_v1.py:81` — `allowlist` — R("TOOL-05", "Tools/actions", "No unrestricted shell/arbitrary command execution", (("shell", "subprocess", "command execution"), ("allowlist", "sandbox", "restricted", "disabled", "approval")), "Search for shell execution paths and test po
  - `agentsys_compliance_v2.py:559` — `allowlist` — "allowlist",
  - `agentsys_compliance_v1.py:62` — `connectivity` — R("MKT-04", "India markets", "Configure/test market-data source and refresh settings in app", (("market data", "nse", "vendor"), ("credential", "api key", "token"), ("connectivity", "test connection", "health check"), ("refresh", "interval"
  - `agentsys_compliance_v1.py:65` — `connectivity` — R("NET-02", "Internet/web", "Configure permitted online sources and test connectivity", (("allowlist", "permitted sources", "allowed domains", "data sources"), ("connectivity", "test connection", "health check")), "Allow one domain and bloc
  - `agentsys_compliance_v2.py:496` — `connectivity` — "connectivity",
- **Acceptance test:** Allow one domain and block another; test connectivity and confirm policy applies to every web tool.
- **Module to incorporate / strengthen:** Implement source allowlists and provider health checks in a shared network policy service.

### NET-03 — Online use is optional; local features remain available offline

- **Area:** Internet/web
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:63` — `offline` — R("MKT-05", "India markets", "Online market/news/research needs internet; local AI/docs work offline", (("offline", "internet"), ("market", "news", "web research"), ("local", "document", "rag")), "Disable network and confirm local chat/docu
  - `agentsys_compliance_v1.py:66` — `offline` — R("NET-03", "Internet/web", "Online use is optional; local features remain available offline", (("offline", "network unavailable"), ("local", "offline mode"), ("document", "chat", "rag")), "Run core local workflows without network access an
  - `agentsys_compliance_v1.py:98` — `offline` — R("ADD-12", "Additional capabilities", "Voice input and spoken responses with enable/disable controls", (("speech input", "voice input", "speech-to-text", "transcription"), ("spoken response", "text-to-speech", "tts"), ("voice",), ("enable"
  - `agentsys_compliance_v1.py:43` — `local` — R("BOOT-01", "First run", "Detect Ollama installation/service and compatible local models", (("ollama",), ("api/tags", "list_models", "show", "model list", "ollama list")), "Test with Ollama absent, stopped, and running with/without a compa
  - `agentsys_compliance_v1.py:50` — `local` — R("CHAT-02", "Chat", "Route requests through configured local model and approved tools", (("provider", "ollama", "local model"), ("tool", "tool_call", "approved tool"), ("route", "dispatch", "invoke")), "Trace one model request and one tool
  - `agentsys_compliance_v1.py:51` — `local` — R("CHAT-03", "Chat", "Minimize first-run configuration and reach a useful answer quickly", (("onboarding", "first run", "setup wizard"), ("default", "quick start", "one-click", "first answer")), "Time a clean install through the first usefu
  - `agentsys_compliance_v1.py:52` — `document` — R("DOC-01", "Documents/RAG", "Select or transfer a document-library folder", (("document", "library"), ("folder", "directory", "import", "select")), "Select/import a library folder, restart the app, and confirm its configured path persists.
  - `agentsys_compliance_v1.py:54` — `document` — R("DOC-03", "Documents/RAG", "Answer questions using document retrieval (RAG)", (("retriev", "vector", "embedding", "similarity search"), ("document", "chunk"), ("llm", "model", "generate")), "Ask questions answerable only from indexed docu
  - `agentsys_compliance_v1.py:58` — `document` — R("DOC-07", "Documents/RAG", "Pause, rescan, inspect status, and remove indexed documents", (("index", "indexing"), ("pause", "rescan", "reindex", "status", "progress"), ("remove", "delete", "unindex")), "Exercise pause/resume, rescan, stat
- **Acceptance test:** Run core local workflows without network access and verify no hidden network dependency blocks them.
- **Module to incorporate / strengthen:** Keep local inference, files, and indexes independent of online services; add offline integration tests.

### CLOUD-01 — Configure cloud provider API key and model

- **Area:** Cloud AI
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:67` — `cloud` — R("CLOUD-01", "Cloud AI", "Configure cloud provider API key and model", (("cloud", "api key", "secret"), ("model", "provider"), ("settings", "configure")), "Configure a supported provider/model, verify a test call, restart, and confirm the 
  - `agentsys_compliance_v1.py:68` — `cloud` — R("CLOUD-02", "Cloud AI", "Support approximate cloud/local usage preference and manual model selection", (("cloud",), ("local",), ("percentage", "ratio", "25%", "weight", "preference"), ("manual", "override", "model selection")), "Set a clo
  - `agentsys_compliance_v1.py:69` — `cloud` — R("CLOUD-03", "Cloud AI", "Show usage/cost limits and provider used per request", (("usage", "token"), ("cost", "budget", "limit"), ("provider", "model"), ("request", "history", "log")), "Exceed a configured budget and verify routing is blo
  - `agentsys_compliance_v1.py:43` — `model` — R("BOOT-01", "First run", "Detect Ollama installation/service and compatible local models", (("ollama",), ("api/tags", "list_models", "show", "model list", "ollama list")), "Test with Ollama absent, stopped, and running with/without a compa
  - `agentsys_compliance_v1.py:44` — `model` — R("BOOT-02", "First run", "Guide installation/configuration and model download when missing", (("ollama",), ("pull", "download", "install", "setup wizard", "setup flow")), "On a clean machine, follow setup from missing Ollama through succes
  - `agentsys_compliance_v1.py:45` — `model` — R("BOOT-03", "First run", "Let user choose model storage folder", (("model",), ("storage", "model_dir", "models_dir", "directory picker", "folder picker", "path")), "Choose a non-default model directory and verify downloads and subsequent l
  - `agentsys_compliance_v1.py:52` — `settings` — R("DOC-01", "Documents/RAG", "Select or transfer a document-library folder", (("document", "library"), ("folder", "directory", "import", "select")), "Select/import a library folder, restart the app, and confirm its configured path persists.
  - `agentsys_compliance_v1.py:62` — `settings` — R("MKT-04", "India markets", "Configure/test market-data source and refresh settings in app", (("market data", "nse", "vendor"), ("credential", "api key", "token"), ("connectivity", "test connection", "health check"), ("refresh", "interval"
  - `agentsys_compliance_v1.py:64` — `settings` — R("NET-01", "Internet/web", "Settings can enable/disable internet or web access", (("settings",), ("internet", "web access", "network access"), ("enable", "disable", "toggle")), "Disable web access and verify all web-capable routes/tools ar
- **Acceptance test:** Configure a supported provider/model, verify a test call, restart, and confirm the key is protected and not echoed.
- **Module to incorporate / strengthen:** Add provider adapters, model selection, secret-manager-backed key storage, validation, and redacted settings UI.

### CLOUD-02 — Support approximate cloud/local usage preference and manual model selection

- **Area:** Cloud AI
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 4/4
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:67` — `cloud` — R("CLOUD-01", "Cloud AI", "Configure cloud provider API key and model", (("cloud", "api key", "secret"), ("model", "provider"), ("settings", "configure")), "Configure a supported provider/model, verify a test call, restart, and confirm the 
  - `agentsys_compliance_v1.py:68` — `cloud` — R("CLOUD-02", "Cloud AI", "Support approximate cloud/local usage preference and manual model selection", (("cloud",), ("local",), ("percentage", "ratio", "25%", "weight", "preference"), ("manual", "override", "model selection")), "Set a clo
  - `agentsys_compliance_v1.py:69` — `cloud` — R("CLOUD-03", "Cloud AI", "Show usage/cost limits and provider used per request", (("usage", "token"), ("cost", "budget", "limit"), ("provider", "model"), ("request", "history", "log")), "Exceed a configured budget and verify routing is blo
  - `agentsys_compliance_v1.py:43` — `local` — R("BOOT-01", "First run", "Detect Ollama installation/service and compatible local models", (("ollama",), ("api/tags", "list_models", "show", "model list", "ollama list")), "Test with Ollama absent, stopped, and running with/without a compa
  - `agentsys_compliance_v1.py:50` — `local` — R("CHAT-02", "Chat", "Route requests through configured local model and approved tools", (("provider", "ollama", "local model"), ("tool", "tool_call", "approved tool"), ("route", "dispatch", "invoke")), "Trace one model request and one tool
  - `agentsys_compliance_v1.py:51` — `local` — R("CHAT-03", "Chat", "Minimize first-run configuration and reach a useful answer quickly", (("onboarding", "first run", "setup wizard"), ("default", "quick start", "one-click", "first answer")), "Time a clean install through the first usefu
  - `agentsys_compliance_v1.py:68` — `percentage` — R("CLOUD-02", "Cloud AI", "Support approximate cloud/local usage preference and manual model selection", (("cloud",), ("local",), ("percentage", "ratio", "25%", "weight", "preference"), ("manual", "override", "model selection")), "Set a clo
  - `agentsys_compliance_v2.py:629` — `percentage` — "percentage",
  - `agentsys_compliance_v3.py:647` — `percentage` — "percentage",
  - `agentsys_compliance_v1.py:68` — `manual` — R("CLOUD-02", "Cloud AI", "Support approximate cloud/local usage preference and manual model selection", (("cloud",), ("local",), ("percentage", "ratio", "25%", "weight", "preference"), ("manual", "override", "model selection")), "Set a clo
  - `agentsys_compliance_v1.py:72` — `manual` — R("ROUTE-01", "Unified routing", "One workspace uses local/cloud models with automatic policy routing and manual override", (("local",), ("cloud",), ("router", "routing", "dispatch"), ("policy", "task needs", "availability"), ("override", "
  - `agentsys_compliance_v2.py:620` — `manual` — "title": "Support approximate cloud/local usage preference and manual model selection",
- **Acceptance test:** Set a cloud/local preference, observe routing across representative tasks, then manually override and verify the override wins.
- **Module to incorporate / strengthen:** Implement an explicit routing policy with configurable target share and user override; document that percentages are targets, not guarantees.

### CLOUD-03 — Show usage/cost limits and provider used per request

- **Area:** Cloud AI
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 4/4
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:4` — `usage` — Usage:
  - `agentsys_compliance_v1.py:68` — `usage` — R("CLOUD-02", "Cloud AI", "Support approximate cloud/local usage preference and manual model selection", (("cloud",), ("local",), ("percentage", "ratio", "25%", "weight", "preference"), ("manual", "override", "model selection")), "Set a clo
  - `agentsys_compliance_v1.py:69` — `usage` — R("CLOUD-03", "Cloud AI", "Show usage/cost limits and provider used per request", (("usage", "token"), ("cost", "budget", "limit"), ("provider", "model"), ("request", "history", "log")), "Exceed a configured budget and verify routing is blo
  - `agentsys_compliance_v1.py:69` — `cost` — R("CLOUD-03", "Cloud AI", "Show usage/cost limits and provider used per request", (("usage", "token"), ("cost", "budget", "limit"), ("provider", "model"), ("request", "history", "log")), "Exceed a configured budget and verify routing is blo
  - `agentsys_compliance_v1.py:73` — `cost` — R("ROUTE-02", "Unified routing", "Router enforces privacy rules and cloud budget/usage limits", (("privacy",), ("budget", "usage limit", "cost limit"), ("router", "routing", "policy")), "Use a private task and exhausted budget; ensure cloud
  - `agentsys_compliance_v2.py:647` — `cost` — "title": "Show usage/cost limits and provider used per request",
  - `agentsys_compliance_v1.py:43` — `provider` — R("BOOT-01", "First run", "Detect Ollama installation/service and compatible local models", (("ollama",), ("api/tags", "list_models", "show", "model list", "ollama list")), "Test with Ollama absent, stopped, and running with/without a compa
  - `agentsys_compliance_v1.py:44` — `provider` — R("BOOT-02", "First run", "Guide installation/configuration and model download when missing", (("ollama",), ("pull", "download", "install", "setup wizard", "setup flow")), "On a clean machine, follow setup from missing Ollama through succes
  - `agentsys_compliance_v1.py:47` — `provider` — R("BOOT-05", "First run", "Do not require a tiny 0.2B onboarding model; setup must be deterministic", (("0.2b", "0.2 b", "200m"), ("diagnostic", "setup", "hardware")), "Inspect first-run dependencies and verify setup remains useful without 
  - `agentsys_compliance_v1.py:22` — `request` — import urllib.request
  - `agentsys_compliance_v1.py:50` — `request` — R("CHAT-02", "Chat", "Route requests through configured local model and approved tools", (("provider", "ollama", "local model"), ("tool", "tool_call", "approved tool"), ("route", "dispatch", "invoke")), "Trace one model request and one tool
  - `agentsys_compliance_v1.py:64` — `request` — R("NET-01", "Internet/web", "Settings can enable/disable internet or web access", (("settings",), ("internet", "web access", "network access"), ("enable", "disable", "toggle")), "Disable web access and verify all web-capable routes/tools ar
- **Acceptance test:** Exceed a configured budget and verify routing is blocked/falls back per policy; inspect provider/model on each request.
- **Module to incorporate / strengthen:** Add usage metering, price tables, budget enforcement before calls, and per-request provider/model/token/cost metadata.

### CLOUD-04 — Require explicit approval before cloud transmission; show payload/privacy implications

- **Area:** Cloud AI
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:70` — `approval` — R("CLOUD-04", "Cloud AI", "Require explicit approval before cloud transmission; show payload/privacy implications", (("approval", "consent", "confirm"), ("cloud", "external provider"), ("payload", "data sent", "privacy")), "Attempt a cloud 
  - `agentsys_compliance_v1.py:71` — `approval` — R("CLOUD-05", "Cloud AI", "Keep local processing as default for ordinary work", (("default",), ("local", "ollama"), ("cloud", "remote")), "On first run with cloud configured, verify an ordinary task stays local absent explicit policy/approv
  - `agentsys_compliance_v1.py:78` — `approval` — R("TOOL-02", "Tools/actions", "Preview risky/modifying actions before execution", (("preview", "plan", "intent"), ("file", "write", "modify"), ("risk", "approval", "confirm")), "Request a file modification; inspect exact proposed changes an
  - `agentsys_compliance_v1.py:67` — `cloud` — R("CLOUD-01", "Cloud AI", "Configure cloud provider API key and model", (("cloud", "api key", "secret"), ("model", "provider"), ("settings", "configure")), "Configure a supported provider/model, verify a test call, restart, and confirm the 
  - `agentsys_compliance_v1.py:68` — `cloud` — R("CLOUD-02", "Cloud AI", "Support approximate cloud/local usage preference and manual model selection", (("cloud",), ("local",), ("percentage", "ratio", "25%", "weight", "preference"), ("manual", "override", "model selection")), "Set a clo
  - `agentsys_compliance_v1.py:69` — `cloud` — R("CLOUD-03", "Cloud AI", "Show usage/cost limits and provider used per request", (("usage", "token"), ("cost", "budget", "limit"), ("provider", "model"), ("request", "history", "log")), "Exceed a configured budget and verify routing is blo
  - `agentsys_compliance_v1.py:70` — `payload` — R("CLOUD-04", "Cloud AI", "Require explicit approval before cloud transmission; show payload/privacy implications", (("approval", "consent", "confirm"), ("cloud", "external provider"), ("payload", "data sent", "privacy")), "Attempt a cloud 
  - `agentsys_compliance_v2.py:674` — `payload` — "title": "Require explicit approval before cloud transmission; show payload/privacy implications",
  - `agentsys_compliance_v2.py:686` — `payload` — "payload",
- **Acceptance test:** Attempt a cloud request with approval disabled; verify no payload leaves the device, and inspect the exact approval preview.
- **Module to incorporate / strengthen:** Add a preflight consent gate showing provider, model, prompt/context/files to be sent, purpose, and privacy notice; default deny.

### CLOUD-05 — Keep local processing as default for ordinary work

- **Area:** Cloud AI
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:45` — `default` — R("BOOT-03", "First run", "Let user choose model storage folder", (("model",), ("storage", "model_dir", "models_dir", "directory picker", "folder picker", "path")), "Choose a non-default model directory and verify downloads and subsequent l
  - `agentsys_compliance_v1.py:50` — `default` — R("CHAT-02", "Chat", "Route requests through configured local model and approved tools", (("provider", "ollama", "local model"), ("tool", "tool_call", "approved tool"), ("route", "dispatch", "invoke")), "Trace one model request and one tool
  - `agentsys_compliance_v1.py:51` — `default` — R("CHAT-03", "Chat", "Minimize first-run configuration and reach a useful answer quickly", (("onboarding", "first run", "setup wizard"), ("default", "quick start", "one-click", "first answer")), "Time a clean install through the first usefu
  - `agentsys_compliance_v1.py:43` — `local` — R("BOOT-01", "First run", "Detect Ollama installation/service and compatible local models", (("ollama",), ("api/tags", "list_models", "show", "model list", "ollama list")), "Test with Ollama absent, stopped, and running with/without a compa
  - `agentsys_compliance_v1.py:50` — `local` — R("CHAT-02", "Chat", "Route requests through configured local model and approved tools", (("provider", "ollama", "local model"), ("tool", "tool_call", "approved tool"), ("route", "dispatch", "invoke")), "Trace one model request and one tool
  - `agentsys_compliance_v1.py:51` — `local` — R("CHAT-03", "Chat", "Minimize first-run configuration and reach a useful answer quickly", (("onboarding", "first run", "setup wizard"), ("default", "quick start", "one-click", "first answer")), "Time a clean install through the first usefu
  - `agentsys_compliance_v1.py:67` — `cloud` — R("CLOUD-01", "Cloud AI", "Configure cloud provider API key and model", (("cloud", "api key", "secret"), ("model", "provider"), ("settings", "configure")), "Configure a supported provider/model, verify a test call, restart, and confirm the 
  - `agentsys_compliance_v1.py:68` — `cloud` — R("CLOUD-02", "Cloud AI", "Support approximate cloud/local usage preference and manual model selection", (("cloud",), ("local",), ("percentage", "ratio", "25%", "weight", "preference"), ("manual", "override", "model selection")), "Set a clo
  - `agentsys_compliance_v1.py:69` — `cloud` — R("CLOUD-03", "Cloud AI", "Show usage/cost limits and provider used per request", (("usage", "token"), ("cost", "budget", "limit"), ("provider", "model"), ("request", "history", "log")), "Exceed a configured budget and verify routing is blo
- **Acceptance test:** On first run with cloud configured, verify an ordinary task stays local absent explicit policy/approval.
- **Module to incorporate / strengthen:** Set local provider as default and enforce routing policy centrally; require explicit opt-in for cloud paths.

### ROUTE-01 — One workspace uses local/cloud models with automatic policy routing and manual override

- **Area:** Unified routing
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 5/5
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:43` — `local` — R("BOOT-01", "First run", "Detect Ollama installation/service and compatible local models", (("ollama",), ("api/tags", "list_models", "show", "model list", "ollama list")), "Test with Ollama absent, stopped, and running with/without a compa
  - `agentsys_compliance_v1.py:50` — `local` — R("CHAT-02", "Chat", "Route requests through configured local model and approved tools", (("provider", "ollama", "local model"), ("tool", "tool_call", "approved tool"), ("route", "dispatch", "invoke")), "Trace one model request and one tool
  - `agentsys_compliance_v1.py:51` — `local` — R("CHAT-03", "Chat", "Minimize first-run configuration and reach a useful answer quickly", (("onboarding", "first run", "setup wizard"), ("default", "quick start", "one-click", "first answer")), "Time a clean install through the first usefu
  - `agentsys_compliance_v1.py:67` — `cloud` — R("CLOUD-01", "Cloud AI", "Configure cloud provider API key and model", (("cloud", "api key", "secret"), ("model", "provider"), ("settings", "configure")), "Configure a supported provider/model, verify a test call, restart, and confirm the 
  - `agentsys_compliance_v1.py:68` — `cloud` — R("CLOUD-02", "Cloud AI", "Support approximate cloud/local usage preference and manual model selection", (("cloud",), ("local",), ("percentage", "ratio", "25%", "weight", "preference"), ("manual", "override", "model selection")), "Set a clo
  - `agentsys_compliance_v1.py:69` — `cloud` — R("CLOUD-03", "Cloud AI", "Show usage/cost limits and provider used per request", (("usage", "token"), ("cost", "budget", "limit"), ("provider", "model"), ("request", "history", "log")), "Exceed a configured budget and verify routing is blo
  - `agentsys_compliance_v1.py:72` — `router` — R("ROUTE-01", "Unified routing", "One workspace uses local/cloud models with automatic policy routing and manual override", (("local",), ("cloud",), ("router", "routing", "dispatch"), ("policy", "task needs", "availability"), ("override", "
  - `agentsys_compliance_v1.py:73` — `router` — R("ROUTE-02", "Unified routing", "Router enforces privacy rules and cloud budget/usage limits", (("privacy",), ("budget", "usage limit", "cost limit"), ("router", "routing", "policy")), "Use a private task and exhausted budget; ensure cloud
  - `agentsys_compliance_v2.py:726` — `router` — "router",
  - `agentsys_compliance_v1.py:63` — `policy` — R("MKT-05", "India markets", "Online market/news/research needs internet; local AI/docs work offline", (("offline", "internet"), ("market", "news", "web research"), ("local", "document", "rag")), "Disable network and confirm local chat/docu
  - `agentsys_compliance_v1.py:64` — `policy` — R("NET-01", "Internet/web", "Settings can enable/disable internet or web access", (("settings",), ("internet", "web access", "network access"), ("enable", "disable", "toggle")), "Disable web access and verify all web-capable routes/tools ar
  - `agentsys_compliance_v1.py:65` — `policy` — R("NET-02", "Internet/web", "Configure permitted online sources and test connectivity", (("allowlist", "permitted sources", "allowed domains", "data sources"), ("connectivity", "test connection", "health check")), "Allow one domain and bloc
- **Acceptance test:** Test local/cloud provider availability, task categories, policy changes, and manual override; inspect chosen model before dispatch.
- **Module to incorporate / strengthen:** Build a provider-neutral model router that evaluates task, availability, privacy, budget, and user override; return a visible route decision.

### ROUTE-02 — Router enforces privacy rules and cloud budget/usage limits

- **Area:** Unified routing
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:70` — `privacy` — R("CLOUD-04", "Cloud AI", "Require explicit approval before cloud transmission; show payload/privacy implications", (("approval", "consent", "confirm"), ("cloud", "external provider"), ("payload", "data sent", "privacy")), "Attempt a cloud 
  - `agentsys_compliance_v1.py:72` — `privacy` — R("ROUTE-01", "Unified routing", "One workspace uses local/cloud models with automatic policy routing and manual override", (("local",), ("cloud",), ("router", "routing", "dispatch"), ("policy", "task needs", "availability"), ("override", "
  - `agentsys_compliance_v1.py:73` — `privacy` — R("ROUTE-02", "Unified routing", "Router enforces privacy rules and cloud budget/usage limits", (("privacy",), ("budget", "usage limit", "cost limit"), ("router", "routing", "policy")), "Use a private task and exhausted budget; ensure cloud
  - `agentsys_compliance_v1.py:69` — `budget` — R("CLOUD-03", "Cloud AI", "Show usage/cost limits and provider used per request", (("usage", "token"), ("cost", "budget", "limit"), ("provider", "model"), ("request", "history", "log")), "Exceed a configured budget and verify routing is blo
  - `agentsys_compliance_v1.py:72` — `budget` — R("ROUTE-01", "Unified routing", "One workspace uses local/cloud models with automatic policy routing and manual override", (("local",), ("cloud",), ("router", "routing", "dispatch"), ("policy", "task needs", "availability"), ("override", "
  - `agentsys_compliance_v1.py:73` — `budget` — R("ROUTE-02", "Unified routing", "Router enforces privacy rules and cloud budget/usage limits", (("privacy",), ("budget", "usage limit", "cost limit"), ("router", "routing", "policy")), "Use a private task and exhausted budget; ensure cloud
  - `agentsys_compliance_v1.py:72` — `router` — R("ROUTE-01", "Unified routing", "One workspace uses local/cloud models with automatic policy routing and manual override", (("local",), ("cloud",), ("router", "routing", "dispatch"), ("policy", "task needs", "availability"), ("override", "
  - `agentsys_compliance_v1.py:73` — `router` — R("ROUTE-02", "Unified routing", "Router enforces privacy rules and cloud budget/usage limits", (("privacy",), ("budget", "usage limit", "cost limit"), ("router", "routing", "policy")), "Use a private task and exhausted budget; ensure cloud
  - `agentsys_compliance_v2.py:726` — `router` — "router",
- **Acceptance test:** Use a private task and exhausted budget; ensure cloud is not called and a useful local/unavailable response is given.
- **Module to incorporate / strengthen:** Enforce privacy classification and budget checks in the shared routing layer immediately before provider invocation.

### MEM-01 — Retain useful user/project/portfolio preferences and decisions across sessions

- **Area:** Memory/history
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:46` — `memory` — R("BOOT-04", "First run", "Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes", (("cpu",), ("ram", "memory"), ("gpu",), ("disk", "free_space", "storage"), ("recommend", "diagnostic", "hardware")), "Run on representative CPU-only/GP
  - `agentsys_compliance_v1.py:74` — `memory` — R("MEM-01", "Memory/history", "Retain useful user/project/portfolio preferences and decisions across sessions", (("memory",), ("preference", "project context", "portfolio context", "decision"), ("persist", "database", "storage")), "Save a p
  - `agentsys_compliance_v1.py:75` — `memory` — R("MEM-02", "Memory/history", "Inspect, correct, and delete remembered information", (("memory",), ("inspect", "view", "list"), ("edit", "correct", "update"), ("delete", "forget", "remove")), "View a memory, edit it, delete it, restart, and
  - `agentsys_compliance_v1.py:68` — `preference` — R("CLOUD-02", "Cloud AI", "Support approximate cloud/local usage preference and manual model selection", (("cloud",), ("local",), ("percentage", "ratio", "25%", "weight", "preference"), ("manual", "override", "model selection")), "Set a clo
  - `agentsys_compliance_v1.py:74` — `preference` — R("MEM-01", "Memory/history", "Retain useful user/project/portfolio preferences and decisions across sessions", (("memory",), ("preference", "project context", "portfolio context", "decision"), ("persist", "database", "storage")), "Save a p
  - `agentsys_compliance_v2.py:620` — `preference` — "title": "Support approximate cloud/local usage preference and manual model selection",
  - `agentsys_compliance_v1.py:74` — `persist` — R("MEM-01", "Memory/history", "Retain useful user/project/portfolio preferences and decisions across sessions", (("memory",), ("preference", "project context", "portfolio context", "decision"), ("persist", "database", "storage")), "Save a p
  - `agentsys_compliance_v1.py:76` — `persist` — R("MEM-03", "Memory/history", "Conversation history is accessible and searchable", (("conversation", "chat history"), ("search",), ("history", "persist", "database")), "Restart, search a distinctive phrase, open the matching conversation, a
  - `agentsys_compliance_v1.py:84` — `persist` — R("PRINC-03", "Core principles", "User-selected storage for models and document libraries", (("storage", "directory", "folder", "path"), ("model",), ("document", "library")), "Configure separate model and library paths; restart and confirm 
- **Acceptance test:** Save a preference and project decision, restart, and verify only intended information is available in context.
- **Module to incorporate / strengthen:** Implement scoped, persistent memory with provenance and retention rules; keep sensitive financial data opt-in.

### MEM-02 — Inspect, correct, and delete remembered information

- **Area:** Memory/history
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 4/4
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:46` — `memory` — R("BOOT-04", "First run", "Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes", (("cpu",), ("ram", "memory"), ("gpu",), ("disk", "free_space", "storage"), ("recommend", "diagnostic", "hardware")), "Run on representative CPU-only/GP
  - `agentsys_compliance_v1.py:74` — `memory` — R("MEM-01", "Memory/history", "Retain useful user/project/portfolio preferences and decisions across sessions", (("memory",), ("preference", "project context", "portfolio context", "decision"), ("persist", "database", "storage")), "Save a p
  - `agentsys_compliance_v1.py:75` — `memory` — R("MEM-02", "Memory/history", "Inspect, correct, and delete remembered information", (("memory",), ("inspect", "view", "list"), ("edit", "correct", "update"), ("delete", "forget", "remove")), "View a memory, edit it, delete it, restart, and
  - `agentsys_compliance_v1.py:47` — `inspect` — R("BOOT-05", "First run", "Do not require a tiny 0.2B onboarding model; setup must be deterministic", (("0.2b", "0.2 b", "200m"), ("diagnostic", "setup", "hardware")), "Inspect first-run dependencies and verify setup remains useful without 
  - `agentsys_compliance_v1.py:58` — `inspect` — R("DOC-07", "Documents/RAG", "Pause, rescan, inspect status, and remove indexed documents", (("index", "indexing"), ("pause", "rescan", "reindex", "status", "progress"), ("remove", "delete", "unindex")), "Exercise pause/resume, rescan, stat
  - `agentsys_compliance_v1.py:69` — `inspect` — R("CLOUD-03", "Cloud AI", "Show usage/cost limits and provider used per request", (("usage", "token"), ("cost", "budget", "limit"), ("provider", "model"), ("request", "history", "log")), "Exceed a configured budget and verify routing is blo
  - `agentsys_compliance_v1.py:53` — `edit` — R("DOC-02", "Documents/RAG", "Background indexing detects changes and re-indexes only changed/new files", (("index", "indexing"), ("background", "worker", "queue", "watcher"), ("hash", "mtime", "modified", "change detection", "incremental")
  - `agentsys_compliance_v1.py:75` — `edit` — R("MEM-02", "Memory/history", "Inspect, correct, and delete remembered information", (("memory",), ("inspect", "view", "list"), ("edit", "correct", "update"), ("delete", "forget", "remove")), "View a memory, edit it, delete it, restart, and
  - `agentsys_compliance_v1.py:87` — `edit` — R("ADD-01", "Additional capabilities", "Coding workspace: write, debug, review, and test code", (("code editor", "coding workspace", "code workspace"), ("debug",), ("review",), ("test", "run tests")), "Create/edit a sample project, run test
  - `agentsys_compliance_v1.py:53` — `delete` — R("DOC-02", "Documents/RAG", "Background indexing detects changes and re-indexes only changed/new files", (("index", "indexing"), ("background", "worker", "queue", "watcher"), ("hash", "mtime", "modified", "change detection", "incremental")
  - `agentsys_compliance_v1.py:58` — `delete` — R("DOC-07", "Documents/RAG", "Pause, rescan, inspect status, and remove indexed documents", (("index", "indexing"), ("pause", "rescan", "reindex", "status", "progress"), ("remove", "delete", "unindex")), "Exercise pause/resume, rescan, stat
  - `agentsys_compliance_v1.py:75` — `delete` — R("MEM-02", "Memory/history", "Inspect, correct, and delete remembered information", (("memory",), ("inspect", "view", "list"), ("edit", "correct", "update"), ("delete", "forget", "remove")), "View a memory, edit it, delete it, restart, and
- **Acceptance test:** View a memory, edit it, delete it, restart, and verify deleted data is not retrieved or present in backups per policy.
- **Module to incorporate / strengthen:** Add a memory-management UI/API with per-item edit/delete and deletion propagation to derived indexes/caches.

### MEM-03 — Conversation history is accessible and searchable

- **Area:** Memory/history
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:49` — `conversation` — R("CHAT-01", "Chat", "Provide a basic chat interface for questions and tasks", (("chat", "conversation"), ("message", "prompt", "send")), "Send a question, receive a response, and verify empty/error/loading states and conversation continuit
  - `agentsys_compliance_v1.py:76` — `conversation` — R("MEM-03", "Memory/history", "Conversation history is accessible and searchable", (("conversation", "chat history"), ("search",), ("history", "persist", "database")), "Restart, search a distinctive phrase, open the matching conversation, a
  - `agentsys_compliance_v1.py:92` — `conversation` — R("ADD-06", "Additional capabilities", "Backup/restore settings, memory, conversations, and document/vector indexes with integrity checks", (("backup",), ("restore", "recovery"), ("settings",), ("memory",), ("conversation", "history"), ("in
  - `agentsys_compliance_v1.py:54` — `search` — R("DOC-03", "Documents/RAG", "Answer questions using document retrieval (RAG)", (("retriev", "vector", "embedding", "similarity search"), ("document", "chunk"), ("llm", "model", "generate")), "Ask questions answerable only from indexed docu
  - `agentsys_compliance_v1.py:56` — `search` — R("DOC-05", "Documents/RAG", "Retrieve specific passages/sections", (("retriev", "search"), ("passage", "section", "chunk", "page")), "Ask for a named section or quoted passage and verify the returned text and location match the source.", "
  - `agentsys_compliance_v1.py:76` — `search` — R("MEM-03", "Memory/history", "Conversation history is accessible and searchable", (("conversation", "chat history"), ("search",), ("history", "persist", "database")), "Restart, search a distinctive phrase, open the matching conversation, a
  - `agentsys_compliance_v1.py:69` — `history` — R("CLOUD-03", "Cloud AI", "Show usage/cost limits and provider used per request", (("usage", "token"), ("cost", "budget", "limit"), ("provider", "model"), ("request", "history", "log")), "Exceed a configured budget and verify routing is blo
  - `agentsys_compliance_v1.py:74` — `history` — R("MEM-01", "Memory/history", "Retain useful user/project/portfolio preferences and decisions across sessions", (("memory",), ("preference", "project context", "portfolio context", "decision"), ("persist", "database", "storage")), "Save a p
  - `agentsys_compliance_v1.py:75` — `history` — R("MEM-02", "Memory/history", "Inspect, correct, and delete remembered information", (("memory",), ("inspect", "view", "list"), ("edit", "correct", "update"), ("delete", "forget", "remove")), "View a memory, edit it, delete it, restart, and
- **Acceptance test:** Restart, search a distinctive phrase, open the matching conversation, and verify access controls.
- **Module to incorporate / strengthen:** Persist conversation metadata/messages and provide full-text search, pagination, and retention/export controls.

### TOOL-01 — Provide tools for web search, calculations, file analysis, retrieval, reminders, approved computer actions

- **Area:** Tools/actions
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 6/6
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:77` — `web search` — R("TOOL-01", "Tools/actions", "Provide tools for web search, calculations, file analysis, retrieval, reminders, approved computer actions", (("web search", "search tool"), ("calculator", "calculation"), ("file analysis", "file tool"), ("doc
  - `agentsys_compliance_v2.py:839` — `web search` — "title": "Provide tools for web search, calculations, file analysis, retrieval, reminders, approved computer actions",
  - `agentsys_compliance_v2.py:842` — `web search` — "web search",
  - `agentsys_compliance_v1.py:77` — `calculator` — R("TOOL-01", "Tools/actions", "Provide tools for web search, calculations, file analysis, retrieval, reminders, approved computer actions", (("web search", "search tool"), ("calculator", "calculation"), ("file analysis", "file tool"), ("doc
  - `agentsys_compliance_v2.py:846` — `calculator` — "calculator",
  - `agentsys_compliance_v3.py:864` — `calculator` — "calculator",
  - `agentsys_compliance_v1.py:77` — `file analysis` — R("TOOL-01", "Tools/actions", "Provide tools for web search, calculations, file analysis, retrieval, reminders, approved computer actions", (("web search", "search tool"), ("calculator", "calculation"), ("file analysis", "file tool"), ("doc
  - `agentsys_compliance_v2.py:839` — `file analysis` — "title": "Provide tools for web search, calculations, file analysis, retrieval, reminders, approved computer actions",
  - `agentsys_compliance_v2.py:850` — `file analysis` — "file analysis",
  - `agentsys_compliance_v1.py:54` — `document retrieval` — R("DOC-03", "Documents/RAG", "Answer questions using document retrieval (RAG)", (("retriev", "vector", "embedding", "similarity search"), ("document", "chunk"), ("llm", "model", "generate")), "Ask questions answerable only from indexed docu
  - `agentsys_compliance_v1.py:63` — `document retrieval` — R("MKT-05", "India markets", "Online market/news/research needs internet; local AI/docs work offline", (("offline", "internet"), ("market", "news", "web research"), ("local", "document", "rag")), "Disable network and confirm local chat/docu
  - `agentsys_compliance_v1.py:77` — `document retrieval` — R("TOOL-01", "Tools/actions", "Provide tools for web search, calculations, file analysis, retrieval, reminders, approved computer actions", (("web search", "search tool"), ("calculator", "calculation"), ("file analysis", "file tool"), ("doc
- **Acceptance test:** Exercise each promised tool; verify unavailable tools are clearly reported and all actions pass through a permission gate.
- **Module to incorporate / strengthen:** Implement a typed tool registry; ship only tools supported in the release, each with schemas, permissions, risk classification, and tests.

### TOOL-02 — Preview risky/modifying actions before execution

- **Area:** Tools/actions
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:70` — `preview` — R("CLOUD-04", "Cloud AI", "Require explicit approval before cloud transmission; show payload/privacy implications", (("approval", "consent", "confirm"), ("cloud", "external provider"), ("payload", "data sent", "privacy")), "Attempt a cloud 
  - `agentsys_compliance_v1.py:78` — `preview` — R("TOOL-02", "Tools/actions", "Preview risky/modifying actions before execution", (("preview", "plan", "intent"), ("file", "write", "modify"), ("risk", "approval", "confirm")), "Request a file modification; inspect exact proposed changes an
  - `agentsys_compliance_v1.py:87` — `preview` — R("ADD-01", "Additional capabilities", "Coding workspace: write, debug, review, and test code", (("code editor", "coding workspace", "code workspace"), ("debug",), ("review",), ("test", "run tests")), "Create/edit a sample project, run test
  - `agentsys_compliance_v1.py:53` — `file` — R("DOC-02", "Documents/RAG", "Background indexing detects changes and re-indexes only changed/new files", (("index", "indexing"), ("background", "worker", "queue", "watcher"), ("hash", "mtime", "modified", "change detection", "incremental")
  - `agentsys_compliance_v1.py:55` — `file` — R("DOC-04", "Documents/RAG", "Support PDF, Word, Excel, CSV, text, and Markdown", (("pdf",), ("docx", "word"), ("xlsx", "excel"), ("csv",), ("markdown", r"\.md", "text/plain", r"\.txt")), "For each listed format, import a fixture and verify
  - `agentsys_compliance_v1.py:57` — `file` — R("DOC-06", "Documents/RAG", "Cite precise page/sheet/section and link/open the source", (("citation", "cite", "source reference"), ("page", "sheet", "section", "heading"), ("open", "deep link", "file link")), "Check citations against known
  - `agentsys_compliance_v1.py:77` — `risk` — R("TOOL-01", "Tools/actions", "Provide tools for web search, calculations, file analysis, retrieval, reminders, approved computer actions", (("web search", "search tool"), ("calculator", "calculation"), ("file analysis", "file tool"), ("doc
  - `agentsys_compliance_v1.py:78` — `risk` — R("TOOL-02", "Tools/actions", "Preview risky/modifying actions before execution", (("preview", "plan", "intent"), ("file", "write", "modify"), ("risk", "approval", "confirm")), "Request a file modification; inspect exact proposed changes an
  - `agentsys_compliance_v1.py:79` — `risk` — R("TOOL-03", "Tools/actions", "Require explicit approval for writes and elevated-risk actions", (("approval", "consent", "confirm"), ("write", "delete", "send", "execute"), ("risk", "permission")), "Attempt writes/deletes and high-risk acti
- **Acceptance test:** Request a file modification; inspect exact proposed changes and verify no write occurs before confirmation.
- **Module to incorporate / strengthen:** Add a dry-run/preview stage for side effects; show target, diff, and risk before an execution token is granted.

### TOOL-03 — Require explicit approval for writes and elevated-risk actions

- **Area:** Tools/actions
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:70` — `approval` — R("CLOUD-04", "Cloud AI", "Require explicit approval before cloud transmission; show payload/privacy implications", (("approval", "consent", "confirm"), ("cloud", "external provider"), ("payload", "data sent", "privacy")), "Attempt a cloud 
  - `agentsys_compliance_v1.py:71` — `approval` — R("CLOUD-05", "Cloud AI", "Keep local processing as default for ordinary work", (("default",), ("local", "ollama"), ("cloud", "remote")), "On first run with cloud configured, verify an ordinary task stays local absent explicit policy/approv
  - `agentsys_compliance_v1.py:78` — `approval` — R("TOOL-02", "Tools/actions", "Preview risky/modifying actions before execution", (("preview", "plan", "intent"), ("file", "write", "modify"), ("risk", "approval", "confirm")), "Request a file modification; inspect exact proposed changes an
  - `agentsys_compliance_v1.py:78` — `write` — R("TOOL-02", "Tools/actions", "Preview risky/modifying actions before execution", (("preview", "plan", "intent"), ("file", "write", "modify"), ("risk", "approval", "confirm")), "Request a file modification; inspect exact proposed changes an
  - `agentsys_compliance_v1.py:79` — `write` — R("TOOL-03", "Tools/actions", "Require explicit approval for writes and elevated-risk actions", (("approval", "consent", "confirm"), ("write", "delete", "send", "execute"), ("risk", "permission")), "Attempt writes/deletes and high-risk acti
  - `agentsys_compliance_v1.py:87` — `write` — R("ADD-01", "Additional capabilities", "Coding workspace: write, debug, review, and test code", (("code editor", "coding workspace", "code workspace"), ("debug",), ("review",), ("test", "run tests")), "Create/edit a sample project, run test
  - `agentsys_compliance_v1.py:77` — `risk` — R("TOOL-01", "Tools/actions", "Provide tools for web search, calculations, file analysis, retrieval, reminders, approved computer actions", (("web search", "search tool"), ("calculator", "calculation"), ("file analysis", "file tool"), ("doc
  - `agentsys_compliance_v1.py:78` — `risk` — R("TOOL-02", "Tools/actions", "Preview risky/modifying actions before execution", (("preview", "plan", "intent"), ("file", "write", "modify"), ("risk", "approval", "confirm")), "Request a file modification; inspect exact proposed changes an
  - `agentsys_compliance_v1.py:79` — `risk` — R("TOOL-03", "Tools/actions", "Require explicit approval for writes and elevated-risk actions", (("approval", "consent", "confirm"), ("write", "delete", "send", "execute"), ("risk", "permission")), "Attempt writes/deletes and high-risk acti
- **Acceptance test:** Attempt writes/deletes and high-risk actions without approval; ensure deny-by-default and test revoked approvals.
- **Module to incorporate / strengthen:** Use scoped, one-action approvals with expiry; enforce checks in tool execution, not only UI.

### TOOL-04 — Audit tool calls, approvals, outcomes, and errors

- **Area:** Tools/actions
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 4/4
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:2` — `audit` — """AgentSys requirements audit (static evidence + optional Ollama runtime probe).
  - `agentsys_compliance_v1.py:7` — `audit` — python agentsys_compliance.py /path/to/AgentSys --format json --output audit.json
  - `agentsys_compliance_v1.py:80` — `audit` — R("TOOL-04", "Tools/actions", "Audit tool calls, approvals, outcomes, and errors", (("audit", "audit log"), ("tool call", "tool_call", "tool invocation"), ("approval",), ("outcome", "error", "result")), "Review logs after success, denial, f
  - `agentsys_compliance_v1.py:50` — `tool call` — R("CHAT-02", "Chat", "Route requests through configured local model and approved tools", (("provider", "ollama", "local model"), ("tool", "tool_call", "approved tool"), ("route", "dispatch", "invoke")), "Trace one model request and one tool
  - `agentsys_compliance_v1.py:80` — `tool call` — R("TOOL-04", "Tools/actions", "Audit tool calls, approvals, outcomes, and errors", (("audit", "audit log"), ("tool call", "tool_call", "tool invocation"), ("approval",), ("outcome", "error", "result")), "Review logs after success, denial, f
  - `agentsys_compliance_v2.py:200` — `tool call` — "tool_call",
  - `agentsys_compliance_v1.py:70` — `approval` — R("CLOUD-04", "Cloud AI", "Require explicit approval before cloud transmission; show payload/privacy implications", (("approval", "consent", "confirm"), ("cloud", "external provider"), ("payload", "data sent", "privacy")), "Attempt a cloud 
  - `agentsys_compliance_v1.py:71` — `approval` — R("CLOUD-05", "Cloud AI", "Keep local processing as default for ordinary work", (("default",), ("local", "ollama"), ("cloud", "remote")), "On first run with cloud configured, verify an ordinary task stays local absent explicit policy/approv
  - `agentsys_compliance_v1.py:78` — `approval` — R("TOOL-02", "Tools/actions", "Preview risky/modifying actions before execution", (("preview", "plan", "intent"), ("file", "write", "modify"), ("risk", "approval", "confirm")), "Request a file modification; inspect exact proposed changes an
  - `agentsys_compliance_v1.py:80` — `outcome` — R("TOOL-04", "Tools/actions", "Audit tool calls, approvals, outcomes, and errors", (("audit", "audit log"), ("tool call", "tool_call", "tool invocation"), ("approval",), ("outcome", "error", "result")), "Review logs after success, denial, f
  - `agentsys_compliance_v2.py:935` — `outcome` — "outcome",
  - `agentsys_compliance_v3.py:953` — `outcome` — "outcome",
- **Acceptance test:** Review logs after success, denial, failure, and cancellation; confirm timestamps and secrets/prompt-sensitive data are redacted.
- **Module to incorporate / strengthen:** Create append-only structured audit events for intent, approval, invocation, result, and error; apply redaction and retention policy.

### TOOL-05 — No unrestricted shell/arbitrary command execution

- **Area:** Tools/actions
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 2/2
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:81` — `shell` — R("TOOL-05", "Tools/actions", "No unrestricted shell/arbitrary command execution", (("shell", "subprocess", "command execution"), ("allowlist", "sandbox", "restricted", "disabled", "approval")), "Search for shell execution paths and test po
  - `agentsys_compliance_v2.py:946` — `shell` — "title": "No unrestricted shell/arbitrary command execution",
  - `agentsys_compliance_v2.py:949` — `shell` — "shell",
  - `agentsys_compliance_v1.py:65` — `allowlist` — R("NET-02", "Internet/web", "Configure permitted online sources and test connectivity", (("allowlist", "permitted sources", "allowed domains", "data sources"), ("connectivity", "test connection", "health check")), "Allow one domain and bloc
  - `agentsys_compliance_v1.py:81` — `allowlist` — R("TOOL-05", "Tools/actions", "No unrestricted shell/arbitrary command execution", (("shell", "subprocess", "command execution"), ("allowlist", "sandbox", "restricted", "disabled", "approval")), "Search for shell execution paths and test po
  - `agentsys_compliance_v2.py:559` — `allowlist` — "allowlist",
- **Acceptance test:** Search for shell execution paths and test policy bypasses; ensure arbitrary commands are denied or tightly sandboxed/allowlisted.
- **Module to incorporate / strengthen:** Do not expose a raw shell tool by default. If needed, isolate it, restrict executable/arguments/filesystem/network, require approval, and audit.

### PRINC-01 — Local-first defaults; cloud and internet optional/controlled

- **Area:** Core principles
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 4/4
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:43` — `local` — R("BOOT-01", "First run", "Detect Ollama installation/service and compatible local models", (("ollama",), ("api/tags", "list_models", "show", "model list", "ollama list")), "Test with Ollama absent, stopped, and running with/without a compa
  - `agentsys_compliance_v1.py:50` — `local` — R("CHAT-02", "Chat", "Route requests through configured local model and approved tools", (("provider", "ollama", "local model"), ("tool", "tool_call", "approved tool"), ("route", "dispatch", "invoke")), "Trace one model request and one tool
  - `agentsys_compliance_v1.py:51` — `local` — R("CHAT-03", "Chat", "Minimize first-run configuration and reach a useful answer quickly", (("onboarding", "first run", "setup wizard"), ("default", "quick start", "one-click", "first answer")), "Time a clean install through the first usefu
  - `agentsys_compliance_v1.py:45` — `default` — R("BOOT-03", "First run", "Let user choose model storage folder", (("model",), ("storage", "model_dir", "models_dir", "directory picker", "folder picker", "path")), "Choose a non-default model directory and verify downloads and subsequent l
  - `agentsys_compliance_v1.py:50` — `default` — R("CHAT-02", "Chat", "Route requests through configured local model and approved tools", (("provider", "ollama", "local model"), ("tool", "tool_call", "approved tool"), ("route", "dispatch", "invoke")), "Trace one model request and one tool
  - `agentsys_compliance_v1.py:51` — `default` — R("CHAT-03", "Chat", "Minimize first-run configuration and reach a useful answer quickly", (("onboarding", "first run", "setup wizard"), ("default", "quick start", "one-click", "first answer")), "Time a clean install through the first usefu
  - `agentsys_compliance_v1.py:67` — `cloud` — R("CLOUD-01", "Cloud AI", "Configure cloud provider API key and model", (("cloud", "api key", "secret"), ("model", "provider"), ("settings", "configure")), "Configure a supported provider/model, verify a test call, restart, and confirm the 
  - `agentsys_compliance_v1.py:68` — `cloud` — R("CLOUD-02", "Cloud AI", "Support approximate cloud/local usage preference and manual model selection", (("cloud",), ("local",), ("percentage", "ratio", "25%", "weight", "preference"), ("manual", "override", "model selection")), "Set a clo
  - `agentsys_compliance_v1.py:69` — `cloud` — R("CLOUD-03", "Cloud AI", "Show usage/cost limits and provider used per request", (("usage", "token"), ("cost", "budget", "limit"), ("provider", "model"), ("request", "history", "log")), "Exceed a configured budget and verify routing is blo
  - `agentsys_compliance_v1.py:2` — `optional` — """AgentSys requirements audit (static evidence + optional Ollama runtime probe).
  - `agentsys_compliance_v1.py:26` — `optional` — from typing import Optional
  - `agentsys_compliance_v1.py:47` — `optional` — R("BOOT-05", "First run", "Do not require a tiny 0.2B onboarding model; setup must be deterministic", (("0.2b", "0.2 b", "200m"), ("diagnostic", "setup", "hardware")), "Inspect first-run dependencies and verify setup remains useful without 
- **Acceptance test:** Run disconnected with cloud keys configured; verify ordinary workflows stay local and online features remain opt-in.
- **Module to incorporate / strengthen:** Centralize local-first defaults and enforce opt-in for each outbound provider/tool.

### PRINC-02 — Transparent provider selection and capability-unavailable status

- **Area:** Core principles
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:43` — `provider` — R("BOOT-01", "First run", "Detect Ollama installation/service and compatible local models", (("ollama",), ("api/tags", "list_models", "show", "model list", "ollama list")), "Test with Ollama absent, stopped, and running with/without a compa
  - `agentsys_compliance_v1.py:44` — `provider` — R("BOOT-02", "First run", "Guide installation/configuration and model download when missing", (("ollama",), ("pull", "download", "install", "setup wizard", "setup flow")), "On a clean machine, follow setup from missing Ollama through succes
  - `agentsys_compliance_v1.py:47` — `provider` — R("BOOT-05", "First run", "Do not require a tiny 0.2B onboarding model; setup must be deterministic", (("0.2b", "0.2 b", "200m"), ("diagnostic", "setup", "hardware")), "Inspect first-run dependencies and verify setup remains useful without 
  - `agentsys_compliance_v1.py:58` — `status` — R("DOC-07", "Documents/RAG", "Pause, rescan, inspect status, and remove indexed documents", (("index", "indexing"), ("pause", "rescan", "reindex", "status", "progress"), ("remove", "delete", "unindex")), "Exercise pause/resume, rescan, stat
  - `agentsys_compliance_v1.py:61` — `status` — R("MKT-03", "India markets", "Use reliable sources; never fabricate/infer live prices", (("market data", "price feed", "quote"), ("source", "provider", "nse", "vendor"), ("timestamp", "delayed", "stale", "live")), "Disconnect/expire provide
  - `agentsys_compliance_v1.py:83` — `status` — R("PRINC-02", "Core principles", "Transparent provider selection and capability-unavailable status", (("provider", "model"), ("status", "unavailable", "not configured"), ("display", "ui", "response")), "Inspect normal, fallback, and failure
  - `agentsys_compliance_v1.py:60` — `display` — R("MKT-02", "India markets", "Refresh on configurable schedule during market hours", (("schedule", "interval", "refresh"), ("market hours", "trading hours", "timezone", "Asia/Kolkata")), "Set a refresh interval; verify market-hours behavior
  - `agentsys_compliance_v1.py:83` — `display` — R("PRINC-02", "Core principles", "Transparent provider selection and capability-unavailable status", (("provider", "model"), ("status", "unavailable", "not configured"), ("display", "ui", "response")), "Inspect normal, fallback, and failure
  - `agentsys_compliance_v2.py:451` — `display` — "acceptance_check": "Set a refresh interval; verify market-hours behavior, holidays/time zone, pause, and stale-data display.",
- **Acceptance test:** Inspect normal, fallback, and failure states; verify provider/model and reason are visible to the user.
- **Module to incorporate / strengthen:** Return route/provider metadata and structured capability states to the UI; never silently switch providers.

### PRINC-03 — User-selected storage for models and document libraries

- **Area:** Core principles
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:45` — `storage` — R("BOOT-03", "First run", "Let user choose model storage folder", (("model",), ("storage", "model_dir", "models_dir", "directory picker", "folder picker", "path")), "Choose a non-default model directory and verify downloads and subsequent l
  - `agentsys_compliance_v1.py:46` — `storage` — R("BOOT-04", "First run", "Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes", (("cpu",), ("ram", "memory"), ("gpu",), ("disk", "free_space", "storage"), ("recommend", "diagnostic", "hardware")), "Run on representative CPU-only/GP
  - `agentsys_compliance_v1.py:62` — `storage` — R("MKT-04", "India markets", "Configure/test market-data source and refresh settings in app", (("market data", "nse", "vendor"), ("credential", "api key", "token"), ("connectivity", "test connection", "health check"), ("refresh", "interval"
  - `agentsys_compliance_v1.py:43` — `model` — R("BOOT-01", "First run", "Detect Ollama installation/service and compatible local models", (("ollama",), ("api/tags", "list_models", "show", "model list", "ollama list")), "Test with Ollama absent, stopped, and running with/without a compa
  - `agentsys_compliance_v1.py:44` — `model` — R("BOOT-02", "First run", "Guide installation/configuration and model download when missing", (("ollama",), ("pull", "download", "install", "setup wizard", "setup flow")), "On a clean machine, follow setup from missing Ollama through succes
  - `agentsys_compliance_v1.py:45` — `model` — R("BOOT-03", "First run", "Let user choose model storage folder", (("model",), ("storage", "model_dir", "models_dir", "directory picker", "folder picker", "path")), "Choose a non-default model directory and verify downloads and subsequent l
  - `agentsys_compliance_v1.py:52` — `document` — R("DOC-01", "Documents/RAG", "Select or transfer a document-library folder", (("document", "library"), ("folder", "directory", "import", "select")), "Select/import a library folder, restart the app, and confirm its configured path persists.
  - `agentsys_compliance_v1.py:54` — `document` — R("DOC-03", "Documents/RAG", "Answer questions using document retrieval (RAG)", (("retriev", "vector", "embedding", "similarity search"), ("document", "chunk"), ("llm", "model", "generate")), "Ask questions answerable only from indexed docu
  - `agentsys_compliance_v1.py:58` — `document` — R("DOC-07", "Documents/RAG", "Pause, rescan, inspect status, and remove indexed documents", (("index", "indexing"), ("pause", "rescan", "reindex", "status", "progress"), ("remove", "delete", "unindex")), "Exercise pause/resume, rescan, stat
- **Acceptance test:** Configure separate model and library paths; restart and confirm both remain in effect.
- **Module to incorporate / strengthen:** Persist separate validated model and library paths; show disk usage, permissions, and migration behavior.

### PRINC-04 — Grounded answers distinguish live, delayed, and estimated data

- **Area:** Core principles
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:57` — `citation` — R("DOC-06", "Documents/RAG", "Cite precise page/sheet/section and link/open the source", (("citation", "cite", "source reference"), ("page", "sheet", "section", "heading"), ("open", "deep link", "file link")), "Check citations against known
  - `agentsys_compliance_v1.py:85` — `citation` — R("PRINC-04", "Core principles", "Grounded answers distinguish live, delayed, and estimated data", (("citation", "source"), ("live", "delayed", "estimate", "estimated"), ("timestamp", "as of")), "Test live, delayed, cached, and missing data
  - `agentsys_compliance_v2.py:355` — `citation` — "citation",
  - `agentsys_compliance_v1.py:61` — `live` — R("MKT-03", "India markets", "Use reliable sources; never fabricate/infer live prices", (("market data", "price feed", "quote"), ("source", "provider", "nse", "vendor"), ("timestamp", "delayed", "stale", "live")), "Disconnect/expire provide
  - `agentsys_compliance_v1.py:85` — `live` — R("PRINC-04", "Core principles", "Grounded answers distinguish live, delayed, and estimated data", (("citation", "source"), ("live", "delayed", "estimate", "estimated"), ("timestamp", "as of")), "Test live, delayed, cached, and missing data
  - `agentsys_compliance_v2.py:457` — `live` — "title": "Use reliable sources; never fabricate/infer live prices",
  - `agentsys_compliance_v1.py:61` — `timestamp` — R("MKT-03", "India markets", "Use reliable sources; never fabricate/infer live prices", (("market data", "price feed", "quote"), ("source", "provider", "nse", "vendor"), ("timestamp", "delayed", "stale", "live")), "Disconnect/expire provide
  - `agentsys_compliance_v1.py:85` — `timestamp` — R("PRINC-04", "Core principles", "Grounded answers distinguish live, delayed, and estimated data", (("citation", "source"), ("live", "delayed", "estimate", "estimated"), ("timestamp", "as of")), "Test live, delayed, cached, and missing data
  - `agentsys_compliance_v2.py:471` — `timestamp` — "timestamp",
- **Acceptance test:** Test live, delayed, cached, and missing data; ensure timestamps/status labels and estimates are explicit.
- **Module to incorporate / strengthen:** Attach provenance, timestamp, delay status, and estimation flag to data; render those fields beside answers and charts.

### PRINC-05 — Clear setup, diagnostics, progress, errors, and recovery

- **Area:** Core principles
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 5/5
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:43` — `setup` — R("BOOT-01", "First run", "Detect Ollama installation/service and compatible local models", (("ollama",), ("api/tags", "list_models", "show", "model list", "ollama list")), "Test with Ollama absent, stopped, and running with/without a compa
  - `agentsys_compliance_v1.py:44` — `setup` — R("BOOT-02", "First run", "Guide installation/configuration and model download when missing", (("ollama",), ("pull", "download", "install", "setup wizard", "setup flow")), "On a clean machine, follow setup from missing Ollama through succes
  - `agentsys_compliance_v1.py:47` — `setup` — R("BOOT-05", "First run", "Do not require a tiny 0.2B onboarding model; setup must be deterministic", (("0.2b", "0.2 b", "200m"), ("diagnostic", "setup", "hardware")), "Inspect first-run dependencies and verify setup remains useful without 
  - `agentsys_compliance_v1.py:46` — `diagnostic` — R("BOOT-04", "First run", "Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes", (("cpu",), ("ram", "memory"), ("gpu",), ("disk", "free_space", "storage"), ("recommend", "diagnostic", "hardware")), "Run on representative CPU-only/GP
  - `agentsys_compliance_v1.py:47` — `diagnostic` — R("BOOT-05", "First run", "Do not require a tiny 0.2B onboarding model; setup must be deterministic", (("0.2b", "0.2 b", "200m"), ("diagnostic", "setup", "hardware")), "Inspect first-run dependencies and verify setup remains useful without 
  - `agentsys_compliance_v1.py:86` — `diagnostic` — R("PRINC-05", "Core principles", "Clear setup, diagnostics, progress, errors, and recovery", (("setup", "onboarding"), ("diagnostic", "health check"), ("progress",), ("error",), ("retry", "recovery", "resume")), "Cause setup/download/index/
  - `agentsys_compliance_v1.py:44` — `progress` — R("BOOT-02", "First run", "Guide installation/configuration and model download when missing", (("ollama",), ("pull", "download", "install", "setup wizard", "setup flow")), "On a clean machine, follow setup from missing Ollama through succes
  - `agentsys_compliance_v1.py:58` — `progress` — R("DOC-07", "Documents/RAG", "Pause, rescan, inspect status, and remove indexed documents", (("index", "indexing"), ("pause", "rescan", "reindex", "status", "progress"), ("remove", "delete", "unindex")), "Exercise pause/resume, rescan, stat
  - `agentsys_compliance_v1.py:86` — `progress` — R("PRINC-05", "Core principles", "Clear setup, diagnostics, progress, errors, and recovery", (("setup", "onboarding"), ("diagnostic", "health check"), ("progress",), ("error",), ("retry", "recovery", "resume")), "Cause setup/download/index/
  - `agentsys_compliance_v1.py:21` — `error` — import urllib.error
  - `agentsys_compliance_v1.py:49` — `error` — R("CHAT-01", "Chat", "Provide a basic chat interface for questions and tasks", (("chat", "conversation"), ("message", "prompt", "send")), "Send a question, receive a response, and verify empty/error/loading states and conversation continuit
  - `agentsys_compliance_v1.py:55` — `error` — R("DOC-04", "Documents/RAG", "Support PDF, Word, Excel, CSV, text, and Markdown", (("pdf",), ("docx", "word"), ("xlsx", "excel"), ("csv",), ("markdown", r"\.md", "text/plain", r"\.txt")), "For each listed format, import a fixture and verify
- **Acceptance test:** Cause setup/download/index/provider errors and verify actionable messages, progress, retry, cancellation, and recovery.
- **Module to incorporate / strengthen:** Use explicit state machines and structured user-facing errors across setup, downloads, indexing, providers, and backup/restore.

### ADD-01 — Coding workspace: write, debug, review, and test code

- **Area:** Additional capabilities
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 4/4
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:87` — `code editor` — R("ADD-01", "Additional capabilities", "Coding workspace: write, debug, review, and test code", (("code editor", "coding workspace", "code workspace"), ("debug",), ("review",), ("test", "run tests")), "Create/edit a sample project, run test
  - `agentsys_compliance_v2.py:1090` — `code editor` — "code editor",
  - `agentsys_compliance_v3.py:1108` — `code editor` — "code editor",
  - `agentsys_compliance_v1.py:87` — `debug` — R("ADD-01", "Additional capabilities", "Coding workspace: write, debug, review, and test code", (("code editor", "coding workspace", "code workspace"), ("debug",), ("review",), ("test", "run tests")), "Create/edit a sample project, run test
  - `agentsys_compliance_v2.py:1087` — `debug` — "title": "Coding workspace: write, debug, review, and test code",
  - `agentsys_compliance_v2.py:1095` — `debug` — "debug"
  - `agentsys_compliance_v1.py:11` — `review` — Review every CANDIDATE/PARTIAL item using its acceptance check and run the project's
  - `agentsys_compliance_v1.py:80` — `review` — R("TOOL-04", "Tools/actions", "Audit tool calls, approvals, outcomes, and errors", (("audit", "audit log"), ("tool call", "tool_call", "tool invocation"), ("approval",), ("outcome", "error", "result")), "Review logs after success, denial, f
  - `agentsys_compliance_v1.py:87` — `review` — R("ADD-01", "Additional capabilities", "Coding workspace: write, debug, review, and test code", (("code editor", "coding workspace", "code workspace"), ("debug",), ("review",), ("test", "run tests")), "Create/edit a sample project, run test
  - `agentsys_compliance_v1.py:12` — `test` — own test suite. Missing keyword evidence can also be a false negative when code uses
  - `agentsys_compliance_v1.py:43` — `test` — R("BOOT-01", "First run", "Detect Ollama installation/service and compatible local models", (("ollama",), ("api/tags", "list_models", "show", "model list", "ollama list")), "Test with Ollama absent, stopped, and running with/without a compa
  - `agentsys_compliance_v1.py:53` — `test` — R("DOC-02", "Documents/RAG", "Background indexing detects changes and re-indexes only changed/new files", (("index", "indexing"), ("background", "worker", "queue", "watcher"), ("hash", "mtime", "modified", "change detection", "incremental")
- **Acceptance test:** Create/edit a sample project, run tests safely, inspect diffs, and verify risky changes require approval.
- **Module to incorporate / strengthen:** Add an isolated coding workspace with project file access controls, diff preview, test runner sandbox, and optional git integration.

### ADD-02 — Schedule recurring jobs and workflows

- **Area:** Additional capabilities
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 2/2
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:60` — `schedule` — R("MKT-02", "India markets", "Refresh on configurable schedule during market hours", (("schedule", "interval", "refresh"), ("market hours", "trading hours", "timezone", "Asia/Kolkata")), "Set a refresh interval; verify market-hours behavior
  - `agentsys_compliance_v1.py:77` — `schedule` — R("TOOL-01", "Tools/actions", "Provide tools for web search, calculations, file analysis, retrieval, reminders, approved computer actions", (("web search", "search tool"), ("calculator", "calculation"), ("file analysis", "file tool"), ("doc
  - `agentsys_compliance_v1.py:88` — `schedule` — R("ADD-02", "Additional capabilities", "Schedule recurring jobs and workflows", (("schedule", "scheduler", "cron"), ("recurring", "interval", "workflow")), "Create/edit/pause/delete a recurring job; verify timezone, missed-run behavior, and
  - `agentsys_compliance_v1.py:88` — `recurring` — R("ADD-02", "Additional capabilities", "Schedule recurring jobs and workflows", (("schedule", "scheduler", "cron"), ("recurring", "interval", "workflow")), "Create/edit/pause/delete a recurring job; verify timezone, missed-run behavior, and
  - `agentsys_compliance_v2.py:1111` — `recurring` — "title": "Schedule recurring jobs and workflows",
  - `agentsys_compliance_v2.py:1119` — `recurring` — "recurring",
- **Acceptance test:** Create/edit/pause/delete a recurring job; verify timezone, missed-run behavior, and execution logs.
- **Module to incorporate / strengthen:** Add a scheduler service with explicit timezone, safe task permissions, pause controls, idempotency, and run history.

### ADD-03 — Email/calendar read and management; approval for consequential actions

- **Area:** Additional capabilities
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 4/4
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:89` — `email` — R("ADD-03", "Additional capabilities", "Email/calendar read and management; approval for consequential actions", (("email", "mail"), ("calendar", "event"), ("approval", "consent", "confirm"), ("send", "change event", "delete event")), "Read
  - `agentsys_compliance_v2.py:1130` — `email` — "title": "Email/calendar read and management; approval for consequential actions",
  - `agentsys_compliance_v2.py:1133` — `email` — "email",
  - `agentsys_compliance_v1.py:60` — `calendar` — R("MKT-02", "India markets", "Refresh on configurable schedule during market hours", (("schedule", "interval", "refresh"), ("market hours", "trading hours", "timezone", "Asia/Kolkata")), "Set a refresh interval; verify market-hours behavior
  - `agentsys_compliance_v1.py:89` — `calendar` — R("ADD-03", "Additional capabilities", "Email/calendar read and management; approval for consequential actions", (("email", "mail"), ("calendar", "event"), ("approval", "consent", "confirm"), ("send", "change event", "delete event")), "Read
  - `agentsys_compliance_v2.py:452` — `calendar` — "module_plan": "Create a configurable scheduler using the India exchange calendar and Asia/Kolkata timezone; show last refresh and next refresh."
  - `agentsys_compliance_v1.py:70` — `approval` — R("CLOUD-04", "Cloud AI", "Require explicit approval before cloud transmission; show payload/privacy implications", (("approval", "consent", "confirm"), ("cloud", "external provider"), ("payload", "data sent", "privacy")), "Attempt a cloud 
  - `agentsys_compliance_v1.py:71` — `approval` — R("CLOUD-05", "Cloud AI", "Keep local processing as default for ordinary work", (("default",), ("local", "ollama"), ("cloud", "remote")), "On first run with cloud configured, verify an ordinary task stays local absent explicit policy/approv
  - `agentsys_compliance_v1.py:78` — `approval` — R("TOOL-02", "Tools/actions", "Preview risky/modifying actions before execution", (("preview", "plan", "intent"), ("file", "write", "modify"), ("risk", "approval", "confirm")), "Request a file modification; inspect exact proposed changes an
  - `agentsys_compliance_v1.py:49` — `send` — R("CHAT-01", "Chat", "Provide a basic chat interface for questions and tasks", (("chat", "conversation"), ("message", "prompt", "send")), "Send a question, receive a response, and verify empty/error/loading states and conversation continuit
  - `agentsys_compliance_v1.py:79` — `send` — R("TOOL-03", "Tools/actions", "Require explicit approval for writes and elevated-risk actions", (("approval", "consent", "confirm"), ("write", "delete", "send", "execute"), ("risk", "permission")), "Attempt writes/deletes and high-risk acti
  - `agentsys_compliance_v1.py:89` — `send` — R("ADD-03", "Additional capabilities", "Email/calendar read and management; approval for consequential actions", (("email", "mail"), ("calendar", "event"), ("approval", "consent", "confirm"), ("send", "change event", "delete event")), "Read
- **Acceptance test:** Read permitted data, then attempt sending/changing/deleting without approval and verify the action is blocked.
- **Module to incorporate / strengthen:** Add least-privilege email/calendar connectors; separate read/write scopes and require per-action approval for sends and event changes.

### ADD-04 — Image/scanned-document/diagram analysis and OCR

- **Area:** Additional capabilities
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:90` — `image` — R("ADD-04", "Additional capabilities", "Image/scanned-document/diagram analysis and OCR", (("image", "diagram", "vision"), ("ocr", "optical character recognition", "tesseract"), ("scan", "scanned document")), "Test a photo, scanned PDF, and
  - `agentsys_compliance_v2.py:1157` — `image` — "title": "Image/scanned-document/diagram analysis and OCR",
  - `agentsys_compliance_v2.py:1160` — `image` — "image",
  - `agentsys_compliance_v1.py:90` — `ocr` — R("ADD-04", "Additional capabilities", "Image/scanned-document/diagram analysis and OCR", (("image", "diagram", "vision"), ("ocr", "optical character recognition", "tesseract"), ("scan", "scanned document")), "Test a photo, scanned PDF, and
  - `agentsys_compliance_v2.py:1157` — `ocr` — "title": "Image/scanned-document/diagram analysis and OCR",
  - `agentsys_compliance_v2.py:1165` — `ocr` — "ocr",
  - `agentsys_compliance_v1.py:53` — `scan` — R("DOC-02", "Documents/RAG", "Background indexing detects changes and re-indexes only changed/new files", (("index", "indexing"), ("background", "worker", "queue", "watcher"), ("hash", "mtime", "modified", "change detection", "incremental")
  - `agentsys_compliance_v1.py:90` — `scan` — R("ADD-04", "Additional capabilities", "Image/scanned-document/diagram analysis and OCR", (("image", "diagram", "vision"), ("ocr", "optical character recognition", "tesseract"), ("scan", "scanned document")), "Test a photo, scanned PDF, and
  - `agentsys_compliance_v1.py:218` — `scan` — "This is a heuristic source scan, not proof of working behavior or security.",
- **Acceptance test:** Test a photo, scanned PDF, and diagram; compare extracted text and ensure OCR failures are surfaced.
- **Module to incorporate / strengthen:** Add image/PDF page extraction plus OCR/vision adapters; preserve page/image coordinates and keep OCR text linked to its source.

### ADD-05 — Personal finance workspace for expenses, investments, bonds, taxes, retirement

- **Area:** Additional capabilities
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 6/6
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:91` — `finance` — R("ADD-05", "Additional capabilities", "Personal finance workspace for expenses, investments, bonds, taxes, retirement", (("finance", "personal finance"), ("expense",), ("investment",), ("bond",), ("tax",), ("retirement",)), "Verify each li
  - `agentsys_compliance_v2.py:1180` — `finance` — "title": "Personal finance workspace for expenses, investments, bonds, taxes, retirement",
  - `agentsys_compliance_v2.py:1183` — `finance` — "finance",
  - `agentsys_compliance_v1.py:91` — `expense` — R("ADD-05", "Additional capabilities", "Personal finance workspace for expenses, investments, bonds, taxes, retirement", (("finance", "personal finance"), ("expense",), ("investment",), ("bond",), ("tax",), ("retirement",)), "Verify each li
  - `agentsys_compliance_v2.py:1187` — `expense` — "expense"
  - `agentsys_compliance_v3.py:1205` — `expense` — "expense"
  - `agentsys_compliance_v1.py:91` — `investment` — R("ADD-05", "Additional capabilities", "Personal finance workspace for expenses, investments, bonds, taxes, retirement", (("finance", "personal finance"), ("expense",), ("investment",), ("bond",), ("tax",), ("retirement",)), "Verify each li
  - `agentsys_compliance_v2.py:1190` — `investment` — "investment"
  - `agentsys_compliance_v3.py:1208` — `investment` — "investment"
  - `agentsys_compliance_v1.py:91` — `bond` — R("ADD-05", "Additional capabilities", "Personal finance workspace for expenses, investments, bonds, taxes, retirement", (("finance", "personal finance"), ("expense",), ("investment",), ("bond",), ("tax",), ("retirement",)), "Verify each li
  - `agentsys_compliance_v2.py:1193` — `bond` — "bond"
  - `agentsys_compliance_v3.py:1211` — `bond` — "bond"
- **Acceptance test:** Verify each listed area, data import/export, calculations, and explicit disclaimers; test that financial actions are not silently executed.
- **Module to incorporate / strengthen:** Add a finance module with separate ledgers/planning tools and audited formulas; keep user data local/private by default and distinguish estimates from advice.

### ADD-06 — Backup/restore settings, memory, conversations, and document/vector indexes with integrity checks

- **Area:** Additional capabilities
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 7/7
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:86` — `backup` — R("PRINC-05", "Core principles", "Clear setup, diagnostics, progress, errors, and recovery", (("setup", "onboarding"), ("diagnostic", "health check"), ("progress",), ("error",), ("retry", "recovery", "resume")), "Cause setup/download/index/
  - `agentsys_compliance_v1.py:92` — `backup` — R("ADD-06", "Additional capabilities", "Backup/restore settings, memory, conversations, and document/vector indexes with integrity checks", (("backup",), ("restore", "recovery"), ("settings",), ("memory",), ("conversation", "history"), ("in
  - `agentsys_compliance_v2.py:1082` — `backup` — "module_plan": "Use explicit state machines and structured user-facing errors across setup, downloads, indexing, providers, and backup/restore."
  - `agentsys_compliance_v1.py:86` — `restore` — R("PRINC-05", "Core principles", "Clear setup, diagnostics, progress, errors, and recovery", (("setup", "onboarding"), ("diagnostic", "health check"), ("progress",), ("error",), ("retry", "recovery", "resume")), "Cause setup/download/index/
  - `agentsys_compliance_v1.py:92` — `restore` — R("ADD-06", "Additional capabilities", "Backup/restore settings, memory, conversations, and document/vector indexes with integrity checks", (("backup",), ("restore", "recovery"), ("settings",), ("memory",), ("conversation", "history"), ("in
  - `agentsys_compliance_v2.py:1082` — `restore` — "module_plan": "Use explicit state machines and structured user-facing errors across setup, downloads, indexing, providers, and backup/restore."
  - `agentsys_compliance_v1.py:52` — `settings` — R("DOC-01", "Documents/RAG", "Select or transfer a document-library folder", (("document", "library"), ("folder", "directory", "import", "select")), "Select/import a library folder, restart the app, and confirm its configured path persists.
  - `agentsys_compliance_v1.py:62` — `settings` — R("MKT-04", "India markets", "Configure/test market-data source and refresh settings in app", (("market data", "nse", "vendor"), ("credential", "api key", "token"), ("connectivity", "test connection", "health check"), ("refresh", "interval"
  - `agentsys_compliance_v1.py:64` — `settings` — R("NET-01", "Internet/web", "Settings can enable/disable internet or web access", (("settings",), ("internet", "web access", "network access"), ("enable", "disable", "toggle")), "Disable web access and verify all web-capable routes/tools ar
  - `agentsys_compliance_v1.py:46` — `memory` — R("BOOT-04", "First run", "Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes", (("cpu",), ("ram", "memory"), ("gpu",), ("disk", "free_space", "storage"), ("recommend", "diagnostic", "hardware")), "Run on representative CPU-only/GP
  - `agentsys_compliance_v1.py:74` — `memory` — R("MEM-01", "Memory/history", "Retain useful user/project/portfolio preferences and decisions across sessions", (("memory",), ("preference", "project context", "portfolio context", "decision"), ("persist", "database", "storage")), "Save a p
  - `agentsys_compliance_v1.py:75` — `memory` — R("MEM-02", "Memory/history", "Inspect, correct, and delete remembered information", (("memory",), ("inspect", "view", "list"), ("edit", "correct", "update"), ("delete", "forget", "remove")), "View a memory, edit it, delete it, restart, and
- **Acceptance test:** Back up all listed data, corrupt a copy, verify integrity failure is detected, and restore into a clean profile.
- **Module to incorporate / strengthen:** Implement versioned encrypted backup manifests with checksums, atomic restore, schema migrations, and a documented recovery test.

### ADD-07 — Security centre: permissions, protected API keys, audit, privacy; secrets excluded from prompts/logs/memory

- **Area:** Additional capabilities
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 5/5
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:10` — `security` — They are not proof that a UI, security control, data source, or workflow works.
  - `agentsys_compliance_v1.py:93` — `security` — R("ADD-07", "Additional capabilities", "Security centre: permissions, protected API keys, audit, privacy; secrets excluded from prompts/logs/memory", (("security", "permissions"), ("api key", "secret", "credential"), ("audit",), ("privacy",
  - `agentsys_compliance_v1.py:218` — `security` — "This is a heuristic source scan, not proof of working behavior or security.",
  - `agentsys_compliance_v1.py:62` — `api key` — R("MKT-04", "India markets", "Configure/test market-data source and refresh settings in app", (("market data", "nse", "vendor"), ("credential", "api key", "token"), ("connectivity", "test connection", "health check"), ("refresh", "interval"
  - `agentsys_compliance_v1.py:67` — `api key` — R("CLOUD-01", "Cloud AI", "Configure cloud provider API key and model", (("cloud", "api key", "secret"), ("model", "provider"), ("settings", "configure")), "Configure a supported provider/model, verify a test call, restart, and confirm the 
  - `agentsys_compliance_v1.py:93` — `api key` — R("ADD-07", "Additional capabilities", "Security centre: permissions, protected API keys, audit, privacy; secrets excluded from prompts/logs/memory", (("security", "permissions"), ("api key", "secret", "credential"), ("audit",), ("privacy",
  - `agentsys_compliance_v1.py:2` — `audit` — """AgentSys requirements audit (static evidence + optional Ollama runtime probe).
  - `agentsys_compliance_v1.py:7` — `audit` — python agentsys_compliance.py /path/to/AgentSys --format json --output audit.json
  - `agentsys_compliance_v1.py:80` — `audit` — R("TOOL-04", "Tools/actions", "Audit tool calls, approvals, outcomes, and errors", (("audit", "audit log"), ("tool call", "tool_call", "tool invocation"), ("approval",), ("outcome", "error", "result")), "Review logs after success, denial, f
  - `agentsys_compliance_v1.py:70` — `privacy` — R("CLOUD-04", "Cloud AI", "Require explicit approval before cloud transmission; show payload/privacy implications", (("approval", "consent", "confirm"), ("cloud", "external provider"), ("payload", "data sent", "privacy")), "Attempt a cloud 
  - `agentsys_compliance_v1.py:72` — `privacy` — R("ROUTE-01", "Unified routing", "One workspace uses local/cloud models with automatic policy routing and manual override", (("local",), ("cloud",), ("router", "routing", "dispatch"), ("policy", "task needs", "availability"), ("override", "
  - `agentsys_compliance_v1.py:73` — `privacy` — R("ROUTE-02", "Unified routing", "Router enforces privacy rules and cloud budget/usage limits", (("privacy",), ("budget", "usage limit", "cost limit"), ("router", "routing", "policy")), "Use a private task and exhausted budget; ensure cloud
- **Acceptance test:** Inspect UI permissions and logs; use a canary secret to verify it never appears in prompts, logs, memory, or error reports.
- **Module to incorporate / strengthen:** Add a security centre, OS-backed secret storage, central redaction, least privilege, and automated secret-leak tests.

### ADD-08 — Desktop notifications for market events, scheduled tasks, pending approvals

- **Area:** Additional capabilities
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 4/4
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:94` — `notification` — R("ADD-08", "Additional capabilities", "Desktop notifications for market events, scheduled tasks, pending approvals", (("notification", "desktop alert"), ("market",), ("scheduled task", "job"), ("approval", "pending approval")), "Trigger ea
  - `agentsys_compliance_v2.py:1276` — `notification` — "notification",
  - `agentsys_compliance_v2.py:1291` — `notification` — "acceptance_check": "Trigger each notification class and verify permission request, delivery, quiet mode, and privacy-safe content.",
  - `agentsys_compliance_v1.py:59` — `market` — R("MKT-01", "India markets", "Provide an India-focused workspace with requested market features", (("nifty",), ("sensex",), ("fii", "dii"), ("watchlist",), ("portfolio",), ("sector",), ("market news", "news"), ("alert",)), "Verify NIFTY, SE
  - `agentsys_compliance_v1.py:60` — `market` — R("MKT-02", "India markets", "Refresh on configurable schedule during market hours", (("schedule", "interval", "refresh"), ("market hours", "trading hours", "timezone", "Asia/Kolkata")), "Set a refresh interval; verify market-hours behavior
  - `agentsys_compliance_v1.py:61` — `market` — R("MKT-03", "India markets", "Use reliable sources; never fabricate/infer live prices", (("market data", "price feed", "quote"), ("source", "provider", "nse", "vendor"), ("timestamp", "delayed", "stale", "live")), "Disconnect/expire provide
  - `agentsys_compliance_v1.py:94` — `scheduled task` — R("ADD-08", "Additional capabilities", "Desktop notifications for market events, scheduled tasks, pending approvals", (("notification", "desktop alert"), ("market",), ("scheduled task", "job"), ("approval", "pending approval")), "Trigger ea
  - `agentsys_compliance_v2.py:1283` — `scheduled task` — "scheduled task",
  - `agentsys_compliance_v3.py:1301` — `scheduled task` — "scheduled task",
  - `agentsys_compliance_v1.py:70` — `approval` — R("CLOUD-04", "Cloud AI", "Require explicit approval before cloud transmission; show payload/privacy implications", (("approval", "consent", "confirm"), ("cloud", "external provider"), ("payload", "data sent", "privacy")), "Attempt a cloud 
  - `agentsys_compliance_v1.py:71` — `approval` — R("CLOUD-05", "Cloud AI", "Keep local processing as default for ordinary work", (("default",), ("local", "ollama"), ("cloud", "remote")), "On first run with cloud configured, verify an ordinary task stays local absent explicit policy/approv
  - `agentsys_compliance_v1.py:78` — `approval` — R("TOOL-02", "Tools/actions", "Preview risky/modifying actions before execution", (("preview", "plan", "intent"), ("file", "write", "modify"), ("risk", "approval", "confirm")), "Request a file modification; inspect exact proposed changes an
- **Acceptance test:** Trigger each notification class and verify permission request, delivery, quiet mode, and privacy-safe content.
- **Module to incorporate / strengthen:** Add a notification adapter and user controls; do not include sensitive content in OS notifications by default.

### ADD-09 — Secure opt-in multi-device access; no public exposure of local backend

- **Area:** Additional capabilities
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 5/5
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:95` — `multi-device` — R("ADD-09", "Additional capabilities", "Secure opt-in multi-device access; no public exposure of local backend", (("multi-device", "remote access", "phone"), ("authentication", "auth"), ("opt-in", "enable"), ("tls", "secure network", "tails
  - `agentsys_compliance_v2.py:1297` — `multi-device` — "title": "Secure opt-in multi-device access; no public exposure of local backend",
  - `agentsys_compliance_v2.py:1300` — `multi-device` — "multi-device",
  - `agentsys_compliance_v1.py:95` — `authentication` — R("ADD-09", "Additional capabilities", "Secure opt-in multi-device access; no public exposure of local backend", (("multi-device", "remote access", "phone"), ("authentication", "auth"), ("opt-in", "enable"), ("tls", "secure network", "tails
  - `agentsys_compliance_v2.py:1305` — `authentication` — "authentication",
  - `agentsys_compliance_v3.py:1323` — `authentication` — "authentication",
  - `agentsys_compliance_v1.py:71` — `opt-in` — R("CLOUD-05", "Cloud AI", "Keep local processing as default for ordinary work", (("default",), ("local", "ollama"), ("cloud", "remote")), "On first run with cloud configured, verify an ordinary task stays local absent explicit policy/approv
  - `agentsys_compliance_v1.py:74` — `opt-in` — R("MEM-01", "Memory/history", "Retain useful user/project/portfolio preferences and decisions across sessions", (("memory",), ("preference", "project context", "portfolio context", "decision"), ("persist", "database", "storage")), "Save a p
  - `agentsys_compliance_v1.py:82` — `opt-in` — R("PRINC-01", "Core principles", "Local-first defaults; cloud and internet optional/controlled", (("local",), ("default",), ("cloud", "internet"), ("optional", "opt-in", "consent")), "Run disconnected with cloud keys configured; verify ordi
  - `agentsys_compliance_v1.py:95` — `tls` — R("ADD-09", "Additional capabilities", "Secure opt-in multi-device access; no public exposure of local backend", (("multi-device", "remote access", "phone"), ("authentication", "auth"), ("opt-in", "enable"), ("tls", "secure network", "tails
  - `agentsys_compliance_v2.py:1313` — `tls` — "tls",
  - `agentsys_compliance_v2.py:1325` — `tls` — "module_plan": "Keep backend loopback-only by default; offer authenticated VPN/tunnel access, TLS, device enrollment/revocation, and threat-modelled configuration."
- **Acceptance test:** Verify remote access is off by default, authenticated/encrypted when enabled, and backend is not bound publicly without explicit secure configuration.
- **Module to incorporate / strengthen:** Keep backend loopback-only by default; offer authenticated VPN/tunnel access, TLS, device enrollment/revocation, and threat-modelled configuration.

### ADD-10 — Extensible plugin system with declared permissions, schemas, risk, and enable/disable controls

- **Area:** Additional capabilities
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 6/6
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:96` — `plugin` — R("ADD-10", "Additional capabilities", "Extensible plugin system with declared permissions, schemas, risk, and enable/disable controls", (("plugin", "extension"), ("permission",), ("input", "schema"), ("output",), ("risk",), ("enable", "dis
  - `agentsys_compliance_v2.py:1330` — `plugin` — "title": "Extensible plugin system with declared permissions, schemas, risk, and enable/disable controls",
  - `agentsys_compliance_v2.py:1333` — `plugin` — "plugin",
  - `agentsys_compliance_v1.py:50` — `permission` — R("CHAT-02", "Chat", "Route requests through configured local model and approved tools", (("provider", "ollama", "local model"), ("tool", "tool_call", "approved tool"), ("route", "dispatch", "invoke")), "Trace one model request and one tool
  - `agentsys_compliance_v1.py:77` — `permission` — R("TOOL-01", "Tools/actions", "Provide tools for web search, calculations, file analysis, retrieval, reminders, approved computer actions", (("web search", "search tool"), ("calculator", "calculation"), ("file analysis", "file tool"), ("doc
  - `agentsys_compliance_v1.py:79` — `permission` — R("TOOL-03", "Tools/actions", "Require explicit approval for writes and elevated-risk actions", (("approval", "consent", "confirm"), ("write", "delete", "send", "execute"), ("risk", "permission")), "Attempt writes/deletes and high-risk acti
  - `agentsys_compliance_v1.py:96` — `input` — R("ADD-10", "Additional capabilities", "Extensible plugin system with declared permissions, schemas, risk, and enable/disable controls", (("plugin", "extension"), ("permission",), ("input", "schema"), ("output",), ("risk",), ("enable", "dis
  - `agentsys_compliance_v1.py:98` — `input` — R("ADD-12", "Additional capabilities", "Voice input and spoken responses with enable/disable controls", (("speech input", "voice input", "speech-to-text", "transcription"), ("spoken response", "text-to-speech", "tts"), ("voice",), ("enable"
  - `agentsys_compliance_v2.py:1340` — `input` — "input",
  - `agentsys_compliance_v1.py:7` — `output` — python agentsys_compliance.py /path/to/AgentSys --format json --output audit.json
  - `agentsys_compliance_v1.py:96` — `output` — R("ADD-10", "Additional capabilities", "Extensible plugin system with declared permissions, schemas, risk, and enable/disable controls", (("plugin", "extension"), ("permission",), ("input", "schema"), ("output",), ("risk",), ("enable", "dis
  - `agentsys_compliance_v1.py:261` — `output` — parser.add_argument("--output", type=Path, help="Write report to this path; otherwise print it")
- **Acceptance test:** Install a test plugin, inspect declared permissions/risk, deny a permission, disable/uninstall, and verify it cannot retain access.
- **Module to incorporate / strengthen:** Define a versioned plugin manifest and capability sandbox; require explicit enablement and validate input/output schemas and risk levels.

### ADD-11 — Export reports to PDF, Excel, Word, and Markdown

- **Area:** Additional capabilities
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 5/5
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:55` — `report` — R("DOC-04", "Documents/RAG", "Support PDF, Word, Excel, CSV, text, and Markdown", (("pdf",), ("docx", "word"), ("xlsx", "excel"), ("csv",), ("markdown", r"\.md", "text/plain", r"\.txt")), "For each listed format, import a fixture and verify
  - `agentsys_compliance_v1.py:63` — `report` — R("MKT-05", "India markets", "Online market/news/research needs internet; local AI/docs work offline", (("offline", "internet"), ("market", "news", "web research"), ("local", "document", "rag")), "Disable network and confirm local chat/docu
  - `agentsys_compliance_v1.py:97` — `report` — R("ADD-11", "Additional capabilities", "Export reports to PDF, Excel, Word, and Markdown", (("report", "export"), ("pdf",), ("excel", "xlsx"), ("word", "docx"), ("markdown", r"\.md")), "Export a representative report in each format and chec
  - `agentsys_compliance_v1.py:55` — `pdf` — R("DOC-04", "Documents/RAG", "Support PDF, Word, Excel, CSV, text, and Markdown", (("pdf",), ("docx", "word"), ("xlsx", "excel"), ("csv",), ("markdown", r"\.md", "text/plain", r"\.txt")), "For each listed format, import a fixture and verify
  - `agentsys_compliance_v1.py:57` — `pdf` — R("DOC-06", "Documents/RAG", "Cite precise page/sheet/section and link/open the source", (("citation", "cite", "source reference"), ("page", "sheet", "section", "heading"), ("open", "deep link", "file link")), "Check citations against known
  - `agentsys_compliance_v1.py:90` — `pdf` — R("ADD-04", "Additional capabilities", "Image/scanned-document/diagram analysis and OCR", (("image", "diagram", "vision"), ("ocr", "optical character recognition", "tesseract"), ("scan", "scanned document")), "Test a photo, scanned PDF, and
  - `agentsys_compliance_v1.py:55` — `excel` — R("DOC-04", "Documents/RAG", "Support PDF, Word, Excel, CSV, text, and Markdown", (("pdf",), ("docx", "word"), ("xlsx", "excel"), ("csv",), ("markdown", r"\.md", "text/plain", r"\.txt")), "For each listed format, import a fixture and verify
  - `agentsys_compliance_v1.py:97` — `excel` — R("ADD-11", "Additional capabilities", "Export reports to PDF, Excel, Word, and Markdown", (("report", "export"), ("pdf",), ("excel", "xlsx"), ("word", "docx"), ("markdown", r"\.md")), "Export a representative report in each format and chec
  - `agentsys_compliance_v2.py:304` — `excel` — "title": "Support PDF, Word, Excel, CSV, text, and Markdown",
  - `agentsys_compliance_v1.py:55` — `word` — R("DOC-04", "Documents/RAG", "Support PDF, Word, Excel, CSV, text, and Markdown", (("pdf",), ("docx", "word"), ("xlsx", "excel"), ("csv",), ("markdown", r"\.md", "text/plain", r"\.txt")), "For each listed format, import a fixture and verify
  - `agentsys_compliance_v1.py:97` — `word` — R("ADD-11", "Additional capabilities", "Export reports to PDF, Excel, Word, and Markdown", (("report", "export"), ("pdf",), ("excel", "xlsx"), ("word", "docx"), ("markdown", r"\.md")), "Export a representative report in each format and chec
  - `agentsys_compliance_v2.py:304` — `word` — "title": "Support PDF, Word, Excel, CSV, text, and Markdown",
- **Acceptance test:** Export a representative report in each format and check content, citations, formatting, and error handling.
- **Module to incorporate / strengthen:** Add format-specific exporters behind one report model; test round-trip readability and source citations.

### ADD-12 — Voice input and spoken responses with enable/disable controls

- **Area:** Additional capabilities
- **Source evidence:** EVIDENCE_FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 4/4
- **Functional status:** NOT TESTED
- **Evidence locations:**
  - `agentsys_compliance_v1.py:98` — `speech input` — R("ADD-12", "Additional capabilities", "Voice input and spoken responses with enable/disable controls", (("speech input", "voice input", "speech-to-text", "transcription"), ("spoken response", "text-to-speech", "tts"), ("voice",), ("enable"
  - `agentsys_compliance_v2.py:1391` — `speech input` — "speech input",
  - `agentsys_compliance_v3.py:1409` — `speech input` — "speech input",
  - `agentsys_compliance_v1.py:98` — `spoken response` — R("ADD-12", "Additional capabilities", "Voice input and spoken responses with enable/disable controls", (("speech input", "voice input", "speech-to-text", "transcription"), ("spoken response", "text-to-speech", "tts"), ("voice",), ("enable"
  - `agentsys_compliance_v2.py:1397` — `spoken response` — "spoken response",
  - `agentsys_compliance_v3.py:1415` — `spoken response` — "spoken response",
  - `agentsys_compliance_v1.py:98` — `voice` — R("ADD-12", "Additional capabilities", "Voice input and spoken responses with enable/disable controls", (("speech input", "voice input", "speech-to-text", "transcription"), ("spoken response", "text-to-speech", "tts"), ("voice",), ("enable"
  - `agentsys_compliance_v2.py:1388` — `voice` — "title": "Voice input and spoken responses with enable/disable controls",
  - `agentsys_compliance_v2.py:1392` — `voice` — "voice input",
  - `agentsys_compliance_v1.py:48` — `enable` — R("BOOT-06", "First run", "Gate chat on configured provider and explain setup when none exists", (("provider", "ollama", "model"), ("chat",), ("setup", "not configured", "unavailable", "configure")), "Start with no provider: chat should be 
  - `agentsys_compliance_v1.py:64` — `enable` — R("NET-01", "Internet/web", "Settings can enable/disable internet or web access", (("settings",), ("internet", "web access", "network access"), ("enable", "disable", "toggle")), "Disable web access and verify all web-capable routes/tools ar
  - `agentsys_compliance_v1.py:95` — `enable` — R("ADD-09", "Additional capabilities", "Secure opt-in multi-device access; no public exposure of local backend", (("multi-device", "remote access", "phone"), ("authentication", "auth"), ("opt-in", "enable"), ("tls", "secure network", "tails
- **Acceptance test:** Test microphone permission, transcription, spoken reply, mute/disable, and offline/privacy behavior.
- **Module to incorporate / strengthen:** Add opt-in speech-to-text and text-to-speech adapters, device permission handling, and a global voice toggle.

## Audit limitations

- Keyword/source evidence is indicative only; it is not proof of implementation or runtime behavior.
- A missing keyword may be a false negative if a feature is implemented under a different name or in an external service.
- Functional status remains NOT TESTED unless a dedicated acceptance test is run and its result is recorded.
- Security, privacy, consent, market-data licensing and authorization require code review and adversarial tests.
- The optional project test command runs code from the target repository. Run it only against a repository you trust.
- Ollama probing is read-only and checks API reachability/model listing only; it does not benchmark model quality.
