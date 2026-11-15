# ADR-005: Vector-store abstraction and implementation

- **Status:** Accepted (SQLite default, 2026-11-15)
- **Source:** Product Plan v1.3, Architecture v1.3, Execution Plan v1.3

## Context
SQLite is the source of truth while vector search is derived data. Chroma introduces a second store to reconcile and native dependencies to package.

## Decision
Use SQLite as the default vector store. FTS5 is the lexical index and packed
float32 vectors in `ingest_vectors` are derived data. Hybrid retrieval uses
Reciprocal Rank Fusion when local Ollama embeddings are available; lexical-only
retrieval remains available when Ollama is offline.

## Consequences
Vector data must be rebuildable. An index manifest should record embedding digest, dimension, chunker version, and extractor versions to prevent incompatible mixing.

## Validation / follow-up
Compare recall, RAM, query time, and bundle size on the same corpus. Final acceptance remains open.

## Historical deferral (recorded 2026-11-14)
- Document retrieval is not in the V1 first-release scope, so the Chroma-vs-SQLite comparison is **deferred to Phase 1/2** rather than gating Phase 0 exit.
- V1 default: **SQLite** (already used for conversation persistence; no vector search yet). Chroma 1.5.9 is installed on Python 3.12 but has no code integration.
- The embedding benchmark harness currently compares candidates on in-memory vectors; no measured Chroma/SQLite comparison results exist. `files/embedding_smoke_results.jsonl` exists but is empty (0 bytes) — the three candidate models (`nomic-embed-text`, `all-minilm`, `qllama/bge-small-en-v1.5`) were verified available via the Ollama API, but no Recall@5/10 was measured or recorded.
- Phase 4/5 implementation selected SQLite on 2026-11-15. Reconsider Chroma only when measurement on a representative corpus demonstrates a material recall, latency, RAM, or packaging advantage.
