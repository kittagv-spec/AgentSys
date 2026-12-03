# AgentSys (`v0.1.13`) — Cross-Platform Source & User Guide

**AgentSys** is a local-first AI desktop workspace designed to run privately on CPU-only hardware (16 GB RAM recommended) using **Ollama**, **FastAPI**, **React/TypeScript**, **SQLite**, and **Chroma**. Nothing leaves your computer unless you explicitly enable Web Search or approve a cloud model request.

This guide covers extracting, building, running, packaging, and using AgentSys from the **source package** on **Windows 11**, **macOS (Apple Silicon & Intel)**, and **Linux (Ubuntu/Debian/Fedora/Arch)**.

---

## 1. Distribution Package Formats (What You Receive)

Depending on how AgentSys was shared with you, you will receive one of the following:

1. **Cross-Platform Source Package (`AgentSys-0.1.13-source.zip` or `AgentSys/` folder):**
   * **Works on:** Windows 11, macOS, and Linux.
   * **Format:** Standard `.zip` archive (or `.tar.gz` / Git repository folder) containing the full Python backend, React/TypeScript frontend source, desktop wrapper, and build scripts.
   * **What to do first:** Extract the `.zip` archive into a permanent working folder (for example, `D:\AgentSys` on Windows, `~/AgentSys` on macOS/Linux) and follow **Section 3** below.
