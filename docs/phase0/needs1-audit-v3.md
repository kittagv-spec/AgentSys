# AgentSys Requirements Compliance Audit

- **Auditor:** 3.0.0
- **Project:** `D:\AgentSys`
- **Generated (UTC):** 2026-11-16T07:28:14.977578+00:00
- **Implementation files scanned:** 502
- **Requirements assessed:** 56

## Executive result

**Overall:** NOT CERTIFIED — 56 of 56 requirements lack passing acceptance tests or carry gaps/risks

- Strong evidence (still unverified unless tested): **56**
- Weak evidence: **0**
- Partial evidence: **0**
- No implementation evidence: **0**
- Functional PASS / FAIL / NOT TESTED: **0 / 0 / 56**
- Requirements carrying static risk flags: **10**

- Test mapping: 106 test cases read from C:\Users\NXTGN\AppData\Local\Temp\agentsys_junit_hmilvrg0.xml

## Need-file traceability

Needs file: `Need1_AgentSys.md`

| Need section | Title | Need bullets | Requirements |
|---|---|---|---|
| 1 | First launch and model setup | 6 | 6 |
| 2 | Chat and everyday assistance | 3 | 3 |
| 3 | Documents and RAG | 7 | 7 |
| 4 | Indian market workspace | 7 | 5 |
| 5 | Internet and web access | 3 | 3 |
| 6 | Cloud AI configuration | 5 | 5 |
| 7 | Unified model routing | 3 | 2 |
| 8 | Personal memory and history | 3 | 3 |
| 9 | Agent tools and controlled actions | 5 | 5 |
| 10 | Core product principles | 5 | 5 |
| 11 | Additional capabilities requested | 18 | 12 |

- All need sections and section-11 capabilities map to catalogue requirements.

## Gap action list (modules to incorporate, highest priority first)

- **ADD-07** — Security centre: permissions, protected API keys, audit, privacy; secrets excluded from prompts/logs/memory  
  *RISK — high-severity static finding*  
  **How:** Add a security centre, OS-backed secret storage, central redaction, least privilege, and automated secret-leak tests.
- **ADD-09** — Secure opt-in multi-device access; no public exposure of local backend  
  *RISK — high-severity static finding*  
  **How:** Keep backend loopback-only by default; offer authenticated VPN/tunnel access, TLS, device enrollment/revocation, and threat-modelled configuration.
- **CLOUD-01** — Configure cloud provider API key and model  
  *RISK — high-severity static finding*  
  **How:** Add provider adapters, model selection, secret-manager-backed key storage, validation, and redacted settings UI.
- **MKT-04** — Configure/test market-data source and refresh settings in app  
  *RISK — high-severity static finding*  
  **How:** Add a provider setup form with secure secret storage, connectivity test, source terms/licensing notice, and refresh controls.
- **TOOL-03** — Require explicit approval for writes and elevated-risk actions  
  *RISK — high-severity static finding*  
  **How:** Use scoped, one-action approvals with expiry; enforce checks in tool execution, not only UI.
- **TOOL-05** — No unrestricted shell/arbitrary command execution  
  *RISK — high-severity static finding*  
  **How:** Do not expose a raw shell tool by default. If needed, isolate it, restrict executable/arguments/filesystem/network, require approval, and audit.
- **CLOUD-04** — Require explicit approval before cloud transmission; show payload/privacy implications  
  *REVIEW — medium static finding*  
  **How:** Add a preflight consent gate showing provider, model, prompt/context/files to be sent, purpose, and privacy notice; default deny.
- **CLOUD-05** — Keep local processing as default for ordinary work  
  *REVIEW — medium static finding*  
  **How:** Set local provider as default and enforce routing policy centrally; require explicit opt-in for cloud paths.
- **ROUTE-02** — Router enforces privacy rules and cloud budget/usage limits  
  *REVIEW — medium static finding*  
  **How:** Enforce privacy classification and budget checks in the shared routing layer immediately before provider invocation.
- **TOOL-04** — Audit tool calls, approvals, outcomes, and errors  
  *REVIEW — medium static finding*  
  **How:** Create append-only structured audit events for intent, approval, invocation, result, and error; apply redaction and retention policy.

## Static risk findings

### SHELL-01 [HIGH] — Possible arbitrary command/code execution path
Affects: TOOL-05, TOOL-03. **Fix:** Remove, or wrap behind an allowlisted executable/argument schema with approval and audit.

