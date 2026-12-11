"""SQLite persistence for the AgentSys prototype.

Data root follows ADR-001: AgentSys-owned data lives under %LOCALAPPDATA%\\AgentSys,
behind a configurable data-root abstraction (AGENTSYS_DATA_ROOT overrides it).
"""

from __future__ import annotations

import json
import os
import sqlite3
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

_MIGRATIONS: list[tuple[int, str]] = [
    (
        1,
        """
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

        CREATE INDEX IF NOT EXISTS idx_messages_conversation
            ON messages (conversation_id, created_at);

        CREATE TABLE IF NOT EXISTS reminders (
            id          TEXT PRIMARY KEY,
            title       TEXT NOT NULL,
            due_at      REAL NOT NULL,
            active      INTEGER NOT NULL DEFAULT 1,
            created_at  REAL NOT NULL,
            notified_at REAL
        );

        CREATE INDEX IF NOT EXISTS idx_reminders_active
            ON reminders (active, due_at);
        """,
    ),
    (
        2,
        """
        CREATE TABLE IF NOT EXISTS settings (
            key        TEXT PRIMARY KEY,
            value      TEXT NOT NULL,
            updated_at REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS feature_switches (
            key        TEXT PRIMARY KEY,
            enabled    INTEGER NOT NULL,
            updated_at REAL NOT NULL
        );
        """,
    ),
    (
        3,
        """
        CREATE TABLE IF NOT EXISTS cloud_approvals (
            id              TEXT PRIMARY KEY,
            conversation_id TEXT NOT NULL,
            model           TEXT NOT NULL,
            messages        TEXT NOT NULL,
            payload_hash    TEXT NOT NULL,
            created_at      REAL NOT NULL,
            expires_at      REAL NOT NULL,
            used_at         REAL
        );

        CREATE INDEX IF NOT EXISTS idx_cloud_approvals_active
            ON cloud_approvals (used_at, expires_at);
        """,
    ),
    (
        4,
        """
        ALTER TABLE cloud_approvals
            ADD COLUMN adapter TEXT NOT NULL DEFAULT 'openai';
        """,
    ),
    (
        # Phase 3: bounded agent runtime journal (Architecture v1.3.2 §4.1/§4.4).
        5,
        """
        CREATE TABLE IF NOT EXISTS runs (
            id              TEXT PRIMARY KEY,
            conversation_id TEXT,
            model           TEXT,
            goal            TEXT NOT NULL,
            recipe          TEXT,
            state           TEXT NOT NULL,
            plan            TEXT,
            reason          TEXT,
            detail          TEXT,
            started_at      REAL NOT NULL,
            updated_at      REAL NOT NULL,
            deadline_at     REAL,
            finished_at     REAL
        );

        CREATE INDEX IF NOT EXISTS idx_runs_conversation
            ON runs (conversation_id, started_at);
        CREATE INDEX IF NOT EXISTS idx_runs_state
            ON runs (state, started_at);

        CREATE TABLE IF NOT EXISTS run_steps (
            id              TEXT PRIMARY KEY,
            run_id          TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
            step_index      INTEGER NOT NULL,
            tool            TEXT NOT NULL,
            tool_version    TEXT NOT NULL,
            args            TEXT NOT NULL,
            result          TEXT,
            ok              INTEGER,
            decision        TEXT NOT NULL,
            error_class     TEXT,
            approval_id     TEXT,
            attempt         INTEGER NOT NULL DEFAULT 1,
            duration_ms     INTEGER,
            started_at      REAL NOT NULL,
            finished_at     REAL
        );

        CREATE INDEX IF NOT EXISTS idx_run_steps_run
            ON run_steps (run_id, step_index);

        CREATE TABLE IF NOT EXISTS audit_events (
            id              TEXT PRIMARY KEY,
            correlation_id  TEXT NOT NULL,
            run_id          TEXT,
            step_id         TEXT,
            type            TEXT NOT NULL,
            ts              REAL NOT NULL,
            ts_utc          TEXT NOT NULL,
            redaction_level TEXT NOT NULL DEFAULT 'metadata',
            payload         TEXT
        );

        CREATE INDEX IF NOT EXISTS idx_audit_run
            ON audit_events (run_id, ts);
        CREATE INDEX IF NOT EXISTS idx_audit_correlation
            ON audit_events (correlation_id, ts);

        CREATE TABLE IF NOT EXISTS step_approvals (
            id              TEXT PRIMARY KEY,
            run_id          TEXT NOT NULL,
            step_index      INTEGER NOT NULL,
            tool            TEXT NOT NULL,
            tool_version    TEXT NOT NULL,
            args            TEXT NOT NULL,
            payload_hash    TEXT NOT NULL,
            nonce           TEXT NOT NULL,
            created_at      REAL NOT NULL,
            expires_at      REAL NOT NULL,
            used_at         REAL
        );

        CREATE INDEX IF NOT EXISTS idx_step_approvals_run
            ON step_approvals (run_id, created_at);
        CREATE INDEX IF NOT EXISTS idx_step_approvals_active
            ON step_approvals (used_at, expires_at);
        """,
    ),
    (
        6,
        """
        CREATE TABLE IF NOT EXISTS ingest_sources (
            id           TEXT PRIMARY KEY,
            root         TEXT NOT NULL,
            display_name TEXT NOT NULL,
            created_at   REAL NOT NULL,
            updated_at   REAL NOT NULL,
            UNIQUE(root)
        );
        CREATE TABLE IF NOT EXISTS ingest_documents (
            id              TEXT PRIMARY KEY,
            source_id       TEXT NOT NULL,
            path            TEXT NOT NULL,
            sha256          TEXT NOT NULL,
            size_bytes      INTEGER NOT NULL,
            mtime           REAL NOT NULL,
            title           TEXT NOT NULL,
            doc_kind        TEXT NOT NULL,
            extractor       TEXT NOT NULL,
            chunker_version TEXT NOT NULL,
            status          TEXT NOT NULL,
            chunk_count     INTEGER NOT NULL DEFAULT 0,
            error           TEXT,
            indexed_at      REAL,
            created_at      REAL NOT NULL,
            UNIQUE(source_id, path)
        );
        CREATE INDEX IF NOT EXISTS idx_ingest_documents_source ON ingest_documents (source_id, path);
        CREATE INDEX IF NOT EXISTS idx_ingest_documents_sha ON ingest_documents (sha256);
        CREATE TABLE IF NOT EXISTS ingest_chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doc_id TEXT NOT NULL REFERENCES ingest_documents(id) ON DELETE CASCADE,
            chunk_index INTEGER NOT NULL,
            heading_path TEXT NOT NULL,
            text TEXT NOT NULL,
            token_count INTEGER NOT NULL DEFAULT 0,
            UNIQUE(doc_id, chunk_index)
        );
        CREATE INDEX IF NOT EXISTS idx_ingest_chunks_doc ON ingest_chunks (doc_id, chunk_index);
        CREATE VIRTUAL TABLE IF NOT EXISTS ingest_chunks_fts USING fts5(
            text, heading_path, doc_id UNINDEXED, chunk_index UNINDEXED, tokenize = 'unicode61'
        );
        CREATE TABLE IF NOT EXISTS ingest_manifest (key TEXT PRIMARY KEY, value TEXT NOT NULL, updated_at REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS ingest_vectors (
            chunk_rowid INTEGER PRIMARY KEY, dim INTEGER NOT NULL, model TEXT NOT NULL, vec BLOB NOT NULL, updated_at REAL NOT NULL
        );
        """,
    ),
    (
        7,
        """
        CREATE TABLE IF NOT EXISTS conversation_context (
            conversation_id TEXT PRIMARY KEY REFERENCES conversations(id) ON DELETE CASCADE,
            summary TEXT NOT NULL DEFAULT '', updated_at REAL NOT NULL
        );
        CREATE TABLE IF NOT EXISTS memory_candidates (
            id TEXT PRIMARY KEY,
            conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
            source_message_id TEXT NOT NULL REFERENCES messages(id) ON DELETE CASCADE,
            candidate TEXT NOT NULL, sensitive INTEGER NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'candidate', created_at REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_memory_candidates_conversation ON memory_candidates(conversation_id, created_at);
        """,
    ),
    (
        8,
        """
        CREATE TABLE IF NOT EXISTS usage_events (
            id TEXT PRIMARY KEY,
            conversation_id TEXT,
            provider TEXT NOT NULL,
            model TEXT NOT NULL,
            adapter TEXT,
            prompt_tokens INTEGER,
            output_tokens INTEGER,
            cost_usd_estimate REAL,
            ts REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_usage_events_ts ON usage_events(ts);
        CREATE INDEX IF NOT EXISTS idx_usage_events_provider ON usage_events(provider, ts);
        """,
    ),
    (
        9,
        """
        ALTER TABLE ingest_documents ADD COLUMN embedding_status TEXT NOT NULL DEFAULT 'pending';
        ALTER TABLE ingest_documents ADD COLUMN embedding_error TEXT;
        ALTER TABLE ingest_documents ADD COLUMN embedding_model TEXT;
        UPDATE ingest_documents SET embedding_status = CASE
            WHEN chunk_count=0 THEN 'empty'
            WHEN (SELECT COUNT(*) FROM ingest_chunks c JOIN ingest_vectors v ON v.chunk_rowid=c.id WHERE c.doc_id=ingest_documents.id)=chunk_count THEN 'complete'
            ELSE 'pending' END;
        UPDATE ingest_documents SET embedding_model=(SELECT v.model FROM ingest_chunks c JOIN ingest_vectors v ON v.chunk_rowid=c.id WHERE c.doc_id=ingest_documents.id LIMIT 1)
            WHERE embedding_status='complete';
        """,
    ),
]

