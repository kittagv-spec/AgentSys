"""Phase 5 grounded retrieval.

Hybrid search over the Phase 4 knowledge base with an Off/Smart/Always router
(ADR-006), FTS5 lexical search plus optional dense vectors fused with Reciprocal
Rank Fusion, metadata filters, and explicit abstention when the query is outside
the indexed corpus or confidence is below threshold.

Default backend is SQLite (ADR-005): FTS5 is always available; the vector leg is
optional and used only when embeddings exist in ``ingest_vectors``. The result
is deterministic given the corpus and query, so recall/throughput can be
measured against the same corpus the Phase 0 harness compared.
"""

from __future__ import annotations

import math
import os
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable

from ingestion_store import IngestionStore, unpack_vector

#: RRF constant (the original paper's k=60).
RRF_K = 60
#: Below this fused score, abstain rather than answer.
ABSTAIN_THRESHOLD = 0.0
#: Dense hits below this cosine similarity are ignored.
DENSE_MIN_SIMILARITY = 0.35
#: Stop words ignored by the lexical query (tiny list; FTS5 does its own work).
_STOP = {"the", "a", "an", "of", "in", "on", "and", "or", "to", "is", "are",
         "what", "which", "how", "do", "does", "for", "with", "about"}


class RetrievalMode(str, Enum):
    OFF = "off"
    SMART = "smart"
    ALWAYS = "always"


class Router:
    """Select a retrieval mode for a query (Architecture §8 / ADR-006).

    ``off``     — never retrieve (chat-only).
    ``smart``   — retrieve when the query looks like a document lookup.
    ``always``  — always retrieve.
    """

    def __init__(self, default: RetrievalMode = RetrievalMode.SMART,
                 always_prefixes: tuple[str, ...] = ("find ", "search ", "what does",
                                                     "where is", "in my docs")):
        self.default = default
        self.always_prefixes = tuple(p.lower() for p in always_prefixes)

    def choose(self, query: str, forced: RetrievalMode | None = None
               ) -> RetrievalMode:
        if forced is not None:
            return forced
        if self.default is RetrievalMode.OFF:
            return RetrievalMode.OFF
        if self.default is RetrievalMode.ALWAYS:
            return RetrievalMode.ALWAYS
        q = (query or "").lower().strip()
        if any(q.startswith(p) for p in self.always_prefixes):
            return RetrievalMode.ALWAYS
        return RetrievalMode.SMART

    def should_retrieve(self, query: str, forced: RetrievalMode | None = None
                        ) -> bool:
        return self.choose(query, forced) is not RetrievalMode.OFF


@dataclass
class Hit:
    chunk_rowid: int
    doc_id: str
    path: str
    heading_path: str
    text: str
    score: float
    sources: list[str] = field(default_factory=list)
    citation: str = ""

    def as_dict(self) -> dict[str, Any]:
        return self.__dict__.copy()


@dataclass
class SearchResult:
    mode: str
    query: str
    hits: list[Hit]
    abstained: bool
    reason: str
    filters: dict[str, Any]

    def as_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode, "query": self.query,
            "hits": [h.as_dict() for h in self.hits],
            "abstained": self.abstained, "reason": self.reason,
            "filters": self.filters,
        }


def _keywords(query: str) -> list[str]:
    words = re.findall(r"[^\W_]+", query.lower(), flags=re.UNICODE)
    return [w for w in words if w not in _STOP and len(w) > 1]


def _fts_query(query: str) -> str:
    """Build an FTS5 MATCH string from a natural-language query."""
    terms = _keywords(query)
    if not terms:
        return ""
    return " OR ".join(terms)


def _citation(doc_id: str, heading_path: str) -> str:
    return f"{doc_id[:8]} :: {heading_path}" if heading_path else doc_id[:8]


def _lexical(store: IngestionStore, query: str, limit: int) -> list[Hit]:
    match = _fts_query(query)
    if not match:
        return []
    sql = (
        "SELECT f.rowid AS rowid, f.doc_id AS doc_id, f.heading_path AS heading_path, "
        "f.text AS text, bm25(ingest_chunks_fts) AS rank "
        "FROM ingest_chunks_fts f WHERE ingest_chunks_fts MATCH ? "
        "ORDER BY rank LIMIT ?")
    try:
        rows = store.conn.execute(sql, (match, limit * 4)).fetchall()
    except Exception:  # noqa: BLE001 - malformed query degrades gracefully
        return []
    hits: list[Hit] = []
    for r in rows:
        doc = store.document(r["doc_id"])
        hits.append(Hit(
            chunk_rowid=r["rowid"], doc_id=r["doc_id"],
            path=doc["path"] if doc else "", heading_path=r["heading_path"],
            text=r["text"], score=0.0, sources=["lexical"],
            citation=_citation(r["doc_id"], r["heading_path"])))
    return hits


