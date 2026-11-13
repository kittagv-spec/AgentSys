# ADR-003: Chat and embedding model selection

- **Status:** Chat model user-selected; Phase 0 validation open. Embedding model open.
- **Source:** Product Plan v1.3, Execution Plan v1.3, user direction on 2026-11-13

## Context
The plans require model choice to be benchmark-led on the target PC. The target is an Intel Core i7-4790S with 16 GB dual-channel DDR3 and CPU-only inference.

## Decision
Per the user's explicit instruction, use Phi-4 Mini (`phi4-mini:4b`, Q4_K_M, digest prefix `3d8405fd2f21`) as the selected chat model for the current baseline. This records a user choice; it does not claim that all comparative Phase 0 gates have passed. No embedding model has been selected; `nomic-embed-text` is the currently installed baseline candidate.

## Evidence
The supplied preliminary results report, for Phi-4 Mini with thinking off: 21.44 s cold load, 21.87 s cold first token, 0.49 s warm short-prompt first token, 7.96 tokens/s generation, 100% valid JSON, and 100% tool selection across 10 cases. The thinking-on record reports 7.86 tokens/s and the same 10-case scores.

## Consequences
Do not represent the 10-case tool check as the plan's 100-prompt structured-output evaluation. Grounded-answer quality, citation/refusal behavior, 300-token completion time, RAM, and embedding recall/throughput remain unverified. The recorded 0.07 GB RAM value requires remeasurement.

## Validation / follow-up
Validate the selected model's relevant latency, RAM, cancellation, structured-output, and grounded-answer behavior. Compare embedding candidates on a common retrieval set for Recall@5/10, indexing throughput, and RAM. Close ADR-003 only when the evidence and any approved waivers are recorded.