2. **Pre-Built Windows Binary Package (`AgentSys-0.1.13-win-x64.zip` or `AgentSys-0.1.13-setup.exe`):**
   * **Works on:** Windows 10 / 11 (x64) only—no Python or Node.js installation required.
   * **What to do first:** Extract `AgentSys-0.1.13-win-x64.zip` (e.g., to `D:\AgentSys\dist\AgentSys-0.1.13\`) or run `AgentSys-0.1.13-setup.exe`, then double-click **`app\desktop\AgentSysDesktop\AgentSysDesktop.exe`**.

---

## 2. Repository Layout & Key Source Files

Once extracted, your `AgentSys` folder contains:

```text
AgentSys/
├── VERSION                          # Active application version ("0.1.13")
├── README.md                        # This documentation
├── app/
│   ├── backend/
│   │   ├── main.py                  # FastAPI server (SSE chat, Ollama discovery, routing, approvals)
│   │   ├── tools.py                 # Multi-folder file tools + liteparse document extraction
│   │   ├── file_actions.py          # Atomic create/write/update, unified diffs & .agentsys-backup
│   │   ├── tool_registry.py         # Tool schema & dispatch registration
│   │   ├── requirements.txt         # Backend Python dependencies
│   │   ├── test_smoke.py            # Core backend smoke tests
│   │   └── test_phase67.py          # Phase 6/7 tool, approval & routing tests
│   ├── frontend/
│   │   ├── package.json             # Node/Vite/React dependencies & build scripts
│   │   ├── index.html               # HTML entry point
│   │   └── src/
│   │       ├── App.tsx              # Main layout, topbar, modals (File Approvals, Settings, etc.)
│   │       ├── api.ts               # Typed REST/SSE client for the local backend
│   │       ├── types.ts             # TypeScript interfaces
│   │       ├── styles.css           # Light/Dark themes & responsive modal layout
│   │       └── components/
│   │           ├── Sidebar.tsx      # Persistent AgentSys v0.1.13 header, Folders/KB/Reminders, chat list
│   │           └── MessageList.tsx  # Chat transcript + AGENT model/timestamp response header
│   └── desktop/                     # Native desktop shell wrapper (WebView2 / Tauri / pywebview)
└── scripts/
    └── build_frozen_release.ps1     # Windows PyInstaller release packager (builds dist/AgentSys-0.1.13)
```

---

## 3. Prerequisites (All Operating Systems)

Before setting up the source folder, install these prerequisites on your machine:

1. **Ollama** (Local LLM runtime):
   * Download from <https://ollama.com> (or install via `brew install ollama` on macOS / `curl -fsSL https://ollama.com/install.sh | sh` on Linux).
   * Ensure the Ollama service is running at `http://127.0.0.1:11434` and pull at least one local model:
     ```bash
     ollama pull phi4-mini:4b
     # Optional alternative:
     ollama pull qwen3.5:4b
     ```
2. **Python 3.11 – 3.13** (64-bit) with `venv` and `pip`.
3. **Node.js 20+ LTS** and **npm** (required to compile the React/TypeScript frontend).
4. **System WebView / Build Tools (for native desktop window):**
   * **Windows 11:** Microsoft Edge WebView2 Runtime (pre-installed on Windows 11).
   * **macOS:** Xcode Command Line Tools (`xcode-select --install`).
   * **Linux (Ubuntu/Debian):** `sudo apt install -y build-essential python3-venv python3-dev libwebkit2gtk-4.1-dev libgtk-3-dev`

---

## 4. Installation & Running from Source (Step-by-Step by OS)

### Option A: Windows 11 (PowerShell)

1. **Extract the Source Archive:**
   * Right-click **`AgentSys-0.1.13-source.zip`** $\rightarrow$ **Extract All...** $\rightarrow$ extract into a dedicated folder such as **`D:\AgentSys`** (make sure `VERSION`, `README.md`, and `app\` sit directly inside `D:\AgentSys`).
2. **Open PowerShell inside the extracted source folder:**
   ```powershell
   cd D:\AgentSys
   ```
3. **Create a Python virtual environment inside the source folder & install backend dependencies:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install --upgrade pip
   pip install -r app\backend\requirements.txt
   pip install liteparse tzdata pypdf python-docx pytest
   ```
4. **Build the React frontend bundle:**
   ```powershell
   Push-Location app\frontend
   npm install
   npm run build
   Pop-Location
   ```
5. **Verify backend tests (optional but recommended):**
   ```powershell
   .\.venv\Scripts\python.exe -m pytest app\backend\test_smoke.py app\backend\test_phase67.py -q
   ```
6. **Next — Launch AgentSys (choose Mode 1 or Mode 2):**
   * **Mode 1 — Run directly from source (2 terminals):**
     * **Terminal 1 (Start Backend API on port 8175):**
       ```powershell
       cd D:\AgentSys\app\backend
       ..\..\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8175
       ```
     * **Terminal 2 (Start Frontend UI on port 5173):**
       ```powershell
       cd D:\AgentSys\app\frontend
       npm run preview -- --host 127.0.0.1 --port 5173
       ```
     * Open **`http://127.0.0.1:5173`** in Microsoft Edge or Chrome (or run the desktop entry script in `app\desktop\`).
   * **Mode 2 — Build standalone Windows `.exe` release (creates `dist\AgentSys-0.1.13\`):**
     ```powershell
     cd D:\AgentSys
     .\scripts\build_frozen_release.ps1 -Version "0.1.13"
     Start-Process ".\dist\AgentSys-0.1.13\app\desktop\AgentSysDesktop\AgentSysDesktop.exe"
     ```
     * **Main Desktop Executable:** `D:\AgentSys\dist\AgentSys-0.1.13\app\desktop\AgentSysDesktop\AgentSysDesktop.exe`
     * **Backend Server Executable:** `D:\AgentSys\dist\AgentSys-0.1.13\app\backend\AgentSysBackend\AgentSysBackend.exe`

---

### Option B: macOS (Apple Silicon M1–M4 & Intel)

1. **Extract the Source Archive:**
   * Double-click **`AgentSys-0.1.13-source.zip`** in Finder (or run `unzip AgentSys-0.1.13-source.zip -d ~/AgentSys` in Terminal) so that `VERSION`, `README.md`, and `app/` are inside `~/AgentSys`.
2. **Install Homebrew prerequisites (if not already installed):**
   ```bash
   brew install python@3.13 node ollama
   brew services start ollama
   ollama pull phi4-mini:4b
   ```
3. **Open Terminal in the extracted source folder, create `.venv`, and install backend packages:**
   ```bash
   cd ~/AgentSys
   python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install --upgrade pip
   pip install -r app/backend/requirements.txt
   pip install liteparse tzdata pypdf python-docx pytest
   ```
4. **Build the React frontend bundle:**
   ```bash
   cd ~/AgentSys/app/frontend
   npm install
   npm run build
   cd ~/AgentSys
   ```
5. **Verify backend tests:**
   ```bash
   .venv/bin/python -m pytest app/backend/test_smoke.py app/backend/test_phase67.py -q
   ```
6. **Next — Start AgentSys (2 terminals):**
   * **Terminal 1 (Start Backend API on port 8175):**
     ```bash
     cd ~/AgentSys/app/backend
     ../../.venv/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8175
     ```
   * **Terminal 2 (Start Frontend UI on port 5173):**
     ```bash
     cd ~/AgentSys/app/frontend
     npm run preview -- --host 127.0.0.1 --port 5173
     ```
   * Open **`http://127.0.0.1:5173`** in Safari or Chrome (or run the desktop launcher inside `~/AgentSys/app/desktop/`).

---

### Option C: Linux (Ubuntu / Debian / Fedora / Arch)

1. **Extract the Source Archive:**
   ```bash
   unzip AgentSys-0.1.13-source.zip -d ~/AgentSys
   cd ~/AgentSys
   ```
2. **Install OS system packages:**
   * **Ubuntu / Debian:**
     ```bash
     sudo apt update
     sudo apt install -y python3 python3-venv python3-pip nodejs npm curl unzip
     ```
   * **Fedora:**
     ```bash
     sudo dnf install -y python3 python3-pip nodejs npm curl unzip
     ```
   * **Arch Linux:**
     ```bash
     sudo pacman -S --needed python nodejs npm curl unzip
     ```
3. **Ensure Ollama is running and has a model:**
   ```bash
   ollama serve &
   ollama pull phi4-mini:4b
   ```
4. **Create `.venv` inside `~/AgentSys` and install backend packages:**
   ```bash
   cd ~/AgentSys
   python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install --upgrade pip
   pip install -r app/backend/requirements.txt
   pip install liteparse tzdata pypdf python-docx pytest
   ```
5. **Build the React frontend bundle:**
   ```bash
   cd ~/AgentSys/app/frontend
   npm install
   npm run build
   cd ~/AgentSys
   ```
6. **Verify backend tests:**
   ```bash
   .venv/bin/python -m pytest app/backend/test_smoke.py app/backend/test_phase67.py -q
   ```
7. **Next — Start AgentSys (2 terminals):**
   * **Terminal 1 (Start Backend API on port 8175):**
     ```bash
     cd ~/AgentSys/app/backend
     ../../.venv/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8175
     ```
   * **Terminal 2 (Start Frontend UI on port 5173):**
     ```bash
     cd ~/AgentSys/app/frontend
     npm run preview -- --host 127.0.0.1 --port 5173
     ```
   * Open **`http://127.0.0.1:5173`** in Firefox or Chrome (or run the desktop launcher inside `~/AgentSys/app/desktop/`).

---

## 5. Runtime Data, Approved Folders & Safety Paths

AgentSys stores runtime state outside the source folder in your user profile directory:

| OS | Runtime State Directory (`tool_scope.json`, SQLite DB, Chroma) |
| :--- | :--- |
| **Windows 11** | `%LOCALAPPDATA%\AgentSys\prototype\` (`C:\Users\<user>\AppData\Local\AgentSys\prototype\`) |
| **macOS** | `~/Library/Application Support/AgentSys/prototype/` (or `~/.local/share/AgentSys/prototype/`) |
| **Linux** | `~/.local/share/AgentSys/prototype/` |

### Built-In File Safety Rules
* **Strict Folder Sandboxing:** The AI model can **only** list, read, create, write, or update files inside folders you explicitly add via the **Folders** button (or via the `AGENTSYS_TOOL_ROOTS` environment variable).
* **Automatic Backup Snapshots:** Whenever an existing file is updated or overwritten, AgentSys automatically saves a snapshot copy (`<filename>.agentsys-backup`) in the same folder before replacing the file atomically.
* **Multi-Format Reading (`liteparse`):** The `read_text_file` tool uses `liteparse` (with fallbacks to `pypdf`, `python-docx`, and UTF-8) to extract text from `.txt`, `.md`, `.csv`, `.json`, `.py`, `.pdf`, `.docx`, and `.xlsx` files across any approved folder, including line-limited reads (`max_lines`).

---

## 6. First-Time Setup After Launching

1. **Verify Ollama Connection:** Check the bottom-left corner of the sidebar—a green dot and `Ollama <version>` confirms the local LLM engine is connected.
2. **Approve Working Folders:** Click **Folders** in the left sidebar and add the folder paths you want the assistant to work with (e.g., `D:\Database_kitta` on Windows, `~/Documents/Projects` on macOS/Linux).
3. **Configure Theme & File Policy:** Click **⚙ Settings** (top-right):
   * Choose **Light** or **Dark** theme.
   * Set **Approved folders file access** to:
     * `Ask approval with diff preview` *(recommended default)*
     * `Allow directly inside approved folders`
     * `Read-only (block create/write/update)`
4. **Select a Model & Chat:** Choose your pulled Ollama model in the top-left dropdown and type a message.

---

## 7. Complete Interface Guide (Every Button & Panel)

### Left Sidebar (Top to Bottom)
* **`◆ AgentSys v0.1.13` Header**: Permanently displays the application title and active release version.
* **`Folders` (with count badge)**: Opens the **Approved Folders** modal to add or remove directories the assistant may read, create, write, or update.
* **`Knowledge Base` (with count badge)**: Opens the local Chroma document indexer so you can ingest documents for semantic search across chats.
* **`Reminders` (with count badge)**: Opens the local reminders panel to add, review, or dismiss reminders.
* **`+ New chat`**: Starts a new conversation session.
* **Conversation History List**:
  * **Single-click** a conversation to load it.
  * **Double-click** a conversation title to rename it inline (`Enter` to save, `Esc` to cancel).
  * **`↓` (Export)**: Exports the full conversation as a Markdown (`.md`) file.
  * **`×` (Delete)**: Deletes the conversation from local SQLite history.
* **Bottom Status Indicator**: Shows live **Ollama** connectivity and detected Ollama version.

### Top Bar (Left to Right)
* **Model Selector Dropdown** (e.g., `phi4-mini:4b`, `qwen3.5:4b`): Switches between installed local Ollama models (and optional cloud models if configured in Settings).
* **`File Approvals`**: Opens the **File Approvals & Access Policy** dialog. Displays a `(1)` badge whenever the AI proposes creating, writing, or updating a file so you can inspect the unified diff and click **Approve & Execute** or **Deny**.
* **`Web ON` / `Web OFF`**: Toggles web search for up-to-date lookups and opens web search configuration.
* **`Memory`**: Opens the memory review modal for the active conversation to inspect, approve, or clear saved facts.
* **`Runtime`**: Opens the execution timeline showing tool calls, latency, token usage, and backend status.
* **`⚙ Settings`**: Opens the scrollable Settings modal:
  * **Theme (`Dark` / `Light`)**: Switches the UI between dark mode and light mode immediately.
  * **Approved folders file access**: Controls approval vs. automatic vs. read-only file access.
  * **Local API & Ollama Defaults**: Displays the local API URL (`http://127.0.0.1:8175`), API token, `Keep-alive` timer, and custom system prompt prefix.
  * **Cloud Keys & Routing**: Optional API keys for OpenAI, Anthropic, and Gemini (cloud routing defaults to `0%` / local-only).

### Main Chat Area & Footer
* **Assistant Response Header**: Displays `AGENT (<model_name> (Ollama discovered)) YYYY-MM-DD HH:MM:SS AM/PM` at the top of every model response, followed by token speed and timing metrics (`TTFT`, `tok/s`, output/prompt tokens).
* **Message Composer (`Message AgentSys...`)**: Press **`Enter`** to send (**`Shift + Enter`** for a newline). Click **`Stop`** while streaming to abort generation immediately.
* **Bottom System Resource Bar**: Shows real-time free system **RAM** (MiB) and currently **LOADED** Ollama models so you can monitor memory usage on 16 GB systems.

---

## 8. Quick Troubleshooting (All Platforms)

| Symptom | Cause | Fix |
| :--- | :--- | :--- |
| **Bottom-left shows `Ollama offline`** | Ollama background daemon is not running | Run `ollama serve` (Linux/macOS) or start Ollama from the Start Menu (Windows), then refresh. |
| **Model dropdown is empty** | No models downloaded in Ollama yet | Run `ollama pull phi4-mini:4b` in terminal and reload AgentSys. |
| **`Port 8175 already in use`** | An earlier backend instance is still running | Stop the old `uvicorn` / `AgentSysBackend` process before starting a new one. |
| **File read/write says `outside the approved folders`** | Target folder has not been added yet | Click **Folders** in the left sidebar and add the parent directory first. |