def _dense(store: IngestionStore, query: str, limit: int,
           embed: Callable[[list[str]], list[list[float]]] | None) -> list[Hit]:
    if embed is None:
        return []
    rowids = set(store.chunk_rowids())
    if not rowids:
        return []
    vectors = {rid: vec for rid, vec in store.all_vectors() if rid in rowids}
    if not vectors:
        return []
    try:
        qv = embed([query])[0]
    except Exception:  # noqa: BLE001 - embedding failure degrades to lexical
        return []
    if not qv:
        return []
    dim = len(qv)
    qn = math.sqrt(sum(x * x for x in qv)) or 1.0
    scored: list[tuple[int, float]] = []
    for rid, vec in vectors.items():
        if len(vec) != dim:
            continue  # old model or corrupt vector: skip, do not stop search
        vn = math.sqrt(sum(x * x for x in vec)) or 1.0
        dot = sum(a * b for a, b in zip(qv, vec))
        cos = dot / (qn * vn)
        if cos >= DENSE_MIN_SIMILARITY:
            scored.append((rid, cos))
    scored.sort(key=lambda x: x[1], reverse=True)
    out: list[Hit] = []
    for rid, cos in scored[:limit]:
        row = store.conn.execute(
            "SELECT doc_id, heading_path, text FROM ingest_chunks WHERE rowid=?",
            (rid,)).fetchone()
        if not row:
            continue
        doc = store.document(row["doc_id"])
        out.append(Hit(
            chunk_rowid=rid, doc_id=row["doc_id"],
            path=doc["path"] if doc else "", heading_path=row["heading_path"],
            text=row["text"], score=cos, sources=["dense"],
            citation=_citation(row["doc_id"], row["heading_path"])))
    return out


def _rrf_fuse(lists: list[list[Hit]], k: int = RRF_K) -> list[Hit]:
    """Reciprocal Rank Fusion: score = sum 1/(k + rank) across lists."""
    fused: dict[int, dict[str, Any]] = {}
    for hits in lists:
        for rank, h in enumerate(hits):
            entry = fused.setdefault(h.chunk_rowid, {
                "hit": h, "score": 0.0, "sources": []})
            entry["score"] += 1.0 / (k + rank + 1)
            for s in h.sources:
                if s not in entry["sources"]:
                    entry["sources"].append(s)
    out: list[Hit] = []
    for entry in fused.values():
        h = entry["hit"]
        h.score = entry["score"]
        h.sources = entry["sources"]
        out.append(h)
    out.sort(key=lambda x: x.score, reverse=True)
    return out


def search(store: IngestionStore, query: str, *,
           mode: RetrievalMode | None = None,
           router: Router | None = None,
           limit: int = 8,
           filters: dict[str, Any] | None = None,
           abstain_threshold: float = ABSTAIN_THRESHOLD,
           embed: Callable[[list[str]], list[list[float]]] | None = None
           ) -> SearchResult:
    """Hybrid retrieval with routing, RRF fusion, filtering and abstention."""
    router = router or Router()
    filters = filters or {}
    chosen = router.choose(query, mode)
    if chosen is RetrievalMode.OFF:
        return SearchResult(mode=chosen.value, query=query, hits=[],
                            abstained=True, reason="retrieval is off",
                            filters=filters)

    # pre-resolve doc-kind filter into an id allow-set.
    kind_filter = filters.get("doc_kinds")
    allowed_ids: set[str] | None = None
    if kind_filter:
        kind_set = set(kind_filter)
        if filters.get("source_id"):
            docs = store.documents_for_source(filters["source_id"])
        else:
            rows = store.conn.execute(
                "SELECT id, doc_kind FROM ingest_documents").fetchall()
            docs = [dict(r) for r in rows]
        allowed_ids = {d["id"] for d in docs if d["doc_kind"] in kind_set}
        if not allowed_ids:
            return SearchResult(mode=chosen.value, query=query, hits=[],
                                abstained=True,
                                reason="no documents match the kind filter",
                                filters=filters)

    candidate_limit = max(limit * 4, 24)
    lexical = _lexical(store, query, candidate_limit)
    dense = _dense(store, query, candidate_limit, embed)
    fused = _rrf_fuse([lexical, dense])
    if allowed_ids is not None:
        fused = [h for h in fused if h.doc_id in allowed_ids]
    # Overlapping sources can index the same file twice; keep one copy.
    seen: set[tuple[str, str, str]] = set()
    deduped: list[Hit] = []
    for hit in fused:
        key = (os.path.normcase(os.path.normpath(hit.path or "")),
               hit.heading_path or "", hit.text or "")
        if key in seen:
            continue
        seen.add(key)
        deduped.append(hit)
    fused = deduped[:limit]

    if not fused or fused[0].score <= abstain_threshold:
        return SearchResult(mode=chosen.value, query=query, hits=[],
                            abstained=True,
                            reason="no confident match in the indexed corpus",
                            filters=filters)
    return SearchResult(mode=chosen.value, query=query, hits=fused,
                        abstained=False, reason="", filters=filters)