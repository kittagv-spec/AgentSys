"""Runtime tool implementations for the Phase 4/5 knowledge base.

These wrap :mod:`retrieval` so the agent can search the indexed documents as a
SAFE, read-only step. The tool takes only the query and optional filters; the
store is resolved from the service context. Path scope is not needed here —
retrieval is bounded to the indexed corpus, not the filesystem.
"""

from __future__ import annotations

from typing import Any

from ingestion_store import IngestionStore
from retrieval import RetrievalMode, Router, search


def _resolve_store() -> IngestionStore:
    """Resolve the shared ingestion store from the app's Store singleton."""
    import main
    return IngestionStore(main.store)


def _embed(texts: list[str]) -> list[list[float]]:
    """Call Ollama from the runtime worker without an event-loop dependency."""
    import asyncio
    import main
    return asyncio.run(main.client.embed(texts))


def run_search(args: dict[str, Any]) -> str:
    """Search the indexed knowledge base and return a compact citation list.

    Registered as a ToolContract whose ``run`` receives the validated args
    dict (see ``run_manager.run_sync_tool``), so unpack it here.
    """
    query = str(args.get("query", "")).strip()
    mode = str(args.get("mode", "smart"))
    try:
        limit = int(args.get("limit", 8))
    except (TypeError, ValueError):
        limit = 8
    doc_kinds = args.get("doc_kinds")
    store = _resolve_store()
    forced = None
    if mode in ("off", "smart", "always"):
        forced = RetrievalMode(mode)
    filters: dict[str, Any] = {}
    if isinstance(doc_kinds, list) and doc_kinds:
        filters["doc_kinds"] = [str(k) for k in doc_kinds]
    result = search(store, query, mode=forced, limit=max(1, min(limit, 25)),
                    filters=filters, embed=_embed)
    if result.abstained:
        return f"(no grounded match: {result.reason})"
    blocks: list[str] = []
    for i, h in enumerate(result.hits[:3]):
        header = f"[{i + 1}] {h.citation}" + (f" ({h.path})" if h.path else "")
        blocks.append(header + "\n" + (h.text or "")[:900].strip())
    return (f"Results ({len(result.hits)} hits, top {len(blocks)} passages):\n"
            + "\n\n".join(blocks))