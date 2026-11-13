# AgentSys v1.3.2 vs v1.3.1 — comparison

**Reviewed:** 13 November 2026  
**Scope:** Product Plan, Architecture, and Execution Plan DOCX text, plus the current local `bench2.py` copies. Comparison only: no plan source or ADR was edited, and the user's running embedding benchmark was not accessed or interrupted.

## Overall

v1.3.2 primarily reinterprets the second chat-model benchmark as **contended**, retains only qualitative loop/cache findings from it, and proposes handling resource pressure explicitly. It does not change the interim model leader: `phi4-mini:4b`; ADR-003 remains open. The revised Round 3 protocol is a reasonable next step, but its referenced benchmark-script version is not present in the workspace, so do not run its `--force` command against the current script.

## Changes by plan

**Product Plan:** Adds a note that round two ran under low free-memory conditions and that absolute speed figures are not comparable with round one. It adds two measurement conditions: a clean system (at least 10 GB free RAM and idle CPU) and a typical desktop session with the user's usual apps open. The performance difference must be reported, and the application should surface resource pressure rather than fail silently. Phi-4 Mini remains only the interim leader.

**Architecture:** Updates the agent-loop interpretation: prefix reuse is strong for Phi-4 Mini in the tested loop, weak for Gemma 3 4B, and absent for Qwen 3.5 4B. Adds a proposed resource guard: diagnostics for free RAM, resident Ollama models, CPU load/clock and large memory consumers; a load warning based on model resident size plus an initial 3 GB margin; pausing or not starting indexing/OCR below a threshold; and a one-loaded-model recommendation. These are marked **Proposed**, not approved design decisions.

**Execution Plan:** Reclassifies round-two absolute speeds as invalid for model ranking because the machine was contended, while keeping the loop/cache observations as useful. It corrects the Qwen 2B tag to the installed `qwen3.5:2b-unsloth` and adds a clean-system Round 3, followed by a typical-desktop run. It also asks for the golden-set quality gate and then an ADR-003 decision.

## Checks and caveats

- **The referenced `bench2.py` v2.1 is missing here.** The workspace's `bench2.py` and `files/bench2.py` are identical, dated 13 November 2026 at 16:27, and show the earlier round-two implementation. Their CLI has no `--force`; it does not contain the described CPU-load/clock snapshot or busy-machine refusal. The v1.3.2 instruction says to replace the script first; obtain or create that version separately before following the Round 3 commands. This review did not change either script.
- **Two RAM rules need a clear relationship.** The Product Plan's clean-run criterion is at least 10 GB free; the Architecture's proposed load threshold is model resident size plus 3 GB. They can serve different purposes (benchmark condition versus load guard), but the plans should say so explicitly and define which rule governs indexing/OCR.
- **The Execution Plan retains the old 6.4 Round 2 plan and the obsolete `qwen3.5:2b` tag**, labelled original/superseded. It is safer to mark it non-executable or remove it in a later authorized document revision so it is not copied accidentally.
- **Embedding status remains stale/incomplete.** The v1.3.2 status row still says the embedding benchmark is not started. The user reports the separate three-model smoke test is still running. No conclusion or further inference run was made here. Keep that status distinct from the final representative-corpus Recall@5/10, throughput and RAM gate.
- The new resource guard and diagnostics are proposals. This comparison does not adopt them, revise the Architecture, or change the model-selection ADR.

## Next step

Wait for the user's current embedding benchmark to finish. Before any Round 3 chat-model run, obtain/verify `bench2.py` v2.1 and its clean-system checks. Keep ADR-003 open until repeatable clean/typical measurements, representative grounding/refusal quality, and memory evidence are available.
