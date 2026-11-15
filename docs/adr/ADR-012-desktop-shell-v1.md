# ADR-012: Desktop shell for V1 — retain pywebview, defer Tauri

- **Status:** Accepted (2026-11-14)
- **Source:** Execution Plan v1.3.2 Phase 1; ADR-010; Phase 1 Stage B sidecar/Job Object work

## Context
The Execution Plan names Tauri 2 as the Phase 1 shell. ADR-010 already accepted a pywebview one-process shell for Phase 0, and Phase 1 Stage B added a separate backend sidecar supervised by a Windows Job Object. Tauri would require Rust, a Tauri CLI, WebView2 bundling, and a rework of the sidecar contract; none of that is required to satisfy the security and lifecycle goals already met by the current shell.

## Decision
**Retain pywebview for the V1 desktop shell.** The Tauri migration is deferred until one of the following is true:
- code signing / auto-update / MSI/NSIS packaging is required;
- the Python shell cannot meet a cold-start, crash-recovery, or antivirus/SmartScreen target;
- the sidecar contract needs OS-level isolation beyond the Job Object.

The pywebview shell keeps: separate backend sidecar process, Job Object kill-on-close, graceful `/api/shutdown` with WAL checkpoint, loopback-only API, token auth, and relative-path release layout.

## Consequences
- V1 ships with the existing shell; no Rust toolchain or Tauri build in the critical path.
- Tauri-specific hardening (Rust sidecar supervision, WebView2 fixed runtime, updater) is out of V1 scope.
- The sidecar interface (`sidecar.py`, `PORT`, `AGENTSYS_API_TOKEN`, `/api/shutdown`) is the migration seam if Tauri is adopted later.

## Validation / follow-up
- ✅ Sidecar + Job Object verified (shell crash kills sidecar).
- ✅ Graceful shutdown checkpoints WAL.
- ✅ Portable release starts from a copied folder.
- ✅ Phase 1 exit (2026-11-14): NSIS/MSI installers built and uninstall-smoke-verified for internal unsigned release.
- ⏳ Revisit/migrate only if code signing, auto-update, SmartScreen/installer constraints, or cold-start/crash targets force Tauri (signing/SmartScreen deferred; required before public distribution).