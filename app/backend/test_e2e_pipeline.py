"""End-to-end pipeline connectivity tests.

These tests exercise the *wiring between stages*, not just each stage in
isolation: HTTP -> agent loop -> tool execution -> file-approval queue ->
runtime journal -> ingestion/retrieval. The model provider is a deterministic
scripted stub (no network, no Ollama), so every stage after the model boundary
runs for real against the actual FastAPI app, store and file system.

Run from ``app/`` like the rest of the suite::

    python -m pytest backend/test_e2e_pipeline.py -q
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, AsyncIterator

import pytest

_BACKEND = Path(__file__).resolve().parent
sys.path.insert(0, str(_BACKEND))

_TMP = tempfile.mkdtemp(prefix="agentsys-e2e-")
os.environ.setdefault("AGENTSYS_DATA_ROOT", _TMP)
os.environ.setdefault("LOCALAPPDATA", _TMP)
os.environ.setdefault("AGENTSYS_API_TOKEN", "test-token")

from fastapi.testclient import TestClient  # noqa: E402

import file_approval_api  # noqa: E402
import main  # noqa: E402

TOKEN = {"X-AgentSys-Token": "test-token"}


@pytest.fixture()
def client():
    with TestClient(main.app, headers=TOKEN) as c:
        yield c


@pytest.fixture(autouse=True)
def _clean_file_queue():
    """The approval queue is a process-global singleton; isolate each test."""
    file_approval_api.queue._pending.clear()  # noqa: SLF001 - test isolation
    file_approval_api.queue._claimed.clear()  # noqa: SLF001
    yield
    file_approval_api.queue._pending.clear()  # noqa: SLF001
    file_approval_api.queue._claimed.clear()  # noqa: SLF001


@pytest.fixture()
def scope_dir(client, tmp_path):
    """Approve a fresh temp folder as the file-tool scope root."""
    d = tmp_path / "e2e_scope"
    d.mkdir()
    resp = client.post("/api/scope", json={"path": str(d)})
    assert resp.status_code == 200, resp.text
    return d


@pytest.fixture()
def new_conversation(client):
    return client.post("/api/conversations").json()["id"]


# -- scripted model provider --------------------------------------------------

def _content(text: str) -> dict[str, Any]:
    return {"message": {"role": "assistant", "content": text}}


def _done() -> dict[str, Any]:
    return {"done": True, "eval_count": 12, "eval_duration": 2_000_000_000,
            "prompt_eval_count": 40}


def scripted_provider(turns: list[Any]):
    """Build a stream_chat replacement that replays scripted turns.

    Each turn is either a string (one content chunk), a list of strings
    (several content chunks), or a list of raw chunk dicts. When the script is
    exhausted the provider answers 'done'.
    """
    script = list(turns)
    calls: list[list[dict[str, Any]]] = []

    async def stream_chat(*, model: str, messages: list[dict[str, Any]],
                         tools=None, options=None, **_kw
                         ) -> AsyncIterator[dict[str, Any]]:
        calls.append(messages)
        turn = script.pop(0) if script else "done"
        if isinstance(turn, str):
            turn = [turn]
        for item in turn:
            if isinstance(item, str):
                yield _content(item)
            else:
                yield item
        yield _done()

    stream_chat.calls = calls  # type: ignore[attr-defined]
    return stream_chat


def use_provider(monkeypatch, turns: list[Any]):
    provider = scripted_provider(turns)
    monkeypatch.setattr(main.local_provider, "stream_chat", provider)
    return provider


def tool_call_json(name: str, args: dict[str, Any]) -> str:
    return json.dumps({"tool": name, "arguments": args})


def sse_events(resp) -> list[dict[str, Any]]:
    """Collect every ``data:`` JSON event from an SSE response."""
    events: list[dict[str, Any]] = []
    for line in "".join(resp.iter_text()).splitlines():
        line = line.strip()
        if line.startswith("data:"):
            payload = line[5:].strip()
            if payload:
                events.append(json.loads(payload))
    return events


def agent_events(client, conversation_id: str, content: str,
                 model: str = "e2e-model") -> list[dict[str, Any]]:
    with client.stream("POST", "/api/agent", json={
            "conversation_id": conversation_id, "model": model,
            "content": content}) as resp:
        assert resp.status_code == 200, resp.read().decode()
        return sse_events(resp)


# == 1. API surface connectivity ==============================================

def test_e2e_catalog_connectivity(client, monkeypatch):
    """Every core endpoint answers with the expected envelope."""
    async def fake_models():
        return ["phi4-mini:4b"]

    monkeypatch.setattr(main.client, "list_models", fake_models)

    assert client.get("/api/health").status_code == 200
    assert client.get("/api/health").json()["ok"] is True

    models = client.get("/api/models")
    assert models.status_code == 200 and "phi4-mini:4b" in models.json()["models"]

    tools = client.get("/api/tools")
    assert tools.status_code == 200
    names = {t["name"] for t in tools.json()["tools"]}
    assert {"get_datetime", "list_directory", "read_text_file",
            "write_text_file", "update_text_file"} <= names

    scope = client.get("/api/scope")
    assert scope.status_code == 200 and "roots" in scope.json()

    assert client.get("/api/settings").status_code == 200
    assert client.get("/api/switches").status_code == 200
    assert client.get("/api/conversations").status_code == 200
    assert client.get("/api/runtime/tools").status_code == 200
    assert client.get("/api/runtime/runs").status_code == 200
    assert client.get("/api/file-approvals").status_code == 200


# == 2. Chat pipeline =========================================================

def test_e2e_agent_plain_answer_streams_and_persists(client, new_conversation,
                                                     monkeypatch):
    """delta -> done SSE flow, stats, and durable conversation history."""
    # One turn made of two content chunks -> deltas must reassemble in order.
    use_provider(monkeypatch, [["Hello ", "there!"]])

    events = agent_events(client, new_conversation, "say hello")
    types = [e["type"] for e in events]
    assert types[0] == "start" and types[-1] == "done"
    assert "delta" in types and "error" not in types

    deltas = "".join(e["content"] for e in events if e["type"] == "delta")
    assert "Hello" in deltas and "there" in deltas

    done = events[-1]
    assert done["stats"]["output_tokens"] == 12
    assert done["stats"]["elapsed_s"] >= 0

    conv = client.get(f"/api/conversations/{new_conversation}").json()
    roles = [m["role"] for m in conv["messages"]]
    assert roles == ["user", "assistant"]
    assert conv["messages"][-1]["content"]

    # Second turn must receive the prior history (pipeline carries context).
    provider = use_provider(monkeypatch, ["second answer"])
    agent_events(client, new_conversation, "and again")
    last_call = provider.calls[-1]
    assert any(m["role"] == "user" and "say hello" in m["content"]
               for m in last_call)
    assert any(m["role"] == "assistant" and "Hello" in m["content"]
               for m in last_call)


# == 3. Tool pipeline (agent loop) =============================================

def test_e2e_agent_get_datetime_executes(client, new_conversation, monkeypatch):
    """Read-only tools run inline: tool_start/tool_end then final answer."""
    use_provider(monkeypatch, [
        tool_call_json("get_datetime", {}),
        "It is the current local time.",
    ])

    events = agent_events(client, new_conversation, "what time is it?")
    types = [e["type"] for e in events]
    assert "tool_start" in types and "tool_end" in types

    tool_end = next(e for e in events if e["type"] == "tool_end")
    assert tool_end["name"] == "get_datetime" and tool_end["ok"] is True
    assert "Current local date and time" in tool_end["summary"]

    done = events[-1]
    assert done["type"] == "done"
    assert any(s["name"] == "get_datetime" and s["ok"] for s in
               done["stats"].get("steps", []))


def test_e2e_agent_unknown_tool_is_denied(client, new_conversation, monkeypatch):
    """ADR-004: a tool name outside the registry never executes.

    ``_extract_tool_call`` only recognises registered tools, so an unknown
    name is never dispatched — the turn completes as plain answer text with
    no tool_start/tool_end events and nothing executed.
    """
    use_provider(monkeypatch, [
        tool_call_json("definitely_not_a_tool", {}),
        "I cannot do that.",
    ])
    events = agent_events(client, new_conversation, "run something weird")
    types = [e["type"] for e in events]
    assert "tool_start" not in types and "tool_end" not in types
    assert types[-1] == "done"


# == 4. File-write approval pipeline ===========================================

def client_get_file_approvals() -> list[dict[str, Any]]:
    # helper kept module-level for readability; uses a throwaway client
    with TestClient(main.app, headers=TOKEN) as c:
        return c.get("/api/file-approvals").json()["approvals"]


def test_e2e_file_write_full_approval_cycle(client, scope_dir,
                                            new_conversation, monkeypatch):
    """model proposes write -> SSE event -> queue -> approve -> file on disk
    -> result posted back to the conversation -> one-shot consumed."""
    target = scope_dir / "e2e_note.txt"
    use_provider(monkeypatch, [
        tool_call_json("write_text_file",
                       {"path": str(target), "content": "hello e2e"}),
    ])

    events = agent_events(client, new_conversation, "create the note file")
    approval_events = [e for e in events
                       if e["type"] == "file_approval_required"]
    assert len(approval_events) == 1, events
    ev = approval_events[0]
    approval_id, sha = ev["approval_id"], ev["sha256"]
    assert ev["operation"] == "write_text_file"
    assert ev["arguments"]["path"] == str(target)
    assert not target.exists()  # nothing executed before approval

    # Queue endpoint exposes the exact reviewed payload.
    pending = client.get("/api/file-approvals").json()["approvals"]
    match = [p for p in pending if p["approval_id"] == approval_id]
    assert len(match) == 1
    assert match[0]["sha256"] == sha
    assert match[0]["conversation_id"] == new_conversation

    # Approve with the reviewed hash -> executes exactly once.
    resp = client.post(f"/api/file-approvals/{approval_id}/approve",
                       json={"reviewed_hash": sha})
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["ok"] is True and body["sha256"] == sha
    assert target.read_text(encoding="utf-8") == "hello e2e"

    # The outcome is posted back into the originating conversation.
    conv = client.get(f"/api/conversations/{new_conversation}").json()
    assert any("Completed `write_text_file`" in m["content"]
               for m in conv["messages"])

    # One-shot: a second approve of the same id is rejected.
    resp2 = client.post(f"/api/file-approvals/{approval_id}/approve",
                        json={"reviewed_hash": sha})
    assert resp2.status_code in (404, 409)


def test_e2e_file_write_reject_and_hash_mismatch(client, scope_dir,
                                                 new_conversation, monkeypatch):
    """Reject removes the proposal; a wrong hash can never execute."""
    target = scope_dir / "e2e_reject.txt"
    use_provider(monkeypatch, [
        tool_call_json("write_text_file",
                       {"path": str(target), "content": "nope"}),
    ])
    events = agent_events(client, new_conversation, "write a file")
    ev = next(e for e in events if e["type"] == "file_approval_required")
    approval_id = ev["approval_id"]

    # Wrong hash -> 409, file untouched.
    bad = client.post(f"/api/file-approvals/{approval_id}/approve",
                      json={"reviewed_hash": "0" * 64})
    assert bad.status_code == 409
    assert not target.exists()

    # Reject -> gone from the queue.
    rej = client.post(f"/api/file-approvals/{approval_id}/reject")
    assert rej.status_code == 200
    gone = client.post(f"/api/file-approvals/{approval_id}/approve",
                       json={"reviewed_hash": ev["sha256"]})
    assert gone.status_code == 404
    assert not target.exists()


def test_e2e_update_text_file_approval_replaces_and_backups(
        client, scope_dir, new_conversation, monkeypatch):
    """update_text_file now reaches the approval queue (was unreachable)."""
    target = scope_dir / "e2e_update.txt"
    target.write_text("alpha beta gamma", encoding="utf-8")

    use_provider(monkeypatch, [
        tool_call_json("update_text_file", {
            "path": str(target), "old_text": "beta", "new_text": "BETA",
            "mode": "replace"}),
    ])
    events = agent_events(client, new_conversation, "update the file")
    ev = next(e for e in events if e["type"] == "file_approval_required")
    assert ev["operation"] == "update_text_file"

    resp = client.post(f"/api/file-approvals/{ev['approval_id']}/approve",
                       json={"reviewed_hash": ev["sha256"]})
    assert resp.status_code == 200 and resp.json()["ok"] is True
    assert target.read_text(encoding="utf-8") == "alpha BETA gamma"
    backup = scope_dir / "e2e_update.txt.agentsys-backup"
    assert backup.read_text(encoding="utf-8") == "alpha beta gamma"


def test_e2e_write_mode_auto_executes_without_approval(
        client, scope_dir, new_conversation, monkeypatch):
    """write_mode=auto runs the write inline; no proposal is queued."""
    client.post("/api/scope/write-mode", json={"mode": "auto"})
    try:
        target = scope_dir / "e2e_auto.txt"
        use_provider(monkeypatch, [
            tool_call_json("write_text_file",
                           {"path": str(target), "content": "auto write"}),
            "Done, file written.",
        ])
        events = agent_events(client, new_conversation, "write it now")
        assert not any(e["type"] == "file_approval_required" for e in events)
        tool_end = next(e for e in events if e["type"] == "tool_end")
        assert tool_end["ok"] is True
        assert target.read_text(encoding="utf-8") == "auto write"
    finally:
        client.post("/api/scope/write-mode", json={"mode": "approve"})


def test_e2e_write_mode_off_blocks_writes(client, scope_dir,
                                          new_conversation, monkeypatch):
    """write_mode=off refuses write tools with an explanatory tool result."""
    client.post("/api/scope/write-mode", json={"mode": "off"})
    try:
        target = scope_dir / "e2e_off.txt"
        use_provider(monkeypatch, [
            tool_call_json("write_text_file",
                           {"path": str(target), "content": "no"}),
            "Writes are disabled.",
        ])
        events = agent_events(client, new_conversation, "write a file")
        assert not any(e["type"] == "file_approval_required" for e in events)
        tool_end = next(e for e in events if e["type"] == "tool_end")
        assert tool_end["ok"] is False
        assert "disabled" in tool_end["summary"].lower()
        assert not target.exists()
        assert not client_get_file_approvals()
    finally:
        client.post("/api/scope/write-mode", json={"mode": "approve"})


# == 5. Runtime (run manager) pipeline =========================================

def _runtime_body(**over) -> dict[str, Any]:
    body = {"goal": "e2e run", "plan_mode": "explicit",
            "steps": [{"tool": "echo", "args": {"text": "ping"}},
                      {"tool": "calculate", "args": {"expression": "2+2"}}]}
    body.update(over)
    return body


def _run_events(resp) -> list[dict[str, Any]]:
    return sse_events(resp)


def test_e2e_runtime_safe_plan_executes_to_complete(client, new_conversation):
    """explicit plan -> execute SSE -> journaled complete run."""
    created = client.post("/api/runtime/runs",
                          json=_runtime_body(conversation_id=new_conversation))
    assert created.status_code == 200, created.text
    run_id = created.json()["run_id"]

    with client.stream("POST", f"/api/runtime/runs/{run_id}/execute",
                       json=_runtime_body()) as resp:
        assert resp.status_code == 200
        events = _run_events(resp)
    types = [e["type"] for e in events]
    assert "run.start" in types and "run.done" in types
    assert events[-1]["state"] == "complete"
    steps = [e for e in events if e["type"] == "step"]
    assert [s["tool"] for s in steps] == ["echo", "calculate"]
    assert all(s["ok"] for s in steps)

    detail = client.get(f"/api/runtime/runs/{run_id}").json()
    assert detail["run"]["state"] == "complete"
    assert len(detail["steps"]) == 2


def test_e2e_runtime_write_step_pauses_then_approves(client, scope_dir,
                                                    new_conversation):
    """Elevated step -> awaiting_approval -> approve endpoint resumes the run
    through legal state transitions and executes the write once."""
    target = scope_dir / "e2e_run_write.txt"
    body = _runtime_body(
        conversation_id=new_conversation,
        steps=[{"tool": "write_text_file",
                "args": {"path": str(target), "content": "run approved"}}])
    run_id = client.post("/api/runtime/runs", json=body).json()["run_id"]

    with client.stream("POST", f"/api/runtime/runs/{run_id}/execute",
                       json=body) as resp:
        events = _run_events(resp)
    assert events[-1]["state"] == "awaiting_approval"
    step_ev = next(e for e in events if e["type"] == "step")
    approval_id = step_ev["approval_id"]
    assert approval_id and not target.exists()

    # Approval is listed for the run.
    pending = client.get("/api/runtime/approvals",
                         params={"run_id": run_id}).json()["approvals"]
    assert any(a["id"] == approval_id for a in pending)

    # Approve -> resume -> complete (regression: this used to TransitionError).
    with client.stream("POST",
                       f"/api/runtime/approvals/{approval_id}/approve",
                       json={"run_id": run_id, "approval_id": approval_id}) as resp:
        assert resp.status_code == 200
        events2 = _run_events(resp)
    assert events2[-1]["type"] == "run.done"
    assert events2[-1]["state"] == "complete"
    assert target.read_text(encoding="utf-8") == "run approved"

    # Deny path on a fresh run: terminal denied, file never written.
    target2 = scope_dir / "e2e_run_deny.txt"
    body2 = _runtime_body(
        steps=[{"tool": "write_text_file",
                "args": {"path": str(target2), "content": "denied"}}])
    run_id2 = client.post("/api/runtime/runs", json=body2).json()["run_id"]
    with client.stream("POST", f"/api/runtime/runs/{run_id2}/execute",
                       json=body2) as resp:
        ev3 = _run_events(resp)
    ap2 = next(e for e in ev3 if e["type"] == "step")["approval_id"]
    deny = client.post(f"/api/runtime/approvals/{ap2}/deny",
                       json={"run_id": run_id2, "approval_id": ap2,
                             "reason": "no"})
    assert deny.status_code == 200
    assert not target2.exists()
    detail2 = client.get(f"/api/runtime/runs/{run_id2}").json()
    assert detail2["run"]["state"] == "denied"


# == 6. Ingestion -> retrieval pipeline ========================================

def test_e2e_ingest_index_search_pipeline(client, tmp_path, monkeypatch):
    """register source -> scan -> index (fake embeddings) -> lexical+dense
    search -> status reflects the corpus."""
    root = tmp_path / "e2e_corpus"
    root.mkdir()
    (root / "notes.md").write_text(
        "# Field Notes\n\nThe turbine bearing was replaced in March.",
        encoding="utf-8")

    # Ingest sources must live inside an approved scope root.
    assert client.post("/api/scope", json={"path": str(root)}).status_code == 200
    src = client.post("/api/ingest/sources", json={
        "path": str(root), "display_name": "E2E corpus"}).json()["source"]
    scan = client.post(f"/api/ingest/sources/{src['id']}/scan")
    assert scan.status_code == 200 and scan.json()["scanned"] == 1

    async def fake_embed(texts):
        return [[float(len(t)) % 13, 1.0, 0.0] for t in texts]

    monkeypatch.setattr(main.client, "embed", fake_embed)
    idx = client.post(f"/api/ingest/sources/{src['id']}/index")
    assert idx.status_code == 200, idx.text

    status = client.get(f"/api/ingest/sources/{src['id']}/status").json()
    assert status["stats"]["documents"] == 1
    assert status["stats"]["chunks"] >= 1

    result = client.post("/api/search", json={
        "query": "turbine bearing replaced", "mode": "smart"}).json()
    assert result["abstained"] is False
    assert any("notes.md" in (h.get("path") or "") for h in result["hits"])


def test_e2e_search_documents_tool_contract_runs(client, monkeypatch):
    """The registry contract for search_documents now accepts the args dict
    (regression: run_sync_tool passed a dict into a str parameter)."""
    from run_manager import run_sync_tool, CancellationToken
    import tool_registry

    contract = tool_registry.get("search_documents")
    assert contract is not None
    outcome = run_sync_tool(contract, {"query": "anything", "mode": "off"},
                            timeout_s=10.0, token=CancellationToken())
    # mode=off abstains cleanly instead of crashing on a dict query.
    assert outcome.ok is True
    assert "no grounded match" in outcome.result


# == 7. Cloud adapter gating ===================================================

def test_e2e_cloud_tool_requires_adapter_and_never_auto_runs(
        client, new_conversation, monkeypatch):
    """Cloud tools pause for approval; with no adapter configured the turn
    reports the limitation instead of sending anything."""
    monkeypatch.setattr(main, "get_openai_adapter", lambda: None)
    monkeypatch.setattr(main, "get_gemini_adapter", lambda: None)
    use_provider(monkeypatch, [
        tool_call_json("openai_chat", {"prompt": "hello cloud"}),
        "Cloud is not configured.",
    ])
    events = agent_events(client, new_conversation, "ask the cloud")
    tool_end = next(e for e in events if e["type"] == "tool_end")
    assert tool_end["name"] == "openai_chat"
    assert tool_end["ok"] is False
    assert "not configured" in tool_end["summary"].lower()


# == 8. Document retrieval in normal chat (0.1.20) ===========================

def test_e2e_search_documents_is_available_in_normal_chat(
        client, new_conversation, tmp_path, monkeypatch):
    import tools
    assert "search_documents" in tools.TOOLS
    assert tools.requires_approval("search_documents") is False
    names = {t["name"] for t in client.get("/api/tools").json()["tools"]}
    assert "search_documents" in names

    root = tmp_path / "chat_corpus"
    root.mkdir()
    (root / "turbine.md").write_text(
        "# Turbine\n\nThe turbine bearing was replaced in March.",
        encoding="utf-8")
    assert client.post("/api/scope", json={"path": str(root)}).status_code == 200
    src = client.post("/api/ingest/sources", json={
        "path": str(root), "display_name": "Chat corpus"}).json()["source"]

    async def fake_embed(texts):
        return [[float(len(t)) % 13, 1.0, 0.0] for t in texts]

    monkeypatch.setattr(main.client, "embed", fake_embed)
    assert client.post(f"/api/ingest/sources/{src['id']}/index").status_code == 200

    provider = use_provider(monkeypatch, [
        tool_call_json("search_documents", {"query": "turbine bearing"}),
        "The turbine bearing was replaced in March.",
    ])
    events = agent_events(client, new_conversation,
                          "Search my indexed documents for turbine bearing")
    tool_end = next(e for e in events if e["type"] == "tool_end")
    assert tool_end["name"] == "search_documents" and tool_end["ok"] is True
    assert "Results" in tool_end["summary"]
    system = provider.calls[0][0]["content"]
    assert "search_documents" in system


def test_e2e_auto_inject_gate_and_threshold(
        client, new_conversation, tmp_path, monkeypatch):
    root = tmp_path / "gate_corpus"
    root.mkdir()
    (root / "budget.md").write_text(
        "# Budget\n\nThe quarterly budget is 42000 dollars.", encoding="utf-8")
    assert client.post("/api/scope", json={"path": str(root)}).status_code == 200
    src = client.post("/api/ingest/sources", json={
        "path": str(root), "display_name": "Gate corpus"}).json()["source"]
    assert client.post(f"/api/ingest/sources/{src['id']}/index").status_code == 200

    assert main._has_indexed_documents() is True
    assert main._wants_tools("What is the budget?") is True
    assert main._wants_tools("35+25*3") is False

    context = main._document_context("Tell me the budget from the report")
    assert context and "Relevant passages" in context and "42000" in context
    assert main._document_context("35+25*3") is None
    assert main._document_context("search zebra quantum lattice") is None

    provider = use_provider(monkeypatch, ["ok"])
    agent_events(client, new_conversation, "Tell me the budget from the report")
    assert any(m["role"] == "system" and "Relevant passages" in m["content"]
               for m in provider.calls[0])

    provider2 = use_provider(monkeypatch, ["125"])
    agent_events(client, new_conversation, "35+25*3")
    assert not any("Relevant passages" in m["content"]
                   for m in provider2.calls[0] if m["role"] == "system")


def test_e2e_overlapping_sources_are_rejected(client, tmp_path):
    root = tmp_path / "overlap_parent"
    nested = root / "child"
    nested.mkdir(parents=True)
    assert client.post("/api/scope", json={"path": str(root)}).status_code == 200
    first = client.post("/api/ingest/sources", json={"path": str(root)})
    assert first.status_code == 200
    same = client.post("/api/ingest/sources", json={"path": str(root)})
    assert same.status_code == 200
    assert same.json()["source"]["id"] == first.json()["source"]["id"]
    bad = client.post("/api/ingest/sources", json={"path": str(nested)})
    assert bad.status_code == 400
    assert "overlaps" in bad.json()["detail"]


# == 9. AutoRAG BM25 search in normal chat (0.1.21) ===========================

def test_e2e_search_autorag_is_available_in_normal_chat(
        client, new_conversation, tmp_path, monkeypatch):
    import autorag_tool
    import tools
    assert "search_autorag" in tools.TOOLS
    assert tools.requires_approval("search_autorag") is False
    names = {t["name"] for t in client.get("/api/tools").json()["tools"]}
    assert "search_autorag" in names

    cfg = tmp_path / "AutoRag" / "config.json"
    cfg.parent.mkdir()
    cfg.write_text("{}", encoding="utf-8")
    monkeypatch.setenv("AGENTSYS_AUTORAG_CONFIG", str(cfg))
    monkeypatch.setattr(autorag_tool, "cli_command", lambda: ["autorag"])
    assert main._has_autorag_index() is True
    assert main._wants_tools("Use AutoRAG to find the pension form") is True

    payload = json.dumps({
        "ok": True, "stale": False,
        "results": [{
            "source": r"D:\Database_kitta\markdown\Scheme Certificate Form 10C_6a057499.md",
            "metadata": {"section": "Example"},
            "content": "Form 10C is the withdrawal application.",
        }],
    })

    class _Proc:
        returncode = 0
        stdout = payload
        stderr = ""

    monkeypatch.setattr(autorag_tool.subprocess, "run",
                        lambda cmd, **kw: _Proc())

    provider = use_provider(monkeypatch, [
        tool_call_json("search_autorag", {"query": "Scheme Certificate Form 10C"}),
        "Form 10C is the withdrawal application.",
    ])
    events = agent_events(client, new_conversation,
                          "Search AutoRAG for Scheme Certificate Form 10C")
    tool_end = next(e for e in events if e["type"] == "tool_end")
    assert tool_end["name"] == "search_autorag" and tool_end["ok"] is True
    assert "AutoRAG results" in tool_end["summary"]
    system = provider.calls[0][0]["content"]
    assert "search_autorag" in system

    # Auto-injection fallback works only for an explicit AutoRAG cue.
    context = main._document_context("Search AutoRAG for zqxjkv pension rule")
    assert context and "AutoRAG index" in context and "Form 10C" in context
    assert main._document_context("35+25*3") is None


# == 10. Current date in every chat prompt (0.1.22) ==========================

def test_e2e_date_is_in_every_chat_prompt(client, new_conversation, monkeypatch):
    """Chat without tools still gets today's date in a system message."""
    provider = use_provider(monkeypatch, ["ok"])
    with client.stream("POST", "/api/chat", json={
            "conversation_id": new_conversation, "model": "e2e-model",
            "content": "hi"}) as resp:
        assert resp.status_code == 200
        sse_events(resp)
    system = [m["content"] for m in provider.calls[0] if m["role"] == "system"]
    assert any("The current local date and time is" in s for s in system)
    assert any("Treat this as today" in s for s in system)
    assert any("not in the future" in s for s in system)

    provider2 = use_provider(monkeypatch, ["ok"])
    agent_events(client, new_conversation, "35+25*3")
    system2 = [m["content"] for m in provider2.calls[0] if m["role"] == "system"]
    assert any("The current local date and time is" in s for s in system2)
    assert any("Treat this as today" in s for s in system2)



