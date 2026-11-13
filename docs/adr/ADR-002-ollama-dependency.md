# ADR-002: Ollama as a separately managed dependency

- **Status:** Locked
- **Source:** Product Plan v1.3, Architecture v1.3

## Context
Bundling a second model runtime and copying large model files would increase installer size and duplicate user-managed assets.

## Decision
Use Ollama as an external, separately managed local dependency. AgentSys detects its endpoint and model availability, reports diagnostics, and never duplicates model files.

## Consequences
AgentSys must handle missing, stopped, incompatible, or unreachable Ollama instances cleanly. Model identity and runtime settings must be recorded.

## Validation / follow-up
The user reports Ollama 0.40.16 and model storage at `D:\\AI_new\\Ollama\\models`. A local API request from this execution session failed with a Windows socket access-permission error; service integration remains to be verified.
