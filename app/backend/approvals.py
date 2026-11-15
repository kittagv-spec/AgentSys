"""Payload-bound, expiring, one-time approvals for the Phase 3 runtime.

Architecture v1.3.2 §4.1/§8.2 and Product Plan v1.3.2 §10.1/§12: an approval
binds the normalized action (tool, version, arguments), an expiry and a one-time
nonce. It is consumed atomically before the action runs, so a double-approve
cannot execute twice, an expired approval cannot be used, and a changed payload
invalidates it.

The service is deliberately independent of ``cloud_approvals``: that table is the
ADR-009 cloud path, this is the general Phase 3 approval service. Both keep the
same invariants.
"""

from __future__ import annotations

import hashlib
import json
import secrets
import time
from typing import Any

import tool_registry
from contracts import ContractError
from run_store import RunStore

DEFAULT_TTL_S = 300.0
MAX_TTL_S = 3600.0


def payload_hash(tool: str, version: str, args: dict[str, Any]) -> str:
    """Stable SHA-256 over the normalized action payload."""
    raw = json.dumps(
        {"tool": tool, "version": version, "args": args},
        sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class ApprovalError(Exception):
    """An approval could not be created (bad tool or arguments)."""


class ApprovalService:
    """Creates, inspects and consumes one-time approvals."""

    def __init__(self, store: RunStore, *, ttl_s: float = DEFAULT_TTL_S,
                 correlation_id: str = "") -> None:
        self.store = store
        self.ttl_s = ttl_s
        self._sq = store.store._conn
        self._audit_correlation = correlation_id

    # -- creation ------------------------------------------------------------

    def create(self, *, run_id: str, step_index: int, tool: str,
               args: dict[str, Any], ttl_s: float | None = None,
               correlation_id: str | None = None) -> dict[str, Any]:
        """Bind an approval to one exact action payload.

        The tool must exist and the arguments must validate against its
        contract, so an approval can never be minted for an impossible call.
        """
        contract = tool_registry.get(tool)
        if contract is None:
            raise ApprovalError(f"Unknown tool '{tool}'.")
        from contracts import validate_arguments
        clean, error = validate_arguments(contract, args)
        if error:
            raise ApprovalError(error)

        approval_id = secrets.token_urlsafe(24)
        nonce = secrets.token_hex(16)
        digest = payload_hash(contract.name, contract.version, clean)
        if ttl_s is not None:
            ttl = float(ttl_s)          # tests may pass a negative ttl to force expiry
        else:
            ttl = max(1.0, min(float(self.ttl_s), MAX_TTL_S))
        now = time.time()
        expires_at = now + ttl  # a non-positive ttl yields an already-expired approval

        with self.store.store._tx() as tx:
            tx.execute(
                "INSERT INTO step_approvals (id, run_id, step_index, tool,"
                " tool_version, args, payload_hash, nonce, created_at, expires_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (approval_id, run_id, step_index, contract.name, contract.version,
                 json.dumps(clean), digest, nonce, now, expires_at))
        if correlation_id:
            self.store.audit(correlation_id, "approval.created", run_id=run_id,
                             payload={"tool": tool, "expires_at": expires_at})
        return self.get(approval_id)

    # -- reads ---------------------------------------------------------------

    def get(self, approval_id: str) -> dict[str, Any] | None:
        row = self._sq.execute(
            "SELECT * FROM step_approvals WHERE id = ?", (approval_id,)).fetchone()
        if not row:
            return None
        data = dict(row)
        data["args"] = json.loads(data["args"]) if data["args"] else {}
        return data

    def status(self, approval_id: str) -> str:
        data = self.get(approval_id)
        if data is None:
            return "unknown"
        if data["used_at"] is not None:
            return "used"
        if data["expires_at"] <= time.time():
            return "expired"
        return "pending"

    def list_pending(self, run_id: str | None = None,
                     limit: int = 50) -> list[dict[str, Any]]:
        limit = max(1, min(int(limit), 200))
        now = time.time()
        if run_id:
            rows = self._sq.execute(
                "SELECT * FROM step_approvals WHERE run_id = ?"
                " ORDER BY created_at DESC LIMIT ?", (run_id, limit)).fetchall()
        else:
            rows = self._sq.execute(
                "SELECT * FROM step_approvals WHERE used_at IS NULL AND expires_at > ?"
                " ORDER BY created_at DESC LIMIT ?", (now, limit)).fetchall()
        out = []
        for row in rows:
            item = dict(row)
            item["args"] = json.loads(item["args"]) if item["args"] else {}
            item["nonce"] = None  # never expose the nonce
            out.append(item)
        return out

    # -- consumption ---------------------------------------------------------

    def consume(self, approval_id: str, *, args: dict[str, Any],
                tool: str) -> tuple[bool, str]:
        """Atomically claim an approval and verify the payload still matches.

        Returns (ok, message). Claiming happens before the action runs, so a
        replay cannot execute twice. A changed payload is refused (the hash will
        not match) and a used or expired approval is refused.
        """
        data = self.get(approval_id)
        if data is None:
            return False, "Approval not found."
        now = time.time()
        if data["used_at"] is not None:
            return False, "Approval already used."
        if data["expires_at"] <= now:
            return False, "Approval expired."
        if data["tool"] != tool:
            return False, "Approval was issued for a different tool."

        expected = payload_hash(data["tool"], data["tool_version"], data["args"])
        supplied = payload_hash(tool, data["tool_version"], args)
        if expected != supplied:
            return False, "Payload mismatch: approval does not cover these arguments."

        with self.store.store._tx() as tx:
            cur = tx.execute(
                "UPDATE step_approvals SET used_at = ?"
                " WHERE id = ? AND used_at IS NULL AND expires_at > ?",
                (now, approval_id, now))
            claimed = cur.rowcount == 1
        if not claimed:
            return False, "Approval already used."
        self.store.audit(self._audit_correlation, "approval.consumed",
                         run_id=data["run_id"],
                         payload={"approval_id": approval_id})
        return True, "ok"

    def consume_or_fail(self, approval_id: str, *, args: dict[str, Any],
                        tool: str) -> None:
        ok, message = self.consume(approval_id, args=args, tool=tool)
        if not ok:
            raise ApprovalError(message)