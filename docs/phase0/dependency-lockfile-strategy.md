# Phase 0: Dependency and lockfile strategy

## Baseline policy
- Pin exact dependency versions; avoid floating runtime dependency ranges.
- Commit generated lockfiles alongside manifests so clean installs are repeatable.
- Record runtime/toolchain versions used for a release build.
- Do not finalize a Python lock until the Windows compatibility spike chooses Python 3.13 or 3.14 and the PDF/vector dependencies are tested.

## Candidate lockfiles
- Frontend: `package.json` plus the chosen package manager's committed lockfile; select the manager when the React/Vite/Tauri shell is initialized.
- Rust/Tauri: commit `Cargo.lock` for the desktop application.
- Python: use a reproducible, hashable lock format compatible with the selected Python version; choose and validate the tool during the Windows dependency spike.

## Open Phase 0 decisions
- Select the Python lock-generation tool after testing Python 3.13 and 3.14 with the required Windows packages.
- Select the JavaScript package manager before frontend dependencies are installed.
- Verify clean installation from the lockfiles on a clean Windows environment.

## Status
This is a preliminary policy record, not a completed dependency compatibility result. See ADR-006 for the Python runtime decision. No application dependencies have been installed by this step.
