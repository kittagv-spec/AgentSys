# Clean-Machine Regression — Windows Sandbox Checklist

**Version under test:** 0.1.1 · **Artifact:** `dist\AgentSys-0.1.1-setup.exe` (SHA256 `D0212184762971ABBD51CD5E336941959442141DB8CD01648DBD7D719F061E0D`)
**Environment:** Windows Sandbox (feature `Containers-DisposableClientVM` = Enabled, user-confirmed 2026-11-15). Sandbox resets on close — record evidence as you go.

## Pre-flight (host)
- [ ] Re-verify installer SHA256 before copying (artifact must be unchanged).
- [ ] Confirm Ollama is **not** expected inside Sandbox: AgentSys must show its "Ollama offline" messaging gracefully (ADR-002: external dependency, detected not started).

## 1. Copy and install
- [ ] Copy `AgentSys-0.1.1-setup.exe` into the Sandbox (clipboard/ mapped folder).
- [ ] Install double-click (GUI) AND record SmartScreen/UDAC prompt wording exactly.
- [ ] Silent check: `AgentSys-0.1.1-setup.exe /S` in a second pass if desired.
- Expected: per-user dir `%LOCALAPPDATA%\Programs\AgentSys`, desktop + Start Menu shortcuts, HKCU ARP entry, VERSION.txt = 0.1.1.

## 2. Launch
- [ ] Launch from the desktop shortcut.
- Expected: ONE `pythonw` process, no terminal windows; WebView2 window "AgentSys"; API 127.0.0.1:8175, UI 127.0.0.1:8176 healthy; first-run wizard appears (fresh Sandbox = fresh data root).
- [ ] Record cold-start time (target: window visible < 10 s; note actual).

## 3. Functionality + missing dependencies
Sandbox has no Ollama and no API keys — verify graceful degradation:
- [ ] Ollama offline indicator shown (no crash, user-presentable error).
- [ ] Send a chat message → friendly "cannot reach Ollama" error, message still persisted.
- [ ] Settings modal opens; token shown; folders modal opens (add/revoke works without Ollama).
- [ ] Web toggle reports key unconfigured state correctly; cloud models section empty with no error.
- [ ] Reminders CRUD + `.ics` download works offline.
- [ ] Diagnostics banner renders (RAM/CPU values sane, no loaded-model warning).
- [ ] Phase 3 runtime: create a run with the `echo` recipe → executes offline, timeline renders, audit recorded.
- Record any missing-dependency errors verbatim (likely candidates: WebView2 runtime present in Sandbox image; check `%LOCALAPPDATA%\AgentSys\prototype\app.log`).

## 4. Normal-user permissions
- [ ] Everything above already runs as a standard user (Sandbox user is non-admin).
- [ ] Confirm no writes outside `%LOCALAPPDATA%\AgentSys` + install dir (no Program Files / HKLM writes for the NSIS per-user install).

## 5. Restart behavior
- [ ] Close the window → app exits; verify port 8175 freed and `pythonw` gone (Job Object kill-on-close).
- [ ] Relaunch → conversation history from step 3 survives (restart durability).
- [ ] Kill `pythonw` abruptly from Task Manager → relaunch; DB not corrupted; recovery path fine.

## 6. Upgrade + uninstall
- [ ] Build a test `0.1.2` (`scripts\build_installer.ps1 -Version 0.1.2`) if code changed; otherwise re-run 0.1.1 over 0.1.1 → upgrade in place, VERSION.txt/ARP updated, data preserved.
- [ ] Silent uninstall: `uninstall.exe /S` (or ARP entry) → install dir, shortcuts, HKCU ARP removed; `%LOCALAPPDATA%\AgentSys\prototype` data KEPT.

## 7. Record issues
- Log each issue with: step #, expected vs actual, exact error text, app.log excerpt.
- Rebuild 0.1.1 (or bump) only after the list is triaged; re-hash artifacts after any rebuild (`PendingList.md` §4.3).

## Evidence
Paste results/checkmarks into this file (or `files/sandbox-regression-<date>.md`) while the Sandbox session is open — the environment is disposable and unresettable afterward.
