# ADR-001: Installed Windows application and LocalAppData data root

- **Status:** Locked
- **Source:** Product Plan v1.3, Architecture v1.3

## Context
AgentSys V1 targets one local user on Windows 11. Portable and removable-drive operation is not a V1 requirement.

## Decision
Ship an installed Windows desktop application. Store AgentSys-owned data under `%LOCALAPPDATA%\\AgentSys`, behind a configurable internal data-root abstraction. Ollama model files remain under the user's separately managed Ollama location.

## Consequences
Installation, upgrade, rollback, clean uninstall, and data-retention behavior must be tested. The data root is not to be silently moved or duplicated.

## Validation / follow-up
Phase 0 packaging spike must verify LocalAppData permissions and install/uninstall behavior. No packaging evidence recorded yet.
