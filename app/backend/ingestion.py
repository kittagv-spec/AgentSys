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
    duration_s: float = 0.0

    def as_dict(self) -> dict[str, Any]:
        return self.__dict__.copy()


def ingest_root(store: IngestionStore, root: str, *, display_name: str | None = None,
                is_generating: Callable[[], bool] | None = None,
                embed: Callable[[list[str]], list[list[float]]] | None = None,
                embedding_model: str = "nomic-embed-text:latest",
                sleep_s: float = 0.05) -> IngestProgress:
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

    # 1. scan
    result = scanner.scan(root_path)
    prog.scanned = len(result.files)
    prog.skipped_reparse = len(result.skipped_reparse)
    prog.skipped_too_large = len(result.skipped_too_large)

    # 2. diff against existing index
    existing = store.existing_index(source_id)
    changed, removed = scanner.diff_for_index(result.files, existing)
    prog.changed = len(changed)

    # 3. remove deleted documents
    for rel in removed:
        doc = existing.get(str(rel))
        if doc:
            store.delete_document(doc["id"])
            prog.removed += 1

    # 4. (re)index changed/new documents
    for sf in changed:
        if is_generating and is_generating():
            # Cooperatively wait until generation finishes.
            while is_generating():
                time.sleep(sleep_s)
        rel = str(sf.path)
        try:
            extracted = extractors.extract(sf.path)
        except extractors.ExtractError as exc:
            doc_id = store.upsert_document(
                source_id=source_id, path=rel, sha256=sf.sha256,
                size_bytes=sf.size_bytes, mtime=sf.mtime,
                title=sf.path.stem, doc_kind="unknown", extractor="none",
                chunker_version=CHUNKER_VERSION)
            store.set_document_error(doc_id, str(exc))
            prog.failed += 1
            continue
        chunks = extractors.chunk(extracted)
        doc_id = store.upsert_document(
            source_id=source_id, path=rel, sha256=sf.sha256,
            size_bytes=sf.size_bytes, mtime=sf.mtime,
            title=extracted.title, doc_kind=extracted.doc_kind,
            extractor=extracted.extractor, chunker_version=CHUNKER_VERSION)
        chunk_rowids = store.set_document_chunks(doc_id, chunks)
        if embed and chunks:
            try:
                vectors = embed([chunk["text"] for chunk in chunks])
                if len(vectors) != len(chunk_rowids):
                    raise ValueError("embedding count did not match chunk count")
                for rowid, vector in zip(chunk_rowids, vectors):
                    if not vector or not all(isinstance(value, (int, float)) for value in vector):
                        raise ValueError("embedding response contained a non-numeric vector")
                    store.put_vector(rowid, [float(value) for value in vector],
                                     embedding_model, len(vector))
            except Exception:
                # Ollama is an optional external dependency. FTS indexing stays
                # useful offline; a later re-index can add the dense vectors.
                pass
        prog.indexed += 1
        prog.bytes_indexed += sf.size_bytes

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
    return prog