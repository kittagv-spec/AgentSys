# AgentSys (`v0.1.24`)

**AgentSys** is a local-first Windows desktop AI workspace built to run privately on CPU-only hardware via **Ollama**, **SQLite**, and **Chroma**—with optional, user-approved cloud model routing and web search. Nothing leaves your machine unless you explicitly enable Web Search or approve a cloud model request.

### What changed in 0.1.24

- Fixed `get_stock_quote`: it now uses Yahoo's public chart endpoint (`v8/finance/chart`) with a standard browser User-Agent instead of the broken `v7/finance/quote` (401 Unauthorized). Bare tickers are kept as-is unless an exchange is given; pass `exchange: "NSE"` (or `"BSE"`) or a full symbol like `SBICARD.NS`.
- Added a deterministic Tavily fallback inside the backend: if Yahoo fails (401/404/timeout/error) and `TAVILY_API_KEY` is available, `get_stock_quote` automatically calls `web_search` in Python with "<symbol> share price previous close day high low" and returns those results (with their real source URLs) directly to the model. The model does not need to emit a second tool call.

### What changed in 0.1.23

- New read-only `get_stock_quote` tool for NSE and BSE stocks. It uses the Yahoo Finance public feed (no API key) and returns one compact result: symbol, currency, current price, previous close, change in rupees and percent, open, day high/low, timestamp, market state, and source URL. A bare ticker such as `SBICARD` becomes `SBICARD.NS` (NSE) by default; use `SBICARD.BO` or `exchange: "BSE"` for BSE. The tool is offered only when the Web switch is on.
- The agent loop now adds a `Sources:` list when a web tool ran and the final answer has no URL. The list uses the real URLs returned by the tool (`web_search`, `fetch_page`, or `get_stock_quote`). If the answer already has a link, nothing is added.
- Tighter web price rules. For stock or share price questions, the tool prompt tells the model to call `get_stock_quote` first, use NSE by default, report all numbers from one result only, never stitch a range across sites, and always give the full source link. `web_search` now also points to `get_stock_quote` first.

### What changed in 0.1.22

- Every chat prompt now includes the current local date and time. The model treats this date as today and never calls a date on or before today "in the future". Before this, only chats with tools got the date.
- Web search answers for share prices and other live data follow new rules. The model checks the date in each result, can search again with today's date, and can open a live quote page. It gives the date and time (IST for India), one price per exchange, the previous close, the day high/low, and one source link. It does not show a range from different sources. If the market is closed, it says the number is the last close and gives its date.
- `web_search` output now starts with a "Today is …" line. It also shows a "Published:" line when a result has a date.
- The tool prompt and the web rules apply to every chat with tools on. The date fix applies to all chats, with or without tools.

### What changed in 0.1.21

- New read-only `search_autorag` tool. It runs `autorag lite retrieve` on the local AutoRAG BM25 index (`D:\AutoRag\config.json`). It gives fast keyword search across all parsed files and needs no CPU embeddings or approval.
- The tool removes the AutoRAG `diagnostics` list from the output. The model gets only the top 5–6 hits (up to 900 characters each) with path, section, and line numbers.
- A message that names AutoRAG turns on the tool, and can add AutoRAG passages when the Knowledge Base finds nothing. Normal messages do not change.
- The config path can be changed with `AGENTSYS_AUTORAG_CONFIG` or the `autorag_config` setting. The CLI path can be changed with `AGENTSYS_AUTORAG_CLI`.
- AgentSys never refreshes or rebuilds the AutoRAG index. If the index is stale, the tool adds a warning.

### What changed in 0.1.20

- Normal chat can now call `search_documents`. The assistant cites indexed documents in answers.
- `Smart` retrieval mode now uses dense (embedding) search and keyword search together.
- The assistant gets the top 3 passages (up to 900 characters each) with citations.
- The `doc_kinds` filter now works across all sources when no source is selected.
- Removing a Knowledge Base source now removes its search rows and vectors.
- Orphan search and vector rows from older data are removed when an index starts.
- Large vector lookups no longer fail. Non-English keywords and wrong-size vectors are handled safely.
- The Knowledge Base warns about overlapping folder paths, and the backend rejects them.
- If you change the Ollama embedding model, re-index your sources to get dense search again.

