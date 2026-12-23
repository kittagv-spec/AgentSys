# AgentSys 0.1.20 Release Plan — Document Retrieval Fixes

**Date:** 2026-12-23
**Baseline:** 0.1.19 (`929503d Release AgentSys 0.1.19`)
**Rule:** Do not modify `dist/AgentSys-0.1.19` or any 0.1.19 artifact. All fixes go into a new 0.1.20 build.

---

## 1. Goal

Make document search work from normal chat and make the Knowledge Base return
better answers. The 0.1.19 build stays installed and untouched until 0.1.20 is
built and checked.

## 2. Problems in 0.1.19

| # | Problem | Effect on the user |
| :-- | :-- | :-- |
| 1 | Normal chat (`/api/agent`) cannot call `search_documents`. The tool is only in `tool_registry.py` for runtime runs, not in `tools.TOOLS`. | The assistant cannot search indexed documents in normal chat. |
| 2 | The `smart` mode runs only keyword (lexical) search. The embedding (dense) search runs only in `always` mode. | Smart search misses matches that use different words. |
| 3 | The `doc_kinds` filter is ignored when no `source_id` is given. | A filter for Markdown or PDF files has no effect across sources. |
| 4 | `IngestionStore.delete_source()` deletes documents but leaves FTS rows and vectors. | Removed sources still show up in search, or search fails. |
| 5 | `vectors_for()` sends all row ids in one SQL `IN (...)` list. | Search fails when the index has more rows than the SQLite variable limit (about 999–32766). |
| 6 | The model gets only the citations and 300 characters of the top hit. | Answers lack context and often miss the answer. |
| 7 | Dense search does not skip vectors with the wrong dimension, and `_keywords()` only accepts ASCII. | A model change can break dense search. Non-English words are dropped. |

## 3. Work Items

Do the work in this order. Each item lists the file and the change.

### Step A — Retrieval core (`app/backend/retrieval.py`)

1. Run the dense search in `smart` mode as well as `always`. Keep `off` as no search.
2. Set the candidate limit to `max(limit * 4, 24)` before fusion.
3. Add `DENSE_MIN_SIMILARITY = 0.35`. Drop dense hits below this score.
4. Check each vector's dimension against the query vector. Skip vectors that do not match. Do not let one bad vector stop the search.
5. Fix the `doc_kinds` filter so it works across all sources when `source_id` is empty.
6. Make `_keywords()` accept Unicode word characters, not only ASCII.
7. Remove the dead helpers `_apply_filters` and `_doc_kind`.

### Step B — Ingestion store (`app/backend/ingestion_store.py`)

1. In `delete_source()`, delete the matching `ingest_chunks_fts` rows and `ingest_vectors` rows before deleting the documents. Keep one transaction.
2. In `vectors_for()`, query in batches of 500 row ids.
3. Add `all_vectors()` that returns every `(chunk_rowid, vector)` pair. Use it in the dense dimension check.
4. Add a one-time cleanup that removes orphan FTS rows and vector rows for existing 0.1.19 data. Run it when the store opens or when an index starts.

### Step C — Search tool output (`app/backend/doc_tools.py`)

1. Return the top 3 passages, each up to 900 characters, with citations.
2. Keep the `(no grounded match: ...)` message for abstained results.

### Step D — Chat integration (`app/backend/tools.py`, `app/backend/main.py`)

1. `tools.py`: add `_run_search_documents`, which calls `doc_tools.run_search`. Add `search_documents` to `READ_ONLY_TOOLS` and `TOOLS`.
2. `main.py`:
   - Add document keywords to `_TOOL_HINTS` (for example: document, documents, knowledge base, indexed, passage, passages).
   - Add `_has_indexed_documents()`. Return true when at least one indexed document exists.
   - In `_wants_tools()`, enable tools when the message is a question (contains `?`) and indexed documents exist. Keep the existing hints.
   - Add a prompt rule in `_build_tool_system_prompt()`: use `search_documents` for questions about indexed documents.
   - Add `_document_context()`: in `/api/agent`, put the top 3 keyword hits into a system message when tools are not enabled. Skip this if the user turned retrieval off.
3. Do not add a write tool. `search_documents` is read-only and needs no approval.

