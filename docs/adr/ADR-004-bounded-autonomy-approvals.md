# ADR-004: Bounded autonomy and one-time approvals

- **Status:** Core trust rule Locked; non-switchable policy amendment Proposed
- **Source:** Product Plan v1.3, Architecture v1.3, Execution Plan v1.3

## Context
A model is an untrusted proposer. Prompts alone cannot authorize tool use or safely control execution.

## Decision
The locked rule is that deterministic backend code authorizes tools, approves actions, and advances the runtime state machine. Runs use bounded steps, retries, timeouts, deadlines, cancellation, and payload-bound one-time approvals.

## Proposed amendment (not approved)
Make the policy engine, tool validation, path scope, and approval service fixed On in release builds. Recipe-first planning and a three-step cap for free-form planning are also proposals in the v1.3 plans.

## Consequences
No command execution, arbitrary filesystem access, deletion, or autonomous irreversible actions in V1. Every write requires preview, exact-payload approval, backup, and recovery.

## Validation / follow-up
Security regression and policy property tests are required. Obtain an explicit decision on the proposed amendment and planning limits before treating them as new baseline commitments.
