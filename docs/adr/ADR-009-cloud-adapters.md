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
- **Implemented 2026-11-14:** `/api/cloud/models` lists adapter models only when a Credential Manager key exists; the picker shows them under "Cloud (OpenAI)"; sending one opens the exact-payload approval chip; approving calls `/api/cloud/chat` exactly once and persists the user/assistant messages. With no key stored, `/api/cloud/chat` returns `ok=false` before any HTTP call (covered by `test_cloud_chat_without_configuration_sends_nothing`).
- **Tool-loop wiring (2026-11-14):** when an OpenAI key is configured, `openai_chat` is offered to the model; a proposal emits `approval_required` with the exact prompt and a server-side approval record (hash, expiry, one-time claim), and the run pauses. The UI approval chip calls `POST /api/cloud/approved`, which claims the approval before sending, so a double-approve cannot send twice. Replay and expiry are rejected.
- **Offline traffic verification (2026-11-14):** `scripts/verify_cloud_traffic.py` uses an `httpx.MockTransport` and proves: unconfigured cloud sends 0 requests; one approval sends exactly 1 request to `https://api.openai.com/v1/chat/completions` with the previewed body; replay sends 0 additional requests. Runs in CI.
- **Hardening (2026-11-14):** approvals are limited to 5 pending per conversation per 10 minutes; created/replay/expired/claim-failed events are logged with the approval id (never the prompt); the UI shows an expiry countdown.
- **Gemini (2026-11-14):** keys imported from `D:\Keys\.env` to Credential Manager (`AgentSys-Gemini`, `AgentSys-OpenAI` present; `AgentSys-Anthropic` absent). Live `/api/cloud/approved` (Gemini, real key) succeeded once: `gemini-3-flash-preview` → `OK`, audit `used` (one-shot, no prompt/payload stored). `gemini-3.8-flash` is listed but live generateContent timed out in this environment; Gemini adapter/script read timeout is configurable (`AGENTSYS_GEMINI_READ_TIMEOUT`, default 120s) and defaults prefer `gemini-3-flash-preview` fallback. **Gemini 3.8 live validation skipped per user direction.**
- **OpenAI/Anthropic (2026-11-14):** OpenAI key imported but live chat returns `429 insufficient_quota` / `credit_balance_exhausted` (no successful capture). Anthropic not configured (no key). Live provider captures remain blocked pending funded/valid keys and are deferred by user.
- **Remaining:** live network capture for OpenAI/Anthropic with funded/valid keys; retry Gemini 3.8 when network responds (skipped). Verify zero cloud traffic without approval by network capture and verify keys never appear in logs or UI (offline contract verified; live captures pending).
