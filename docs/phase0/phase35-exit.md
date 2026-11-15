# Phase 3.5 — Model-as-Planner: Exit Record

**Date:** 2026-11-15

## Delivered

- Natural-language planning is wired through `POST /api/runtime/plan` and `POST /api/runtime/runs`.
- Planning is recipe-first; otherwise the local Ollama provider proposes a JSON-only bounded plan.
- Model output is untrusted: it is extracted, parsed, validated against the typed tool registry, limited to three free-form steps, and allowed one repair attempt.
- File tools are registered as typed, path-scoped SAFE contracts.
- Document recipes now call `search_documents`, not `echo`; `find_across_files` is registered and `compare_documents.topic2` is genuinely optional.

## Verification

- `test_phase35.py`: 11 tests passed on Python 3.12.
- `test_phase3.py`, `test_smoke.py`, `test_phase35.py`, and `test_phase45.py` are run together for the consolidated local result recorded in the current Phase 4/5 exit note.

## Deferred

- Live Ollama planner-quality measurements remain runtime evidence, not a prerequisite for the deterministic parser, policy, and execution boundaries above.