---

## 1. Key Locations & Executable Files

| Item | Path | Purpose |
| :--- | :--- | :--- |
| **Desktop Executable (Main App)** | `D:\AgentSys\dist\AgentSys-0.1.24\app\desktop\AgentSysDesktop\AgentSysDesktop.exe` | Double-click to launch the AgentSys desktop window (automatically starts the local backend service). |
| **Backend Server Executable** | `D:\AgentSys\dist\AgentSys-0.1.24\app\backend\AgentSysBackend\AgentSysBackend.exe` | Local FastAPI engine (`http://127.0.0.1:8175`) spawned automatically by `AgentSysDesktop.exe`. |
| **Portable Release Archive** | `D:\AgentSys\dist\AgentSys-0.1.24-win-x64.zip` | Standalone portable ZIP distribution for backup or copying to another Windows 11 PC. |
| **Windows Installer (if NSIS enabled)** | `D:\AgentSys\dist\AgentSys-0.1.24-setup.exe` | Standard Windows installer package generated by `scripts\build_frozen_release.ps1`. |
| **Local Data & Scope Storage** | `%LOCALAPPDATA%\AgentSys\prototype\` | Stores SQLite chat history, `tool_scope.json` (approved folders), and local Chroma vector embeddings. |

---

## 2. Installation & First-Time Setup

### Prerequisites
1. **Windows 10 / 11 (x64)** (16 GB RAM recommended for local 4B–8B models).
2. **Ollama** installed and running locally (`http://127.0.0.1:11434`) with at least one model pulled (for example: `ollama pull phi4-mini:4b` or `ollama pull qwen3.5:4b`).

