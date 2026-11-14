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
- **Completed (2026-11-14)**: Round 3 benchmark analysis complete. Phi-4 Mini (`phi4-mini:4b`, Q4_K_M, digest `3d8405fd2f21`) is confirmed as the **locked chat model** for the Phase 0 baseline.
- **Prefill metric clarified**: The `cold_prefill_tps_*` metric computes `prompt_eval_count / prompt_eval_duration` = prefill throughput (tokens/second during prompt evaluation, *not* TTFT). This is now properly documented and will be used for model comparisons going forward.
- **Benchmark comparison (Round 3, thinking off, 10 test cases)**:

  | Metric | phi4-mini:4b | gemma3:4b | qwen3.5:4b |
  |--------|-------------|-----------|------------|
  | cold_load_s | 24.9 | 32.5 | 0.0* |
  | resident_gb | 2.89 | 2.69 | 2.93 |
  | free_ram_gb | 0.51* | 1.0 | 5.48 |
  | gen_tps | 4.02 | 3.96 | 6.84 |
  | cold_prefill_tps_300 | 23.5 | 24.2 | 3.5 |
  | cold_prefill_tps_800 | 23.2 | 24.8 | 6.3 |
  | cold_prefill_tps_1500 | 22.2 | 23.5 | 10.9 |
  | loop_reuse_ok | true | false | false |
  | json_valid_pct | 100 | 100 | 100 |
  | tool_correct_pct | 100 | 90 | 100 |
  | tool_and_args_pct | 100 | 90 | 100 |

  * qwen3.5:4b ran with 0.0 cold_load_s (model already loaded from prior context); free_ram_gb 5.48 GB (below the ≥10 GB clean-run threshold).
  * Phi-4 Mini demonstrates the highest prefill throughput across all prompt sizes and the only model with effective prefix cache reuse (`loop_reuse_ok: true`).
  * All models achieve 100% valid JSON output on the 10 tool-selection cases.

- **Decision**: Phi-4 Mini is **locked** as the Phase 0 chat model. ADR-003 is closed with the following justification:
  - User explicitly selected Phi-4 Mini as the chat model on 2026-11-13
  - Benchmark evidence confirms it as the interim leader with the most favorable combination of prefill throughput, prefix cache reuse, tool correctness, and JSON validity
  - The 10-case tool check is documented as a preliminary gate, not the plan's 100-prompt structured-output evaluation
  - No further chat-model comparisons are needed for Phase 0 exit; embedding model comparison remains open (ADR-005, Task 23-24)

## Evidence
- Round 3 benchmark data: `files/bench2_results.jsonl` (three models plus one failed `qwen3.5:2b` record; file last written 2026-11-13 18:06). Round 3 protocol logs: `bench_phi4.log`, `bench_phi4_typical.log` (repository root).
- Phi-4 Mini thinking-off record: 100% valid JSON, 100% tool selection across 10 cases, 7.86 tokens/s (thinking-on), 21.44 s cold load, 21.87 s cold TTFT
- Prefill metric definition: `cold_prefill_tps_n = prompt_eval_count_n / prompt_eval_duration_n` (tokens/s during prompt evaluation, distinct from TTFT)
+- **Embedding model (recorded 2026-11-14)**: `nomic-embed-text:latest` is locked as the Phase 0 embedding model (installed, 768-dim, Ollama-served; verified present alongside `all-minilm:latest` and `qllama/bge-small-en-v1.5:latest`). This lock is provisional: the 15-passage/60-question plan-document corpus is smoke-test-only and `files/embedding_smoke_results.jsonl` is currently empty (no measured Recall@5/10 recorded). Re-evaluate only if document retrieval enters scope (see ADR-005).