def _init_schema(conn: sqlite3.Connection) -> int:
    """Apply pending migrations. Returns the resulting schema version."""
    conn.execute(
        "CREATE TABLE IF NOT EXISTS schema_version (version INTEGER PRIMARY KEY)")
    row = conn.execute("SELECT COALESCE(MAX(version), 0) AS v FROM schema_version").fetchone()
    current = int(row["v"]) if row else 0
    for version, script in _MIGRATIONS:
        if version > current:
            conn.executescript(script)
            conn.execute(
                "INSERT OR REPLACE INTO schema_version (version) VALUES (?)",
                (version,))
            current = version
    conn.commit()
    return current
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
        self.schema_version = _init_schema(self._conn)

    @contextmanager
    def _tx(self) -> Iterator[sqlite3.Connection]:
        try:
            yield self._conn
            self._conn.commit()
        except Exception:
            self._conn.rollback()
            raise

    def close(self) -> None:
        """Checkpoint WAL and close the database (crash-safe shutdown)."""
        try:
            self._conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        except Exception:
            pass
        self._conn.close()

    # -- settings / feature switches ---------------------------------------

    def get_setting(self, key: str, default: str | None = None) -> str | None:
        row = self._conn.execute(
            "SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else default

    def set_setting(self, key: str, value: str) -> None:
        with self._tx() as tx:
            tx.execute(
                "INSERT INTO settings (key, value, updated_at) VALUES (?, ?, ?)"
                " ON CONFLICT(key) DO UPDATE SET value = excluded.value,"
                " updated_at = excluded.updated_at",
                (key, value, time.time()))

    def list_settings(self) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT key, value, updated_at FROM settings ORDER BY key").fetchall()
        return [dict(r) for r in rows]

    def get_switch(self, key: str, default: bool = False) -> bool:
        row = self._conn.execute(
            "SELECT enabled FROM feature_switches WHERE key = ?", (key,)).fetchone()
        return bool(row["enabled"]) if row else default

    def set_switch(self, key: str, enabled: bool) -> None:
        with self._tx() as tx:
            tx.execute(
                "INSERT INTO feature_switches (key, enabled, updated_at)"
                " VALUES (?, ?, ?) ON CONFLICT(key) DO UPDATE SET"
                " enabled = excluded.enabled, updated_at = excluded.updated_at",
                (key, 1 if enabled else 0, time.time()))

    def list_switches(self) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT key, enabled, updated_at FROM feature_switches ORDER BY key"
        ).fetchall()
        return [dict(r) for r in rows]

    # -- cloud approvals (ADR-009: payload-bound, expiring, one-time) ------

    def create_cloud_approval(self, conversation_id: str, model: str,
                              messages: list[dict[str, str]], payload_hash: str,
                              expires_at: float,
                              adapter: str = "openai") -> dict[str, Any]:
        approval_id = uuid.uuid4().hex
        with self._tx() as tx:
            tx.execute(
                "INSERT INTO cloud_approvals"
                " (id, conversation_id, model, adapter, messages, payload_hash,"
                "  created_at, expires_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (approval_id, conversation_id, model, adapter,
                 json.dumps(messages), payload_hash, time.time(), expires_at))
        return {"id": approval_id, "model": model, "adapter": adapter,
                "messages": messages, "expires_at": expires_at}

    def get_cloud_approval(self, approval_id: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT * FROM cloud_approvals WHERE id = ?", (approval_id,)).fetchone()
        if not row:
            return None
        data = dict(row)
        data["messages"] = json.loads(data["messages"])
        return data

    def claim_cloud_approval(self, approval_id: str) -> bool:
        """Atomically mark an approval used. False if missing/used/expired."""
        now = time.time()
        with self._tx() as tx:
            cur = tx.execute(
                "UPDATE cloud_approvals SET used_at = ?"
                " WHERE id = ? AND used_at IS NULL AND expires_at > ?",
                (now, approval_id, now))
            return cur.rowcount == 1

    def count_recent_cloud_approvals(self, conversation_id: str,
                                     since: float) -> int:
        row = self._conn.execute(
            "SELECT COUNT(*) AS n FROM cloud_approvals"
            " WHERE conversation_id = ? AND created_at >= ?",
            (conversation_id, since)).fetchone()
        return int(row["n"])

    def record_usage_event(self, event: dict[str, Any]) -> None:
        """Persist one routed-request metering row (router.py)."""
        with self._tx() as tx:
            tx.execute(
                "INSERT INTO usage_events (id, conversation_id, provider, model,"
                " adapter, prompt_tokens, output_tokens, cost_usd_estimate, ts)"
                " VALUES (:id, :conversation_id, :provider, :model, :adapter,"
                " :prompt_tokens, :output_tokens, :cost_usd_estimate, :ts)",
                event)

    def month_usage(self, adapter: str | None = None) -> dict[str, Any]:
        """Month-to-date metering: total requests, cloud requests, cost estimate.

        Cost numbers are ESTIMATES from the router's approximate price table
        and are labelled as estimates wherever surfaced (PRINC-04).
        """
        now = time.time()
        month_start = time.mktime(time.strptime(
            time.strftime("%Y-%m-01", time.localtime(now)), "%Y-%m-%d"))
        if adapter:
            row = self._conn.execute(
                "SELECT COUNT(*) AS requests, 0 AS cloud_requests,"
                " COALESCE(SUM(cost_usd_estimate), 0) AS cost_usd_estimate"
                " FROM usage_events WHERE ts >= ? AND adapter = ?",
                (month_start, adapter)).fetchone()
        else:
            row = self._conn.execute(
                "SELECT COUNT(*) AS requests,"
                " SUM(CASE WHEN adapter IS NOT NULL THEN 1 ELSE 0 END)"
                "   AS cloud_requests,"
                " COALESCE(SUM(cost_usd_estimate), 0) AS cost_usd_estimate"
                " FROM usage_events WHERE ts >= ?",
                (month_start,)).fetchone()
        d = dict(row)
        d["month_start"] = month_start
        d["cost_is_estimate"] = True
        return d

    def list_cloud_approvals(self, limit: int = 20) -> list[dict[str, Any]]:
        """Recent approval audit rows (no prompt/payload; ADR-009)."""
        now = time.time()
        rows = self._conn.execute(
            "SELECT id, conversation_id, model, adapter, created_at,"
            "       expires_at, used_at"
            " FROM cloud_approvals ORDER BY created_at DESC LIMIT ?",
            (max(1, min(int(limit), 200)),)).fetchall()
        out = []
        for row in rows:
            item = dict(row)
            if item["used_at"] is not None:
                item["status"] = "used"
            elif item["expires_at"] <= now:
                item["status"] = "expired"
            else:
                item["status"] = "pending"
            out.append(item)
        return out

    # -- reminders ---------------------------------------------------------

    def list_reminders(self) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT id, title, due_at, active, created_at, notified_at"
            " FROM reminders ORDER BY due_at").fetchall()
        return [dict(r) for r in rows]

    def get_reminder(self, rid: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT id, title, due_at, active, created_at, notified_at"
            " FROM reminders WHERE id = ?", (rid,)).fetchone()
        return dict(row) if row else None

    def create_reminder(self, title: str, due_at: float) -> dict[str, Any]:
        rid = _new_id()
        now = time.time()
        with self._tx() as tx:
            tx.execute(
                "INSERT INTO reminders (id, title, due_at, active, created_at, notified_at)"
                " VALUES (?, ?, ?, 1, ?, NULL)",
                (rid, title.strip()[:200], due_at, now))
        return self.get_reminder(rid)

    def delete_reminder(self, rid: str) -> bool:
        with self._tx() as tx:
            cur = tx.execute("DELETE FROM reminders WHERE id = ?", (rid,))
        return cur.rowcount > 0

    def toggle_reminder(self, rid: str) -> bool:
        r = self.get_reminder(rid)
        if not r:
            return False
        active = 0 if r["active"] else 1
        with self._tx() as tx:
            tx.execute("UPDATE reminders SET active = ? WHERE id = ?", (active, rid))
        return True

    def mark_reminder_notified(self, rid: str, when: float) -> None:
        """Record that the scheduler fired this reminder."""
        with self._tx() as tx:
            tx.execute("UPDATE reminders SET notified_at = ? WHERE id = ?", (when, rid))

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
        out = []
        for r in rows:
            d = dict(r)
            d["created_at_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(float(d["created_at"])))
            d["updated_at_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(float(d["updated_at"])))
            out.append(d)
        return out

    def get_conversation(self, conversation_id: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT id, title, model, created_at, updated_at FROM conversations WHERE id = ?",
            (conversation_id,)).fetchone()
        if not row:
            return None
        d = dict(row)
        d["created_at_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(float(d["created_at"])))
        d["updated_at_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(float(d["updated_at"])))
        return d

    def delete_conversation(self, conversation_id: str) -> bool:
        with self._tx() as tx:
            cur = tx.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
        return cur.rowcount > 0

    def rename_conversation(self, conversation_id: str, title: str) -> dict[str, Any] | None:
        conv = self.get_conversation(conversation_id)
        if not conv:
            return None
        title = (title or "").strip()[:120] or conv.get("title") or "New chat"
        with self._tx() as tx:
            tx.execute("UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
                       (title, time.time(), conversation_id))
        return self.get_conversation(conversation_id)

    def truncate_messages_from(self, conversation_id: str, message_id: str) -> bool:
        row = self._conn.execute(
            "SELECT created_at, rowid FROM messages WHERE id = ? AND conversation_id = ?",
            (message_id, conversation_id)).fetchone()
        if not row:
            return False
        created_at = float(row["created_at"])
        rowid = int(row["rowid"])
        with self._tx() as tx:
            tx.execute(
                "DELETE FROM messages WHERE conversation_id = ? AND (created_at > ? OR (created_at = ? AND rowid >= ?))",
                (conversation_id, created_at, created_at, rowid))
            tx.execute("UPDATE conversations SET updated_at = ? WHERE id = ?",
                       (time.time(), conversation_id))
        return True

    # -- messages ---------------------------------------------------------

    def add_message(self, conversation_id: str, role: str, content: str,
                    model: str | None = None, stats: dict[str, Any] | None = None) -> dict[str, Any]:
        now = time.time()
        msg = {"id": _new_id(), "conversation_id": conversation_id, "role": role,
               "content": content, "model": model,
               "stats": _dump_stats(stats) if stats is not None else None,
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
            d["created_at_utc"] = time.strftime(
                "%Y-%m-%dT%H:%M:%SZ", time.gmtime(float(d.get("created_at") or 0.0)))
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
