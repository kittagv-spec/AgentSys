# Review of the AgentSys v1.3.1 plan set

**Review date:** 13 November 2026  
**Scope:** Compared the Product Plan, Architecture, and Execution Plan v1.3.1 documents with their v1.3 versions; inspected `bench2.py`, `files/bench2_results.jsonl`, and the user's attached output from the still-running embedding benchmark. The source plan documents were not modified.

## Verdict

The v1.3.1 revisions improve traceability: they add confirmed target hardware, disclose round-one benchmark defects, keep Phi-4 Mini as an **interim** leader rather than a locked selection, and add explicit memory, latency, cache, and operating-system considerations. That direction is sound.

I would not yet treat v1.3.1 as a fully reconciled Phase 0 baseline. The plans contain internal inconsistencies, the later round-two results already supersede some of the v1.3.1 status, and the target Windows installation has a supportability issue that may not be solvable by a routine OS upgrade on this CPU.

## Findings to resolve

### 1. Windows support is a release gate, not just a warning

The plan correctly flags Windows 11 Pro build 22621 / 22H2 as out of servicing: Microsoft ended Home and Pro security updates for 22H2 on 8 October 2024 [1]. However, the confirmed i7-4790S is a fourth-generation Intel Core processor [3], while Microsoft's supported Intel processor list for Windows 11 includes later Core generations and does not list this CPU [2]. Therefore, “move to a supported Windows 11 build before R1” is not yet a confirmed action available on this PC. The plan should make the supported-OS path an explicit decision gate: verify a supported upgrade path, decide whether target hardware must change, or record a deliberate support exception before R1. Do not assume that installing a newer build by bypassing requirements provides supported status.

### 2. The benchmark evidence and the plan status have moved on

The v1.3.1 Execution Plan says round two is next, but `files/bench2_results.jsonl` now contains three successful model records plus a 404 for `qwen3.5:2b`. The successful round-two generation rates are 4.02 tokens/s for Phi-4 Mini, 3.96 for Gemma 3 4B, and 6.84 for Qwen 3.5 4B—materially different from the round-one 8.0 / 8.0 / 4.75 figures. The file also reports only 0.51 GB free system RAM during the Phi-4 Mini record, so memory headroom needs careful confirmation. The 2B failure is consistent with a tag mismatch: the supplied installed-model list showed `qwen3.5:2b-unsloth`, not `qwen3.5:2b`. Use the exact installed tag or deliberately install the intended tag, then record which model/digest was actually tested.

There is also a run-count conflict inside v1.3.1: Execution Plan §6.1 says “three runs per measurement,” while Architecture §5.4 says most figures came from a single run. State the actual sample count separately for each metric. Round-one findings should remain labelled indicative, and the new round-two results should be added to the plan/status record before model decisions are made.

### 3. `bench2.py` mislabels its prefill-rate calculation

`generate()` computes an Ollama prompt-evaluation rate from `prompt_eval_count / prompt_eval_duration` and returns it as `prefill_tps`. But the cold-prefill loop in `bench2.py` calculates `cold_prefill_tps_*` as `prompt_tokens / ttft` instead. TTFT includes time to the first generated/thinking token, so this is not a pure prefill rate. Use the returned prompt-evaluation rate, or rename the metric to make clear it is an approximate prompt-tokens-per-TTFT ratio. The script also records only two unique prompts per length and reports the final repetition for that rate; do not describe those values as robust p50 prefill measurements.

### 4. Two latency-budget statements do not reconcile

Product Plan §5.1 says the typical working prompt should be 1,800 tokens or less. Architecture §5.3's budget sums to 1,760–1,980 tokens: the upper case uses four 220-token retrieved chunks. Either cap retrieval at three chunks for the 1,800-token target or revise the target and explain the trade-off.

The Product Plan's “70–90 s” estimate for generating 300 tokens is not explained by the round-one 4.75–8 tokens/s rates: generation alone at those rates is about 38–63 seconds, before prompt prefill and first-token delay. Measure an end-to-end 300-token answer under the stated warm/cold conditions, or show the arithmetic with prompt and load time separated. The round-two rates should be used when refreshing this estimate.

### 5. Keep the embedding acceptance gate at full scope

The Execution Plan's benchmark criteria still call for Recall@5 and Recall@10, chunks per second, and RAM. Its §6.2 round-two bullet narrows this to Nomic plus one alternative and Recall@5/chunks per second. Clarify that this is only a screening smoke test if that narrowing is intentional; the final model decision should retain the stated recall and memory gates and compare the required alternatives on the same representative corpus.

The user's attached output confirms both small model pulls succeeded (`qllama/bge-small-en-v1.5:latest` and `all-minilm:latest`) and that the three-model run has started on 15 passages / 60 questions. The output ends as the Nomic run begins, so there are no embedding results to assess yet. This current plan-derived corpus is a smoke test, not the v1.3.1 acceptance corpus of 20–30 representative user documents. Do not use it alone to select the production embedding model.

### 6. Reconcile the status snapshot with the workspace

The v1.3.1 Execution Plan status table lists the repository and ADR stubs as “Not started,” while the current `WhatisDone.txt` records that the local Git repository and ADR-001 through ADR-009 stubs exist. The embedding row also predates the current in-progress smoke test. Update the status snapshot so it reflects the actual workspace, while keeping the representative-document quality gate and the final embedding benchmark open.

## Recommended next actions

Let the user's current embedding smoke test finish; do not start another inference run in parallel. Preserve its full output and confirm that all three model records complete before interpreting it. Then correct the `bench2.py` prefill metric and the Qwen 2B tag, integrate the later chat-model results, reconcile the prompt budget and run counts, and make the Windows supportability decision explicit. Keep ADR-003 open until representative grounding/refusal quality and memory evidence are complete.

## References

[1]: https://learn.microsoft.com/en-us/lifecycle/announcements/windows-11-22h2-end-of-updates-home-pro "Windows 11 version 22H2 Home and Pro end of updates"
[2]: https://learn.microsoft.com/en-us/windows-hardware/design/minimum/supported/windows-11-supported-intel-processors "Windows 11 supported Intel processors"
[3]: https://www.intel.com/content/www/us/en/products/sku/80808/intel-core-i74790s-processor-8m-cache-up-to-4-00-ghz/specifications.html "Intel Core i7-4790S processor specifications"