# == 11. Web Sources fallback and tighter price guidance (0.1.23) ============

def test_web_source_urls_extracts_real_source_lines():
    search = (
        'Web search results for "SBICARD share price":\n'
        "[1] SBICARD share price - NSE India\n"
        "   Source: https://www.nseindia.com/get-quotes/equity?symbol=SBICARD\n"
        "   540.35 INR in this snippet https://snippet.example/not-a-source [1]\n"
        "Sources:\n"
        "[1] https://www.nseindia.com/get-quotes/equity?symbol=SBICARD\n"
    )
    assert main._web_source_urls(search) == [
        "https://www.nseindia.com/get-quotes/equity?symbol=SBICARD"]
    assert main._web_source_urls(
        "Content of https://example.com/quote:\nprice 540.35") == [
        "https://example.com/quote"]
    quote = ("Stock quote for SBICARD.NS\n"
             '{"symbol": "SBICARD.NS"}\n'
             "Source: https://finance.yahoo.com/quote/SBICARD.NS\n")
    assert main._web_source_urls(quote) == [
        "https://finance.yahoo.com/quote/SBICARD.NS"]
    assert main._web_source_urls("no urls here") == []


def test_e2e_web_sources_added_when_answer_has_no_url(
        client, new_conversation, monkeypatch):
    """A web tool ran and the answer has no link: append its real URLs."""
    monkeypatch.setattr(main, "web_enabled", True)
    assert main._wants_tools("Check the share price of SBICARD today") is True
    search_result = (
        'Web search results for "SBICARD share price":\n'
        "Today is Thursday, 24 December 2026, 13:09 India Standard Time.\n"
        "[1] SBICARD share price - NSE India\n"
        "   Source: https://www.nseindia.com/get-quotes/equity?symbol=SBICARD\n"
        "Sources:\n"
        "[1] https://www.nseindia.com/get-quotes/equity?symbol=SBICARD\n"
    )
    monkeypatch.setattr(main, "web_execute",
                        lambda name, args: (search_result, True))
    provider = use_provider(monkeypatch, [
        tool_call_json("web_search", {"query": "SBICARD share price today"}),
        "SBICARD is 540.35 INR today.",
    ])
    events = agent_events(client, new_conversation,
                          "Check the share price of SBICARD today")
    tool_end = next(e for e in events if e["type"] == "tool_end")
    assert tool_end["name"] == "web_search" and tool_end["ok"] is True
    deltas = "".join(e["content"] for e in events if e["type"] == "delta")
    assert "SBICARD is 540.35 INR today." in deltas
    assert deltas.rstrip().endswith(
        "Sources:\n- https://www.nseindia.com/get-quotes/equity?symbol=SBICARD")

    conv = client.get(f"/api/conversations/{new_conversation}").json()
    saved = conv["messages"][-1]["content"]
    assert "Sources:\n- https://www.nseindia.com/get-quotes/equity?symbol=SBICARD" in saved

    system = provider.calls[0][0]["content"]
    assert "get_stock_quote" in system
    assert "ONE result only" in system
    assert "Never stitch a range across sites" in system


