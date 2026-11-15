# ADR-004: Bounded autonomy and one-time approvals

- **Status:** Core trust rule Locked; amendment approved (2026-11-14) for read-only auto-execution with the Web switch as web consent; approval-chip UI deferred to Phase 1
- **Source:** Product Plan v1.3, Architecture v1.3, Execution Plan v1.3

## Context
A model is an untrusted proposer. Prompts alone cannot authorize tool use or safely control execution. V1 local tools are read-only (list_directory, read_text_file). Web and write operations require explicit user consent.

## Decision
The locked rule is that deterministic backend code authorizes tools, approves actions, and advances the runtime state machine. Runs use bounded steps, retries, timeouts, deadlines, cancellation, and payload-bound one-time approvals.

**Amendment (approved, 2026-11-14):**
1. Read-only in-scope tools (`READ_ONLY_TOOLS = {"list_directory", "read_text_file"}`) executed within AGENTSYS_TOOL_ROOTS auto-execute without per-call approval.
2. **Web tools (web_search, fetch_page) in Phase 0**: the persisted Web switch (default OFF, enabled via the 🌐 Web UI and POST /api/web) is the user's explicit consent — when ON, web tools may auto-execute subject to the keyword gate; when OFF they are never offered or executed. This is recorded as the consent mechanism instead of a per-call chip.
3. All other tool calls — write operations, cloud model calls, and any future tool beyond the read-only scope — require exact-payload one-time user approval via an approval chip in the UI. The approval is recorded per-conversation and persists for the session.
4. Until the approval-chip UI exists (Phase 1), any proposed tool outside (1) and (2) is denied by the backend with a user-presentable step event ("requires approval — not yet available") rather than executed.

## Consequences
Read-only tools auto-execute as before — no UI change needed for the common case. Web tools remain strictly gated by the Web switch (SR-04). The approval-chip UI is a Phase 1 requirement and must be implemented and tested with at least one write/tool-out-of-scope scenario before the tool set expands (see phase1-backlog.md). The earlier "Proposed amendment (not approved)" duplicate section was a drafting error and has been removed; its remaining content (fixed-On policy engine, recipe-first planning, three-step cap) stays a Phase 1 proposal under review.

## Validation / follow-up
Security regression and policy property tests are required before Phase 1 expands the tool set. The backend enforces rule (4): non-read-only, non-web tool proposals are denied without execution. Test the denial path in Phase 1 alongside the approval-chip implementation.

**Phase 3 evolution (2026-11-15):** the runtime now enforces this ADR as code, not prompt. A deterministic policy engine (`app/backend/policy.py`) decides allow / deny / require-approval from the tool contract, feature switch, path scope, risk tier and run budgets; a 500-case property test asserts no proposal is ever allowed outside policy. Payload-bound one-time approvals with a nonce and expiry (`app/backend/approvals.py`) gate every elevated / controlled-write tool, and the run state machine (`app/run_state.py`) refuses any step that did not pass through `Awaiting policy`. The approval-chip UI is now delivered as the activity timeline + approval flow (`/api/runtime/*`, `components/ActivityTimeline.tsx`). See `docs/phase0/phase3-exit.md`.
