"""Persistence for the Phase 4 document knowledge base.

Owns the ``ingest_*`` tables (created by schema migration v6 in :mod:`store`).
The vector column lives in ``ingest_vectors`` as a packed float32 blob so the
SQLite default (ADR-005) needs no second store; cosine similarity is computed
in :mod:`retrieval`.
"""

from __future__ import annotations

import json
import os
import struct
import time
from pathlib import Path
from typing import Any, Iterable

from store import Store


def pack_vector(vec: list[float]) -> bytes:
    """Pack a float list into a compact float32 blob."""
    return struct.pack(f"<{len(vec)}f", *vec)


def unpack_vector(blob: bytes) -> list[float]:
    return list(struct.unpack(f"<{len(blob) // 4}f", blob))


def _norm_root(root: str) -> str:
    return os.path.normcase(os.path.normpath(str(Path(root).resolve())))


def paths_overlap(a: str, b: str) -> bool:
    """True when two folder paths are equal or one contains the other."""
    na, nb = _norm_root(a), _norm_root(b)
    return (na == nb or na.startswith(nb + os.sep)
            or nb.startswith(na + os.sep))


class IngestionStore:
    """Thin DAO over the ingest tables. All times are epoch seconds."""

    def __init__(self, store: Store):
        self.store = store

    @property
    def conn(self):
        return self.store._conn

    # -- sources ------------------------------------------------------------

    def add_source(self, root: str, display_name: str) -> dict[str, Any]:
        resolved = str(Path(root).resolve())
        overlaps = self.overlapping_sources(resolved)
        for existing in overlaps:
            if _norm_root(existing["root"]) == _norm_root(resolved):
                return existing  # same folder already indexed: reuse it
        if overlaps:
            other = overlaps[0]["root"]
            raise ValueError(
                f"Folder '{resolved}' overlaps an indexed folder already in the "
                f"Knowledge Base: '{other}'. Remove the overlapping folder "
                "first, or index only the parent folder.")
        now = time.time()
        self.conn.execute(
            "INSERT INTO ingest_sources (id, root, display_name, created_at, "
            "updated_at) VALUES (?,?,?,?,?) "
            "ON CONFLICT(root) DO UPDATE SET display_name=excluded.display_name, "
            "updated_at=excluded.updated_at",
            (_new_id(), resolved, display_name, now, now))
        self.conn.commit()
        return self.get_source_by_root(resolved)

    def get_source(self, source_id: str) -> dict[str, Any] | None:
        row = self.conn.execute(
            "SELECT * FROM ingest_sources WHERE id=?", (source_id,)).fetchone()
        return dict(row) if row else None

    def get_source_by_root(self, root: str) -> dict[str, Any] | None:
        row = self.conn.execute(
            "SELECT * FROM ingest_sources WHERE root=?", (root,)).fetchone()
        return dict(row) if row else None

    def list_sources(self) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT * FROM ingest_sources ORDER BY created_at").fetchall()
        return [dict(r) for r in rows]

    def overlapping_sources(self, root: str,
                            exclude_id: str | None = None) -> list[dict[str, Any]]:
        return [s for s in self.list_sources()
                if s["id"] != exclude_id and paths_overlap(root, s["root"])]

    def delete_source(self, source_id: str) -> None:
        doc_ids = "SELECT id FROM ingest_documents WHERE source_id=?"
        chunk_ids = f"SELECT id FROM ingest_chunks WHERE doc_id IN ({doc_ids})"
        self.conn.execute(
            f"DELETE FROM ingest_vectors WHERE chunk_rowid IN ({chunk_ids})",
            (source_id,))
        self.conn.execute(
            f"DELETE FROM ingest_chunks_fts WHERE doc_id IN ({doc_ids})",
            (source_id,))
        self.conn.execute(
            f"DELETE FROM ingest_chunks WHERE doc_id IN ({doc_ids})",
            (source_id,))
        self.conn.execute(
            "DELETE FROM ingest_documents WHERE source_id=?", (source_id,))
        self.conn.execute(
            "DELETE FROM ingest_sources WHERE id=?", (source_id,))
        self.conn.commit()

    def cleanup_orphans(self) -> None:
        """Remove chunks, FTS rows and vectors left by older 0.1.19 data."""
        self.conn.execute(
            "DELETE FROM ingest_vectors WHERE chunk_rowid NOT IN "
            "(SELECT id FROM ingest_chunks)")
        self.conn.execute(
            "DELETE FROM ingest_chunks_fts WHERE doc_id NOT IN "
            "(SELECT id FROM ingest_documents)")
        self.conn.execute(
            "DELETE FROM ingest_chunks WHERE doc_id NOT IN "
            "(SELECT id FROM ingest_documents)")
        self.conn.execute(
            "DELETE FROM ingest_chunks_fts WHERE rowid NOT IN "
            "(SELECT id FROM ingest_chunks)")
        self.conn.commit()

    # -- documents ----------------------------------------------------------

    def existing_index(self, source_id: str) -> dict[str, dict[str, Any]]:
        """Map path -> {id, sha256, mtime, status} for change detection."""
        rows = self.conn.execute(
            "SELECT id, path, sha256, mtime, status, chunk_count, embedding_status FROM ingest_documents "
            "WHERE source_id=?", (source_id,)).fetchall()
        return {r["path"]: dict(r) for r in rows}

    def upsert_document(self, *, source_id: str, path: str, sha256: str,
                        size_bytes: int, mtime: float, title: str,
                        doc_kind: str, extractor: str,
                        chunker_version: str) -> str:
        now = time.time()
        row = self.conn.execute(
            "SELECT id FROM ingest_documents WHERE source_id=? AND path=?",
            (source_id, path)).fetchone()
        doc_id = row["id"] if row else _new_id()
        self.conn.execute(
            "INSERT INTO ingest_documents (id, source_id, path, sha256, "
            "size_bytes, mtime, title, doc_kind, extractor, chunker_version, "
            "status, chunk_count, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(source_id, path) DO UPDATE SET "
            "sha256=excluded.sha256, size_bytes=excluded.size_bytes, "
            "mtime=excluded.mtime, title=excluded.title, "
            "doc_kind=excluded.doc_kind, extractor=excluded.extractor, "
            "chunker_version=excluded.chunker_version, status=excluded.status, "
            "chunk_count=excluded.chunk_count, error=NULL, indexed_at=NULL",
            (doc_id, source_id, path, sha256, size_bytes, mtime, title,
             doc_kind, extractor, chunker_version, "indexed", 0, now))
        self.conn.commit()
        return doc_id

    def set_document_chunks(self, doc_id: str, chunks: list[dict]) -> list[int]:
        """Replace a document's chunks, rebuild FTS rows, and return row ids."""
        self.conn.execute(
            "DELETE FROM ingest_vectors WHERE chunk_rowid IN "
            "(SELECT id FROM ingest_chunks WHERE doc_id=?)", (doc_id,))
        self.conn.execute("DELETE FROM ingest_chunks WHERE doc_id=?", (doc_id,))
        self.conn.execute(
            "DELETE FROM ingest_chunks_fts WHERE doc_id=?", (doc_id,))
        rowids: list[int] = []
        for c in chunks:
            self.conn.execute(
                "INSERT INTO ingest_chunks (doc_id, chunk_index, heading_path, "
                "text, token_count) VALUES (?,?,?,?,?)",
                (doc_id, c["chunk_index"], c["heading_path"], c["text"],
                 c["token_count"]))
            rowid = self.conn.execute(
                "SELECT last_insert_rowid()").fetchone()[0]
            rowids.append(rowid)
            self.conn.execute(
                "INSERT INTO ingest_chunks_fts (rowid, text, heading_path, "
                "doc_id, chunk_index) VALUES (?,?,?,?,?)",
                (rowid, c["text"], c["heading_path"], doc_id, c["chunk_index"]))
        self.conn.execute(
            "UPDATE ingest_documents SET chunk_count=?, status='indexed', "
            "embedding_status=?, embedding_error=NULL, embedding_model=NULL, "
            "indexed_at=? WHERE id=?",
            (len(chunks), "pending" if chunks else "empty", time.time(), doc_id))
        self.conn.commit()
        return rowids

    def set_document_error(self, doc_id: str, error: str) -> None:
        self.conn.execute(
            "UPDATE ingest_documents SET status='error', error=?, "
            "embedding_status='error', embedding_error=?, indexed_at=? "
            "WHERE id=?", (error[:2000], error[:2000], time.time(), doc_id))
        self.conn.commit()

    def delete_document(self, doc_id: str) -> None:
        self.conn.execute(
            "DELETE FROM ingest_vectors WHERE chunk_rowid IN "
            "(SELECT id FROM ingest_chunks WHERE doc_id=?)", (doc_id,))
        self.conn.execute(
            "DELETE FROM ingest_chunks_fts WHERE doc_id=?", (doc_id,))
        self.conn.execute("DELETE FROM ingest_chunks WHERE doc_id=?", (doc_id,))
        self.conn.execute("DELETE FROM ingest_documents WHERE id=?", (doc_id,))
        self.conn.commit()

    def document(self, doc_id: str) -> dict[str, Any] | None:
        row = self.conn.execute(
            "SELECT * FROM ingest_documents WHERE id=?", (doc_id,)).fetchone()
        return dict(row) if row else None

    def documents_for_source(self, source_id: str) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT * FROM ingest_documents WHERE source_id=? ORDER BY path",
            (source_id,)).fetchall()
        return [dict(r) for r in rows]

    # -- vectors ------------------------------------------------------------

    def put_vector(self, chunk_rowid: int, vec: list[float], model: str,
                   dim: int) -> None:
        self.conn.execute(
            "INSERT INTO ingest_vectors (chunk_rowid, dim, model, vec, "
            "updated_at) VALUES (?,?,?,?,?) "
            "ON CONFLICT(chunk_rowid) DO UPDATE SET dim=excluded.dim, "
            "model=excluded.model, vec=excluded.vec, updated_at=excluded.updated_at",
            (chunk_rowid, dim, model, pack_vector(vec), time.time()))
        self.conn.commit()

    def put_vectors(self, rows: list[tuple[int, list[float]]], model: str) -> None:
        """Persist one bounded vector batch with a single SQLite commit."""
        now = time.time()
        self.conn.executemany(
            "INSERT INTO ingest_vectors (chunk_rowid, dim, model, vec, updated_at) "
            "VALUES (?,?,?,?,?) ON CONFLICT(chunk_rowid) DO UPDATE SET "
            "dim=excluded.dim, model=excluded.model, vec=excluded.vec, "
            "updated_at=excluded.updated_at",
            [(rowid, len(vec), model, pack_vector(vec), now)
             for rowid, vec in rows])
        self.conn.commit()

    def chunks_without_vectors(self, doc_id: str, model: str | None = None) -> list[tuple[int, str]]:
        sql = ("SELECT c.id, c.text FROM ingest_chunks c LEFT JOIN ingest_vectors v "
               "ON v.chunk_rowid=c.id WHERE c.doc_id=? AND ")
        args: list[Any] = [doc_id]
        if model:
            sql += "(v.chunk_rowid IS NULL OR v.model<>?)"
            args.append(model)
        else:
            sql += "v.chunk_rowid IS NULL"
        sql += " ORDER BY c.chunk_index"
        return [(int(r[0]), str(r[1])) for r in self.conn.execute(sql, args).fetchall()]

    def needs_vectors(self, doc_id: str, model: str) -> bool:
        row = self.conn.execute(
            "SELECT 1 FROM ingest_chunks c LEFT JOIN ingest_vectors v "
            "ON v.chunk_rowid=c.id WHERE c.doc_id=? "
            "AND (v.chunk_rowid IS NULL OR v.model<>?) LIMIT 1",
            (doc_id, model)).fetchone()
        return row is not None

    def set_embedding_status(self, doc_id: str, status: str, error: str | None = None) -> None:
        self.conn.execute(
            "UPDATE ingest_documents SET embedding_status=?, embedding_error=? WHERE id=?",
            (status, error[:2000] if error else None, doc_id))
        self.conn.commit()

    def vectors_for(self, chunk_rowids: Iterable[int]) -> list[tuple[int, list[float]]]:
        ids = list(chunk_rowids)
        if not ids:
            return []
        out: list[tuple[int, list[float]]] = []
        for start in range(0, len(ids), 500):
            batch = ids[start:start + 500]
            q = ",".join("?" * len(batch))
            rows = self.conn.execute(
                f"SELECT chunk_rowid, vec FROM ingest_vectors "
                f"WHERE chunk_rowid IN ({q})", batch).fetchall()
            out.extend((r["chunk_rowid"], unpack_vector(r["vec"])) for r in rows)
        return out

    def all_vectors(self) -> list[tuple[int, list[float]]]:
        rows = self.conn.execute(
            "SELECT chunk_rowid, vec FROM ingest_vectors "
            "ORDER BY chunk_rowid").fetchall()
        return [(r["chunk_rowid"], unpack_vector(r["vec"])) for r in rows]

    def chunk_rowids(self) -> list[int]:
        rows = self.conn.execute(
            "SELECT id AS rowid FROM ingest_chunks ORDER BY id").fetchall()
        return [r["rowid"] for r in rows]

    # -- manifest -----------------------------------------------------------

    def manifest_get(self, key: str) -> str | None:
        row = self.conn.execute(
            "SELECT value FROM ingest_manifest WHERE key=?", (key,)).fetchone()
        return row["value"] if row else None

    def manifest_set(self, key: str, value: str) -> None:
        self.conn.execute(
            "INSERT INTO ingest_manifest (key, value, updated_at) VALUES (?,?,?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value, "
            "updated_at=excluded.updated_at",
            (key, value, time.time()))
        self.conn.commit()

    def manifest_get_json(self, key: str, default: Any = None) -> Any:
        raw = self.manifest_get(key)
        if raw is None:
            return default
        try:
            return json.loads(raw)
        except ValueError:
            return default

    def manifest_set_json(self, key: str, value: Any) -> None:
        self.manifest_set(key, json.dumps(value))

    def stats(self, source_id: str) -> dict[str, Any]:
        row = self.conn.execute(
            "SELECT COUNT(*) AS documents, "
            "COALESCE(SUM(chunk_count),0) AS chunks, "
            "COALESCE(SUM(size_bytes),0) AS bytes "
            "FROM ingest_documents WHERE source_id=?", (source_id,)).fetchone()
        return dict(row)


def _new_id() -> str:
    import uuid
    return uuid.uuid4().hex
