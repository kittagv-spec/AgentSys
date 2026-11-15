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

## Phase 1 update (2026-11-14)
- The backend now runs as a separate **sidecar process** (`app/desktop/sidecar.py`) supervised by a **Windows Job Object** (`app/desktop/jobserver.py`, `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`). If the shell dies, the OS terminates the sidecar; verified by killing the shell and confirming the sidecar exits.
- The shell requests a graceful sidecar shutdown (`POST /api/shutdown`) on window close, which checkpoints WAL and exits; the job object is the hard backstop.
- Still no Tauri, MSI/NSIS, code signing, auto-update, or SmartScreen evidence. The Tauri decision remains open for Phase 1/2.

## Validation / follow-up
- ✅ App starts terminal-free from the shortcut; window titled "AgentSys"; API + UI healthy (verified 2026-11-13/14).
- ✅ Data-root behavior matches ADR-001 (SQLite DB, tool_scope.json, web_switch.json, app.log under `%LOCALAPPDATA%\AgentSys\prototype`).
- ✅ Sidecar Job Object: shell crash kills the backend (2026-11-14); graceful `/api/shutdown` checkpoints WAL.
- ✅ Portable release build (`scripts/build_release.ps1`) starts from a copied folder; `AgentSysStart.bat` uses relative paths.
- ✅ Per-user install/uninstall: `scripts/install.ps1` copies the release, creates desktop/Start Menu shortcuts, and registers an Add/Remove Programs entry under HKCU; `scripts/uninstall.ps1` removes shortcuts, files, and the registry key. Tested both directions.
- ✅ NSIS installer (`dist\AgentSys-0.1.1-setup.exe`, rebuilt 2026-11-14 22:29:55, SHA256 `D0212184762971ABBD51CD5E336941959442141DB8CD01648DBD7D719F061E0D`) and MSI (`dist\AgentSys-0.1.1.msi`, rebuilt 22:26:00, SHA256 `1238055C18085ACAC5203D7689F9D45585EF8B798AE932287B7D40FDAAF840C4`) built from current source; ZIP `dist\AgentSys-0.1.1-win-x64.zip` (22:25:57, SHA256 `A67006A848890FCBC1C1E063451FB460FC129C5B4905E4545865C7A8D411D62B`). Defender custom scans: no threats.
- ✅ Silent NSIS install (`/S`) and uninstall verified (install dir/shortcuts/HKCU ARP removed, `%LOCALAPPDATA%\AgentSys\prototype` data preserved). Silent MSI install/uninstall verified (install dir/shortcut/ARP removed, data preserved). Uninstall cleanup fixes applied in `installer/AgentSys.nsi` and `installer/AgentSys.wxs`.
- ⏳ **Code signing deferred (required before public distribution).** SmartScreen/antivirus reputation evidence and clean-machine regression pending (Windows Sandbox requires elevation / no clean VM).
- ⏳ Phase 1/2: Tauri sign-off/migration only if signing/auto-update/installer or cold-start/crash targets require it. Optional per-user MSI ICE38/ICE64 hardening (HKCU keypaths).
