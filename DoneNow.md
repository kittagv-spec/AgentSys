# AgentSys - Completed Work Record

Release: 0.1.6
Date: 15 November 2026


## 1. Application Architecture

- Desktop: Python 3.12 with pywebview.
- Backend: Python 3.13 with FastAPI and Uvicorn.
- Frontend: 127.0.0.1:8176.
- Backend API: 127.0.0.1:8175.
- Backend packaged as a separate executable.
- Desktop supervises backend through Windows Job Object.
- Graceful shutdown through backend shutdown API.
- WebView2 used for desktop rendering.
- WebView2 Evergreen Bootstrapper included in installer.
- No globally installed Python required.
- User data under %LOCALAPPDATA%\AgentSys preserved during uninstall.

Architecture decisions:
- ADR-006: Python 3.13 backend, Python 3.12 desktop.
- ADR-010: pywebview, supervised backend and graceful shutdown.
- ADR-012: retain pywebview for V1; defer Tauri.

## 2. Backend and Ingestion Corrections

Fixed:
- CSV quoted-field extraction.
- TSV tab-delimiter handling.
- Chunk overlap duplication.
- Invalid chunk parameter validation.

Added tests:
- test_extract_csv_preserves_quoted_fields
- test_extract_tsv_uses_tab_delimiter
- test_chunk_overlap_is_correct
- test_chunk_rejects_invalid_parameters

Full backend test result: 102 passed, 1 warning.

## 3. Desktop Startup Correction

Updated app\desktop\run.py:

- UI server binds before readiness testing.
- serve_forever() runs in a dedicated daemon thread.
- start_ui() no longer blocks the main thread.
- Added stop_ui() for controlled shutdown.
- UI server releases its socket during shutdown.
- UI readiness checked during startup.

Manual smoke test:
- UI starts without blocking.
- Port 8176 returns HTTP 200.
- HTML received successfully.
- Server stops and port is released.

## 4. WebView2 Installer Correction

- Identified missing WebView2 runtime in initial Sandbox testing.
- Included official Microsoft Evergreen Bootstrapper.
- Verified its Authenticode signature.
- Installer checks for WebView2 runtime.
- Installs runtime when required.
- Verifies runtime after installation.
- Shared runtime is preserved during uninstall.


## 5. Centralised Version Management

Single source of truth:

D:\AgentSys\VERSION

Current version: 0.1.6

Changes:
- Build script reads VERSION automatically.
- Frontend package.json synchronised.
- Frontend package-lock.json synchronised.
- Desktop source mode reads root VERSION.
- Frozen desktop reads release VERSION.txt.
- Desktop passes AGENTSYS_VERSION to backend.
- FastAPI obtains its version from AGENTSYS_VERSION.

Verified:
- Root VERSION: 0.1.6
- package.json: 0.1.6
- package-lock.json: 0.1.6
- Desktop source version: 0.1.6

## 6. Release 0.1.6 Build

Frontend:
- TypeScript compilation passed.
- Vite production build passed.
- 490 modules transformed.

Backend:
- 102 tests passed.
- One non-fatal deprecation warning.

Additional checks:
- Python syntax checks passed.
- PowerShell build script syntax passed.
- Frozen release build completed.

Release artifacts:

| Artifact | Location |
|---|---|
| Release | D:\AgentSys\dist\AgentSys-0.1.6 |
| ZIP | D:\AgentSys\dist\AgentSys-0.1.6-win-x64.zip |
| Installer | D:\AgentSys\dist\AgentSys-0.1.6-setup.exe |

Installer size: 32,685,700 bytes.
ZIP size: 40,425,998 bytes.

Desktop executable:
D:\AgentSys\dist\AgentSys-0.1.6\app\desktop\AgentSysDesktop\AgentSysDesktop.exe

Backend executable:
D:\AgentSys\dist\AgentSys-0.1.6\app\backend\AgentSysBackend\AgentSysBackend.exe

Previous 0.1.5 release preserved.


## 7. Windows Sandbox Acceptance Test

AgentSys 0.1.6 installed successfully.

Verified:
- Installer completed.
- Desktop launched and rendered correctly.
- Backend sidecar started.
- Frontend returned HTTP 200.
- Backend OpenAPI endpoint responded.
- Backend version reported 0.1.6.

Backend response:
- Title: AgentSys
- Version: 0.1.6

Frontend response:
- HTTP 200
- HTML response: 596 bytes

Process relationship:
AgentSysDesktop.exe
    └── AgentSysBackend.exe

## 8. Tavily Web Search

Existing Tavily integration retained.

Backend implementation:
app\backend\web_tools.py

Environment locations searched:
- %LOCALAPPDATA%\AgentSys\prototype\.env
- D:\AgentSys\.env
- D:\Keys\.env
- %USERPROFILE%\.continue\.env

Host-PC verification:
- D:\Keys\.env exists.
- TAVILY_API_KEY exists and has a value.
- Backend get_env() successfully retrieved it.
- Key length: 58 characters.
- Secret value was not exposed.

