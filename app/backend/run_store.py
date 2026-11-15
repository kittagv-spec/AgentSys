"""Durable run journal for the Phase 3 bounded agent runtime.

Everything the crash-recovery rules (Architecture v1.3.2 §4.4) need is written
to SQLite *before* the next action: run state transitions, step results and
audit events. A second :class:`Store` is opened over the same database in tests
to prove the journal survives a restart.

The store owns the SQL only. Transition legality lives in ``run_state`` and the
orchestration lives in ``run_manager``, so this module stays a thin, auditable
data-access layer.
"""

from __future__ import annotations

import json
import time
import uuid
from typing import Any

from store import Store
from run_state import TERMINAL_STATES, RunState

AUDIT_REDACTED = "metadata"


def _new_id() -> str:
    return uuid.uuid4().hex


def _utc(ts: float) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ts))


class RunStore:
    """Journal for runs, steps and audit events over the shared SQLite store."""

    def __init__(self, store: Store) -> None:
        self.store = store

    # -- runs ----------------------------------------------------------------

    def create_run(self, *, conversation_id: str | None, model: str | None,
                   goal: str, deadline_at: float | None,
                   correlation_id: str) -> dict[str, Any]:
        run_id = _new_id()
        now = time.time()
        with self.store._tx() as tx:
            tx.execute(
                "INSERT INTO runs (id, conversation_id, model, goal, state,"
                " started_at, updated_at, deadline_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (run_id, conversation_id, model, goal, RunState.RECEIVED.value,
                 now, now, deadline_at))
        self.audit(correlation_id, "run.created", run_id=run_id,
                   payload={"conversation_id": conversation_id,
                            "model": model, "deadline_at": deadline_at})
        return self.get_run(run_id)

    def get_run(self, run_id: str) -> dict[str, Any] | None:
        row = self.store._conn.execute(
            "SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
        if not row:
            return None
        data = dict(row)
        data["plan"] = json.loads(data["plan"]) if data["plan"] else None
        data["detail"] = json.loads(data["detail"]) if data["detail"] else None
        return data

    def get_run_state(self, run_id: str) -> str:
        row = self.store._conn.execute(
            "SELECT state FROM runs WHERE id = ?", (run_id,)).fetchone()
        if not row:
            raise KeyError(f"Unknown run {run_id}")
        return str(row["state"])

    def set_run_state(self, run_id: str, state: RunState, *, reason: str = "",
                      detail: dict | None = None,
                      correlation_id: str | None = None) -> None:
        """Persist a state change and journal it, in one transaction."""
        now = time.time()
        terminal = state in TERMINAL_STATES
        with self.store._tx() as tx:
            tx.execute(
                "UPDATE runs SET state = ?, reason = ?, detail = ?,"
                " updated_at = ?, finished_at = CASE WHEN ? THEN ? ELSE finished_at END"
                " WHERE id = ?",
                (state.value, reason,
                 json.dumps(detail) if detail is not None else None,
                 now, 1 if terminal else 0, now if terminal else None, run_id))
        if correlation_id:
            self.audit(correlation_id, "run.state", run_id=run_id,
                       payload={"state": state.value, "reason": reason})

    def set_run_plan(self, run_id: str, plan: dict[str, Any],
                     *, recipe: str | None = None,
                     correlation_id: str | None = None) -> None:
        with self.store._tx() as tx:
            tx.execute(
                "UPDATE runs SET plan = ?, recipe = COALESCE(?, recipe),"
                " updated_at = ? WHERE id = ?",
                (json.dumps(plan), recipe, time.time(), run_id))
        if correlation_id:
            self.audit(correlation_id, "run.plan", run_id=run_id,
                       payload={"recipe": recipe,
                                "steps": len(plan.get("steps", []))})

    def set_reason(self, run_id: str, reason: str) -> None:
        with self.store._tx() as tx:
            tx.execute("UPDATE runs SET reason = ? WHERE id = ?",
                       (reason, run_id))

    def list_runs(self, conversation_id: str | None = None,
                  limit: int = 50) -> list[dict[str, Any]]:
        limit = max(1, min(int(limit), 200))
        if conversation_id:
            rows = self.store._conn.execute(
                "SELECT * FROM runs WHERE conversation_id = ?"
                " ORDER BY started_at DESC LIMIT ?",
                (conversation_id, limit)).fetchall()
        else:
            rows = self.store._conn.execute(
                "SELECT * FROM runs ORDER BY started_at DESC LIMIT ?",
                (limit,)).fetchall()
        return [self._public_run(dict(r)) for r in rows]

    def runs_in_state(self, states: tuple[RunState, ...]) -> list[dict[str, Any]]:
        placeholders = ",".join("?" for _ in states)
        rows = self.store._conn.execute(
            f"SELECT * FROM runs WHERE state IN ({placeholders})"
            " ORDER BY started_at",
            tuple(s.value for s in states)).fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def _public_run(data: dict[str, Any]) -> dict[str, Any]:
        out = dict(data)
        out["plan"] = json.loads(out["plan"]) if out["plan"] else None
        out["detail"] = json.loads(out["detail"]) if out["detail"] else None
        return out

    # -- steps ---------------------------------------------------------------

    def begin_step(self, run_id: str, *, step_index: int, tool: str,
                   tool_version: str, args: dict[str, Any],
                   decision: str) -> dict[str, Any]:
        step_id = _new_id()
        now = time.time()
        with self.store._tx() as tx:
            tx.execute(
                "INSERT INTO run_steps (id, run_id, step_index, tool,"
                " tool_version, args, decision, attempt, started_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)",
                (step_id, run_id, step_index, tool, tool_version,
                 json.dumps(args), decision, now))
        return self.get_step(step_id)

    def get_step(self, step_id: str) -> dict[str, Any] | None:
        row = self.store._conn.execute(
            "SELECT * FROM run_steps WHERE id = ?", (step_id,)).fetchone()
        return self._public_step(dict(row)) if row else None

    def list_steps(self, run_id: str) -> list[dict[str, Any]]:
        rows = self.store._conn.execute(
            "SELECT * FROM run_steps WHERE run_id = ? ORDER BY step_index, attempt",
            (run_id,)).fetchall()
        return [self._public_step(dict(r)) for r in rows]

    def last_step(self, run_id: str) -> dict[str, Any] | None:
        rows = self.store._conn.execute(
            "SELECT * FROM run_steps WHERE run_id = ?"
            " ORDER BY step_index DESC, attempt DESC LIMIT 1",
            (run_id,)).fetchall()
        return self._public_step(dict(rows[0])) if rows else None

    def bump_attempt(self, step_id: str) -> None:
        with self.store._tx() as tx:
            tx.execute(
                "UPDATE run_steps SET attempt = attempt + 1, result = NULL,"
                " ok = NULL, finished_at = NULL WHERE id = ?", (step_id,))

    def finish_step(self, step_id: str, *, result: str | None, ok: bool,
                    error_class: str | None = None,
                    duration_ms: int | None = None,
                    approval_id: str | None = None) -> None:
        with self.store._tx() as tx:
            tx.execute(
                "UPDATE run_steps SET result = ?, ok = ?, error_class = ?,"
                " duration_ms = ?, approval_id = COALESCE(?, approval_id),"
                " finished_at = ? WHERE id = ?",
                (result, 1 if ok else 0, error_class, duration_ms,
                 approval_id, time.time(), step_id))

    def pending_step(self, run_id: str) -> dict[str, Any] | None:
        """A step that was left mid-flight by a crash (row with no result)."""
        rows = self.store._conn.execute(
            "SELECT * FROM run_steps WHERE run_id = ? AND finished_at IS NULL"
            " ORDER BY step_index DESC LIMIT 1", (run_id,)).fetchall()
        return self._public_step(dict(rows[0])) if rows else None

    @staticmethod
    def _public_step(data: dict[str, Any]) -> dict[str, Any]:
        out = dict(data)
        out["args"] = json.loads(out["args"]) if out.get("args") else {}
        out["ok"] = bool(out.get("ok"))
        out["finished"] = out.get("finished_at") is not None
        return out

    # -- audit ---------------------------------------------------------------

    def audit(self, correlation_id: str, event_type: str, *,
              run_id: str | None = None, step_id: str | None = None,
              payload: dict[str, Any] | None = None,
              redaction_level: str = AUDIT_REDACTED) -> str:
        """Append an audit event. Metadata only by default (Architecture §12)."""
        event_id = _new_id()
        now = time.time()
        with self.store._tx() as tx:
            tx.execute(
                "INSERT INTO audit_events (id, correlation_id, run_id, step_id,"
                " type, ts, ts_utc, redaction_level, payload)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (event_id, correlation_id, run_id, step_id, event_type, now,
                 _utc(now), redaction_level,
                 json.dumps(payload) if payload is not None else None))
        return event_id

    def list_audit(self, run_id: str | None = None,
                   correlation_id: str | None = None,
                   limit: int = 200) -> list[dict[str, Any]]:
        limit = max(1, min(int(limit), 1000))
        if run_id:
            rows = self.store._conn.execute(
                "SELECT * FROM audit_events WHERE run_id = ? ORDER BY ts LIMIT ?",
                (run_id, limit)).fetchall()
        elif correlation_id:
            rows = self.store._conn.execute(
                "SELECT * FROM audit_events WHERE correlation_id = ?"
                " ORDER BY ts LIMIT ?", (correlation_id, limit)).fetchall()
        else:
            rows = self.store._conn.execute(
                "SELECT * FROM audit_events ORDER BY ts DESC LIMIT ?",
                (limit,)).fetchall()
        out = []
        for row in rows:
            item = dict(row)
            item["payload"] = json.loads(item["payload"]) if item["payload"] else None
            out.append(item)
        return out