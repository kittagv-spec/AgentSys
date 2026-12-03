"""Isolated, fail-closed one-shot file-operation approval queue for AgentSys.

This module is a staging component. It does not modify AgentSys or execute file
operations. Integrators must connect it to the UI and executor deliberately.
"""
from __future__ import annotations

import hashlib
import json
import secrets
import threading
import time
from dataclasses import dataclass
from typing import Any

DEFAULT_TTL_SECONDS = 180
MAX_PENDING = 32


def canonical_payload(operation: str, arguments: dict[str, Any]) -> bytes:
    if not isinstance(operation, str) or not operation.strip():
        raise ValueError("operation must be a non-empty string")
    if not isinstance(arguments, dict):
        raise ValueError("arguments must be an object")
    return json.dumps({"operation": operation, "arguments": arguments},
                      ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def payload_hash(operation: str, arguments: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_payload(operation, arguments)).hexdigest()


@dataclass(frozen=True)
class PendingApproval:
    approval_id: str
    operation: str
    arguments: dict[str, Any]
    digest: str
    created_at: float
    expires_at: float
    conversation_id: str | None = None


class ApprovalQueue:
    """Thread-safe bounded queue; payloads are immutable snapshots by JSON roundtrip."""
    def __init__(self, ttl_seconds: int = DEFAULT_TTL_SECONDS,
                 max_pending: int = MAX_PENDING,
                 clock=time.time) -> None:
        if ttl_seconds <= 0 or max_pending <= 0:
            raise ValueError("ttl_seconds and max_pending must be positive")
        self._ttl = ttl_seconds
        self._max = max_pending
        self._clock = clock
        self._lock = threading.Lock()
        self._pending: dict[str, PendingApproval] = {}
        self._claimed: set[str] = set()

    def _expire_locked(self) -> None:
        now = self._clock()
        self._pending = {k: v for k, v in self._pending.items()
                         if v.expires_at > now and k not in self._claimed}

    def propose(self, operation: str, arguments: dict[str, Any],
                *, conversation_id: str | None = None) -> PendingApproval:
        # Canonicalize and deep-copy before storing: later caller mutation cannot
        # alter the proposal which the user reviewed.
        raw = canonical_payload(operation, arguments)
        snapshot = json.loads(raw.decode("utf-8"))
        digest = hashlib.sha256(raw).hexdigest()
        now = self._clock()
        item = PendingApproval(secrets.token_urlsafe(24), operation,
                              snapshot["arguments"], digest, now, now + self._ttl,
                              conversation_id=conversation_id)
        with self._lock:
            self._expire_locked()
            if len(self._pending) >= self._max:
                raise RuntimeError("approval queue is full")
            self._pending[item.approval_id] = item
        return item

    def inspect(self, approval_id: str) -> PendingApproval | None:
        with self._lock:
            self._expire_locked()
            item = self._pending.get(approval_id)
            if item is None or approval_id in self._claimed:
                return None
            # Integrity check against stored snapshot.
            if payload_hash(item.operation, item.arguments) != item.digest:
                self._pending.pop(approval_id, None)
                return None
            return item

    def claim(self, approval_id: str, reviewed_hash: str) -> PendingApproval:
        """Consume once, only if the reviewed hash matches the exact proposal."""
        with self._lock:
            self._expire_locked()
            item = self._pending.get(approval_id)
            if item is None:
                raise KeyError("approval missing or expired")
            if approval_id in self._claimed:
                raise RuntimeError("approval already consumed")
            actual = payload_hash(item.operation, item.arguments)
            if actual != item.digest or not secrets.compare_digest(item.digest, reviewed_hash):
                raise ValueError("approval payload mismatch")
            self._claimed.add(approval_id)
            self._pending.pop(approval_id, None)
            return item

    def reject(self, approval_id: str) -> bool:
        with self._lock:
            self._expire_locked()
            item = self._pending.pop(approval_id, None)
            return item is not None

    def list_pending(self) -> list[PendingApproval]:
        with self._lock:
            self._expire_locked()
            return sorted(self._pending.values(), key=lambda p: p.created_at)
