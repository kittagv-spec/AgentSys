# ADR-005: Vector-store abstraction and implementation

- **Status:** Proposed
- **Source:** Product Plan v1.3, Architecture v1.3, Execution Plan v1.3

## Context
SQLite is the source of truth while vector search is derived data. Chroma introduces a second store to reconcile and native dependencies to package.

## Proposed decision
Put vector access behind a `VectorStore` interface and use persistent Chroma as the default, subject to a Phase 0 comparison with an embedded SQLite-based alternative.

## Consequences
Vector data must be rebuildable. An index manifest should record embedding digest, dimension, chunker version, and extractor versions to prevent incompatible mixing.

## Validation / follow-up
Compare recall, RAM, query time, and bundle size on the same corpus. Final acceptance remains open.
