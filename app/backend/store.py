"""SQLite persistence for the AgentSys prototype.

Data root follows ADR-001: AgentSys-owned data lives under %LOCALAPPDATA%\\AgentSys,
behind a configurable data-root abstraction (AGENTSYS_DATA_ROOT overrides it).
"""

from __future__ import annotations

import os
import sqlite3
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

_SCHEMA = """
CREATE TABLE IF NOT EXISTS conversations (
    id         TEXT PRIMARY KEY,
    title      TEXT NOT NULL,
    model      TEXT,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS messages (
    id              TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role            TEXT NOT NULL CHECK (role IN ('user','assistant','system')),
    content         TEXT NOT NULL,
    model           TEXT,
    stats           TEXT,
    created_at      REAL NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_messages_conversation ON messages (conversation_id, created_at);
"""


def data_root() -> Path:
    """Resolve the AgentSys data root (ADR-001), overridable for tests."""
    root = os.environ.get("AGENTSYS_DATA_ROOT")
    if not root:
        base = os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))
        root = str(Path(base) / "AgentSys")
    path = Path(root)
    path.mkdir(parents=True, exist_ok=True)
    return path


def _new_id() -> str:
    return uuid.uuid4().hex


def _title_from(text: str, limit: int = 60) -> str:
    collapsed = " ".join(text.split())
    if not collapsed:
        return "New chat"
    return collapsed[:limit] + ("\u2026" if len(collapsed) > limit else "")


class Store:
    def __init__(self, path: Path | None = None) -> None:
        self.path = Path(path) if path else data_root() / "prototype" / "agentsys.db"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.execute("PRAGMA journal_mode = WAL")
        self._conn.executescript(_SCHEMA)
        self._conn.commit()

    @contextmanager
    def _tx(self) -> Iterator[sqlite3.Connection]:
        try:
            yield self._conn
            self._conn.commit()
        except Exception:
            self._conn.rollback()
            raise

    # -- conversations ----------------------------------------------------

    def create_conversation(self, model: str | None = None) -> dict[str, Any]:
        now = time.time()
        conv = {"id": _new_id(), "title": "New chat", "model": model,
                "created_at": now, "updated_at": now}
        with self._tx() as tx:
            tx.execute(
                "INSERT INTO conversations (id, title, model, created_at, updated_at)"
                " VALUES (:id, :title, :model, :created_at, :updated_at)", conv)
        return conv

    def list_conversations(self) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT c.id, c.title, c.model, c.created_at, c.updated_at,"
            " (SELECT content FROM messages m WHERE m.conversation_id = c.id"
            "  ORDER BY m.created_at DESC LIMIT 1) AS preview"
            " FROM conversations c ORDER BY c.updated_at DESC").fetchall()
        return [dict(r) for r in rows]

    def get_conversation(self, conversation_id: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT id, title, model, created_at, updated_at FROM conversations WHERE id = ?",
            (conversation_id,)).fetchone()
        return dict(row) if row else None

    def delete_conversation(self, conversation_id: str) -> bool:
        with self._tx() as tx:
            cur = tx.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
        return cur.rowcount > 0

    # -- messages ---------------------------------------------------------

    def add_message(self, conversation_id: str, role: str, content: str,
                    model: str | None = None, stats: dict[str, Any] | None = None) -> dict[str, Any]:
        now = time.time()
        msg = {"id": _new_id(), "conversation_id": conversation_id, "role": role,
               "content": content, "model": model,
               "stats": str(stats) if stats is None else _dump_stats(stats),
               "created_at": now}
        with self._tx() as tx:
            tx.execute(
                "INSERT INTO messages (id, conversation_id, role, content, model, stats, created_at)"
                " VALUES (:id, :conversation_id, :role, :content, :model, :stats, :created_at)", msg)
            if role == "user":
                tx.execute(
                    "UPDATE conversations SET updated_at = ?,"
                    " title = CASE WHEN title = 'New chat' THEN ? ELSE title END"
                    " WHERE id = ?",
                    (now, _title_from(content), conversation_id))
            else:
                tx.execute("UPDATE conversations SET updated_at = ? WHERE id = ?",
                           (now, conversation_id))
        msg["stats"] = stats or {}
        return msg

    def get_messages(self, conversation_id: str) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT id, conversation_id, role, content, model, stats, created_at"
            " FROM messages WHERE conversation_id = ? ORDER BY created_at, rowid",
            (conversation_id,)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["stats"] = _load_stats(d["stats"])
            out.append(d)
        return out


def _dump_stats(stats: dict[str, Any]) -> str:
    import json
    return json.dumps(stats)


def _load_stats(raw: str | None) -> dict[str, Any]:
    if not raw:
        return {}
    import json
    try:
        return json.loads(raw)
    except (TypeError, ValueError):
        return {}
