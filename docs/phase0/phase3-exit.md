# Phase 3 — Bounded Agent Runtime: Exit Record

**Date:** 2026-11-15  
**Source:** Execution Plan v1.3.2 §4 (Phase 3), Architecture v1.3.2 §4/§8/§12, ADR-004.

## Delivered

| Area | Module | Notes |
|------|--------|-------|
| Run state machine | `app/backend/run_state.py` | Received → Planning → Awaiting policy → Awaiting approval → Executing → Observing → Replanning → Answering → Validating → Complete/Failed/Cancelled/Denied/Budget exhausted. Transitions are code; illegal edges raise `TransitionError`. |
| Durable journal | `app/backend/run_store.py`, `store.py` migration v5 | `runs`, `run_steps`, `audit_events`, `step_approvals`. Every state change and step result is written before the next action (§4.4). |
| Typed tool registry | `app/backend/contracts.py`, `tool_registry.py` | Versioned contracts: name/version, Pydantic-style schema, risk tier, side-effect class, scopes, timeout, output cap, switch, owner. Built-ins: `calculate` (AST, safe) and `echo` (diagnostic). |
| Policy engine | `app/backend/policy.py` | Deterministic allow/deny/require-approval from contract + switch + scope + tier + budget. Non-switchable (Fixed-On). |
| Approval service | `app/backend/approvals.py` | Payload hash (normalized action), nonce, expiry, one-time atomic consume; altered payload / replay / expiry all refused. |
| Planner + recipes | `app/backend/planner.py` | Recipe-first routing; typed slots; free-form plans capped at 3 steps, hard plan cap 5; one repair budget. |
| Run manager / executor | `app/backend/run_manager.py` | Per-tool timeout (thread-isolated), run deadline, retry-once on transient, cancellation token, output cap, journal-before-next-action. |
| Crash recovery | `run_manager.recover_interrupted` | Awaiting approval → expired; write-interrupted → failed (never auto-resumed); planning/observing/answering → resumable. |
| API | `main.py` `/api/runtime/*` | tools, recipes, runs (create/list/detail), execute (SSE), cancel, approvals (list/approve/deny), audit, recover. |
| UI | `components/ActivityTimeline.tsx`, `types.ts`, `api.ts`, `styles.css` | Run list + per-run timeline: state, steps, decisions, error classes, durations, approvals, audit. |
| Service bridge | `runtime_service.py` | Offered-tools filter, recipe/free-form planning, execution, inspection. |

## Verification

- `app/backend/test_phase3.py`: **40/40 pass** — state-machine transitions and illegal edges; step-cannot-execute-without-policy-allow; tool contract validation (unknown arg, missing required, bad type); registry has no unknown tool; calculator determinism + injection block; policy allow/deny/require-approval + 500-case Fixed-On invariant; planner bounding + recipe typed slots + keyword routing; approval payload binding / altered payload / expiry / unknown tool / stable hash; run completes within budget; step-budget cap; cancellation stops before next step; retry-on-transient then success; hard failure stops plan; deadline exhausted; clamp never widens; recovery (approval expired, resumable); restart journal survives reopen; audit records transitions; independent run creation.
- `app/backend/test_smoke.py`: **25/25 pass** (unchanged) — combined **65/65**.
- Frontend `npm run build`: pass.
- `scripts/verify_cloud_traffic.py`: pass (offline; unchanged ADR-009 behavior).

## Exit criteria (Execution Plan §4 Phase 3)

| Criterion | Status | Evidence |
|-----------|--------|----------|
| Multi-step test task succeeds with every step inspectable | Met | `test_run_completes_within_budget`, timeline UI. |
| Malformed, unknown, disabled and stale-approval calls blocked and logged | Met | policy + contract + approval tests; audit events. |
| Cancellation and budget exhaustion tested | Met | `test_cancellation_stops_before_next_step`, `test_step_budget_caps_execution`, `test_budget_deadline_exhausted`. |
| No tool starts after cancellation | Met | token checked between steps and inside the tool wrapper. |
| Crash-recovery rules verified | Met | `test_recovery_expires_awaiting_approval`, `test_recovery_marks_resumable`, `test_restart_journal_survives_reopen`. |

## Deferred / follow-up

- Wiring the local Ollama model as the planner (proposal → plan) so runs can be created from natural language without a client-supplied plan. The manager, journal, policy and approvals are model-agnostic and tested with scripted runners; the HTTP `execute` endpoint accepts a resolved plan today.
- Document recipes (document question, summarize, compare, find across files) are stubbed to the echo tool until the Phase 4/5 retrieval tools exist; the framework is in place and tested.
- Path-scoped file tools (list_directory, read_text_file) are not yet registered as Phase 3 contracts; they remain in `tools.py` and can be wrapped when Phase 4/7 lands.
- Schema migration v5 adds `step_approvals`; the existing ADR-009 `cloud_approvals` table is unchanged and both coexist.