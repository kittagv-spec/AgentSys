"""Session memory with conservative, user-message-only extraction."""
from __future__ import annotations
import re, time, uuid
from typing import Any

_SECRET = re.compile(r"(?i)(api[_ -]?key|token|password|secret|ssn|credit\s*card)\s*[:=]\s*\S+")
_EMAIL = re.compile(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b")
MAX_SUMMARY_CHARS = 4000


def is_sensitive(text: str) -> bool:
    return bool(_SECRET.search(text) or _EMAIL.search(text))


def extract_candidates(text: str) -> list[dict[str, Any]]:
    """Extract explicit preference/fact candidates from user text only."""
    out = []
    for line in re.split(r"[\n.!?]+", text):
        line = " ".join(line.split()).strip()
        if not line:
            continue
        if is_sensitive(line):
            out.append({"candidate": "[redacted sensitive content]", "sensitive": True})
            continue
        if len(line) < 8:
            continue
        if re.search(r"(?i)\b(i\s+(?:prefer|like|use|am|work|live|need|want)|my\s+name\s+is)\b", line):
            out.append({"candidate": line[:500], "sensitive": False})
    return out


def update(store: Any, conversation_id: str, user_message_id: str, user_text: str,
           *, max_messages: int = 12) -> dict[str, Any]:
    """Persist candidates and a bounded rolling summary; never inspect assistant text."""
    candidates = extract_candidates(user_text)
    now = time.time()
    with store._tx() as tx:
        for item in candidates:
            tx.execute("INSERT INTO memory_candidates(id,conversation_id,source_message_id,candidate,sensitive,status,created_at) VALUES (?,?,?,?,?,?,?)",
                       (uuid.uuid4().hex, conversation_id, user_message_id, item["candidate"], int(item["sensitive"]), "candidate", now))
        rows = tx.execute("SELECT id,role,content FROM messages WHERE conversation_id=? AND role='user' ORDER BY created_at DESC,rowid DESC LIMIT ?", (conversation_id, max_messages)).fetchall()
        lines = ["User context:"]
        for r in reversed(rows):
            text = str(r["content"])
            lines.append("- [redacted sensitive user message]" if is_sensitive(text) else f"- {text[:500]}")
        summary = "\n".join(lines)[-MAX_SUMMARY_CHARS:]
        tx.execute("INSERT INTO conversation_context(conversation_id,summary,updated_at) VALUES (?,?,?) ON CONFLICT(conversation_id) DO UPDATE SET summary=excluded.summary,updated_at=excluded.updated_at", (conversation_id, summary, now))
    return {"summary": summary, "candidates": candidates}


def get_context(store: Any, conversation_id: str) -> dict[str, Any]:
    row = store._conn.execute("SELECT summary,updated_at FROM conversation_context WHERE conversation_id=?", (conversation_id,)).fetchone()
    candidates = store._conn.execute("SELECT id,candidate,sensitive,status,created_at,source_message_id FROM memory_candidates WHERE conversation_id=? ORDER BY created_at", (conversation_id,)).fetchall()
    return {"summary": row["summary"] if row else "", "updated_at": row["updated_at"] if row else None, "candidates": [dict(r) for r in candidates]}


def review_candidate(store: Any, conversation_id: str, candidate_id: str, decision: str) -> dict[str, Any] | None:
    if decision not in {"approved", "discarded"}:
        raise ValueError("decision must be approved or discarded")
    with store._tx() as tx:
        cur = tx.execute("UPDATE memory_candidates SET status=? WHERE id=? AND conversation_id=? AND status='candidate'", (decision, candidate_id, conversation_id))
        if cur.rowcount != 1:
            return None
    return get_context(store, conversation_id)


def prompt_context(store: Any, conversation_id: str) -> str:
    context = get_context(store, conversation_id)
    lines = []
    if context["summary"]:
        lines.append(context["summary"])
    approved = [c["candidate"] for c in context["candidates"] if c["status"] == "approved"]
    if approved:
        lines.append("Approved user memory:\n" + "\n".join(f"- {c}" for c in approved))
    return "\n\n".join(lines)

