# ADR-005: Vector-store abstraction and implementation

- **Status:** Proposed (Phase 0 comparison deferred 2026-11-14; document retrieval not in V1 first-release scope)
- **Source:** Product Plan v1.3, Architecture v1.3, Execution Plan v1.3

## Context
SQLite is the source of truth while vector search is derived data. Chroma introduces a second store to reconcile and native dependencies to package.

## Proposed decision
Put vector access behind a `VectorStore` interface and use persistent Chroma as the default, subject to a Phase 0 comparison with an embedded SQLite-based alternative.

## Consequences
Vector data must be rebuildable. An index manifest should record embedding digest, dimension, chunker version, and extractor versions to prevent incompatible mixing.

## Validation / follow-up
Compare recall, RAM, query time, and bundle size on the same corpus. Final acceptance remains open.

## Deferred decision (recorded 2026-11-14)
- Document retrieval is not in the V1 first-release scope, so the Chroma-vs-SQLite comparison is **deferred to Phase 1/2** rather than gating Phase 0 exit.
- V1 default: **SQLite** (already used for conversation persistence; no vector search yet). Chroma 1.5.9 is installed on Python 3.12 but has no code integration.
- The embedding benchmark harness currently compares candidates on in-memory vectors; no measured Chroma/SQLite comparison results exist. `files/embedding_smoke_results.jsonl` exists but is empty (0 bytes) — the three candidate models (`nomic-embed-text`, `all-minilm`, `qllama/bge-small-en-v1.5`) were verified available via the Ollama API, but no Recall@5/10 was measured or recorded.
- Reopen this ADR when document/personal-knowledge retrieval enters scope: implement the `VectorStore` interface, add Chroma integration, compare recall/throughput against SQLite, and swap the default only if measurably advantageous.
