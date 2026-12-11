"""Phase 4 ingestion pipeline.

Scans an approved root, extracts text, chunks it, persists chunks + FTS rows,
and records a manifest so re-scans only touch changed files. Runs at
below-normal process priority and cooperatively pauses while a run is generating
(ADR-004 / Architecture §9) so ingestion never starves an interactive answer.

The pipeline is the only writer of ``ingest_*`` tables. It never executes a tool
or calls the model; it is deterministic given a root and the extractor/chunker
versions.
"""

from __future__ import annotations

import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import extractors
import scanner
from extractors import CHUNKER_VERSION
from ingestion_store import IngestionStore


def _set_low_priority() -> None:
    """Best-effort: drop this process to below-normal priority (Windows)."""
    try:
        if sys.platform == "win32":
            import ctypes
            BELOW_NORMAL = 0x00004000
            ctypes.windll.kernel32.SetPriorityClass(
                ctypes.windll.kernel32.GetCurrentProcess(), BELOW_NORMAL)
        else:
            os.nice(10)
    except Exception:  # noqa: BLE001 - priority is best-effort only
        pass


@dataclass
class IngestProgress:
    source_id: str
    root: str
    scanned: int = 0
    changed: int = 0
    removed: int = 0
    indexed: int = 0
    failed: int = 0
    skipped_reparse: int = 0
    skipped_too_large: int = 0
    bytes_indexed: int = 0
    vectors_indexed: int = 0
    total_files: int = 0
    current_file: str = ""
    phase: str = "starting"
    cancelled: bool = False
    embedding_errors: int = 0
    duration_s: float = 0.0

    def as_dict(self) -> dict[str, Any]:
        return self.__dict__.copy()


def ingest_root(store: IngestionStore, root: str, *, display_name: str | None = None,
                is_generating: Callable[[], bool] | None = None,
                embed: Callable[[list[str]], list[list[float]]] | None = None,
                embedding_model: str = "nomic-embed-text:latest",
                sleep_s: float = 0.05, batch_size: int = 32,
                cancel: Callable[[], bool] | None = None,
                on_progress: Callable[[dict[str, Any]], None] | None = None) -> IngestProgress:
    """Index ``root`` into the knowledge base.

    ``is_generating`` lets the pipeline pause while an interactive run is active
    so ingestion cannot starve a user answer. Returns an :class:`IngestProgress`
    summary; per-file failures are recorded on the document row, not raised.
    """
    _set_low_priority()
    root_path = Path(root).resolve()
    source = store.add_source(str(root_path), display_name or root_path.name)
    source_id = source["id"]
    prog = IngestProgress(source_id=source_id, root=str(root_path))
    started = time.time()

    def publish(phase: str) -> None:
        prog.phase = phase
        if on_progress:
            on_progress(prog.as_dict())

    def is_cancelled() -> bool:
        return bool(cancel and cancel())

    # 1. scan
    result = scanner.scan(root_path)
    prog.scanned = len(result.files)
    prog.skipped_reparse = len(result.skipped_reparse)
    prog.skipped_too_large = len(result.skipped_too_large)

    # 2. diff against existing index
    existing = store.existing_index(source_id)
    changed, removed = scanner.diff_for_index(result.files, existing)
    prog.changed = len(changed)

    # Retry prior failures and partial/missing vector rows without rebuilding
    # lexical chunks for unchanged files.
    for sf in result.files:
        old = existing.get(str(sf.path))
        if old and old.get("sha256") == sf.sha256 and (
                old.get("status") == "error" or
                (embed is not None and int(old.get("chunk_count") or 0) > 0 and
                 store.needs_vectors(old["id"], embedding_model))):
            if sf not in changed:
                changed.append(sf)
    prog.changed = len(changed)
    prog.total_files = len(changed)
    publish("scanned")

    # 3. remove deleted documents
    for rel in removed:
        doc = existing.get(str(rel))
        if doc:
            store.delete_document(doc["id"])
            prog.removed += 1

    # 4. (re)index changed/new documents
    for sf in changed:
        if is_cancelled():
            prog.cancelled = True
            break
        if is_generating and is_generating():
            # Cooperatively wait until generation finishes.
            while is_generating():
                time.sleep(sleep_s)
        rel = str(sf.path)
        prog.current_file = rel
        publish("extracting")
        old = existing.get(rel)
        unchanged_retry = bool(old and old.get("sha256") == sf.sha256 and
                               old.get("status") != "error")
        try:
            if unchanged_retry:
                doc_id = old["id"]
                chunks = None
            else:
                extracted = extractors.extract(sf.path)
                chunks = extractors.chunk(extracted)
        except extractors.ExtractError as exc:
            doc_id = store.upsert_document(
                source_id=source_id, path=rel, sha256=sf.sha256,
                size_bytes=sf.size_bytes, mtime=sf.mtime,
                title=sf.path.stem, doc_kind="unknown", extractor="none",
                chunker_version=CHUNKER_VERSION)
            store.set_document_error(doc_id, str(exc))
            prog.failed += 1
            continue
        if chunks is not None:
            doc_id = store.upsert_document(
                source_id=source_id, path=rel, sha256=sf.sha256,
                size_bytes=sf.size_bytes, mtime=sf.mtime,
                title=extracted.title, doc_kind=extracted.doc_kind,
                extractor=extracted.extractor, chunker_version=CHUNKER_VERSION)
            store.set_document_chunks(doc_id, chunks)
        pending = store.chunks_without_vectors(doc_id, embedding_model)
        if not pending:
            store.set_embedding_status(doc_id, "empty" if not int((store.document(doc_id) or {}).get("chunk_count", 0)) else "complete")
        elif embed:
            for offset in range(0, len(pending), max(1, batch_size)):
                if is_cancelled():
                    prog.cancelled = True
                    break
                batch = pending[offset:offset + max(1, batch_size)]
                publish("embedding")
                try:
                    vectors = embed([text for _, text in batch])
                    if len(vectors) != len(batch):
                        raise ValueError("embedding count did not match chunk count")
                    prepared = []
                    for (rowid, _), vector in zip(batch, vectors):
                        if not vector or not all(isinstance(value, (int, float)) for value in vector):
                            raise ValueError("embedding response contained a non-numeric vector")
                        prepared.append((rowid, [float(value) for value in vector]))
                    store.put_vectors(prepared, embedding_model)
                    prog.vectors_indexed += len(prepared)
                except Exception as exc:
                    prog.embedding_errors += 1
                    store.set_embedding_status(doc_id, "partial", str(exc))
                    break
            if not prog.cancelled:
                remaining = store.chunks_without_vectors(doc_id, embedding_model)
                store.set_embedding_status(doc_id, "partial" if remaining else "complete",
                                           "Embedding batches failed; re-index to retry." if remaining and prog.embedding_errors else None)
        prog.indexed += 1
        prog.bytes_indexed += sf.size_bytes
        publish("indexing")

    # 5. manifest
    store.manifest_set_json("last_scan", {
        "root": str(root_path),
        "source_id": source_id,
        "scanned": prog.scanned,
        "changed": prog.changed,
        "removed": prog.removed,
        "indexed": prog.indexed,
        "failed": prog.failed,
        "chunker_version": CHUNKER_VERSION,
        "at": time.time(),
    })

    prog.duration_s = time.time() - started
    publish("cancelled" if prog.cancelled else "complete")
    return prog