def test_e2e_web_sources_not_duplicated_when_answer_has_url(
        client, new_conversation, monkeypatch):
    """The quote tool ran and the answer already gives its link: no extra list."""
    monkeypatch.setattr(main, "web_enabled", True)
    quote_result = (
        "Stock quote for SBICARD.NS (single source: Yahoo Finance, "
        "public delayed feed):\n"
        '{"symbol": "SBICARD.NS", "price": 540.35, "source_url": '
        '"https://finance.yahoo.com/quote/SBICARD.NS"}\n'
        "Source: https://finance.yahoo.com/quote/SBICARD.NS\n"
    )
    monkeypatch.setattr(main, "web_execute",
                        lambda name, args: (quote_result, True))
    use_provider(monkeypatch, [
        tool_call_json("get_stock_quote", {"symbol": "SBICARD"}),
        "SBICARD.NS is 540.35 INR. Source: "
        "https://finance.yahoo.com/quote/SBICARD.NS",
    ])
    events = agent_events(client, new_conversation,
                          "What is the SBICARD share price?")
    deltas = "".join(e["content"] for e in events if e["type"] == "delta")
    assert "Sources:" not in deltas
    assert deltas.count("https://finance.yahoo.com/quote/SBICARD.NS") == 1


def test_e2e_web_sources_not_added_for_failed_tool(
        client, new_conversation, monkeypatch):
    """A failed web tool contributes no URLs, so no Sources block is added."""
    monkeypatch.setattr(main, "web_enabled", True)
    failure = "Web search failed: timeout\nSource: https://example.com/stale"
    monkeypatch.setattr(main, "web_execute", lambda name, args: (failure, False))
    use_provider(monkeypatch, [
        tool_call_json("web_search", {"query": "SBICARD share price"}),
        "I could not search the web.",
    ])
    events = agent_events(client, new_conversation,
                          "Check the share price of SBICARD today")
    deltas = "".join(e["content"] for e in events if e["type"] == "delta")
    assert "Sources:" not in deltas


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