- `.build/desktop312/Scripts/bottle.py:145` — `exec(compile('def _raise(*a): raise a[0], a[1], a[2]', '<py3fix>', 'exec'))`
- `.build/desktop312/Scripts/bottle.py:3864` — `return eval('%s.%s' % (module, target), namespace)`
- `.build/desktop312/Scripts/bottle.py:4259` — `exec(self.co, env)`
- `backups/frontend_path_fix_20261115_192513/AgentSys-0.1.2-previous/app/backend/AgentSysBackend/_internal/plyer/platforms/linux/brightness.py:15` — `if os.system("which xbacklight"):`
- `backups/frontend_path_fix_20261115_192513/AgentSys-0.1.2-previous/app/backend/AgentSysBackend/_internal/plyer/platforms/linux/orientation.py:11` — `shell=True`
- `backups/frontend_path_fix_20261115_192513/AgentSys-0.1.2-previous/app/backend/AgentSysBackend/_internal/plyer/platforms/linux/orientation.py:20` — `shell=True`
- `backups/frontend_path_fix_20261115_192513/AgentSys-0.1.2-previous/app/desktop/AgentSysDesktop/_internal/webview/window.py:463` — `var value = eval("{escape_string(script)}");`
- `backups/frontend_path_fix_20261115_192513/AgentSys-0.1.2-previous/app/desktop/AgentSysDesktop/_internal/webview/window.py:477` — `value = eval("{escape_string(script)}");`
- `backups/frontend_path_fix_20261115_192513/AgentSys-0.1.2-previous/app/desktop/AgentSysDesktop/_internal/webview/platforms/cocoa.py:896` — `def eval():`
- `backups/frontend_path_fix_20261115_192513/AgentSys-0.1.2-previous/app/frontend/assets/markdown-B4D-V2fp.js:52` — `]`,g={scope:"string",variants:[u,c,d,p]},m={scope:"number",variants:[{begin:"\\b0[bB][01]+(?:_[01]+)*\\b"},{begin:"\\b0[oO][0-7]+(?:_[0-7]+)*\\b"},{begin:"\\b0[xX][\\da-fA-F]+(?:_[\\da-fA-F]+)*\\b"},{`

### SECRET-01 [HIGH] — Hard-coded credential-like value
Affects: ADD-07, CLOUD-01, MKT-04. **Fix:** Move to OS-backed secret storage (Windows Credential Manager/keyring); rotate the exposed value.

- `scripts/import_cloud_keys.ps1:23` — `ANTHROPIC_API_KEY = "AgentSys-Anthropic"`

### BIND-01 [HIGH] — Server bound beyond loopback
Affects: ADD-09. **Fix:** Bind 127.0.0.1 by default; widen only via explicit opt-in with authentication and TLS/VPN.

- `.build/desktop312/Scripts/bottle.py:3902` — `:param host: Server address to bind to. Pass ``0.0.0.0`` to listens on`

### LOGSECRET-01 [MEDIUM] — Credential-like name passed to a logging/print call
Affects: ADD-07, TOOL-04, CLOUD-01. **Fix:** Route through a central redaction filter; never log raw secrets.

- `app/backend/main.py:153` — `logger.info("AgentSys API starting (schema v%s, token configured=%s)",`
- `backups/frontend_path_fix_20261115_192513/AgentSys-0.1.2-previous/app/frontend/assets/react-uFRf4yrZ.js:24` — ``+u.stack}return{value:e,source:n,stack:l,digest:null}}function Ll(e,n,t){return{value:e,source:null,stack:t??null,digest:n??null}}function du(e,n){try{console.error(n.value)}catch(t){setTimeout(funct`
- `backups/versioning_20261115_220130/app/backend/main.py:153` — `logger.info("AgentSys API starting (schema v%s, token configured=%s)",`

### PLAINSECRET-01 [MEDIUM] — API key possibly stored in plaintext
Affects: ADD-07, CLOUD-01, MKT-04. **Fix:** Store secrets in the OS keystore or an encrypted store; show only masked values in the UI.

- `app/frontend/src/api.ts:28` — `sessionStorage.setItem("agentsys_token", fromUrl);`

### CLOUDOUT-01 [MEDIUM] — Cloud AI endpoint referenced in a module with no consent/approval logic
Affects: CLOUD-04, CLOUD-05, ROUTE-02. **Fix:** Call cloud providers only through the router after a consent gate showing the exact payload.

- `scripts/verify_gemini_live.py:24` — `BASE = "https://generativelanguage.googleapis.com/v1beta"`

## Hardware reference (compare with AgentSys diagnostics, BOOT-04)

- OS: Windows-11-10.0.22621-SP0
- CPU: Intel64 Family 6 Model 60 Stepping 3, GenuineIntel (8 logical cores)
- RAM: 15.9 GB
- Free disk: 78.0 GB
- GPU: Intel(R) HD Graphics 4600

## Ollama runtime probe

- URL: `http://127.0.0.1:11434`
- Reachable: **True**
- Version: `0.40.16`
- Models: `all-minilm:latest`, `qllama/bge-small-en-v1.5:latest`, `qwen2.5:0.5b`, `nomic-embed-text:latest`, `unee:2b`, `llama3.2:3b-q6`, `qwen2.5-coder-ab:3b-q8`, `llama3.2-uncensored:3b`, `crewai-direct:latest`, `qwen2b:latest`, `r1-direct:latest`, `qwen3.5:2b-unsloth`, `r1-python:1.5b`, `crewai-r1:1.5b`, `qwen3.5:4b`, `kitta-v7-f16:latest`, `jan-v35:4b`, `qwen3:4b-thinking-2507`, `phi4-mini:4b`, `kitta-v7:latest`, `vikasit-mini:kitta32k`, `ahinsa0.6:kitta32k`, `hermes3:8b`, `kimi-k2.7-code:cloud`, `minimax-m3:cloud`, `nemotron-3-ultra:cloud`, `llama3.2:3b`, `gemma4:4b`, `qwen2.5vl:7b`, `qwen2.5-coder:7b`, `gemma3:4b`

## Project test-suite execution

- Status: **PASS**
- Command: `['C:\\Program Files\\Python312\\python.exe', '-m', 'pytest', '-q', '--junitxml=C:\\Users\\NXTGN\\AppData\\Local\\Temp\\agentsys_junit_hmilvrg0.xml']`
- Return code: `0`

```text
........................................................................ [ 67%]
..................................                                       [100%]
============================== warnings summary ===============================
C:\Users\NXTGN\AppData\Roaming\Python\Python312\site-packages\starlette\testclient.py:37
  C:\Users\NXTGN\AppData\Roaming\Python\Python312\site-packages\starlette\testclient.py:37: DeprecationWarning: The anyio.abc.BlockingPortal alias is deprecated, use anyio.from_thread.BlockingPortal instead.
    _PortalFactoryType = typing.Callable[[], typing.ContextManager[anyio.abc.BlockingPortal]]

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
106 passed, 1 warning in 12.30s

```

## Requirement-by-requirement findings

### BOOT-01 — Detect Ollama installation/service and compatible local models

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 1  |  **Area:** First run
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 2/2 (specific: 2; best single-module co-occurrence: 2/2)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:2` — `ollama` — """AgentSys requirements audit (static evidence + optional Ollama runtime probe).
  - `agentsys_compliance_v2.py:6` — `ollama` — It performs source-evidence discovery, optional Ollama runtime checks, and
  - `bench2.py:2` — `ollama` — """AgentSys Phase 0 benchmark v2.1 (stdlib only; talks to local Ollama).
  - `agentsys_compliance_v1.py:43` — `api/tags` — R("BOOT-01", "First run", "Detect Ollama installation/service and compatible local models", (("ollama",), ("api/tags", "list_models", "show", "model list", "ollama list")), "Test with Ollama absent, stopped, and running with/without a compa
  - `agentsys_compliance_v2.py:50` — `api/tags` — "api/tags",
  - `bench2.py:177` — `api/tags` — tags = {m["name"]: m for m in get_json("/api/tags").get("models", [])}
- **Acceptance test:** Test with Ollama absent, stopped, and running with/without a compatible model.
- **Module to incorporate / strengthen:** Add a provider-discovery service (e.g. providers/ollama.py) that checks executable/service availability and calls Ollama /api/tags; expose explicit states to setup UI.

### BOOT-02 — Guide installation/configuration and model download when missing

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 1  |  **Area:** First run
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 2/2 (specific: 2; best single-module co-occurrence: 2/2)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:2` — `ollama` — """AgentSys requirements audit (static evidence + optional Ollama runtime probe).
  - `agentsys_compliance_v2.py:6` — `ollama` — It performs source-evidence discovery, optional Ollama runtime checks, and
  - `bench2.py:2` — `ollama` — """AgentSys Phase 0 benchmark v2.1 (stdlib only; talks to local Ollama).
  - `agentsys_compliance_v1.py:44` — `pull` — R("BOOT-02", "First run", "Guide installation/configuration and model download when missing", (("ollama",), ("pull", "download", "install", "setup wizard", "setup flow")), "On a clean machine, follow setup from missing Ollama through succes
  - `agentsys_compliance_v2.py:69` — `pull` — "pull",
  - `.github/workflows/ci.yml:5` — `pull` — pull_request:
- **Acceptance test:** On a clean machine, follow setup from missing Ollama through successful model readiness; verify errors and retry.
- **Module to incorporate / strengthen:** Add a first-run setup wizard with install instructions, model selection/download progress, cancellation, recovery, and provider readiness checks.

### BOOT-03 — Let user choose model storage folder

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 1  |  **Area:** First run
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 2/2 (specific: 1; best single-module co-occurrence: 2/2)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:43` — `model` — R("BOOT-01", "First run", "Detect Ollama installation/service and compatible local models", (("ollama",), ("api/tags", "list_models", "show", "model list", "ollama list")), "Test with Ollama absent, stopped, and running with/without a compa
  - `agentsys_compliance_v2.py:53` — `model` — "model list",
  - `bench2.py:36` — `model` — def generate(model, prompt, ctx, think=False, fmt=None, num_predict=64, keep_alive="10m"):
  - `agentsys_compliance_v1.py:45` — `model_dir` — R("BOOT-03", "First run", "Let user choose model storage folder", (("model",), ("storage", "model_dir", "models_dir", "directory picker", "folder picker", "path")), "Choose a non-default model directory and verify downloads and subsequent l
  - `agentsys_compliance_v2.py:89` — `model_dir` — "model_dir",
- **Acceptance test:** Choose a non-default model directory and verify downloads and subsequent launches use it.
- **Module to incorporate / strengthen:** Add a persisted model-storage setting and pass it to Ollama (OLLAMA_MODELS) or the chosen runtime; validate permissions and free space.

### BOOT-04 — Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 1  |  **Area:** First run
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 5/5 (specific: 2; best single-module co-occurrence: 5/5)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:46` — `cpu` — R("BOOT-04", "First run", "Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes", (("cpu",), ("ram", "memory"), ("gpu",), ("disk", "free_space", "storage"), ("recommend", "diagnostic", "hardware")), "Run on representative CPU-only/GP
  - `agentsys_compliance_v2.py:102` — `cpu` — "title": "Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes",
  - `files/hw_inventory.ps1:5` — `cpu` — "== CPU"
  - `agentsys_compliance_v1.py:46` — `ram` — R("BOOT-04", "First run", "Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes", (("cpu",), ("ram", "memory"), ("gpu",), ("disk", "free_space", "storage"), ("recommend", "diagnostic", "hardware")), "Run on representative CPU-only/GP
  - `agentsys_compliance_v2.py:102` — `ram` — "title": "Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes",
  - `bench2.py:94` — `ram` — def free_ram_gb():
  - `agentsys_compliance_v1.py:46` — `gpu` — R("BOOT-04", "First run", "Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes", (("cpu",), ("ram", "memory"), ("gpu",), ("disk", "free_space", "storage"), ("recommend", "diagnostic", "hardware")), "Run on representative CPU-only/GP
  - `agentsys_compliance_v2.py:102` — `gpu` — "title": "Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes",
  - `agentsys_compliance_v1.py:45` — `free_space` — R("BOOT-03", "First run", "Let user choose model storage folder", (("model",), ("storage", "model_dir", "models_dir", "directory picker", "folder picker", "path")), "Choose a non-default model directory and verify downloads and subsequent l
  - `agentsys_compliance_v2.py:97` — `free_space` — "module_plan": "Add a persisted model-storage setting and pass it to Ollama (OLLAMA_MODELS) or the chosen runtime; validate permissions and free space."
  - `files/hw_inventory.ps1:11` — `free_space` — "== Free space on C:"
  - `agentsys_compliance_v1.py:46` — `recommend` — R("BOOT-04", "First run", "Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes", (("cpu",), ("ram", "memory"), ("gpu",), ("disk", "free_space", "storage"), ("recommend", "diagnostic", "hardware")), "Run on representative CPU-only/GP
- **Acceptance test:** Run on representative CPU-only/GPU systems and verify all five measurements and recommendations; include unavailable sensor handling.
- **Module to incorporate / strengthen:** Create a deterministic diagnostics module using OS/hardware probes and a documented hardware-to-model rules table; show the rationale and allow override.

### BOOT-05 — Do not require a tiny 0.2B onboarding model; setup must be deterministic

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 1  |  **Area:** First run
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 2/2 (specific: 2; best single-module co-occurrence: 2/2)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:47` — `0.2b` — R("BOOT-05", "First run", "Do not require a tiny 0.2B onboarding model; setup must be deterministic", (("0.2b", "0.2 b", "200m"), ("diagnostic", "setup", "hardware")), "Inspect first-run dependencies and verify setup remains useful without 
  - `agentsys_compliance_v2.py:131` — `0.2b` — "title": "Do not require a tiny 0.2B onboarding model; setup must be deterministic",
  - `agentsys_compliance_v1.py:46` — `diagnostic` — R("BOOT-04", "First run", "Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes", (("cpu",), ("ram", "memory"), ("gpu",), ("disk", "free_space", "storage"), ("recommend", "diagnostic", "hardware")), "Run on representative CPU-only/GP
  - `agentsys_compliance_v2.py:121` — `diagnostic` — "diagnostic",
  - `app/backend/main.py:284` — `diagnostic` — def _diagnostic_warning(loaded_models: list[dict[str, Any]], free_ram_mb: int) -> str:
- **Acceptance test:** Inspect first-run dependencies and verify setup remains useful without downloading a tiny model or relying on AI to configure AI.
- **Module to incorporate / strengthen:** Keep onboarding logic in deterministic code (hardware checks, provider checks, fixed wizard states); make any small model optional, never a prerequisite.

### BOOT-06 — Gate chat on configured provider and explain setup when none exists

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 1  |  **Area:** First run
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3 (specific: 2; best single-module co-occurrence: 3/3)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:2` — `ollama` — """AgentSys requirements audit (static evidence + optional Ollama runtime probe).
  - `agentsys_compliance_v2.py:6` — `ollama` — It performs source-evidence discovery, optional Ollama runtime checks, and
  - `bench2.py:2` — `ollama` — """AgentSys Phase 0 benchmark v2.1 (stdlib only; talks to local Ollama).
  - `agentsys_compliance_v1.py:48` — `chat` — R("BOOT-06", "First run", "Gate chat on configured provider and explain setup when none exists", (("provider", "ollama", "model"), ("chat",), ("setup", "not configured", "unavailable", "configure")), "Start with no provider: chat should be 
  - `agentsys_compliance_v2.py:150` — `chat` — "title": "Gate chat on configured provider and explain setup when none exists",
  - `.work/test_agent_e2e.py:39` — `chat` — run("Say OK.", "plain chat (no tool expected)")
  - `agentsys_compliance_v1.py:48` — `not configured` — R("BOOT-06", "First run", "Gate chat on configured provider and explain setup when none exists", (("provider", "ollama", "model"), ("chat",), ("setup", "not configured", "unavailable", "configure")), "Start with no provider: chat should be 
  - `agentsys_compliance_v2.py:162` — `not configured` — "not configured",
  - `app/backend/main.py:725` — `not configured` — if not configured:
- **Acceptance test:** Start with no provider: chat should be disabled or clearly route to setup, not present a misleading working chat.
- **Module to incorporate / strengthen:** Make provider readiness part of application state; render a clear setup call-to-action and only enable inference after a health check.

### CHAT-01 — Provide a basic chat interface for questions and tasks

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 2  |  **Area:** Chat
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 2/2 (specific: 0; best single-module co-occurrence: 2/2)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:48` — `chat` — R("BOOT-06", "First run", "Gate chat on configured provider and explain setup when none exists", (("provider", "ollama", "model"), ("chat",), ("setup", "not configured", "unavailable", "configure")), "Start with no provider: chat should be 
  - `agentsys_compliance_v2.py:150` — `chat` — "title": "Gate chat on configured provider and explain setup when none exists",
  - `.work/test_agent_e2e.py:39` — `chat` — run("Say OK.", "plain chat (no tool expected)")
  - `agentsys_compliance_v1.py:49` — `message` — R("CHAT-01", "Chat", "Provide a basic chat interface for questions and tasks", (("chat", "conversation"), ("message", "prompt", "send")), "Send a question, receive a response, and verify empty/error/loading states and conversation continuit
  - `agentsys_compliance_v2.py:180` — `message` — "message",
  - `.work/test_agent_e2e.py:21` — `message` — if k not in ("type", "message_id")}))
- **Acceptance test:** Send a question, receive a response, and verify empty/error/loading states and conversation continuity.
- **Module to incorporate / strengthen:** Implement a chat UI backed by a conversation service with streaming/loading/error states and accessible controls.

### CHAT-02 — Route requests through configured local model and approved tools

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 2  |  **Area:** Chat
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3 (specific: 3; best single-module co-occurrence: 3/3)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:2` — `ollama` — """AgentSys requirements audit (static evidence + optional Ollama runtime probe).
  - `agentsys_compliance_v2.py:6` — `ollama` — It performs source-evidence discovery, optional Ollama runtime checks, and
  - `bench2.py:2` — `ollama` — """AgentSys Phase 0 benchmark v2.1 (stdlib only; talks to local Ollama).
  - `agentsys_compliance_v1.py:50` — `tool_call` — R("CHAT-02", "Chat", "Route requests through configured local model and approved tools", (("provider", "ollama", "local model"), ("tool", "tool_call", "approved tool"), ("route", "dispatch", "invoke")), "Trace one model request and one tool
  - `agentsys_compliance_v2.py:200` — `tool_call` — "tool_call",
  - `app/backend/main.py:776` — `tool_call` — def _extract_tool_call(text: str) -> tuple[str, dict[str, Any]] | None:
  - `agentsys_compliance_v1.py:48` — `route` — R("BOOT-06", "First run", "Gate chat on configured provider and explain setup when none exists", (("provider", "ollama", "model"), ("chat",), ("setup", "not configured", "unavailable", "configure")), "Start with no provider: chat should be 
  - `agentsys_compliance_v2.py:167` — `route` — "acceptance_check": "Start with no provider: chat should be disabled or clearly route to setup, not present a misleading working chat.",
  - `bench2.py:155` — `route` — TOOL_PROMPT = ("You route requests to tools. Tools: " + json.dumps(TOOLS) +
- **Acceptance test:** Trace one model request and one tool request; confirm only configured providers and enabled tools are reachable.
- **Module to incorporate / strengthen:** Add a request orchestrator that binds the selected local provider and permission-checked tool registry; deny unknown tools by default.

### CHAT-03 — Minimize first-run configuration and reach a useful answer quickly

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 2  |  **Area:** Chat
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 2/2 (specific: 2; best single-module co-occurrence: 2/2)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:47` — `onboarding` — R("BOOT-05", "First run", "Do not require a tiny 0.2B onboarding model; setup must be deterministic", (("0.2b", "0.2 b", "200m"), ("diagnostic", "setup", "hardware")), "Inspect first-run dependencies and verify setup remains useful without 
  - `agentsys_compliance_v2.py:131` — `onboarding` — "title": "Do not require a tiny 0.2B onboarding model; setup must be deterministic",
  - `agentsys_compliance_v1.py:51` — `quick start` — R("CHAT-03", "Chat", "Minimize first-run configuration and reach a useful answer quickly", (("onboarding", "first run", "setup wizard"), ("default", "quick start", "one-click", "first answer")), "Time a clean install through the first usefu
  - `agentsys_compliance_v2.py:224` — `quick start` — "quick start",
- **Acceptance test:** Time a clean install through the first useful answer and record required user actions; remove nonessential setup steps.
- **Module to incorporate / strengthen:** Provide sensible local-first defaults, a short guided setup, and defer optional integrations until needed.

### DOC-01 — Select or transfer a document-library folder

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 3  |  **Area:** Documents/RAG
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 2/2 (specific: 2; best single-module co-occurrence: 2/2)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:52` — `library` — R("DOC-01", "Documents/RAG", "Select or transfer a document-library folder", (("document", "library"), ("folder", "directory", "import", "select")), "Select/import a library folder, restart the app, and confirm its configured path persists.
  - `agentsys_compliance_v2.py:235` — `library` — "title": "Select or transfer a document-library folder",
  - `.build/desktop312/Scripts/bottle.py:9` — `library` — Python Standard Library.
  - `agentsys_compliance_v1.py:15` — `import` — from __future__ import annotations
  - `agentsys_compliance_v2.py:22` — `import` — from __future__ import annotations
  - `bench2.py:22` — `import` — import argparse, json, random, statistics as st, string, subprocess, time, urllib.error, urllib.request
- **Acceptance test:** Select/import a library folder, restart the app, and confirm its configured path persists.
- **Module to incorporate / strengthen:** Add a document-library settings screen with folder selection/import, validation, and persisted path.

### DOC-02 — Background indexing detects changes and re-indexes only changed/new files

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 3  |  **Area:** Documents/RAG
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3 (specific: 3; best single-module co-occurrence: 3/3)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:53` — `indexing` — R("DOC-02", "Documents/RAG", "Background indexing detects changes and re-indexes only changed/new files", (("index", "indexing"), ("background", "worker", "queue", "watcher"), ("hash", "mtime", "modified", "change detection", "incremental")
  - `agentsys_compliance_v2.py:254` — `indexing` — "title": "Background indexing detects changes and re-indexes only changed/new files",
  - `scripts/benchmark_embeddings.py:262` — `indexing` — "document_indexing_s": round(index_elapsed, 4),
  - `agentsys_compliance_v1.py:53` — `background` — R("DOC-02", "Documents/RAG", "Background indexing detects changes and re-indexes only changed/new files", (("index", "indexing"), ("background", "worker", "queue", "watcher"), ("hash", "mtime", "modified", "change detection", "incremental")
  - `agentsys_compliance_v2.py:254` — `background` — "title": "Background indexing detects changes and re-indexes only changed/new files",
  - `.build/desktop312/Scripts/bottle.py:4568` — `background` — html {background-color: #eee; font-family: sans-serif;}
  - `agentsys_compliance_v1.py:53` — `hash` — R("DOC-02", "Documents/RAG", "Background indexing detects changes and re-indexes only changed/new files", (("index", "indexing"), ("background", "worker", "queue", "watcher"), ("hash", "mtime", "modified", "change detection", "incremental")
  - `agentsys_compliance_v2.py:267` — `hash` — "hash",
  - `scripts/verify_cloud_traffic.py:81` — `hash` — main._payload_hash("gpt-4o-mini", messages),
- **Acceptance test:** Index a folder, add/edit/delete files, and verify only affected documents update; test interruption/resume.
- **Module to incorporate / strengthen:** Implement a background job queue plus file watcher or scan manifest (content hash/mtime/size); track file IDs, versions, and deletions.

### DOC-03 — Answer questions using document retrieval (RAG)

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 3  |  **Area:** Documents/RAG
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3 (specific: 2; best single-module co-occurrence: 3/3)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:54` — `retriev` — R("DOC-03", "Documents/RAG", "Answer questions using document retrieval (RAG)", (("retriev", "vector", "embedding", "similarity search"), ("document", "chunk"), ("llm", "model", "generate")), "Ask questions answerable only from indexed docu
  - `agentsys_compliance_v2.py:283` — `retriev` — "retriev",
  - `agentsys_compliance_v1.py:52` — `document` — R("DOC-01", "Documents/RAG", "Select or transfer a document-library folder", (("document", "library"), ("folder", "directory", "import", "select")), "Select/import a library folder, restart the app, and confirm its configured path persists.
  - `agentsys_compliance_v2.py:235` — `document` — "title": "Select or transfer a document-library folder",
  - `bench2.py:152` — `document` — {"name": "document_search", "args": {"query": "string"}},
  - `agentsys_compliance_v1.py:54` — `llm` — R("DOC-03", "Documents/RAG", "Answer questions using document retrieval (RAG)", (("retriev", "vector", "embedding", "similarity search"), ("document", "chunk"), ("llm", "model", "generate")), "Ask questions answerable only from indexed docu
  - `agentsys_compliance_v2.py:293` — `llm` — "llm",
- **Acceptance test:** Ask questions answerable only from indexed documents; verify retrieved chunks are actually passed to generation.
- **Module to incorporate / strengthen:** Add parser → chunker → embedding/index → retriever → grounded answer pipeline; keep retrieval and generation interfaces replaceable.

### DOC-04 — Support PDF, Word, Excel, CSV, text, and Markdown

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 3  |  **Area:** Documents/RAG
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 5/5 (specific: 5; best single-module co-occurrence: 5/5)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:55` — `pdf` — R("DOC-04", "Documents/RAG", "Support PDF, Word, Excel, CSV, text, and Markdown", (("pdf",), ("docx", "word"), ("xlsx", "excel"), ("csv",), ("markdown", r"\.md", "text/plain", r"\.txt")), "For each listed format, import a fixture and verify
  - `agentsys_compliance_v2.py:304` — `pdf` — "title": "Support PDF, Word, Excel, CSV, text, and Markdown",
  - `app/backend/extractors.py:133` — `pdf` — def _extract_pdf(path: Path) -> Extracted:
  - `agentsys_compliance_v1.py:55` — `docx` — R("DOC-04", "Documents/RAG", "Support PDF, Word, Excel, CSV, text, and Markdown", (("pdf",), ("docx", "word"), ("xlsx", "excel"), ("csv",), ("markdown", r"\.md", "text/plain", r"\.txt")), "For each listed format, import a fixture and verify
  - `agentsys_compliance_v2.py:310` — `docx` — "docx",
  - `scripts/build_frozen_release.ps1:138` — `docx` — "--collect-all", "docx",
  - `agentsys_compliance_v1.py:55` — `xlsx` — R("DOC-04", "Documents/RAG", "Support PDF, Word, Excel, CSV, text, and Markdown", (("pdf",), ("docx", "word"), ("xlsx", "excel"), ("csv",), ("markdown", r"\.md", "text/plain", r"\.txt")), "For each listed format, import a fixture and verify
  - `agentsys_compliance_v2.py:314` — `xlsx` — "xlsx",
  - `app/backend/scanner.py:33` — `xlsx` — ".pdf", ".docx", ".doc", ".xlsx", ".xls", ".pptx", ".html", ".htm",
  - `agentsys_compliance_v1.py:55` — `csv` — R("DOC-04", "Documents/RAG", "Support PDF, Word, Excel, CSV, text, and Markdown", (("pdf",), ("docx", "word"), ("xlsx", "excel"), ("csv",), ("markdown", r"\.md", "text/plain", r"\.txt")), "For each listed format, import a fixture and verify
  - `agentsys_compliance_v2.py:304` — `csv` — "title": "Support PDF, Word, Excel, CSV, text, and Markdown",
  - `.build/pyinstaller-backend/AgentSysBackend/xref-AgentSysBackend.html:2023` — `csv` — <a name="_csv"></a>
- **Acceptance test:** For each listed format, import a fixture and verify readable text/tables are extracted or a clear unsupported-file error is shown.
- **Module to incorporate / strengthen:** Create format-specific parsers (PDF, DOCX, XLSX, CSV, TXT/Markdown) behind a common ingestion interface; report parser failures per file.

### DOC-05 — Retrieve specific passages/sections

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 3  |  **Area:** Documents/RAG
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 2/2 (specific: 1; best single-module co-occurrence: 2/2)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:54` — `retriev` — R("DOC-03", "Documents/RAG", "Answer questions using document retrieval (RAG)", (("retriev", "vector", "embedding", "similarity search"), ("document", "chunk"), ("llm", "model", "generate")), "Ask questions answerable only from indexed docu
  - `agentsys_compliance_v2.py:283` — `retriev` — "retriev",
  - `agentsys_compliance_v1.py:56` — `passage` — R("DOC-05", "Documents/RAG", "Retrieve specific passages/sections", (("retriev", "search"), ("passage", "section", "chunk", "page")), "Ask for a named section or quoted passage and verify the returned text and location match the source.", "
  - `agentsys_compliance_v2.py:340` — `passage` — "passage",
  - `backups/frontend_path_fix_20261115_192513/AgentSys-0.1.2-previous/app/backend/AgentSysBackend/_internal/docx/comments.py:42` — `passage` — case where a comment contains a modest passage of plain text. Multiple paragraphs can be
- **Acceptance test:** Ask for a named section or quoted passage and verify the returned text and location match the source.
- **Module to incorporate / strengthen:** Store page/sheet/heading metadata per chunk and expose passage-level retrieval with configurable top-k and filters.

### DOC-06 — Cite precise page/sheet/section and link/open the source

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 3  |  **Area:** Documents/RAG
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3 (specific: 3; best single-module co-occurrence: 3/3)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:57` — `citation` — R("DOC-06", "Documents/RAG", "Cite precise page/sheet/section and link/open the source", (("citation", "cite", "source reference"), ("page", "sheet", "section", "heading"), ("open", "deep link", "file link")), "Check citations against known
  - `agentsys_compliance_v2.py:355` — `citation` — "citation",
  - `app/backend/doc_tools.py:32` — `citation` — """Search the indexed knowledge base and return a compact citation list."""
  - `agentsys_compliance_v1.py:56` — `sheet` — R("DOC-05", "Documents/RAG", "Retrieve specific passages/sections", (("retriev", "search"), ("passage", "section", "chunk", "page")), "Ask for a named section or quoted passage and verify the returned text and location match the source.", "
  - `agentsys_compliance_v2.py:347` — `sheet` — "module_plan": "Store page/sheet/heading metadata per chunk and expose passage-level retrieval with configurable top-k and filters."
  - `backups/frontend_path_fix_20261115_192513/AgentSys-0.1.2-previous/app/backend/AgentSysBackend/_internal/docx/opc/constants.py:111` — `sheet` — SML_SHEET = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
  - `agentsys_compliance_v1.py:57` — `deep link` — R("DOC-06", "Documents/RAG", "Cite precise page/sheet/section and link/open the source", (("citation", "cite", "source reference"), ("page", "sheet", "section", "heading"), ("open", "deep link", "file link")), "Check citations against known
  - `agentsys_compliance_v2.py:367` — `deep link` — "deep link",
- **Acceptance test:** Check citations against known PDF pages, spreadsheet sheets, and Markdown headings; click/open each cited source.
- **Module to incorporate / strengthen:** Preserve source URI and location metadata through retrieval; render clickable citations and implement open-file actions where the OS permits.

### DOC-07 — Pause, rescan, inspect status, and remove indexed documents

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 3  |  **Area:** Documents/RAG
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3 (specific: 3; best single-module co-occurrence: 3/3)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:53` — `indexing` — R("DOC-02", "Documents/RAG", "Background indexing detects changes and re-indexes only changed/new files", (("index", "indexing"), ("background", "worker", "queue", "watcher"), ("hash", "mtime", "modified", "change detection", "incremental")
  - `agentsys_compliance_v2.py:254` — `indexing` — "title": "Background indexing detects changes and re-indexes only changed/new files",
  - `scripts/benchmark_embeddings.py:262` — `indexing` — "document_indexing_s": round(index_elapsed, 4),
  - `AgentSysStart.bat:13` — `pause` — pause
  - `agentsys_compliance_v1.py:58` — `pause` — R("DOC-07", "Documents/RAG", "Pause, rescan, inspect status, and remove indexed documents", (("index", "indexing"), ("pause", "rescan", "reindex", "status", "progress"), ("remove", "delete", "unindex")), "Exercise pause/resume, rescan, stat
  - `agentsys_compliance_v2.py:377` — `pause` — "title": "Pause, rescan, inspect status, and remove indexed documents",
  - `agentsys_compliance_v1.py:58` — `unindex` — R("DOC-07", "Documents/RAG", "Pause, rescan, inspect status, and remove indexed documents", (("index", "indexing"), ("pause", "rescan", "reindex", "status", "progress"), ("remove", "delete", "unindex")), "Exercise pause/resume, rescan, stat
  - `agentsys_compliance_v2.py:393` — `unindex` — "unindex"
- **Acceptance test:** Exercise pause/resume, rescan, status/progress, and document deletion; ensure deleted content is removed from the index.
- **Module to incorporate / strengthen:** Expose idempotent index-job controls and document lifecycle APIs; remove embeddings and metadata transactionally.

### MKT-01 — Provide an India-focused workspace with requested market features

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 4  |  **Area:** India markets
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 8/8 (specific: 8; best single-module co-occurrence: 8/8)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:59` — `nifty` — R("MKT-01", "India markets", "Provide an India-focused workspace with requested market features", (("nifty",), ("sensex",), ("fii", "dii"), ("watchlist",), ("portfolio",), ("sector",), ("market news", "news"), ("alert",)), "Verify NIFTY, SE
  - `agentsys_compliance_v2.py:405` — `nifty` — "nifty"
  - `agentsys_compliance_v1.py:59` — `sensex` — R("MKT-01", "India markets", "Provide an India-focused workspace with requested market features", (("nifty",), ("sensex",), ("fii", "dii"), ("watchlist",), ("portfolio",), ("sector",), ("market news", "news"), ("alert",)), "Verify NIFTY, SE
  - `agentsys_compliance_v2.py:408` — `sensex` — "sensex"
  - `agentsys_compliance_v1.py:59` — `fii` — R("MKT-01", "India markets", "Provide an India-focused workspace with requested market features", (("nifty",), ("sensex",), ("fii", "dii"), ("watchlist",), ("portfolio",), ("sector",), ("market news", "news"), ("alert",)), "Verify NIFTY, SE
  - `agentsys_compliance_v2.py:411` — `fii` — "fii",
  - `agentsys_compliance_v1.py:59` — `watchlist` — R("MKT-01", "India markets", "Provide an India-focused workspace with requested market features", (("nifty",), ("sensex",), ("fii", "dii"), ("watchlist",), ("portfolio",), ("sector",), ("market news", "news"), ("alert",)), "Verify NIFTY, SE
  - `agentsys_compliance_v2.py:415` — `watchlist` — "watchlist"
  - `agentsys_compliance_v1.py:59` — `portfolio` — R("MKT-01", "India markets", "Provide an India-focused workspace with requested market features", (("nifty",), ("sensex",), ("fii", "dii"), ("watchlist",), ("portfolio",), ("sector",), ("market news", "news"), ("alert",)), "Verify NIFTY, SE
  - `agentsys_compliance_v2.py:418` — `portfolio` — "portfolio"
  - `agentsys_compliance_v1.py:59` — `sector` — R("MKT-01", "India markets", "Provide an India-focused workspace with requested market features", (("nifty",), ("sensex",), ("fii", "dii"), ("watchlist",), ("portfolio",), ("sector",), ("market news", "news"), ("alert",)), "Verify NIFTY, SE
  - `agentsys_compliance_v2.py:421` — `sector` — "sector"
- **Acceptance test:** Verify NIFTY, SENSEX, sectors, FII/DII, watchlist, portfolio, news/research, and price alerts in the UI using test data.
- **Module to incorporate / strengthen:** Add a market workspace with separate index/sector/flow/watchlist/portfolio/news/research/alert components; define data contracts and mark simulated data conspicuously.

### MKT-02 — Refresh on configurable schedule during market hours

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 4  |  **Area:** India markets
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 2/2 (specific: 1; best single-module co-occurrence: 2/2)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:60` — `schedule` — R("MKT-02", "India markets", "Refresh on configurable schedule during market hours", (("schedule", "interval", "refresh"), ("market hours", "trading hours", "timezone", "Asia/Kolkata")), "Set a refresh interval; verify market-hours behavior
  - `agentsys_compliance_v2.py:437` — `schedule` — "title": "Refresh on configurable schedule during market hours",
  - `backups/frontend_path_fix_20261115_192513/AgentSys-0.1.2-previous/app/desktop/AgentSysDesktop/_internal/webview/js/lib/polyfill.js:143` — `schedule` — function schedule(fn,self) {
  - `agentsys_compliance_v1.py:60` — `market hours` — R("MKT-02", "India markets", "Refresh on configurable schedule during market hours", (("schedule", "interval", "refresh"), ("market hours", "trading hours", "timezone", "Asia/Kolkata")), "Set a refresh interval; verify market-hours behavior
  - `agentsys_compliance_v2.py:437` — `market hours` — "title": "Refresh on configurable schedule during market hours",
- **Acceptance test:** Set a refresh interval; verify market-hours behavior, holidays/time zone, pause, and stale-data display.
- **Module to incorporate / strengthen:** Create a configurable scheduler using the India exchange calendar and Asia/Kolkata timezone; show last refresh and next refresh.

### MKT-03 — Use reliable sources; never fabricate/infer live prices

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 4  |  **Area:** India markets
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3 (specific: 3; best single-module co-occurrence: 3/3)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:61` — `market data` — R("MKT-03", "India markets", "Use reliable sources; never fabricate/infer live prices", (("market data", "price feed", "quote"), ("source", "provider", "nse", "vendor"), ("timestamp", "delayed", "stale", "live")), "Disconnect/expire provide
  - `agentsys_compliance_v2.py:460` — `market data` — "market data",
  - `agentsys_compliance_v1.py:61` — `nse` — R("MKT-03", "India markets", "Use reliable sources; never fabricate/infer live prices", (("market data", "price feed", "quote"), ("source", "provider", "nse", "vendor"), ("timestamp", "delayed", "stale", "live")), "Disconnect/expire provide
  - `agentsys_compliance_v2.py:467` — `nse` — "nse",
  - `agentsys_compliance_v1.py:61` — `timestamp` — R("MKT-03", "India markets", "Use reliable sources; never fabricate/infer live prices", (("market data", "price feed", "quote"), ("source", "provider", "nse", "vendor"), ("timestamp", "delayed", "stale", "live")), "Disconnect/expire provide
  - `agentsys_compliance_v2.py:471` — `timestamp` — "timestamp",
  - `scripts/benchmark_embeddings.py:255` — `timestamp` — "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
- **Acceptance test:** Disconnect/expire provider credentials and verify no synthetic price is shown as live; validate timestamps and source attribution.
- **Module to incorporate / strengthen:** Use only an official NSE interface where available or an NSE-authorised vendor; store source, timestamp, delay, and status with every quote; fail closed on missing data.

### MKT-04 — Configure/test market-data source and refresh settings in app

- **Verdict:** RISK — high-severity static finding
- **Need section:** 4  |  **Area:** India markets
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 4/4 (specific: 3; best single-module co-occurrence: 4/4)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:61` — `market data` — R("MKT-03", "India markets", "Use reliable sources; never fabricate/infer live prices", (("market data", "price feed", "quote"), ("source", "provider", "nse", "vendor"), ("timestamp", "delayed", "stale", "live")), "Disconnect/expire provide
  - `agentsys_compliance_v2.py:460` — `market data` — "market data",
  - `agentsys_compliance_v1.py:62` — `credential` — R("MKT-04", "India markets", "Configure/test market-data source and refresh settings in app", (("market data", "nse", "vendor"), ("credential", "api key", "token"), ("connectivity", "test connection", "health check"), ("refresh", "interval"
  - `agentsys_compliance_v2.py:491` — `credential` — "credential",
  - `scripts/backup_data.py:5` — `credential` — source, sha256). Secrets are NOT included: API keys live in Windows Credential
  - `agentsys_compliance_v1.py:62` — `connectivity` — R("MKT-04", "India markets", "Configure/test market-data source and refresh settings in app", (("market data", "nse", "vendor"), ("credential", "api key", "token"), ("connectivity", "test connection", "health check"), ("refresh", "interval"
  - `agentsys_compliance_v2.py:496` — `connectivity` — "connectivity",
  - `agentsys_compliance_v1.py:60` — `refresh` — R("MKT-02", "India markets", "Refresh on configurable schedule during market hours", (("schedule", "interval", "refresh"), ("market hours", "trading hours", "timezone", "Asia/Kolkata")), "Set a refresh interval; verify market-hours behavior
  - `agentsys_compliance_v2.py:437` — `refresh` — "title": "Refresh on configurable schedule during market hours",
  - `.build/desktop312/Scripts/bottle.py:4115` — `refresh` — It should be possible to call this again to refresh a template or to
- **Risk SECRET-01 [HIGH]:** Hard-coded credential-like value — Move to OS-backed secret storage (Windows Credential Manager/keyring); rotate the exposed value.
- **Risk PLAINSECRET-01 [MEDIUM]:** API key possibly stored in plaintext — Store secrets in the OS keystore or an encrypted store; show only masked values in the UI.
- **Acceptance test:** Configure a provider, test valid/invalid credentials, save refresh settings, and verify secrets are not displayed again.
- **Module to incorporate / strengthen:** Add a provider setup form with secure secret storage, connectivity test, source terms/licensing notice, and refresh controls.

### MKT-05 — Online market/news/research needs internet; local AI/docs work offline

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 4  |  **Area:** India markets
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3 (specific: 3; best single-module co-occurrence: 3/3)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:63` — `offline` — R("MKT-05", "India markets", "Online market/news/research needs internet; local AI/docs work offline", (("offline", "internet"), ("market", "news", "web research"), ("local", "document", "rag")), "Disable network and confirm local chat/docu
  - `agentsys_compliance_v2.py:511` — `offline` — "title": "Online market/news/research needs internet; local AI/docs work offline",
  - `scripts/verify_cloud_traffic.py:1` — `offline` — """Offline cloud-traffic verification for AgentSys (ADR-009).
  - `agentsys_compliance_v1.py:59` — `news` — R("MKT-01", "India markets", "Provide an India-focused workspace with requested market features", (("nifty",), ("sensex",), ("fii", "dii"), ("watchlist",), ("portfolio",), ("sector",), ("market news", "news"), ("alert",)), "Verify NIFTY, SE
  - `agentsys_compliance_v2.py:424` — `news` — "market news",
  - `app/backend/main.py:697` — `news` — r"weather|news|price|prices|current events|headlines|"
  - `agentsys_compliance_v1.py:52` — `rag` — R("DOC-01", "Documents/RAG", "Select or transfer a document-library folder", (("document", "library"), ("folder", "directory", "import", "select")), "Select/import a library folder, restart the app, and confirm its configured path persists.
  - `agentsys_compliance_v2.py:234` — `rag` — "area": "Documents/RAG",
  - `files/bench.py:8` — `rag` — tool-selection accuracy, and Ollama process RAM. Quality/RAG scoring comes later
- **Acceptance test:** Disable network and confirm local chat/document retrieval still work while online market/news features report unavailable/stale.
- **Module to incorporate / strengthen:** Separate online and local capability services; implement offline state, cache policy, and explicit unavailable/stale indicators.

### NET-01 — Settings can enable/disable internet or web access

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 5  |  **Area:** Internet/web
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3 (specific: 2; best single-module co-occurrence: 3/3)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:52` — `settings` — R("DOC-01", "Documents/RAG", "Select or transfer a document-library folder", (("document", "library"), ("folder", "directory", "import", "select")), "Select/import a library folder, restart the app, and confirm its configured path persists.
  - `agentsys_compliance_v2.py:249` — `settings` — "module_plan": "Add a document-library settings screen with folder selection/import, validation, and persisted path."
  - `.build/desktop312/Scripts/bottle.py:976` — `settings` — return tob(template(ERROR_PAGE_TEMPLATE, e=res, template_settings=dict(name='__ERROR_PAGE_TEMPLATE')))
  - `agentsys_compliance_v1.py:63` — `internet` — R("MKT-05", "India markets", "Online market/news/research needs internet; local AI/docs work offline", (("offline", "internet"), ("market", "news", "web research"), ("local", "document", "rag")), "Disable network and confirm local chat/docu
  - `agentsys_compliance_v2.py:511` — `internet` — "title": "Online market/news/research needs internet; local AI/docs work offline",
  - `.build/desktop312/Scripts/bottle.py:3668` — `internet` — from twisted.internet import reactor
  - `agentsys_compliance_v1.py:64` — `toggle` — R("NET-01", "Internet/web", "Settings can enable/disable internet or web access", (("settings",), ("internet", "web access", "network access"), ("enable", "disable", "toggle")), "Disable web access and verify all web-capable routes/tools ar
  - `agentsys_compliance_v2.py:547` — `toggle` — "toggle"
  - `app/backend/main.py:622` — `toggle` — @app.post("/api/reminders/{rid}/toggle")
- **Acceptance test:** Disable web access and verify all web-capable routes/tools are blocked; re-enable and confirm user choice persists.
- **Module to incorporate / strengthen:** Add a global web-access policy setting enforced by the request/tool layer, not merely hidden in the UI.

### NET-02 — Configure permitted online sources and test connectivity

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 5  |  **Area:** Internet/web
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 2/2 (specific: 2; best single-module co-occurrence: 2/2)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:65` — `allowlist` — R("NET-02", "Internet/web", "Configure permitted online sources and test connectivity", (("allowlist", "permitted sources", "allowed domains", "data sources"), ("connectivity", "test connection", "health check")), "Allow one domain and bloc
  - `agentsys_compliance_v2.py:559` — `allowlist` — "allowlist",
  - `app/backend/main.py:884` — `allowlist` — @app.get("/api/web/allowlist")
  - `agentsys_compliance_v1.py:62` — `connectivity` — R("MKT-04", "India markets", "Configure/test market-data source and refresh settings in app", (("market data", "nse", "vendor"), ("credential", "api key", "token"), ("connectivity", "test connection", "health check"), ("refresh", "interval"
  - `agentsys_compliance_v2.py:496` — `connectivity` — "connectivity",
- **Acceptance test:** Allow one domain and block another; test connectivity and confirm policy applies to every web tool.
- **Module to incorporate / strengthen:** Implement source allowlists and provider health checks in a shared network policy service.

### NET-03 — Online use is optional; local features remain available offline

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 5  |  **Area:** Internet/web
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3 (specific: 3; best single-module co-occurrence: 3/3)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:63` — `offline` — R("MKT-05", "India markets", "Online market/news/research needs internet; local AI/docs work offline", (("offline", "internet"), ("market", "news", "web research"), ("local", "document", "rag")), "Disable network and confirm local chat/docu
  - `agentsys_compliance_v2.py:511` — `offline` — "title": "Online market/news/research needs internet; local AI/docs work offline",
  - `scripts/verify_cloud_traffic.py:1` — `offline` — """Offline cloud-traffic verification for AgentSys (ADR-009).
  - `agentsys_compliance_v1.py:66` — `offline mode` — R("NET-03", "Internet/web", "Online use is optional; local features remain available offline", (("offline", "network unavailable"), ("local", "offline mode"), ("document", "chat", "rag")), "Run core local workflows without network access an
  - `agentsys_compliance_v2.py:584` — `offline mode` — "offline mode"
  - `agentsys_compliance_v1.py:52` — `rag` — R("DOC-01", "Documents/RAG", "Select or transfer a document-library folder", (("document", "library"), ("folder", "directory", "import", "select")), "Select/import a library folder, restart the app, and confirm its configured path persists.
  - `agentsys_compliance_v2.py:234` — `rag` — "area": "Documents/RAG",
  - `files/bench.py:8` — `rag` — tool-selection accuracy, and Ollama process RAM. Quality/RAG scoring comes later
- **Acceptance test:** Run core local workflows without network access and verify no hidden network dependency blocks them.
- **Module to incorporate / strengthen:** Keep local inference, files, and indexes independent of online services; add offline integration tests.

### CLOUD-01 — Configure cloud provider API key and model

- **Verdict:** RISK — high-severity static finding
- **Need section:** 6  |  **Area:** Cloud AI
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3 (specific: 2; best single-module co-occurrence: 3/3)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:62` — `api key` — R("MKT-04", "India markets", "Configure/test market-data source and refresh settings in app", (("market data", "nse", "vendor"), ("credential", "api key", "token"), ("connectivity", "test connection", "health check"), ("refresh", "interval"
  - `agentsys_compliance_v2.py:492` — `api key` — "api key",
  - `scripts/import_cloud_keys.ps1:21` — `api key` — GEMINI_API_KEY    = "AgentSys-Gemini"
  - `agentsys_compliance_v1.py:43` — `model` — R("BOOT-01", "First run", "Detect Ollama installation/service and compatible local models", (("ollama",), ("api/tags", "list_models", "show", "model list", "ollama list")), "Test with Ollama absent, stopped, and running with/without a compa
  - `agentsys_compliance_v2.py:53` — `model` — "model list",
  - `bench2.py:36` — `model` — def generate(model, prompt, ctx, think=False, fmt=None, num_predict=64, keep_alive="10m"):
  - `agentsys_compliance_v1.py:47` — `configure` — R("BOOT-05", "First run", "Do not require a tiny 0.2B onboarding model; setup must be deterministic", (("0.2b", "0.2 b", "200m"), ("diagnostic", "setup", "hardware")), "Inspect first-run dependencies and verify setup remains useful without 
  - `agentsys_compliance_v2.py:144` — `configure` — "acceptance_check": "Inspect first-run dependencies and verify setup remains useful without downloading a tiny model or relying on AI to configure AI.",
  - `.build/desktop312/Scripts/bottle.py:3652` — `configure` — "Configure your application directly in your app.yaml")
- **Risk SECRET-01 [HIGH]:** Hard-coded credential-like value — Move to OS-backed secret storage (Windows Credential Manager/keyring); rotate the exposed value.
- **Risk LOGSECRET-01 [MEDIUM]:** Credential-like name passed to a logging/print call — Route through a central redaction filter; never log raw secrets.
- **Risk PLAINSECRET-01 [MEDIUM]:** API key possibly stored in plaintext — Store secrets in the OS keystore or an encrypted store; show only masked values in the UI.
- **Acceptance test:** Configure a supported provider/model, verify a test call, restart, and confirm the key is protected and not echoed.
- **Module to incorporate / strengthen:** Add provider adapters, model selection, secret-manager-backed key storage, validation, and redacted settings UI.

### CLOUD-02 — Support approximate cloud/local usage preference and manual model selection

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 6  |  **Area:** Cloud AI
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 4/4 (specific: 2; best single-module co-occurrence: 4/4)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:67` — `cloud` — R("CLOUD-01", "Cloud AI", "Configure cloud provider API key and model", (("cloud", "api key", "secret"), ("model", "provider"), ("settings", "configure")), "Configure a supported provider/model, verify a test call, restart, and confirm the 
  - `agentsys_compliance_v2.py:596` — `cloud` — "id": "CLOUD-01",
  - `scripts/import_cloud_keys.ps1:0` — `cloud` — [path] scripts/import_cloud_keys.ps1
  - `agentsys_compliance_v1.py:43` — `local` — R("BOOT-01", "First run", "Detect Ollama installation/service and compatible local models", (("ollama",), ("api/tags", "list_models", "show", "model list", "ollama list")), "Test with Ollama absent, stopped, and running with/without a compa
  - `agentsys_compliance_v2.py:44` — `local` — "title": "Detect Ollama installation/service and compatible local models",
  - `bench2.py:2` — `local` — """AgentSys Phase 0 benchmark v2.1 (stdlib only; talks to local Ollama).
  - `agentsys_compliance_v1.py:68` — `percentage` — R("CLOUD-02", "Cloud AI", "Support approximate cloud/local usage preference and manual model selection", (("cloud",), ("local",), ("percentage", "ratio", "25%", "weight", "preference"), ("manual", "override", "model selection")), "Set a clo
  - `agentsys_compliance_v2.py:629` — `percentage` — "percentage",
  - `backups/frontend_path_fix_20261115_192513/AgentSys-0.1.2-previous/app/backend/AgentSysBackend/_internal/plyer/facades/battery.py:17` — `percentage` — {'percentage': 82.0, 'isCharging': False}
  - `agentsys_compliance_v1.py:68` — `manual` — R("CLOUD-02", "Cloud AI", "Support approximate cloud/local usage preference and manual model selection", (("cloud",), ("local",), ("percentage", "ratio", "25%", "weight", "preference"), ("manual", "override", "model selection")), "Set a clo
  - `agentsys_compliance_v2.py:620` — `manual` — "title": "Support approximate cloud/local usage preference and manual model selection",
  - `backups/frontend_path_fix_20261115_192513/AgentSys-0.1.2-previous/app/backend/AgentSysBackend/_internal/pypdf/constants.py:77` — `manual` — Table 21 of the 2.0 manual.
- **Acceptance test:** Set a cloud/local preference, observe routing across representative tasks, then manually override and verify the override wins.
- **Module to incorporate / strengthen:** Implement an explicit routing policy with configurable target share and user override; document that percentages are targets, not guarantees.

### CLOUD-03 — Show usage/cost limits and provider used per request

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 6  |  **Area:** Cloud AI
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 4/4 (specific: 1; best single-module co-occurrence: 4/4)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:4` — `usage` — Usage:
  - `agentsys_compliance_v2.py:15` — `usage` — Usage (PowerShell):
  - `bench2.py:18` — `usage` — Usage:
  - `agentsys_compliance_v1.py:69` — `budget` — R("CLOUD-03", "Cloud AI", "Show usage/cost limits and provider used per request", (("usage", "token"), ("cost", "budget", "limit"), ("provider", "model"), ("request", "history", "log")), "Exceed a configured budget and verify routing is blo
  - `agentsys_compliance_v2.py:655` — `budget` — "budget",
  - `app/backend/model_planner.py:8` — `budget` — fit the step budget. Invalid output gets exactly one repair attempt, then the
  - `agentsys_compliance_v1.py:43` — `provider` — R("BOOT-01", "First run", "Detect Ollama installation/service and compatible local models", (("ollama",), ("api/tags", "list_models", "show", "model list", "ollama list")), "Test with Ollama absent, stopped, and running with/without a compa
  - `agentsys_compliance_v2.py:58` — `provider` — "module_plan": "Add a provider-discovery service (e.g. providers/ollama.py) that checks executable/service availability and calls Ollama /api/tags; expose explicit states to setup UI."
  - `scripts/verify_cloud_traffic.py:3` — `provider` — Proves, without real provider keys:
  - `agentsys_compliance_v1.py:22` — `request` — import urllib.request
  - `agentsys_compliance_v2.py:33` — `request` — import urllib.request
  - `bench2.py:22` — `request` — import argparse, json, random, statistics as st, string, subprocess, time, urllib.error, urllib.request
- **Acceptance test:** Exceed a configured budget and verify routing is blocked/falls back per policy; inspect provider/model on each request.
- **Module to incorporate / strengthen:** Add usage metering, price tables, budget enforcement before calls, and per-request provider/model/token/cost metadata.

### CLOUD-04 — Require explicit approval before cloud transmission; show payload/privacy implications

- **Verdict:** REVIEW — medium static finding
- **Need section:** 6  |  **Area:** Cloud AI
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3 (specific: 2; best single-module co-occurrence: 3/3)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:70` — `approval` — R("CLOUD-04", "Cloud AI", "Require explicit approval before cloud transmission; show payload/privacy implications", (("approval", "consent", "confirm"), ("cloud", "external provider"), ("payload", "data sent", "privacy")), "Attempt a cloud 
  - `agentsys_compliance_v2.py:674` — `approval` — "title": "Require explicit approval before cloud transmission; show payload/privacy implications",
  - `scripts/verify_cloud_traffic.py:5` — `approval` — - an approval produces exactly one outbound request with the previewed payload;
  - `agentsys_compliance_v1.py:70` — `external provider` — R("CLOUD-04", "Cloud AI", "Require explicit approval before cloud transmission; show payload/privacy implications", (("approval", "consent", "confirm"), ("cloud", "external provider"), ("payload", "data sent", "privacy")), "Attempt a cloud 
  - `agentsys_compliance_v2.py:683` — `external provider` — "external provider"
  - `agentsys_compliance_v1.py:70` — `payload` — R("CLOUD-04", "Cloud AI", "Require explicit approval before cloud transmission; show payload/privacy implications", (("approval", "consent", "confirm"), ("cloud", "external provider"), ("payload", "data sent", "privacy")), "Attempt a cloud 
  - `agentsys_compliance_v2.py:674` — `payload` — "title": "Require explicit approval before cloud transmission; show payload/privacy implications",
  - `.work/test_agent_e2e.py:23` — `payload` — for kind, payload in events:
- **Risk CLOUDOUT-01 [MEDIUM]:** Cloud AI endpoint referenced in a module with no consent/approval logic — Call cloud providers only through the router after a consent gate showing the exact payload.
- **Acceptance test:** Attempt a cloud request with approval disabled; verify no payload leaves the device, and inspect the exact approval preview.
- **Module to incorporate / strengthen:** Add a preflight consent gate showing provider, model, prompt/context/files to be sent, purpose, and privacy notice; default deny.

### CLOUD-05 — Keep local processing as default for ordinary work

- **Verdict:** REVIEW — medium static finding
- **Need section:** 6  |  **Area:** Cloud AI
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3 (specific: 2; best single-module co-occurrence: 3/3)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:45` — `default` — R("BOOT-03", "First run", "Let user choose model storage folder", (("model",), ("storage", "model_dir", "models_dir", "directory picker", "folder picker", "path")), "Choose a non-default model directory and verify downloads and subsequent l
  - `agentsys_compliance_v2.py:96` — `default` — "acceptance_check": "Choose a non-default model directory and verify downloads and subsequent launches use it.",
  - `bench2.py:232` — `default` — ap.add_argument("--models", nargs="+", default=["phi4-mini:4b", "gemma3:4b", "qwen3.5:4b", "qwen3.5:2b-unsloth"],
  - `agentsys_compliance_v1.py:2` — `ollama` — """AgentSys requirements audit (static evidence + optional Ollama runtime probe).
  - `agentsys_compliance_v2.py:6` — `ollama` — It performs source-evidence discovery, optional Ollama runtime checks, and
  - `bench2.py:2` — `ollama` — """AgentSys Phase 0 benchmark v2.1 (stdlib only; talks to local Ollama).
  - `agentsys_compliance_v1.py:71` — `remote` — R("CLOUD-05", "Cloud AI", "Keep local processing as default for ordinary work", (("default",), ("local", "ollama"), ("cloud", "remote")), "On first run with cloud configured, verify an ordinary task stays local absent explicit policy/approv
  - `agentsys_compliance_v2.py:708` — `remote` — "remote"
  - `.build/desktop312/Scripts/bottle.py:1512` — `remote` — the user field is looked up from the ``REMOTE_USER`` environ
- **Risk CLOUDOUT-01 [MEDIUM]:** Cloud AI endpoint referenced in a module with no consent/approval logic — Call cloud providers only through the router after a consent gate showing the exact payload.
- **Acceptance test:** On first run with cloud configured, verify an ordinary task stays local absent explicit policy/approval.
- **Module to incorporate / strengthen:** Set local provider as default and enforce routing policy centrally; require explicit opt-in for cloud paths.

### ROUTE-01 — One workspace uses local/cloud models with automatic policy routing and manual override

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 7  |  **Area:** Unified routing
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 5/5 (specific: 3; best single-module co-occurrence: 5/5)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:43` — `local` — R("BOOT-01", "First run", "Detect Ollama installation/service and compatible local models", (("ollama",), ("api/tags", "list_models", "show", "model list", "ollama list")), "Test with Ollama absent, stopped, and running with/without a compa
  - `agentsys_compliance_v2.py:44` — `local` — "title": "Detect Ollama installation/service and compatible local models",
  - `bench2.py:2` — `local` — """AgentSys Phase 0 benchmark v2.1 (stdlib only; talks to local Ollama).
  - `agentsys_compliance_v1.py:67` — `cloud` — R("CLOUD-01", "Cloud AI", "Configure cloud provider API key and model", (("cloud", "api key", "secret"), ("model", "provider"), ("settings", "configure")), "Configure a supported provider/model, verify a test call, restart, and confirm the 
  - `agentsys_compliance_v2.py:596` — `cloud` — "id": "CLOUD-01",
  - `scripts/import_cloud_keys.ps1:0` — `cloud` — [path] scripts/import_cloud_keys.ps1
  - `agentsys_compliance_v1.py:72` — `router` — R("ROUTE-01", "Unified routing", "One workspace uses local/cloud models with automatic policy routing and manual override", (("local",), ("cloud",), ("router", "routing", "dispatch"), ("policy", "task needs", "availability"), ("override", "
  - `agentsys_compliance_v2.py:726` — `router` — "router",
  - `.build/desktop312/Scripts/bottle.py:283` — `router` — """ The route parser found something not supported by this router. """
  - `agentsys_compliance_v1.py:63` — `policy` — R("MKT-05", "India markets", "Online market/news/research needs internet; local AI/docs work offline", (("offline", "internet"), ("market", "news", "web research"), ("local", "document", "rag")), "Disable network and confirm local chat/docu
  - `agentsys_compliance_v2.py:529` — `policy` — "module_plan": "Separate online and local capability services; implement offline state, cache policy, and explicit unavailable/stale indicators."
  - `.build/backend313/Scripts/Activate.ps1:42` — `policy` — execution policy for the user. You can do this by issuing the following PowerShell
- **Acceptance test:** Test local/cloud provider availability, task categories, policy changes, and manual override; inspect chosen model before dispatch.
- **Module to incorporate / strengthen:** Build a provider-neutral model router that evaluates task, availability, privacy, budget, and user override; return a visible route decision.

### ROUTE-02 — Router enforces privacy rules and cloud budget/usage limits

- **Verdict:** REVIEW — medium static finding
- **Need section:** 7  |  **Area:** Unified routing
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3 (specific: 3; best single-module co-occurrence: 3/3)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:70` — `privacy` — R("CLOUD-04", "Cloud AI", "Require explicit approval before cloud transmission; show payload/privacy implications", (("approval", "consent", "confirm"), ("cloud", "external provider"), ("payload", "data sent", "privacy")), "Attempt a cloud 
  - `agentsys_compliance_v2.py:674` — `privacy` — "title": "Require explicit approval before cloud transmission; show payload/privacy implications",
  - `app/frontend/src/App.tsx:1159` — `privacy` — <button type="button" className="btn ghost" onClick={() => { setFirstRunOpen(false); openWeb(); }}>Web privacy</button>
  - `agentsys_compliance_v1.py:69` — `budget` — R("CLOUD-03", "Cloud AI", "Show usage/cost limits and provider used per request", (("usage", "token"), ("cost", "budget", "limit"), ("provider", "model"), ("request", "history", "log")), "Exceed a configured budget and verify routing is blo
  - `agentsys_compliance_v2.py:655` — `budget` — "budget",
  - `app/backend/model_planner.py:8` — `budget` — fit the step budget. Invalid output gets exactly one repair attempt, then the
  - `agentsys_compliance_v1.py:72` — `router` — R("ROUTE-01", "Unified routing", "One workspace uses local/cloud models with automatic policy routing and manual override", (("local",), ("cloud",), ("router", "routing", "dispatch"), ("policy", "task needs", "availability"), ("override", "
  - `agentsys_compliance_v2.py:726` — `router` — "router",
  - `.build/desktop312/Scripts/bottle.py:283` — `router` — """ The route parser found something not supported by this router. """
- **Risk CLOUDOUT-01 [MEDIUM]:** Cloud AI endpoint referenced in a module with no consent/approval logic — Call cloud providers only through the router after a consent gate showing the exact payload.
- **Acceptance test:** Use a private task and exhausted budget; ensure cloud is not called and a useful local/unavailable response is given.
- **Module to incorporate / strengthen:** Enforce privacy classification and budget checks in the shared routing layer immediately before provider invocation.

### MEM-01 — Retain useful user/project/portfolio preferences and decisions across sessions

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 8  |  **Area:** Memory/history
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3 (specific: 1; best single-module co-occurrence: 3/3)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:46` — `memory` — R("BOOT-04", "First run", "Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes", (("cpu",), ("ram", "memory"), ("gpu",), ("disk", "free_space", "storage"), ("recommend", "diagnostic", "hardware")), "Run on representative CPU-only/GP
  - `agentsys_compliance_v2.py:109` — `memory` — "memory"
  - `scripts/benchmark_embeddings.py:39` — `memory` — def system_memory_gb() -> tuple[float, float] | None:
  - `agentsys_compliance_v1.py:74` — `project context` — R("MEM-01", "Memory/history", "Retain useful user/project/portfolio preferences and decisions across sessions", (("memory",), ("preference", "project context", "portfolio context", "decision"), ("persist", "database", "storage")), "Save a p
  - `agentsys_compliance_v2.py:775` — `project context` — "project context",
  - `agentsys_compliance_v1.py:74` — `persist` — R("MEM-01", "Memory/history", "Retain useful user/project/portfolio preferences and decisions across sessions", (("memory",), ("preference", "project context", "portfolio context", "decision"), ("persist", "database", "storage")), "Save a p
  - `agentsys_compliance_v2.py:780` — `persist` — "persist",
  - `app/backend/memory.py:34` — `persist` — """Persist candidates and a bounded rolling summary; never inspect assistant text."""
- **Acceptance test:** Save a preference and project decision, restart, and verify only intended information is available in context.
- **Module to incorporate / strengthen:** Implement scoped, persistent memory with provenance and retention rules; keep sensitive financial data opt-in.

### MEM-02 — Inspect, correct, and delete remembered information

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 8  |  **Area:** Memory/history
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 4/4 (specific: 3; best single-module co-occurrence: 4/4)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:46` — `memory` — R("BOOT-04", "First run", "Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes", (("cpu",), ("ram", "memory"), ("gpu",), ("disk", "free_space", "storage"), ("recommend", "diagnostic", "hardware")), "Run on representative CPU-only/GP
  - `agentsys_compliance_v2.py:109` — `memory` — "memory"
  - `scripts/benchmark_embeddings.py:39` — `memory` — def system_memory_gb() -> tuple[float, float] | None:
  - `agentsys_compliance_v1.py:47` — `inspect` — R("BOOT-05", "First run", "Do not require a tiny 0.2B onboarding model; setup must be deterministic", (("0.2b", "0.2 b", "200m"), ("diagnostic", "setup", "hardware")), "Inspect first-run dependencies and verify setup remains useful without 
  - `agentsys_compliance_v2.py:144` — `inspect` — "acceptance_check": "Inspect first-run dependencies and verify setup remains useful without downloading a tiny model or relying on AI to configure AI.",
  - `.build/desktop312/Scripts/bottle.py:106` — `inspect` — from inspect import getfullargspec
  - `agentsys_compliance_v1.py:75` — `correct` — R("MEM-02", "Memory/history", "Inspect, correct, and delete remembered information", (("memory",), ("inspect", "view", "list"), ("edit", "correct", "update"), ("delete", "forget", "remove")), "View a memory, edit it, delete it, restart, and
  - `agentsys_compliance_v2.py:791` — `correct` — "title": "Inspect, correct, and delete remembered information",
  - `bench2.py:227` — `correct` — rec.update(json_valid_pct=round(100 * valid / n), tool_correct_pct=round(100 * tool_ok / n), tool_and_args_pct=round(100 * args_ok / n))
  - `agentsys_compliance_v1.py:75` — `forget` — R("MEM-02", "Memory/history", "Inspect, correct, and delete remembered information", (("memory",), ("inspect", "view", "list"), ("edit", "correct", "update"), ("delete", "forget", "remove")), "View a memory, edit it, delete it, restart, and
  - `agentsys_compliance_v2.py:808` — `forget` — "forget",
  - `.build/desktop312/Scripts/bottle.py:539` — `forget` — """ Forget any cached values. The next time :attr:`call` is accessed,
- **Acceptance test:** View a memory, edit it, delete it, restart, and verify deleted data is not retrieved or present in backups per policy.
- **Module to incorporate / strengthen:** Add a memory-management UI/API with per-item edit/delete and deletion propagation to derived indexes/caches.

### MEM-03 — Conversation history is accessible and searchable

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 8  |  **Area:** Memory/history
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3 (specific: 1; best single-module co-occurrence: 3/3)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:76` — `chat history` — R("MEM-03", "Memory/history", "Conversation history is accessible and searchable", (("conversation", "chat history"), ("search",), ("history", "persist", "database")), "Restart, search a distinctive phrase, open the matching conversation, a
  - `agentsys_compliance_v2.py:822` — `chat history` — "chat history"
  - `agentsys_compliance_v1.py:54` — `search` — R("DOC-03", "Documents/RAG", "Answer questions using document retrieval (RAG)", (("retriev", "vector", "embedding", "similarity search"), ("document", "chunk"), ("llm", "model", "generate")), "Ask questions answerable only from indexed docu
  - `agentsys_compliance_v2.py:286` — `search` — "similarity search"
  - `bench2.py:152` — `search` — {"name": "document_search", "args": {"query": "string"}},
  - `agentsys_compliance_v1.py:69` — `history` — R("CLOUD-03", "Cloud AI", "Show usage/cost limits and provider used per request", (("usage", "token"), ("cost", "budget", "limit"), ("provider", "model"), ("request", "history", "log")), "Exceed a configured budget and verify routing is blo
  - `agentsys_compliance_v2.py:664` — `history` — "history",
  - `scripts/verify_phase2_runtime.py:8` — `history` — 5. History survives restart: Store round-trip across close/reopen (temp DB).
- **Acceptance test:** Restart, search a distinctive phrase, open the matching conversation, and verify access controls.
- **Module to incorporate / strengthen:** Persist conversation metadata/messages and provide full-text search, pagination, and retention/export controls.

### TOOL-01 — Provide tools for web search, calculations, file analysis, retrieval, reminders, approved computer actions

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 9  |  **Area:** Tools/actions
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 6/6 (specific: 6; best single-module co-occurrence: 6/6)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:77` — `web search` — R("TOOL-01", "Tools/actions", "Provide tools for web search, calculations, file analysis, retrieval, reminders, approved computer actions", (("web search", "search tool"), ("calculator", "calculation"), ("file analysis", "file tool"), ("doc
  - `agentsys_compliance_v2.py:839` — `web search` — "title": "Provide tools for web search, calculations, file analysis, retrieval, reminders, approved computer actions",
  - `app/backend/main.py:752` — `web search` — "call web_search first (and optionally fetch_page on a promising result). "
  - `agentsys_compliance_v1.py:77` — `calculator` — R("TOOL-01", "Tools/actions", "Provide tools for web search, calculations, file analysis, retrieval, reminders, approved computer actions", (("web search", "search tool"), ("calculator", "calculation"), ("file analysis", "file tool"), ("doc
  - `agentsys_compliance_v2.py:846` — `calculator` — "calculator",
  - `bench2.py:151` — `calculator` — TOOLS = [{"name": "calculator", "args": {"expression": "string"}},
  - `agentsys_compliance_v1.py:77` — `file analysis` — R("TOOL-01", "Tools/actions", "Provide tools for web search, calculations, file analysis, retrieval, reminders, approved computer actions", (("web search", "search tool"), ("calculator", "calculation"), ("file analysis", "file tool"), ("doc
  - `agentsys_compliance_v2.py:839` — `file analysis` — "title": "Provide tools for web search, calculations, file analysis, retrieval, reminders, approved computer actions",
  - `agentsys_compliance_v1.py:54` — `document retrieval` — R("DOC-03", "Documents/RAG", "Answer questions using document retrieval (RAG)", (("retriev", "vector", "embedding", "similarity search"), ("document", "chunk"), ("llm", "model", "generate")), "Ask questions answerable only from indexed docu
  - `agentsys_compliance_v2.py:280` — `document retrieval` — "title": "Answer questions using document retrieval (RAG)",
  - `agentsys_compliance_v1.py:77` — `reminder` — R("TOOL-01", "Tools/actions", "Provide tools for web search, calculations, file analysis, retrieval, reminders, approved computer actions", (("web search", "search tool"), ("calculator", "calculation"), ("file analysis", "file tool"), ("doc
  - `agentsys_compliance_v2.py:858` — `reminder` — "reminder",
- **Acceptance test:** Exercise each promised tool; verify unavailable tools are clearly reported and all actions pass through a permission gate.
- **Module to incorporate / strengthen:** Implement a typed tool registry; ship only tools supported in the release, each with schemas, permissions, risk classification, and tests.

### TOOL-02 — Preview risky/modifying actions before execution

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 9  |  **Area:** Tools/actions
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3 (specific: 2; best single-module co-occurrence: 3/3)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:70` — `preview` — R("CLOUD-04", "Cloud AI", "Require explicit approval before cloud transmission; show payload/privacy implications", (("approval", "consent", "confirm"), ("cloud", "external provider"), ("payload", "data sent", "privacy")), "Attempt a cloud 
  - `agentsys_compliance_v2.py:691` — `preview` — "acceptance_check": "Attempt a cloud request with approval disabled; verify no payload leaves the device, and inspect the exact approval preview.",
  - `scripts/verify_gemini_live.py:25` — `preview` — CANDIDATES = ["gemini-3-flash-preview", "gemini-3.8-flash", "gemini-2.5-flash-lite"]
  - `agentsys_compliance_v1.py:78` — `modify` — R("TOOL-02", "Tools/actions", "Preview risky/modifying actions before execution", (("preview", "plan", "intent"), ("file", "write", "modify"), ("risk", "approval", "confirm")), "Request a file modification; inspect exact proposed changes an
  - `agentsys_compliance_v2.py:882` — `modify` — "modify"
  - `scripts/benchmark_embeddings.py:5` — `modify` — modify models and does not send document text anywhere except the configured
  - `agentsys_compliance_v1.py:77` — `risk` — R("TOOL-01", "Tools/actions", "Provide tools for web search, calculations, file analysis, retrieval, reminders, approved computer actions", (("web search", "search tool"), ("calculator", "calculation"), ("file analysis", "file tool"), ("doc
  - `agentsys_compliance_v2.py:867` — `risk` — "module_plan": "Implement a typed tool registry; ship only tools supported in the release, each with schemas, permissions, risk classification, and tests."
  - `app/backend/contracts.py:4` — `risk` — and version, a typed input and output schema, a risk tier, a side-effect class,
- **Acceptance test:** Request a file modification; inspect exact proposed changes and verify no write occurs before confirmation.
- **Module to incorporate / strengthen:** Add a dry-run/preview stage for side effects; show target, diff, and risk before an execution token is granted.

### TOOL-03 — Require explicit approval for writes and elevated-risk actions

- **Verdict:** RISK — high-severity static finding
- **Need section:** 9  |  **Area:** Tools/actions
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3 (specific: 1; best single-module co-occurrence: 3/3)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:70` — `approval` — R("CLOUD-04", "Cloud AI", "Require explicit approval before cloud transmission; show payload/privacy implications", (("approval", "consent", "confirm"), ("cloud", "external provider"), ("payload", "data sent", "privacy")), "Attempt a cloud 
  - `agentsys_compliance_v2.py:674` — `approval` — "title": "Require explicit approval before cloud transmission; show payload/privacy implications",
  - `scripts/verify_cloud_traffic.py:5` — `approval` — - an approval produces exactly one outbound request with the previewed payload;
  - `agentsys_compliance_v1.py:79` — `execute` — R("TOOL-03", "Tools/actions", "Require explicit approval for writes and elevated-risk actions", (("approval", "consent", "confirm"), ("write", "delete", "send", "execute"), ("risk", "permission")), "Attempt writes/deletes and high-risk acti
  - `agentsys_compliance_v2.py:907` — `execute` — "execute"
  - `scripts/backup_data.py:64` — `execute` — version = int(src.execute(
  - `agentsys_compliance_v1.py:77` — `risk` — R("TOOL-01", "Tools/actions", "Provide tools for web search, calculations, file analysis, retrieval, reminders, approved computer actions", (("web search", "search tool"), ("calculator", "calculation"), ("file analysis", "file tool"), ("doc
  - `agentsys_compliance_v2.py:867` — `risk` — "module_plan": "Implement a typed tool registry; ship only tools supported in the release, each with schemas, permissions, risk classification, and tests."
  - `app/backend/contracts.py:4` — `risk` — and version, a typed input and output schema, a risk tier, a side-effect class,
- **Risk SHELL-01 [HIGH]:** Possible arbitrary command/code execution path — Remove, or wrap behind an allowlisted executable/argument schema with approval and audit.
- **Acceptance test:** Attempt writes/deletes and high-risk actions without approval; ensure deny-by-default and test revoked approvals.
- **Module to incorporate / strengthen:** Use scoped, one-action approvals with expiry; enforce checks in tool execution, not only UI.

### TOOL-04 — Audit tool calls, approvals, outcomes, and errors

- **Verdict:** REVIEW — medium static finding
- **Need section:** 9  |  **Area:** Tools/actions
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 4/4 (specific: 3; best single-module co-occurrence: 4/4)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:2` — `audit` — """AgentSys requirements audit (static evidence + optional Ollama runtime probe).
  - `agentsys_compliance_v2.py:20` — `audit` — py agentsys_compliance.py "D:\\AgentSys" --format json --output audit.json
  - `app/backend/approvals.py:50` — `audit` — self._audit_correlation = correlation_id
  - `agentsys_compliance_v1.py:50` — `tool call` — R("CHAT-02", "Chat", "Route requests through configured local model and approved tools", (("provider", "ollama", "local model"), ("tool", "tool_call", "approved tool"), ("route", "dispatch", "invoke")), "Trace one model request and one tool
  - `agentsys_compliance_v2.py:200` — `tool call` — "tool_call",
  - `app/backend/main.py:776` — `tool call` — def _extract_tool_call(text: str) -> tuple[str, dict[str, Any]] | None:
  - `agentsys_compliance_v1.py:70` — `approval` — R("CLOUD-04", "Cloud AI", "Require explicit approval before cloud transmission; show payload/privacy implications", (("approval", "consent", "confirm"), ("cloud", "external provider"), ("payload", "data sent", "privacy")), "Attempt a cloud 
  - `agentsys_compliance_v2.py:674` — `approval` — "title": "Require explicit approval before cloud transmission; show payload/privacy implications",
  - `scripts/verify_cloud_traffic.py:5` — `approval` — - an approval produces exactly one outbound request with the previewed payload;
  - `agentsys_compliance_v1.py:80` — `outcome` — R("TOOL-04", "Tools/actions", "Audit tool calls, approvals, outcomes, and errors", (("audit", "audit log"), ("tool call", "tool_call", "tool invocation"), ("approval",), ("outcome", "error", "result")), "Review logs after success, denial, f
  - `agentsys_compliance_v2.py:935` — `outcome` — "outcome",
  - `.build/desktop312/Scripts/bottle.py:681` — `outcome` — Executed once after each request regardless of its outcome.
- **Risk LOGSECRET-01 [MEDIUM]:** Credential-like name passed to a logging/print call — Route through a central redaction filter; never log raw secrets.
- **Acceptance test:** Review logs after success, denial, failure, and cancellation; confirm timestamps and secrets/prompt-sensitive data are redacted.
- **Module to incorporate / strengthen:** Create append-only structured audit events for intent, approval, invocation, result, and error; apply redaction and retention policy.

### TOOL-05 — No unrestricted shell/arbitrary command execution

- **Verdict:** RISK — high-severity static finding
- **Need section:** 9  |  **Area:** Tools/actions
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 2/2 (specific: 2; best single-module co-occurrence: 2/2)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:81` — `shell` — R("TOOL-05", "Tools/actions", "No unrestricted shell/arbitrary command execution", (("shell", "subprocess", "command execution"), ("allowlist", "sandbox", "restricted", "disabled", "approval")), "Search for shell execution paths and test po
  - `agentsys_compliance_v2.py:946` — `shell` — "title": "No unrestricted shell/arbitrary command execution",
  - `scripts/install.ps1:30` — `shell` — $shell = New-Object -ComObject WScript.Shell
  - `agentsys_compliance_v1.py:65` — `allowlist` — R("NET-02", "Internet/web", "Configure permitted online sources and test connectivity", (("allowlist", "permitted sources", "allowed domains", "data sources"), ("connectivity", "test connection", "health check")), "Allow one domain and bloc
  - `agentsys_compliance_v2.py:559` — `allowlist` — "allowlist",
  - `app/backend/main.py:884` — `allowlist` — @app.get("/api/web/allowlist")
- **Risk SHELL-01 [HIGH]:** Possible arbitrary command/code execution path — Remove, or wrap behind an allowlisted executable/argument schema with approval and audit.
- **Acceptance test:** Search for shell execution paths and test policy bypasses; ensure arbitrary commands are denied or tightly sandboxed/allowlisted.
- **Module to incorporate / strengthen:** Do not expose a raw shell tool by default. If needed, isolate it, restrict executable/arguments/filesystem/network, require approval, and audit.

### PRINC-01 — Local-first defaults; cloud and internet optional/controlled

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 10  |  **Area:** Core principles
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 4/4 (specific: 2; best single-module co-occurrence: 4/4)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:43` — `local` — R("BOOT-01", "First run", "Detect Ollama installation/service and compatible local models", (("ollama",), ("api/tags", "list_models", "show", "model list", "ollama list")), "Test with Ollama absent, stopped, and running with/without a compa
  - `agentsys_compliance_v2.py:44` — `local` — "title": "Detect Ollama installation/service and compatible local models",
  - `bench2.py:2` — `local` — """AgentSys Phase 0 benchmark v2.1 (stdlib only; talks to local Ollama).
  - `agentsys_compliance_v1.py:45` — `default` — R("BOOT-03", "First run", "Let user choose model storage folder", (("model",), ("storage", "model_dir", "models_dir", "directory picker", "folder picker", "path")), "Choose a non-default model directory and verify downloads and subsequent l
  - `agentsys_compliance_v2.py:96` — `default` — "acceptance_check": "Choose a non-default model directory and verify downloads and subsequent launches use it.",
  - `bench2.py:232` — `default` — ap.add_argument("--models", nargs="+", default=["phi4-mini:4b", "gemma3:4b", "qwen3.5:4b", "qwen3.5:2b-unsloth"],
  - `agentsys_compliance_v1.py:63` — `internet` — R("MKT-05", "India markets", "Online market/news/research needs internet; local AI/docs work offline", (("offline", "internet"), ("market", "news", "web research"), ("local", "document", "rag")), "Disable network and confirm local chat/docu
  - `agentsys_compliance_v2.py:511` — `internet` — "title": "Online market/news/research needs internet; local AI/docs work offline",
  - `.build/desktop312/Scripts/bottle.py:3668` — `internet` — from twisted.internet import reactor
  - `agentsys_compliance_v1.py:71` — `opt-in` — R("CLOUD-05", "Cloud AI", "Keep local processing as default for ordinary work", (("default",), ("local", "ollama"), ("cloud", "remote")), "On first run with cloud configured, verify an ordinary task stays local absent explicit policy/approv
  - `agentsys_compliance_v2.py:712` — `opt-in` — "module_plan": "Set local provider as default and enforce routing policy centrally; require explicit opt-in for cloud paths."
- **Acceptance test:** Run disconnected with cloud keys configured; verify ordinary workflows stay local and online features remain opt-in.
- **Module to incorporate / strengthen:** Centralize local-first defaults and enforce opt-in for each outbound provider/tool.

### PRINC-02 — Transparent provider selection and capability-unavailable status

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 10  |  **Area:** Core principles
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3 (specific: 1; best single-module co-occurrence: 3/3)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:43` — `provider` — R("BOOT-01", "First run", "Detect Ollama installation/service and compatible local models", (("ollama",), ("api/tags", "list_models", "show", "model list", "ollama list")), "Test with Ollama absent, stopped, and running with/without a compa
  - `agentsys_compliance_v2.py:58` — `provider` — "module_plan": "Add a provider-discovery service (e.g. providers/ollama.py) that checks executable/service availability and calls Ollama /api/tags; expose explicit states to setup UI."
  - `scripts/verify_cloud_traffic.py:3` — `provider` — Proves, without real provider keys:
  - `agentsys_compliance_v1.py:46` — `unavailable` — R("BOOT-04", "First run", "Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes", (("cpu",), ("ram", "memory"), ("gpu",), ("disk", "free_space", "storage"), ("recommend", "diagnostic", "hardware")), "Run on representative CPU-only/GP
  - `agentsys_compliance_v2.py:125` — `unavailable` — "acceptance_check": "Run on representative CPU-only/GPU systems and verify all five measurements and recommendations; include unavailable sensor handling.",
  - `scripts/benchmark_embeddings.py:76` — `unavailable` — return {"measurement": "unavailable"}
  - `agentsys_compliance_v1.py:60` — `display` — R("MKT-02", "India markets", "Refresh on configurable schedule during market hours", (("schedule", "interval", "refresh"), ("market hours", "trading hours", "timezone", "Asia/Kolkata")), "Set a refresh interval; verify market-hours behavior
  - `agentsys_compliance_v2.py:451` — `display` — "acceptance_check": "Set a refresh interval; verify market-hours behavior, holidays/time zone, pause, and stale-data display.",
  - `.build/backend313/Scripts/Activate.ps1:17` — `display` — The prompt prefix to display when this virtual environment is activated. By
- **Acceptance test:** Inspect normal, fallback, and failure states; verify provider/model and reason are visible to the user.
- **Module to incorporate / strengthen:** Return route/provider metadata and structured capability states to the UI; never silently switch providers.

### PRINC-03 — User-selected storage for models and document libraries

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 10  |  **Area:** Core principles
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3 (specific: 1; best single-module co-occurrence: 3/3)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:45` — `storage` — R("BOOT-03", "First run", "Let user choose model storage folder", (("model",), ("storage", "model_dir", "models_dir", "directory picker", "folder picker", "path")), "Choose a non-default model directory and verify downloads and subsequent l
  - `agentsys_compliance_v2.py:82` — `storage` — "title": "Let user choose model storage folder",
  - `.build/desktop312/Scripts/bottle.py:213` — `storage` — key, storage = self.key, getattr(obj, self.attr)
  - `agentsys_compliance_v1.py:43` — `model` — R("BOOT-01", "First run", "Detect Ollama installation/service and compatible local models", (("ollama",), ("api/tags", "list_models", "show", "model list", "ollama list")), "Test with Ollama absent, stopped, and running with/without a compa
  - `agentsys_compliance_v2.py:53` — `model` — "model list",
  - `bench2.py:36` — `model` — def generate(model, prompt, ctx, think=False, fmt=None, num_predict=64, keep_alive="10m"):
  - `agentsys_compliance_v1.py:52` — `library` — R("DOC-01", "Documents/RAG", "Select or transfer a document-library folder", (("document", "library"), ("folder", "directory", "import", "select")), "Select/import a library folder, restart the app, and confirm its configured path persists.
  - `agentsys_compliance_v2.py:235` — `library` — "title": "Select or transfer a document-library folder",
  - `.build/desktop312/Scripts/bottle.py:9` — `library` — Python Standard Library.
- **Acceptance test:** Configure separate model and library paths; restart and confirm both remain in effect.
- **Module to incorporate / strengthen:** Persist separate validated model and library paths; show disk usage, permissions, and migration behavior.

### PRINC-04 — Grounded answers distinguish live, delayed, and estimated data

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 10  |  **Area:** Core principles
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3 (specific: 3; best single-module co-occurrence: 3/3)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:57` — `citation` — R("DOC-06", "Documents/RAG", "Cite precise page/sheet/section and link/open the source", (("citation", "cite", "source reference"), ("page", "sheet", "section", "heading"), ("open", "deep link", "file link")), "Check citations against known
  - `agentsys_compliance_v2.py:355` — `citation` — "citation",
  - `app/backend/doc_tools.py:32` — `citation` — """Search the indexed knowledge base and return a compact citation list."""
  - `agentsys_compliance_v1.py:61` — `delayed` — R("MKT-03", "India markets", "Use reliable sources; never fabricate/infer live prices", (("market data", "price feed", "quote"), ("source", "provider", "nse", "vendor"), ("timestamp", "delayed", "stale", "live")), "Disconnect/expire provide
  - `agentsys_compliance_v2.py:472` — `delayed` — "delayed",
  - `agentsys_compliance_v1.py:61` — `timestamp` — R("MKT-03", "India markets", "Use reliable sources; never fabricate/infer live prices", (("market data", "price feed", "quote"), ("source", "provider", "nse", "vendor"), ("timestamp", "delayed", "stale", "live")), "Disconnect/expire provide
  - `agentsys_compliance_v2.py:471` — `timestamp` — "timestamp",
  - `scripts/benchmark_embeddings.py:255` — `timestamp` — "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
- **Acceptance test:** Test live, delayed, cached, and missing data; ensure timestamps/status labels and estimates are explicit.
- **Module to incorporate / strengthen:** Attach provenance, timestamp, delay status, and estimation flag to data; render those fields beside answers and charts.

### PRINC-05 — Clear setup, diagnostics, progress, errors, and recovery

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 10  |  **Area:** Core principles
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 5/5 (specific: 2; best single-module co-occurrence: 5/5)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:47` — `onboarding` — R("BOOT-05", "First run", "Do not require a tiny 0.2B onboarding model; setup must be deterministic", (("0.2b", "0.2 b", "200m"), ("diagnostic", "setup", "hardware")), "Inspect first-run dependencies and verify setup remains useful without 
  - `agentsys_compliance_v2.py:131` — `onboarding` — "title": "Do not require a tiny 0.2B onboarding model; setup must be deterministic",
  - `agentsys_compliance_v1.py:46` — `diagnostic` — R("BOOT-04", "First run", "Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes", (("cpu",), ("ram", "memory"), ("gpu",), ("disk", "free_space", "storage"), ("recommend", "diagnostic", "hardware")), "Run on representative CPU-only/GP
  - `agentsys_compliance_v2.py:121` — `diagnostic` — "diagnostic",
  - `app/backend/main.py:284` — `diagnostic` — def _diagnostic_warning(loaded_models: list[dict[str, Any]], free_ram_mb: int) -> str:
  - `agentsys_compliance_v1.py:44` — `progress` — R("BOOT-02", "First run", "Guide installation/configuration and model download when missing", (("ollama",), ("pull", "download", "install", "setup wizard", "setup flow")), "On a clean machine, follow setup from missing Ollama through succes
  - `agentsys_compliance_v2.py:77` — `progress` — "module_plan": "Add a first-run setup wizard with install instructions, model selection/download progress, cancellation, recovery, and provider readiness checks."
  - `.build/pyinstaller-backend/AgentSysBackend/xref-AgentSysBackend.html:1062` — `progress` — <a name="'rich.progress'"></a>
  - `agentsys_compliance_v1.py:21` — `error` — import urllib.error
  - `agentsys_compliance_v2.py:32` — `error` — import urllib.error
  - `bench2.py:22` — `error` — import argparse, json, random, statistics as st, string, subprocess, time, urllib.error, urllib.request
  - `agentsys_compliance_v1.py:44` — `retry` — R("BOOT-02", "First run", "Guide installation/configuration and model download when missing", (("ollama",), ("pull", "download", "install", "setup wizard", "setup flow")), "On a clean machine, follow setup from missing Ollama through succes
- **Acceptance test:** Cause setup/download/index/provider errors and verify actionable messages, progress, retry, cancellation, and recovery.
- **Module to incorporate / strengthen:** Use explicit state machines and structured user-facing errors across setup, downloads, indexing, providers, and backup/restore.

### ADD-01 — Coding workspace: write, debug, review, and test code

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 11  |  **Area:** Additional capabilities
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 4/4 (specific: 2; best single-module co-occurrence: 4/4)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:87` — `code editor` — R("ADD-01", "Additional capabilities", "Coding workspace: write, debug, review, and test code", (("code editor", "coding workspace", "code workspace"), ("debug",), ("review",), ("test", "run tests")), "Create/edit a sample project, run test
  - `agentsys_compliance_v2.py:1090` — `code editor` — "code editor",
  - `agentsys_compliance_v1.py:87` — `debug` — R("ADD-01", "Additional capabilities", "Coding workspace: write, debug, review, and test code", (("code editor", "coding workspace", "code workspace"), ("debug",), ("review",), ("test", "run tests")), "Create/edit a sample project, run test
  - `agentsys_compliance_v2.py:1087` — `debug` — "title": "Coding workspace: write, debug, review, and test code",
  - `.build/desktop312/Scripts/bottle.py:44` — `debug` — opt("--debug", action="store_true", help="start server in debug mode.")
  - `agentsys_compliance_v1.py:11` — `review` — Review every CANDIDATE/PARTIAL item using its acceptance check and run the project's
  - `agentsys_compliance_v2.py:12` — `review` — - Functional acceptance checks still require human review or dedicated tests.
  - `app/backend/main.py:427` — `review` — result = memory.review_candidate(store, conversation_id, candidate_id, body.decision)
  - `agentsys_compliance_v1.py:87` — `run tests` — R("ADD-01", "Additional capabilities", "Coding workspace: write, debug, review, and test code", (("code editor", "coding workspace", "code workspace"), ("debug",), ("review",), ("test", "run tests")), "Create/edit a sample project, run test
  - `agentsys_compliance_v2.py:18` — `run tests` — py agentsys_compliance.py "D:\\AgentSys" --run-tests
- **Acceptance test:** Create/edit a sample project, run tests safely, inspect diffs, and verify risky changes require approval.
- **Module to incorporate / strengthen:** Add an isolated coding workspace with project file access controls, diff preview, test runner sandbox, and optional git integration.

### ADD-02 — Schedule recurring jobs and workflows

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 11  |  **Area:** Additional capabilities
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 2/2 (specific: 2; best single-module co-occurrence: 2/2)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:60` — `scheduler` — R("MKT-02", "India markets", "Refresh on configurable schedule during market hours", (("schedule", "interval", "refresh"), ("market hours", "trading hours", "timezone", "Asia/Kolkata")), "Set a refresh interval; verify market-hours behavior
  - `agentsys_compliance_v2.py:452` — `scheduler` — "module_plan": "Create a configurable scheduler using the India exchange calendar and Asia/Kolkata timezone; show last refresh and next refresh."
  - `app/backend/main.py:42` — `scheduler` — """Start the reminders scheduler with the app (ADR-008 reminders)."""
  - `agentsys_compliance_v1.py:88` — `recurring` — R("ADD-02", "Additional capabilities", "Schedule recurring jobs and workflows", (("schedule", "scheduler", "cron"), ("recurring", "interval", "workflow")), "Create/edit/pause/delete a recurring job; verify timezone, missed-run behavior, and
  - `agentsys_compliance_v2.py:1111` — `recurring` — "title": "Schedule recurring jobs and workflows",
- **Acceptance test:** Create/edit/pause/delete a recurring job; verify timezone, missed-run behavior, and execution logs.
- **Module to incorporate / strengthen:** Add a scheduler service with explicit timezone, safe task permissions, pause controls, idempotency, and run history.

### ADD-03 — Email/calendar read and management; approval for consequential actions

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 11  |  **Area:** Additional capabilities
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 4/4 (specific: 3; best single-module co-occurrence: 4/4)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:89` — `email` — R("ADD-03", "Additional capabilities", "Email/calendar read and management; approval for consequential actions", (("email", "mail"), ("calendar", "event"), ("approval", "consent", "confirm"), ("send", "change event", "delete event")), "Read
  - `agentsys_compliance_v2.py:1130` — `email` — "title": "Email/calendar read and management; approval for consequential actions",
  - `.build/desktop312/Scripts/bottle.py:72` — `email` — import base64, calendar, email.utils, functools, hmac, itertools,\
  - `agentsys_compliance_v1.py:60` — `calendar` — R("MKT-02", "India markets", "Refresh on configurable schedule during market hours", (("schedule", "interval", "refresh"), ("market hours", "trading hours", "timezone", "Asia/Kolkata")), "Set a refresh interval; verify market-hours behavior
  - `agentsys_compliance_v2.py:452` — `calendar` — "module_plan": "Create a configurable scheduler using the India exchange calendar and Asia/Kolkata timezone; show last refresh and next refresh."
  - `.build/desktop312/Scripts/bottle.py:72` — `calendar` — import base64, calendar, email.utils, functools, hmac, itertools,\
  - `agentsys_compliance_v1.py:70` — `approval` — R("CLOUD-04", "Cloud AI", "Require explicit approval before cloud transmission; show payload/privacy implications", (("approval", "consent", "confirm"), ("cloud", "external provider"), ("payload", "data sent", "privacy")), "Attempt a cloud 
  - `agentsys_compliance_v2.py:674` — `approval` — "title": "Require explicit approval before cloud transmission; show payload/privacy implications",
  - `scripts/verify_cloud_traffic.py:5` — `approval` — - an approval produces exactly one outbound request with the previewed payload;
  - `agentsys_compliance_v1.py:89` — `change event` — R("ADD-03", "Additional capabilities", "Email/calendar read and management; approval for consequential actions", (("email", "mail"), ("calendar", "event"), ("approval", "consent", "confirm"), ("send", "change event", "delete event")), "Read
  - `agentsys_compliance_v2.py:1147` — `change event` — "change event",
  - `backups/frontend_path_fix_20261115_192513/AgentSys-0.1.2-previous/app/desktop/AgentSysDesktop/_internal/webview/platforms/qt.py:621` — `change event` — def changeEvent(self, e):
- **Acceptance test:** Read permitted data, then attempt sending/changing/deleting without approval and verify the action is blocked.
- **Module to incorporate / strengthen:** Add least-privilege email/calendar connectors; separate read/write scopes and require per-action approval for sends and event changes.

### ADD-04 — Image/scanned-document/diagram analysis and OCR

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 11  |  **Area:** Additional capabilities
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 3/3 (specific: 3; best single-module co-occurrence: 3/3)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:90` — `diagram` — R("ADD-04", "Additional capabilities", "Image/scanned-document/diagram analysis and OCR", (("image", "diagram", "vision"), ("ocr", "optical character recognition", "tesseract"), ("scan", "scanned document")), "Test a photo, scanned PDF, and
  - `agentsys_compliance_v2.py:1157` — `diagram` — "title": "Image/scanned-document/diagram analysis and OCR",
  - `backups/frontend_path_fix_20261115_192513/AgentSys-0.1.2-previous/app/backend/AgentSysBackend/_internal/docx/opc/constants.py:13` — `diagram` — DML_DIAGRAM_COLORS = "application/vnd.openxmlformats-officedocument.drawingml.diagramColors+xml"
  - `agentsys_compliance_v1.py:90` — `ocr` — R("ADD-04", "Additional capabilities", "Image/scanned-document/diagram analysis and OCR", (("image", "diagram", "vision"), ("ocr", "optical character recognition", "tesseract"), ("scan", "scanned document")), "Test a photo, scanned PDF, and
  - `agentsys_compliance_v2.py:1157` — `ocr` — "title": "Image/scanned-document/diagram analysis and OCR",
  - `backups/frontend_path_fix_20261115_192513/AgentSys-0.1.2-previous/app/backend/AgentSysBackend/_internal/pypdf/_codecs/adobe_glyphs.py:9295` — `ocr` — "/ocr:hook": "\u2440",
  - `agentsys_compliance_v1.py:90` — `scanned document` — R("ADD-04", "Additional capabilities", "Image/scanned-document/diagram analysis and OCR", (("image", "diagram", "vision"), ("ocr", "optical character recognition", "tesseract"), ("scan", "scanned document")), "Test a photo, scanned PDF, and
  - `agentsys_compliance_v2.py:1157` — `scanned document` — "title": "Image/scanned-document/diagram analysis and OCR",
- **Acceptance test:** Test a photo, scanned PDF, and diagram; compare extracted text and ensure OCR failures are surfaced.
- **Module to incorporate / strengthen:** Add image/PDF page extraction plus OCR/vision adapters; preserve page/image coordinates and keep OCR text linked to its source.

### ADD-05 — Personal finance workspace for expenses, investments, bonds, taxes, retirement

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 11  |  **Area:** Additional capabilities
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 6/6 (specific: 6; best single-module co-occurrence: 6/6)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:91` — `finance` — R("ADD-05", "Additional capabilities", "Personal finance workspace for expenses, investments, bonds, taxes, retirement", (("finance", "personal finance"), ("expense",), ("investment",), ("bond",), ("tax",), ("retirement",)), "Verify each li
  - `agentsys_compliance_v2.py:1180` — `finance` — "title": "Personal finance workspace for expenses, investments, bonds, taxes, retirement",
  - `agentsys_compliance_v1.py:91` — `expense` — R("ADD-05", "Additional capabilities", "Personal finance workspace for expenses, investments, bonds, taxes, retirement", (("finance", "personal finance"), ("expense",), ("investment",), ("bond",), ("tax",), ("retirement",)), "Verify each li
  - `agentsys_compliance_v2.py:1187` — `expense` — "expense"
  - `agentsys_compliance_v1.py:91` — `investment` — R("ADD-05", "Additional capabilities", "Personal finance workspace for expenses, investments, bonds, taxes, retirement", (("finance", "personal finance"), ("expense",), ("investment",), ("bond",), ("tax",), ("retirement",)), "Verify each li
  - `agentsys_compliance_v2.py:1190` — `investment` — "investment"
  - `agentsys_compliance_v1.py:91` — `bond` — R("ADD-05", "Additional capabilities", "Personal finance workspace for expenses, investments, bonds, taxes, retirement", (("finance", "personal finance"), ("expense",), ("investment",), ("bond",), ("tax",), ("retirement",)), "Verify each li
  - `agentsys_compliance_v2.py:1193` — `bond` — "bond"
  - `agentsys_compliance_v1.py:91` — `tax` — R("ADD-05", "Additional capabilities", "Personal finance workspace for expenses, investments, bonds, taxes, retirement", (("finance", "personal finance"), ("expense",), ("investment",), ("bond",), ("tax",), ("retirement",)), "Verify each li
  - `agentsys_compliance_v2.py:1196` — `tax` — "tax"
  - `bench2.py:164` — `tax` — ("Add 120, 85 and 40, then take 18 percent tax on the total", "calculator"),
  - `agentsys_compliance_v1.py:91` — `retirement` — R("ADD-05", "Additional capabilities", "Personal finance workspace for expenses, investments, bonds, taxes, retirement", (("finance", "personal finance"), ("expense",), ("investment",), ("bond",), ("tax",), ("retirement",)), "Verify each li
- **Acceptance test:** Verify each listed area, data import/export, calculations, and explicit disclaimers; test that financial actions are not silently executed.
- **Module to incorporate / strengthen:** Add a finance module with separate ledgers/planning tools and audited formulas; keep user data local/private by default and distinguish estimates from advice.

### ADD-06 — Backup/restore settings, memory, conversations, and document/vector indexes with integrity checks

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 11  |  **Area:** Additional capabilities
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 7/7 (specific: 4; best single-module co-occurrence: 7/7)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:86` — `backup` — R("PRINC-05", "Core principles", "Clear setup, diagnostics, progress, errors, and recovery", (("setup", "onboarding"), ("diagnostic", "health check"), ("progress",), ("error",), ("retry", "recovery", "resume")), "Cause setup/download/index/
  - `agentsys_compliance_v2.py:1082` — `backup` — "module_plan": "Use explicit state machines and structured user-facing errors across setup, downloads, indexing, providers, and backup/restore."
  - `scripts/backup_data.py:0` — `backup` — [path] scripts/backup_data.py
  - `agentsys_compliance_v1.py:86` — `restore` — R("PRINC-05", "Core principles", "Clear setup, diagnostics, progress, errors, and recovery", (("setup", "onboarding"), ("diagnostic", "health check"), ("progress",), ("error",), ("retry", "recovery", "resume")), "Cause setup/download/index/
  - `agentsys_compliance_v2.py:1082` — `restore` — "module_plan": "Use explicit state machines and structured user-facing errors across setup, downloads, indexing, providers, and backup/restore."
  - `scripts/restore_data.py:0` — `restore` — [path] scripts/restore_data.py
  - `agentsys_compliance_v1.py:52` — `settings` — R("DOC-01", "Documents/RAG", "Select or transfer a document-library folder", (("document", "library"), ("folder", "directory", "import", "select")), "Select/import a library folder, restart the app, and confirm its configured path persists.
  - `agentsys_compliance_v2.py:249` — `settings` — "module_plan": "Add a document-library settings screen with folder selection/import, validation, and persisted path."
  - `.build/desktop312/Scripts/bottle.py:976` — `settings` — return tob(template(ERROR_PAGE_TEMPLATE, e=res, template_settings=dict(name='__ERROR_PAGE_TEMPLATE')))
  - `agentsys_compliance_v1.py:46` — `memory` — R("BOOT-04", "First run", "Diagnose CPU, RAM, GPU, OS, and disk; recommend model sizes", (("cpu",), ("ram", "memory"), ("gpu",), ("disk", "free_space", "storage"), ("recommend", "diagnostic", "hardware")), "Run on representative CPU-only/GP
  - `agentsys_compliance_v2.py:109` — `memory` — "memory"
  - `scripts/benchmark_embeddings.py:39` — `memory` — def system_memory_gb() -> tuple[float, float] | None:
- **Acceptance test:** Back up all listed data, corrupt a copy, verify integrity failure is detected, and restore into a clean profile.
- **Module to incorporate / strengthen:** Implement versioned encrypted backup manifests with checksums, atomic restore, schema migrations, and a documented recovery test.

### ADD-07 — Security centre: permissions, protected API keys, audit, privacy; secrets excluded from prompts/logs/memory

- **Verdict:** RISK — high-severity static finding
- **Need section:** 11  |  **Area:** Additional capabilities
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 5/5 (specific: 4; best single-module co-occurrence: 5/5)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:10` — `security` — They are not proof that a UI, security control, data source, or workflow works.
  - `agentsys_compliance_v2.py:1243` — `security` — "title": "Security centre: permissions, protected API keys, audit, privacy; secrets excluded from prompts/logs/memory",
  - `.build/pyinstaller-backend/AgentSysBackend/xref-AgentSysBackend.html:3660` — `security` — &#8226;   <a href="#fastapi.security.api_key">fastapi.security.api_key</a>
  - `agentsys_compliance_v1.py:62` — `api key` — R("MKT-04", "India markets", "Configure/test market-data source and refresh settings in app", (("market data", "nse", "vendor"), ("credential", "api key", "token"), ("connectivity", "test connection", "health check"), ("refresh", "interval"
  - `agentsys_compliance_v2.py:492` — `api key` — "api key",
  - `scripts/import_cloud_keys.ps1:21` — `api key` — GEMINI_API_KEY    = "AgentSys-Gemini"
  - `agentsys_compliance_v1.py:2` — `audit` — """AgentSys requirements audit (static evidence + optional Ollama runtime probe).
  - `agentsys_compliance_v2.py:20` — `audit` — py agentsys_compliance.py "D:\\AgentSys" --format json --output audit.json
  - `app/backend/approvals.py:50` — `audit` — self._audit_correlation = correlation_id
  - `agentsys_compliance_v1.py:70` — `privacy` — R("CLOUD-04", "Cloud AI", "Require explicit approval before cloud transmission; show payload/privacy implications", (("approval", "consent", "confirm"), ("cloud", "external provider"), ("payload", "data sent", "privacy")), "Attempt a cloud 
  - `agentsys_compliance_v2.py:674` — `privacy` — "title": "Require explicit approval before cloud transmission; show payload/privacy implications",
  - `app/frontend/src/App.tsx:1159` — `privacy` — <button type="button" className="btn ghost" onClick={() => { setFirstRunOpen(false); openWeb(); }}>Web privacy</button>
- **Risk SECRET-01 [HIGH]:** Hard-coded credential-like value — Move to OS-backed secret storage (Windows Credential Manager/keyring); rotate the exposed value.
- **Risk LOGSECRET-01 [MEDIUM]:** Credential-like name passed to a logging/print call — Route through a central redaction filter; never log raw secrets.
- **Risk PLAINSECRET-01 [MEDIUM]:** API key possibly stored in plaintext — Store secrets in the OS keystore or an encrypted store; show only masked values in the UI.
- **Acceptance test:** Inspect UI permissions and logs; use a canary secret to verify it never appears in prompts, logs, memory, or error reports.
- **Module to incorporate / strengthen:** Add a security centre, OS-backed secret storage, central redaction, least privilege, and automated secret-leak tests.

### ADD-08 — Desktop notifications for market events, scheduled tasks, pending approvals

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 11  |  **Area:** Additional capabilities
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 4/4 (specific: 3; best single-module co-occurrence: 4/4)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:94` — `notification` — R("ADD-08", "Additional capabilities", "Desktop notifications for market events, scheduled tasks, pending approvals", (("notification", "desktop alert"), ("market",), ("scheduled task", "job"), ("approval", "pending approval")), "Trigger ea
  - `agentsys_compliance_v2.py:1276` — `notification` — "notification",
  - `.build/pyinstaller-backend/AgentSysBackend/xref-AgentSysBackend.html:355` — `notification` — &#8226;   <a href="#plyer.facades.notification">plyer.facades.notification</a>
  - `agentsys_compliance_v1.py:59` — `market` — R("MKT-01", "India markets", "Provide an India-focused workspace with requested market features", (("nifty",), ("sensex",), ("fii", "dii"), ("watchlist",), ("portfolio",), ("sector",), ("market news", "news"), ("alert",)), "Verify NIFTY, SE
  - `agentsys_compliance_v2.py:402` — `market` — "title": "Provide an India-focused workspace with requested market features",
  - `agentsys_compliance_v1.py:94` — `scheduled task` — R("ADD-08", "Additional capabilities", "Desktop notifications for market events, scheduled tasks, pending approvals", (("notification", "desktop alert"), ("market",), ("scheduled task", "job"), ("approval", "pending approval")), "Trigger ea
  - `agentsys_compliance_v2.py:1283` — `scheduled task` — "scheduled task",
  - `agentsys_compliance_v1.py:94` — `pending approval` — R("ADD-08", "Additional capabilities", "Desktop notifications for market events, scheduled tasks, pending approvals", (("notification", "desktop alert"), ("market",), ("scheduled task", "job"), ("approval", "pending approval")), "Trigger ea
  - `agentsys_compliance_v2.py:1288` — `pending approval` — "pending approval"
- **Acceptance test:** Trigger each notification class and verify permission request, delivery, quiet mode, and privacy-safe content.
- **Module to incorporate / strengthen:** Add a notification adapter and user controls; do not include sensitive content in OS notifications by default.

### ADD-09 — Secure opt-in multi-device access; no public exposure of local backend

- **Verdict:** RISK — high-severity static finding
- **Need section:** 11  |  **Area:** Additional capabilities
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 5/5 (specific: 5; best single-module co-occurrence: 5/5)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:95` — `multi-device` — R("ADD-09", "Additional capabilities", "Secure opt-in multi-device access; no public exposure of local backend", (("multi-device", "remote access", "phone"), ("authentication", "auth"), ("opt-in", "enable"), ("tls", "secure network", "tails
  - `agentsys_compliance_v2.py:1297` — `multi-device` — "title": "Secure opt-in multi-device access; no public exposure of local backend",
  - `agentsys_compliance_v1.py:95` — `authentication` — R("ADD-09", "Additional capabilities", "Secure opt-in multi-device access; no public exposure of local backend", (("multi-device", "remote access", "phone"), ("authentication", "auth"), ("opt-in", "enable"), ("tls", "secure network", "tails
  - `agentsys_compliance_v2.py:1305` — `authentication` — "authentication",
  - `.build/desktop312/Scripts/bottle.py:1508` — `authentication` — """ HTTP authentication data as a (user, password) tuple. This
  - `agentsys_compliance_v1.py:71` — `opt-in` — R("CLOUD-05", "Cloud AI", "Keep local processing as default for ordinary work", (("default",), ("local", "ollama"), ("cloud", "remote")), "On first run with cloud configured, verify an ordinary task stays local absent explicit policy/approv
  - `agentsys_compliance_v2.py:712` — `opt-in` — "module_plan": "Set local provider as default and enforce routing policy centrally; require explicit opt-in for cloud paths."
  - `agentsys_compliance_v1.py:95` — `tls` — R("ADD-09", "Additional capabilities", "Secure opt-in multi-device access; no public exposure of local backend", (("multi-device", "remote access", "phone"), ("authentication", "auth"), ("opt-in", "enable"), ("tls", "secure network", "tails
  - `agentsys_compliance_v2.py:1313` — `tls` — "tls",
  - `scripts/verify_gemini_live.py:43` — `tls` — except Exception as exc:  # network/DNS/TLS
  - `agentsys_compliance_v1.py:95` — `localhost` — R("ADD-09", "Additional capabilities", "Secure opt-in multi-device access; no public exposure of local backend", (("multi-device", "remote access", "phone"), ("authentication", "auth"), ("opt-in", "enable"), ("tls", "secure network", "tails
  - `agentsys_compliance_v2.py:1319` — `localhost` — "localhost",
- **Risk BIND-01 [HIGH]:** Server bound beyond loopback — Bind 127.0.0.1 by default; widen only via explicit opt-in with authentication and TLS/VPN.
- **Acceptance test:** Verify remote access is off by default, authenticated/encrypted when enabled, and backend is not bound publicly without explicit secure configuration.
- **Module to incorporate / strengthen:** Keep backend loopback-only by default; offer authenticated VPN/tunnel access, TLS, device enrollment/revocation, and threat-modelled configuration.

### ADD-10 — Extensible plugin system with declared permissions, schemas, risk, and enable/disable controls

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 11  |  **Area:** Additional capabilities
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 6/6 (specific: 2; best single-module co-occurrence: 6/6)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:96` — `plugin` — R("ADD-10", "Additional capabilities", "Extensible plugin system with declared permissions, schemas, risk, and enable/disable controls", (("plugin", "extension"), ("permission",), ("input", "schema"), ("output",), ("risk",), ("enable", "dis
  - `agentsys_compliance_v2.py:1330` — `plugin` — "title": "Extensible plugin system with declared permissions, schemas, risk, and enable/disable controls",
  - `.build/desktop312/Scripts/bottle.py:39` — `plugin` — opt("-p", "--plugin", action="append", help="install additional plugin/s.")
  - `agentsys_compliance_v1.py:50` — `permission` — R("CHAT-02", "Chat", "Route requests through configured local model and approved tools", (("provider", "ollama", "local model"), ("tool", "tool_call", "approved tool"), ("route", "dispatch", "invoke")), "Trace one model request and one tool
  - `agentsys_compliance_v2.py:210` — `permission` — "module_plan": "Add a request orchestrator that binds the selected local provider and permission-checked tool registry; deny unknown tools by default."
  - `.build/desktop312/Scripts/bottle.py:2886` — `permission` — return HTTPError(403, "You do not have permission to access this file.")
  - `agentsys_compliance_v1.py:92` — `schema` — R("ADD-06", "Additional capabilities", "Backup/restore settings, memory, conversations, and document/vector indexes with integrity checks", (("backup",), ("restore", "recovery"), ("settings",), ("memory",), ("conversation", "history"), ("in
  - `agentsys_compliance_v2.py:1238` — `schema` — "module_plan": "Implement versioned encrypted backup manifests with checksums, atomic restore, schema migrations, and a documented recovery test."
  - `bench2.py:171` — `schema` — SCHEMA = {"type": "object", "properties": {"tool": {"type": "string", "enum": [t["name"] for t in TOOLS]},
  - `agentsys_compliance_v1.py:7` — `output` — python agentsys_compliance.py /path/to/AgentSys --format json --output audit.json
  - `agentsys_compliance_v2.py:20` — `output` — py agentsys_compliance.py "D:\\AgentSys" --format json --output audit.json
  - `bench2.py:98` — `output` — capture_output=True, text=True, timeout=20).stdout.strip()
- **Acceptance test:** Install a test plugin, inspect declared permissions/risk, deny a permission, disable/uninstall, and verify it cannot retain access.
- **Module to incorporate / strengthen:** Define a versioned plugin manifest and capability sandbox; require explicit enablement and validate input/output schemas and risk levels.

### ADD-11 — Export reports to PDF, Excel, Word, and Markdown

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 11  |  **Area:** Additional capabilities
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 5/5 (specific: 4; best single-module co-occurrence: 5/5)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:55` — `report` — R("DOC-04", "Documents/RAG", "Support PDF, Word, Excel, CSV, text, and Markdown", (("pdf",), ("docx", "word"), ("xlsx", "excel"), ("csv",), ("markdown", r"\.md", "text/plain", r"\.txt")), "For each listed format, import a fixture and verify
  - `agentsys_compliance_v2.py:13` — `report` — - The report distinguishes missing evidence from verified failure.
  - `bench2.py:162` — `report` — ("How many days between 3 March and 29 April?", "calculator"), ("Which report mentions bearing noise?", "document_search"),
  - `agentsys_compliance_v1.py:55` — `pdf` — R("DOC-04", "Documents/RAG", "Support PDF, Word, Excel, CSV, text, and Markdown", (("pdf",), ("docx", "word"), ("xlsx", "excel"), ("csv",), ("markdown", r"\.md", "text/plain", r"\.txt")), "For each listed format, import a fixture and verify
  - `agentsys_compliance_v2.py:304` — `pdf` — "title": "Support PDF, Word, Excel, CSV, text, and Markdown",
  - `app/backend/extractors.py:133` — `pdf` — def _extract_pdf(path: Path) -> Extracted:
  - `agentsys_compliance_v1.py:55` — `xlsx` — R("DOC-04", "Documents/RAG", "Support PDF, Word, Excel, CSV, text, and Markdown", (("pdf",), ("docx", "word"), ("xlsx", "excel"), ("csv",), ("markdown", r"\.md", "text/plain", r"\.txt")), "For each listed format, import a fixture and verify
  - `agentsys_compliance_v2.py:314` — `xlsx` — "xlsx",
  - `app/backend/scanner.py:33` — `xlsx` — ".pdf", ".docx", ".doc", ".xlsx", ".xls", ".pptx", ".html", ".htm",
  - `agentsys_compliance_v1.py:55` — `docx` — R("DOC-04", "Documents/RAG", "Support PDF, Word, Excel, CSV, text, and Markdown", (("pdf",), ("docx", "word"), ("xlsx", "excel"), ("csv",), ("markdown", r"\.md", "text/plain", r"\.txt")), "For each listed format, import a fixture and verify
  - `agentsys_compliance_v2.py:310` — `docx` — "docx",
  - `scripts/build_frozen_release.ps1:138` — `docx` — "--collect-all", "docx",
- **Acceptance test:** Export a representative report in each format and check content, citations, formatting, and error handling.
- **Module to incorporate / strengthen:** Add format-specific exporters behind one report model; test round-trip readability and source citations.

### ADD-12 — Voice input and spoken responses with enable/disable controls

- **Verdict:** UNVERIFIED — implementation seems present; test needed
- **Need section:** 11  |  **Area:** Additional capabilities
- **Source evidence:** EVIDENCE FOUND — FUNCTIONAL VERIFICATION REQUIRED
- **Evidence groups:** 4/4 (specific: 3; best single-module co-occurrence: 4/4)
- **Functional status:** NOT TESTED (passed 0, failed 0, skipped 0)
  - `agentsys_compliance_v1.py:98` — `speech input` — R("ADD-12", "Additional capabilities", "Voice input and spoken responses with enable/disable controls", (("speech input", "voice input", "speech-to-text", "transcription"), ("spoken response", "text-to-speech", "tts"), ("voice",), ("enable"
  - `agentsys_compliance_v2.py:1391` — `speech input` — "speech input",
  - `agentsys_compliance_v1.py:98` — `spoken response` — R("ADD-12", "Additional capabilities", "Voice input and spoken responses with enable/disable controls", (("speech input", "voice input", "speech-to-text", "transcription"), ("spoken response", "text-to-speech", "tts"), ("voice",), ("enable"
  - `agentsys_compliance_v2.py:1397` — `spoken response` — "spoken response",
  - `agentsys_compliance_v1.py:98` — `voice` — R("ADD-12", "Additional capabilities", "Voice input and spoken responses with enable/disable controls", (("speech input", "voice input", "speech-to-text", "transcription"), ("spoken response", "text-to-speech", "tts"), ("voice",), ("enable"
  - `agentsys_compliance_v2.py:1388` — `voice` — "title": "Voice input and spoken responses with enable/disable controls",
  - `backups/frontend_path_fix_20261115_192513/AgentSys-0.1.2-previous/app/backend/AgentSysBackend/_internal/plyer/facades/stt.py:9` — `voice` — In order to check that your device supports voice recognition use method
  - `agentsys_compliance_v1.py:48` — `enable` — R("BOOT-06", "First run", "Gate chat on configured provider and explain setup when none exists", (("provider", "ollama", "model"), ("chat",), ("setup", "not configured", "unavailable", "configure")), "Start with no provider: chat should be 
  - `agentsys_compliance_v2.py:168` — `enable` — "module_plan": "Make provider readiness part of application state; render a clear setup call-to-action and only enable inference after a health check."
  - `.build/backend313/Scripts/Activate.ps1:41` — `enable` — On Windows, it may be required to enable this Activate.ps1 script by setting the
- **Acceptance test:** Test microphone permission, transcription, spoken reply, mute/disable, and offline/privacy behavior.
- **Module to incorporate / strengthen:** Add opt-in speech-to-text and text-to-speech adapters, device permission handling, and a global voice toggle.

## Audit limitations

- Keyword/source evidence is indicative only; a missing keyword may be a false negative (different naming, external service, docstring-only features).
- A requirement is PASS only when mapped tests (names containing its ID) pass; tests that are weak or unrelated can still produce a PASS, so review the tests too.
- Static risk rules are heuristics: expect false positives and misses. HIGH items need human review.
- Security, privacy, consent and market-data licensing need code review and adversarial tests.
- --run-tests executes code from the target repository. Run it only against a repository you trust.
- Ollama and hardware probes are read-only reference checks; they do not benchmark model quality or judge AgentSys's behaviour.
