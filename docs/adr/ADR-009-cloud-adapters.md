# ADR-009: Staged cloud adapters

- **Status:** Proposed / Open
- **Source:** Product Plan v1.3, Architecture v1.3, Execution Plan v1.3

## Context
Several cloud providers have been listed, creating ongoing compatibility and maintenance cost for an optional feature.

## Proposed decision
If cloud support ships, implement an OpenAI-compatible adapter first and Anthropic second. Cloud models generate text only in V1; tool execution remains local and subject to the local policy engine.

## Consequences
Cloud stays disabled by default. Exact prompt and excerpts are previewed; document excerpts need separate approval; each request requires one-time approval; keys are stored in Windows Credential Manager.

## Validation / follow-up
Approve or reject the proposal. Verify zero cloud traffic without approval by network capture and verify that keys never appear in logs or UI.