### Installing & Running
1. **From the Packaged Release Folder (Recommended):**
   * Extract `AgentSys-0.1.24-win-x64.zip` (or open `D:\AgentSys\dist\AgentSys-0.1.24\`).
   * Run `app\desktop\AgentSysDesktop\AgentSysDesktop.exe`.
   * *(Optional)* Right-click `AgentSysDesktop.exe` $\rightarrow$ **Show more options** $\rightarrow$ **Send to** $\rightarrow$ **Desktop (create shortcut)** for one-click launch.
2. **First Steps Inside the App:**
   * Click **Folders** in the left sidebar and add the local folders you want the assistant to access (e.g., `D:\Database_kitta`, `D:\Apps\Gemini\data`).
   * Open **Settings** (top-right) to choose **Dark** or **Light** theme and select your **Approved folders file access** policy (`Ask approval with diff preview`, `Allow directly`, or `Read-only`).
   * Pick your local Ollama model from the top-left dropdown and start chatting.

---

## 3. Architecture & Key Source Files

* **`app\backend\main.py`**: FastAPI server handling streaming SSE chat, Ollama discovery, tool-call interception, cloud routing, and approval endpoints.
* **`app\backend\tools.py`**: Deterministic multi-folder tool registry (`list_directory`, `read_text_file`, `create_file`, `write_text_file`, `update_text_file`, `get_datetime`) with **`liteparse`** integration for reading `.txt`, `.md`, `.csv`, `.json`, `.py`, `.pdf`, `.docx`, and `.xlsx` files across all approved folders.
* **`app\backend\file_actions.py`**: Atomic file creation, writing, and snippet replacement/append engine with unified diff previews and automatic `.agentsys-backup` snapshots before overwriting.
* **`app\backend\model_health.py`**: Model doctor — live-probes every pinned cloud model (`{adapter}_models` settings) with a one-token request at startup and every 6h, persists verdicts to `prototype\model_health.json`, and flags dead/ degraded endpoints (`GET /api/models/health`, `POST /api/models/doctor`).
* **`app\backend\model_scout.py`**: Model scout — lists each configured adapter's provider catalog (`list_models()` on the OpenAI/Anthropic/Gemini adapters), diffs against pinned models, filters non-chat model types, probes a per-adapter sample, and persists the report to `prototype\model_scout.json` (`GET/POST /api/models/scout`, `POST /api/models/scout/add`).
* **`app\frontend\src\App.tsx` & `components\`**: React + TypeScript UI (`Sidebar.tsx`, `MessageList.tsx`) compiled into `app\frontend\dist` and hosted inside the native WebView2 desktop shell.
* **`scripts\build_frozen_release.ps1`**: Packaging script that compiles the frontend, bundles Python + `liteparse` + `tzdata` via PyInstaller, and builds the standalone release folder and ZIP.

---

## 4. Complete Interface Guide (Every Button & Panel)

### Left Sidebar (Top to Bottom)
* **`◆ AgentSys v0.1.23` Header**: Displays the application brand and active release version permanently.
* **`Folders` (with count badge)**: Opens the **Approved Folders** manager. Only folders added here can be listed, read, created, written, or updated by the AI agent.
* **`Knowledge Base` (with count badge)**: Opens the local document indexer (Chroma) where you can ingest reference documents for semantic retrieval across chats.
* **`Reminders` (with count badge)**: Opens the local reminders manager to create, view, and dismiss scheduled reminders.
* **`+ New chat`**: Starts a fresh conversation thread.
* **Conversation History List**:
  * **Click** any chat to open it.
  * **Double-click** a chat title to rename it inline.
  * **`↓` (Export)**: Downloads the conversation as a clean Markdown (`.md`) file.
  * **`×` (Delete)**: Deletes the conversation from local storage.
* **Bottom Status Indicator**: Shows live **Ollama** connection status and version (e.g., `Ollama 0.40.18`).

### Top Bar (Left to Right)
* **Model Selector Dropdown** (e.g., `phi4-mini:4b`, `qwen3.5:4b`): Selects the active local Ollama model—or an approved cloud model (OpenAI, Anthropic, Gemini) if configured in Settings.
* **`File Approvals`**: Opens the **File Approvals & Access Policy** dialog. Shows a `(1)` highlight badge whenever the model proposes creating, writing, or updating a file, letting you inspect the unified diff and click **Approve & Execute** or **Deny**.
* **`Web ON` / `Web OFF`**: Toggles web search access for current information queries and opens web search provider configuration.
* **`Memory`**: Opens the conversation memory review panel to inspect, approve, or clear extracted facts for the active chat.
* **`Runtime`**: Opens the execution timeline showing tool calls, latency, token counts, and backend activity.
* **`⚙ Settings`**: Opens the scrollable Settings dialog:
  * **Theme (`Dark` / `Light`)**: Switches the entire interface between dark mode and light mode immediately.
  * **Approved folders file access**: Sets whether file changes require diff-preview approval, run automatically inside approved folders, or are restricted to read-only.
  * **Local API & Ollama Defaults**: Displays the local API URL/token, model `Keep-alive` duration, and custom system prompt prefix.
  * **Cloud Keys & Routing**: Securely stores optional OpenAI/Anthropic/Gemini API keys in Windows Credential Manager (0% cloud routing by default).
  * **Model health & discovery**: **Probe cloud models** live-probes every pinned cloud model and lists per-model `ok`/`failed`/`stale` verdicts (auto-runs at startup and every 6h). **Scan for new models** asks each configured adapter what its API key can call, diffs against your pinned list, probe-tests candidates, and offers an **Add** button per model — adding pins it to the adapter's model list; every cloud call still requires the usual approval chip.

### Main Chat Area & Footer
* **Assistant Response Header**: Displays `AGENT (<model_name> (Ollama discovered)) YYYY-MM-DD HH:MM:SS AM/PM` above every model reply, followed by performance metrics (`TTFT`, `tok/s`, prompt/output token counts).
* **Message Composer (`Message AgentSys...`)**: Type your prompt and press **`Enter`** to send (**`Shift + Enter`** for a new line). While generating, the send arrow (`↑`) turns into **`Stop`** to cancel streaming immediately.
* **Bottom Resource Bar**: Displays real-time free system **RAM** (in MiB) and currently **LOADED** Ollama models so you can monitor memory headroom on 16 GB CPU-only systems.