Windows Sandbox cannot automatically access the host PC's D:\Keys\.env.

No new key or source modification required.

## 9. Outstanding Tests

1. Actual Tavily search from installed AgentSys on host PC.
2. Ollama connectivity and model discovery.
3. Chat response and streaming.
4. Document ingestion and indexing.
5. Knowledge-base retrieval and citations.
6. Web search end-to-end operation.
7. ~~Final shutdown and port-release verification~~ — **DONE 2026-11-15 (Windows Sandbox):** desktop closed via window X; AgentSysDesktop and AgentSysBackend terminated, ports 8175 and 8176 released (process + port checks empty). Job Object kill-on-close and graceful-shutdown API verified in the packaged build.

## 10. Known Warnings

- Starlette/httpx TestClient deprecation warning (third-party, non-fatal).
- ~~Python SyntaxWarning in app\desktop\run.py (unescaped backslash in HTML error message)~~ — **Fixed in source 2026-11-15** (`%LOCALAPPDATA%\AgentSys...` now uses an escaped backslash; output unchanged; verified with `py -W error::SyntaxWarning`). The fix is **not** in the 0.1.6 artifacts — 0.1.6 stays frozen as baseline per section 11; the fix ships in the next rebuild.

## 11. Baseline and Preservation

Current baseline: AgentSys 0.1.6.

- Preserve 0.1.5 and 0.1.6 release artifacts.
- Do not rebuild without a specific correction or feature requirement.
- Back up project files before modifications.
- Continue using PowerShell for project operations and source changes.

---

End of completed-work record.


## 12. Final 0.1.6 Sandbox Acceptance — Clean Shutdown

Final shutdown test completed successfully on 15 November 2026.

Test procedure:
- Started AgentSys 0.1.6 in Windows Sandbox.
- Confirmed desktop and backend processes were running.
- Closed AgentSys using the desktop window X button.
- Checked remaining processes and listening ports.

Results:

| Criterion | Result |
|---|---|
| AgentSysDesktop terminated | PASS |
| AgentSysBackend terminated | PASS |
| Port 8175 released | PASS |
| Port 8176 released | PASS |

Both process checks and port checks returned empty results after shutdown.

**Conclusion:** Desktop shutdown correctly terminates the backend sidecar and releases both application ports.

Final 0.1.6 Sandbox installation, startup, rendering, backend version and clean-shutdown acceptance tests are complete.


## 13. Windows Sandbox — In-Place Upgrade Test

**Date:** 15 November 2026  
**Upgrade:** AgentSys 0.1.5 → AgentSys 0.1.6  
**Environment:** Windows Sandbox

Result: PASS

- AgentSys 0.1.5 used as the starting installation.
- AgentSys 0.1.6 installed over the existing installation.
- Upgrade completed successfully.
- AgentSys 0.1.6 launched and worked correctly after upgrading.

**Outstanding:** Silent uninstall and verification that user data under `%LOCALAPPDATA%\AgentSys` is preserved.


### Silent Uninstall Test

Result: PASS — uninstall executed silently in Windows Sandbox.

**User-data preservation:** Awaiting confirmation.


### Silent Uninstall — Windows Sandbox

Result: PASS — silent uninstall executed successfully.

### User-data Preservation

Status: **Verified by source inspection 2026-11-15; one seeded-data Sandbox pass remains for runtime proof.**

