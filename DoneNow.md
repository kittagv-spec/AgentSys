# AgentSys - Completed Work Record

Release: 0.1.7
Date: 16 November 2026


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

Current version: 0.1.7

Changes:
- Build script reads VERSION automatically.
- Frontend package.json synchronised.
- Frontend package-lock.json synchronised.
- Desktop source mode reads root VERSION.
- Frozen desktop reads release VERSION.txt.
- Desktop passes AGENTSYS_VERSION to backend.
- FastAPI obtains its version from AGENTSYS_VERSION.

Verified:
- Root VERSION: 0.1.7
- package.json: 0.1.7
- package-lock.json: 0.1.7
- Desktop source version: 0.1.7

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

## 9. Host-PC Functional Acceptance — 0.1.6

Date: 16 November 2026
Environment: Host PC using the frozen 0.1.6 packaged release
Result: PASS for all executable items

1. Ollama discovery: Ollama 0.40.16 detected; 28 installed models returned.
2. Chat and streaming: `/api/chat` returned SSE `delta` and `done` events.
3. Installed-app Tavily search: Web switch enabled and the AgentSys agent loop completed `web_search` with successful `tool_start`, `tool_end`, and `done` events.
4. Ingestion and indexing: acceptance corpus indexed successfully with 1 document and 1 chunk.
5. Retrieval and citations: search returned a non-abstained result with source path and heading metadata.
6. Web end-to-end: Tavily search completed through the runtime without an error event.

The machine did not expose a registered installed-app entry, so the frozen packaged executable under `dist\AgentSys-0.1.6` was used for this acceptance pass.

## 10. Known Warnings

- Starlette/httpx TestClient deprecation warning (third-party, non-fatal).
- ~~Python SyntaxWarning in app\desktop\run.py (unescaped backslash in HTML error message)~~ — **Fixed in source 2026-11-15 and included in 0.1.7** (`%LOCALAPPDATA%\AgentSys...` now uses an escaped backslash; output unchanged; verified with `py -W error::SyntaxWarning`).

## 11. Baseline and Preservation

Current baseline: AgentSys 0.1.7.

- Preserve 0.1.6 and 0.1.7 release artifacts.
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

## 18. Pytest temporary-directory ACL root-cause investigation — IN PROGRESS

Date: 16-Nov-2026

### Problem reproduced
- D:\AgentSys\.pytest-tmp became ACL-restricted again.
- Root and 25 inspected pytest child directories reported protected ACL inheritance.
- Root owner: KIRON-PC\NXTGN.
- Root DACL contained only:
  - OWNER RIGHTS — Full Control
  - SYSTEM — Full Control
  - BUILTIN\Administrators — Full Control
- Normal user access was not explicitly present in the DACL.

### Audit configuration
- Windows File System auditing enabled for Success and Failure.
- Target directory: D:\AgentSys\.pytest-tmp.
- Audit principal: Everyone.
- Audited rights: ChangePermissions and TakeOwnership.
- Inheritance enabled for child directories and files.
- Audit configuration verified successfully.

### Event investigation
- Event 4663 successfully captured.
- Controlled test identified PowerShell PID 5360.
- PowerShell was an interactive process launched by Explorer.
- Process creation time: 15-Nov-2026 09:51:33.
- Events at 23:58:54 and 23:58:56 corresponded to the controlled audit test.
- Another WRITE_DAC / WRITE_OWNER event appeared at 00:00:45.
- No matching Event 4670 was captured.
- No evidence currently establishes which process caused the original ACL restriction.

### Security and backup inventory
- Microsoft Defender active with real-time protection enabled.
- Windows Search Indexer running.
- Adobe Collaboration Sync processes present.
- Google Updater tasks present.
- Windows Backup service stopped during inspection.
- No backup, antivirus or monitoring process has been identified as the cause.
- No security exclusions or protection settings changed.

### Current decisions
- Preserve existing ACL backups.
- Keep targeted auditing enabled.
- Do not reset ACLs during evidence collection.
- Do not disable Defender or add exclusions.
- Avoid attributing the problem to PowerShell based solely on controlled-test events.

### Pending investigation
1. Extend targeted auditing to %TEMP%\pytest-of-NXTGN.
2. Capture a genuinely new unexpected ACL modification.
3. Examine Event 4670 and related Event 4663 records.
4. Identify the actual executable and process responsible.
5. Determine whether backup, antivirus, indexing or another process is involved.
6. Repair permissions only after preserving relevant evidence.
7. Run repeatability tests after the cause is understood.

Status: IN PROGRESS — ROOT CAUSE NOT IDENTIFIED.

## 19. Phase 6 — Memory

Date: 16 November 2026
Result: PASS

