# ADR-010: Desktop shell — pywebview one-process app for Phase 0

- **Status:** Accepted (2026-11-14)
- **Source:** Phase 0 packaging spike review; Execution Plan v1.3.2 §packaging; prototype work (Phase 0 Steps 11-14)
- **Supersedes (for Phase 0 only):** the plan's Tauri + directory-based Python sidecar packaging path

## Context
The plans specify a Tauri shell with a Python sidecar as the installable deliverable, and the Phase 0 exit criteria include install/start/stop, LocalAppData access, upgrade/uninstall, cold start, and antivirus/SmartScreen observations. The working prototype instead ships as a single `pythonw` process (`app/desktop/run.py`) that hosts the FastAPI backend (127.0.0.1:8175), a static UI server (127.0.0.1:8176), and a native WebView2 window via pywebview 6.2.1 — no terminal windows, closing the window exits everything.

## Decision
Bless the **pywebview one-process desktop app on Python 3.12** as the Phase 0 deliverable (see ADR-006 for the 3.12-shell / 3.13-backend runtime split). "Installable" for Phase 0 means: the app starts from a desktop shortcut (`AgentSysStart.bat` → `pythonw app/desktop/run.py`) with no terminal windows and no Node runtime required. The Tauri + sidecar spike (install/upgrade/uninstall/SmartScreen evidence) is **deferred to Phase 1/2** and is not a Phase 0 exit blocker.

## Consequences
- No installer yet: distribution is a folder + shortcut; upgrade/uninstall behavior is manual until the Tauri (or equivalent installer) work lands.
- pywebview's WebView2 runtime is an OS-provided dependency on Windows 11; no bundling needed.
- Data already lives under `%LOCALAPPDATA%\AgentSys` per ADR-001, so the LocalAppData contract is already satisfied by the current app.
- Security-relevant surface is unchanged: backend listens on 127.0.0.1 only (SR-01); the webview loads only `http://127.0.0.1:8176` (SR context for threat-model §2.1/2.2).
- Revisit if Phase 1 requires code signing, auto-update, or an MSI/NSIS installer.

## Validation / follow-up
- ✅ App starts terminal-free from the shortcut; window titled "AgentSys"; API + UI healthy inside the process (verified 2026-11-13/14).
- ✅ Data-root behavior matches ADR-001 (SQLite DB, tool_scope.json, web_switch.json, app.log under `%LOCALAPPDATA%\AgentSys\prototype`).
- ⏳ Phase 1/2: installer packaging, upgrade/uninstall tests, cold-start timing, SmartScreen/antivirus observations (carried over from the plan's packaging spike).
