# Phases 4–5 — Knowledge Base and Grounded Retrieval: Exit Record

**Date:** 2026-11-15

## Phase 4 delivered

- Native folder picker and Knowledge Base desktop workflow: add a folder, approve the same read scope, scan, index, inspect document/chunk totals, and remove a source.
- Scanner guardrails: ignored folders/files, 25 MiB file limit, SHA-256 change detection, and no reparse-point traversal.
- Incremental ingestion with text/Markdown/CSV/PDF/DOCX extraction, heading-preserving chunking, SQLite persistence, changed/deleted-file reconciliation, and cooperative pause while a run is active.

## Phase 5 delivered

- Retrieval router supports Off, Smart, and Always modes.
- SQLite FTS5 lexical retrieval and local Ollama dense embeddings are RRF-fused when vectors are available; offline/Ollama-unavailable operation degrades safely to lexical search.
- Vectors are derived data in SQLite and are removed before chunk replacement/deletion, preventing stale vector rows.
- `search_documents` is a SAFE runtime contract and document recipes route to it instead of the diagnostic echo tool.

## Verification

- `test_phase45.py`: 22 tests cover scanner limits, extraction, incremental ingestion, vector persistence/replacement, lexical retrieval, router behavior, filters, abstention, and RRF fusion.
- Frontend `npm run build` passes with the Knowledge Base UI.

## 0.1.20 additions

- `smart` mode now runs the dense search as well as keyword search. Dense hits below 0.35 similarity are dropped, and vectors with the wrong dimension are skipped.
- `delete_source()` removes FTS rows and vector rows as well as documents. Orphan-row cleanup also runs at index start for older 0.1.19 data.
- Normal chat can call `search_documents`, and gets top 3 passages with citations.
- The Knowledge Base warns about overlapping folder paths and the backend rejects them.

## Remaining acceptance evidence

- Representative PDF/OCR quality and retrieval-quality measurements remain separate acceptance evidence; no claim is made from the synthetic unit corpus alone.
- The clean-machine Windows Sandbox regression is still blocked in this session because the Sandbox feature query requires elevation and no VM UI/mapped-folder surface is available.