- Source verification: the 0.1.6 uninstaller is built from `installer\AgentSys.nsi` (the frozen pipeline's only NSIS script). Its uninstall section removes only the desktop/Start Menu shortcuts, the HKCU ARP key, and `$INSTDIR` (`$LOCALAPPDATA\Programs\AgentSys`). It **never references the data root `%LOCALAPPDATA%\AgentSys`** — preservation is by construction, consistent with the 0.1.1 host uninstall test where `%LOCALAPPDATA%\AgentSys\prototype` data was preserved.
- To close the runtime proof, Ollama is NOT required — user data can be seeded offline:
  1. Install 0.1.6, launch, dismiss the first-run wizard.
  2. Send any chat message (Ollama offline → the error/partial assistant message is still persisted by design).
  3. Create a reminder (works fully offline).
  4. Run silent uninstall.
  5. Verify `%LOCALAPPDATA%\AgentSys\prototype\agentsys.db` still exists, then reinstall and confirm the conversation + reminder reappear in the UI.

> **Runtime proof COMPLETED 2026-11-15 — see section 15.**


## 14. Offline Runtime and Desktop Timeline Acceptance — 0.1.6

Date: 15 November 2026
Environment: Windows Sandbox
Result: PASS

- Authenticated runtime tools and recipes endpoints.
- Confirmed built-in echo tool and recipe.
- Created and executed offline echo run without Ollama.
- Run ID: 67de05425c8045839c036f1a0d4e9880
- Execution state: complete.
- Echo output verified exactly.
- Audit events verified: run.created, run.plan, step.finished.
- Desktop Run Timeline verified visually.
- UI displayed Complete, echo, ALLOW, 0ms and the exact output.
- No Ollama installation or external model service required.

Conclusion: Offline runtime execution, audit recording and desktop timeline
integration passed on AgentSys 0.1.6.


## 15. Uninstall → Reinstall → Data Preservation → Run Recovery — 0.1.6

Date: 15 November 2026
Environment: Windows Sandbox
Result: PASS

- Reinstalled AgentSys 0.1.6 after a successful silent uninstall.
- Existing user data directory retained; SQLite database unchanged
  (agentsys.db SHA256: 94C8E7B2F73F506C25C8B17E443ECECADA50A5C09C3ED3AB78B512FAE3ED37FA).
- Existing API token unchanged
  (SHA256: 9A9888ED5337A392314E980A85DDE9F0BCBAAC96549692CEBE9C8509C15EBB7C).
- Application launched successfully after reinstall.
- Previous offline runtime run recovered in the Run Timeline: state Complete,
  recipe echo, output AGENTSYS-0.1.6-OFFLINE-ECHO-TEST, decision ALLOW.

Conclusion: uninstall → reinstall → database preservation → API token
preservation → historical run recovery all verified in the packaged build.

SmartScreen behaviour remains NOT VERIFIED — Windows Sandbox did not provide a
reliable environment for that check; SmartScreen/MotW capture is routed to the
code-signing workstream (PendingList §2.4) on the host PC.


## 15. AgentSys 0.1.6 — Reinstall and Historical Recovery Acceptance

Date: 2026-11-15

Status: PASS

Verified in Windows Sandbox:

- Reinstalled AgentSys 0.1.6 after successful silent uninstall.
- Existing user data directory was retained.
- SQLite database remained unchanged.
- Database SHA256:
  94C8E7B2F73F506C25C8B17E443ECECADA50A5C09C3ED3AB78B512FAE3ED37FA
- Existing API token remained unchanged.
- API token SHA256:
  9A9888ED5337A392314E980A85DDE9F0BCBAAC96549692CEBE9C8509C15EBB7C
- Application launched successfully after reinstall.
- Previous offline runtime diagnostic appeared in Run Timeline.
- Recovered run state: Complete.
- Recipe: echo.
- Recovered output: AGENTSYS-0.1.6-OFFLINE-ECHO-TEST.
- Tool decision: ALLOW.

Conclusion:
Uninstall -> reinstall -> database preservation -> API token preservation -> historical run recovery verified.

SmartScreen behaviour remains NOT VERIFIED because Windows Sandbox did not provide a reliable test environment for that check.


## 16. Pytest temporary-directory ACL repair and regression — PASSED

Date: 15-Nov-2026

### ACL repair
- Backed up original ACLs to `acl-backup-20261115`.
- Reset ACLs on `D:\AgentSys\.pytest-tmp` and `%TEMP%\pytest-of-NXTGN`.
- Processed 355 project-temp entries and 131 user-temp entries.
- Zero ACL-reset failures.
- Restored inherited permissions on both directory trees.
- Removed stale pytest temporary directories.
- Write/delete checks passed.

### Pytest configuration
- Corrected `pytest.ini` basetemp configuration.
- Replaced the hard-coded Windows profile path with `.pytest-tmp`.
- Avoided Windows backslash parsing problems.
- Added `httpx2==2.13.0` for Starlette TestClient compatibility.
- Retained existing `httpx` dependency for application networking.
- `pip check` passed.
- FastAPI TestClient import check passed.

### Backend regression
- Test collection: 102 tests.
- Execution: 102 passed.
- Duration: 13.07 seconds.
- Failures: 0.
- Errors: 0.
- No Starlette TestClient deprecation warning.

### Remaining observation
- The original process responsible for changing the temporary-directory ACLs has not been identified.
- ACL backups retained for recovery.

Status: PASSED

## 17. SmartScreen verification and public release — DEFERRED

Date: 15-Nov-2026

- AgentSys 0.1.6 installer and ZIP are validated.
- GitHub publication is deferred until further notice.
- No public repository or release has been created.
- Genuine Edge download and SmartScreen verification remain pending.
- Installer remains unsigned.
- No Windows security settings have been changed.

Resume when explicitly approved:
1. Decide on public distribution while keeping source code private.
2. Publish the release artifacts and SHA-256 checksums.
3. Download through Microsoft Edge on the host machine.
4. Verify Mark of the Web, signature and checksum.
5. Record the actual SmartScreen response.

Status: DEFERRED — NO PUBLICATION AUTHORIZED

> **Owner note (2026-11-15):** SmartScreen verification and any public release/publishing will be done **by the user personally, at their own timing**. Completely out of scope for all agent sessions — do not attempt, prepare, or resume this workstream, even the "resume steps" above, until the user explicitly takes it up.
