# ADR-009: Staged cloud adapters

- **Status:** Accepted
- **Source:** Product Plan v1.3, Architecture v1.3, Execution Plan v1.3

## Context
Several cloud providers have been listed, creating ongoing compatibility and maintenance cost for an optional feature.

## Decision
If cloud support ships, implement an OpenAI-compatible adapter first and Anthropic second. Cloud models generate text only in V1; tool execution remains local and subject to the local policy engine.

**Amendment (approved):** Cloud stays disabled by default. Exact prompt and excerpts are previewed; each request requires one-time user approval via the approval chip before any cloud traffic is sent. Keys must be stored in Windows Credential Manager (never in config files or .env). The first adapter implemented is OpenAI; Anthropic is staged second. Zero cloud traffic without explicit approval is verified by network capture.

## Consequences
Cloud stays disabled by default. Exact prompt and excerpts are previewed; each request requires one-time user approval via the approval chip before any cloud traffic is sent. Keys are stored in Windows Credential Manager (never in config files or .env). The first adapter implemented is OpenAI; Anthropic is staged second. Zero cloud traffic without explicit approval is verified by network capture.

## Validation / follow-up
Verify zero cloud traffic without approval by network capture and verify that keys never appear in logs or UI. Before Phase 1 launch, test the OpenAI adapter with the approval chip: the prompt preview must match the exact outbound request, and the adapter must be disabled (no SSE delta, no tool result) when the user denies.