### Step E — Tests (`app/backend/test_phase45.py`, `app/backend/test_phase3.py`, `app/backend/test_e2e_pipeline.py`)

Keep all 27 existing tests that pass now. Add tests for each fix:

| Test | Checks |
| :-- | :-- |
| Smart mode uses dense hits | A query with no keyword overlap finds the document in `smart` mode. |
| Low-similarity dense hit is dropped | A dense hit below 0.35 does not cause a match. |
| `doc_kinds` filter across sources | A filter works when `source_id` is empty. |
| `delete_source` cleans rows | No `ingest_chunks_fts` or `ingest_vectors` rows remain. |
| Large vector lookup | `vectors_for()` works with more than 1000 row ids. |
| Dimension mismatch | Search skips vectors of a different size and still returns lexical hits. |
| Unicode keywords | A non-ASCII query word is found. |
| `run_search` output | Output has up to 3 passages and citations. |
| Normal chat can call the tool | `search_documents` is in `tools.TOOLS` and runs from `/api/agent`. |
| Question auto-injection | A question with indexed documents adds document context. |

Commands:

```bash
python -m pytest app/backend/test_phase45.py app/backend/test_phase3.py app/backend/test_e2e_pipeline.py -q
cd app/frontend && npm run build
```

### Step F — Version and docs

1. Set `VERSION` to `0.1.20`.
2. Update the version in `README.md` and list the fixed items. `build_frozen_release.ps1` syncs `app/frontend/package.json` and `package-lock.json` from `VERSION`.
3. Add a short note in `docs/phase0/phase45-exit.md` about the orphan-row cleanup and the smart-mode dense search.

### Step G — Build 0.1.20

1. Check that `.build/desktop312` and `.build/backend313` exist.
2. Run the frozen release build:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/build_frozen_release.ps1 -Version 0.1.20
```

3. Check the result:
   - `dist/AgentSys-0.1.20/app/desktop/AgentSysDesktop/AgentSysDesktop.exe`
   - `dist/AgentSys-0.1.20/app/backend/AgentSysBackend/AgentSysBackend.exe`
   - `dist/AgentSys-0.1.20-win-x64.zip`
   - `dist/AgentSys-0.1.20-setup.exe` (if NSIS is installed)
4. The script refuses to overwrite an existing release folder. Check that `dist/AgentSys-0.1.20` does not exist before the build.

### Step H — Manual check of 0.1.20

Run the new build from `dist/AgentSys-0.1.20`. Do not open the 0.1.19 build.

1. Add a document source with PDF and Markdown files. Wait for indexing to finish.
2. Ask a normal chat question about a document, without naming a tool. The answer must cite the document.
3. Ask a question that uses different words from the document. Smart mode must find it.
4. Remove the source. Search must return no hit from it.
5. Filter by `doc_kinds` with no source selected.
6. Restart the app. Check that old 0.1.19 data still opens and that orphan rows are gone.

## 4. Risks and Limits

- **Embedding model changes:** If the user changes the Ollama embedding model, vectors have a new dimension. The new code skips them and falls back to keyword search. Re-index the source to get dense search again. Tell the user this in the release note.
- **Local model behavior:** Small local models may still ignore `search_documents`. The `_document_context()` injection is the fallback for this case.
- **First search after upgrade:** The one-time orphan cleanup changes the local database. Back up `%LOCALAPPDATA%\AgentSys\prototype` before the manual check.
- **Search latency:** Dense search in `smart` mode adds one Ollama embedding call per query. Measure it on CPU-only hardware before release. If it is too slow, keep the dense leg behind a timeout.

## 5. Rollback

If 0.1.20 fails a test or the manual check:

1. Stop the build work. Do not change `dist/AgentSys-0.1.19`.
2. Fix the source or revert the failing change with `git checkout -- <file>`.
3. Rebuild 0.1.20 only after the test passes.

Do not commit, tag, or publish until the tests and the manual check pass. The
0.1.19 folder, ZIP, and installer stay in place as the fallback.

## 6. Exit Criteria

- All retrieval tests pass, including the new tests.
- Frontend build passes.
- 0.1.20 folder, ZIP, and installer exist.
- The manual check in Step H passes on 0.1.20.
- `git status` shows no change to `dist/AgentSys-0.1.19`.