Implemented:
- Rolling per-conversation context summary based on recent user messages.
- Candidate extraction from user messages only; assistant messages are excluded.
- Sensitive-data detection for credentials and personal identifiers.
- Sensitive candidates are stored only as a redacted marker and flagged for policy handling.
- Memory context endpoint: `GET /api/conversations/{conversation_id}/memory`.
- SQLite schema migration to version 7.

Focused memory tests passed as part of the 93-test backend regression run.

## 20. Phase 7 — Approved File Actions

Date: 16 November 2026
Result: PASS

Implemented:
- `write_text_file` tool restricted to approved folder scopes.
- Unified-diff preview endpoint: `POST /api/files/preview`.
- Exact-payload, one-time approval through the existing runtime approval and journal infrastructure.
- UTF-8 content-size limit of 256 KiB.
- Backup-on-replace using `.agentsys-backup`.
- Atomic replacement using a flushed temporary file and `os.replace`.

Focused file-action tests passed as part of the 93-test backend regression run.

## 21. Release 0.1.7 Rebuild and Validation

Date: 16 November 2026
Result: PASS

Release 0.1.7 includes the queued `app\desktop\run.py` escape correction, Phase 6 memory, and Phase 7 approved file actions.

Validation:
- Frontend TypeScript/Vite production build passed.
- Backend regression: 93 passed.
- Packaged 0.1.7 startup and API smoke test passed.
- Packaged OpenAPI version reported 0.1.7.
- Packaged memory endpoint passed.
- Packaged unified-diff preview endpoint passed.

Release artifacts:

| Artifact | SHA256 |
|---|---|
| `dist\AgentSys-0.1.7-setup.exe` | `A8EA82E93D8AA5A8E75ADC079C86A52EC30CC6ABAECFDC1CC42539BDDF8F6937` |
| `dist\AgentSys-0.1.7-win-x64.zip` | `921552C419B8B13EC964DD56C30C7728D409A5F66323CE844DF19F5352FB1680` |

The 0.1.6 artifacts remain preserved as the previous baseline.

## 22. Memory Wiring Completion

Date: 16 November 2026
Status: COMPLETE IN SOURCE — REBUILD PENDING

- Rolling memory summary is now inserted as a redacted `system` context message during chat and agent prompt assembly.
- Sensitive user messages are represented in summaries as `[redacted sensitive user message]`.
- Candidate records have explicit `candidate`, `approved`, and `discarded` states.
- Candidate review endpoint: `POST /api/conversations/{conversation_id}/memory/{candidate_id}`.
- The frontend now provides a Memory review panel with Approve and Discard actions.
- Only approved memory candidates are added to the durable approved-memory prompt section.
- Focused backend memory tests passed; frontend memory review UI compiled successfully before the later source-only Phase 8 changes.

## 23. Phase 8 — Elevated Integrations

Date: 16 November 2026
Status: COMPLETE IN SOURCE — REBUILD PENDING

- Added configurable web domain allowlist via `AGENTSYS_WEB_ALLOWED_DOMAINS` and `/api/web/allowlist`.
- Tavily searches pass approved domains through `include_domains`.
- Public page fetches reject hosts outside the configured allowlist while retaining the private-network SSRF guard.
- Search results now include numbered source attribution and a `Sources:` section for answer grounding.
- Existing knowledge-base retrieval and reminders remain approved in-app integrations.
- Focused allowlist/source-attribution tests passed.

## 24. Phase 10 — Packaging and Hardening Validation

Date: 16 November 2026
Status: VALIDATED AGAINST 0.1.7 DATA PATH

Backup/restore validation:
- Created a schema-v7 database containing a phase10 backup marker.
- Created an archive with `scripts\backup_data.py`.
- Removed the database and restored it with `scripts\restore_data.py`.
- SQLite `PRAGMA integrity_check` returned `ok`.
- The phase10 backup marker was recovered successfully.
- Restore created the documented safety-copy behavior when replacing an existing database.

Upgrade/rollback procedure:
- Upgrade: install the new release over the existing per-user installation; the `%LOCALAPPDATA%\AgentSys` data root is outside the install directory and remains intact.
- Rollback: close AgentSys, reinstall the preserved previous release artifact, and restore the latest backup only if required.
- Uninstall retains user data unless `-RemoveData` is explicitly supplied.

## 25. Post-task Regression

Date: 16 November 2026

- Complete backend regression: **106 passed**.
- Backup/restore validation: SQLite integrity `ok`; phase10 marker recovered.
- Frontend memory review UI build had already passed before the source-only Phase 8 backend changes.
- No release rebuild was performed, per instruction; the current source is ahead of the packaged 0.1.7 artifacts.

Status: PASSED — SOURCE VALIDATED; PACKAGED RELEASE REBUILD PENDING
