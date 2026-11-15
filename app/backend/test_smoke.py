"""AgentSys backend smoke tests.

Run from the repository root:
    python -m pytest app/backend/test_smoke.py -q

These tests exercise the API surface without calling Ollama or any cloud
provider. They use a temporary data root so the real
%LOCALAPPDATA%\\AgentSys database is never touched.
"""

from __future__ import annotations

import os
import sys
import tempfile
import time
from pathlib import Path

import pytest

_BACKEND = Path(__file__).resolve().parent
sys.path.insert(0, str(_BACKEND))

_TMP = tempfile.mkdtemp(prefix="agentsys-test-")
os.environ["AGENTSYS_DATA_ROOT"] = _TMP
os.environ["LOCALAPPDATA"] = _TMP
os.environ["AGENTSYS_API_TOKEN"] = "test-token"

from fastapi.testclient import TestClient  # noqa: E402

import main  # noqa: E402


@pytest.fixture()
def client():
    with TestClient(main.app, headers={"X-AgentSys-Token": "test-token"}) as c:
        yield c


def test_schema_version(client):
    assert main.store.schema_version >= 2


def test_auth_required():
    with TestClient(main.app) as c:
        assert c.get("/api/health").status_code == 200
        assert c.get("/api/diagnostics").status_code == 401
        denied = c.get("/api/diagnostics",
                       headers={"X-AgentSys-Token": "wrong"})
        assert denied.status_code == 401
        allowed = c.get("/api/diagnostics",
                        headers={"X-AgentSys-Token": "test-token"})
        assert allowed.status_code == 200


def test_correlation_id_header(client):
    r = client.get("/api/health")
    assert r.headers.get("X-Request-ID")


def test_cloud_models_unconfigured(monkeypatch, client):
    import ollama_client

    monkeypatch.setattr(main, "openai_adapter", None)
    monkeypatch.setattr(ollama_client, "_openai_adapter", None)
    r = client.get("/api/cloud/models")
    assert r.status_code == 200
    body = r.json()
    assert body["configured"] is False
    assert body["models"] == []


class _FakeAdapter:
    async def chat(self, model: str, messages: list[dict[str, str]]) -> str:
        return f"cloud:{model}:{messages[-1]['content']}"


def test_cloud_approval_flow(monkeypatch, client):
    import ollama_client

    monkeypatch.setattr(main, "openai_adapter", _FakeAdapter())
    monkeypatch.setattr(ollama_client, "_openai_adapter", _FakeAdapter())

    conv = client.post("/api/conversations", json={"model": "phi4-mini:4b"}).json()
    cid = conv["id"]
    messages = [{"role": "user", "content": "cloud please"}]
    approval = main.store.create_cloud_approval(
        cid, "gpt-4o-mini", messages,
        main._payload_hash("gpt-4o-mini", messages),
        time.time() + 60)

    r = client.post("/api/cloud/approved", json={
        "approval_id": approval["id"], "conversation_id": cid})
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert body["response"] == "cloud:gpt-4o-mini:cloud please"

    again = client.post("/api/cloud/approved", json={
        "approval_id": approval["id"], "conversation_id": cid})
    assert again.status_code == 200
    assert again.json()["ok"] is False
    assert "already used" in again.json()["error"].lower()


def test_extract_tool_call_accepts_gemini():
    call = main._extract_tool_call(
        '{"tool": "gemini_chat", "arguments": {"prompt": "hi"}}')
    assert call is not None
    assert call[0] == "gemini_chat"
    assert call[1]["prompt"] == "hi"


def test_cloud_approval_gemini_adapter(monkeypatch, client):
    import ollama_client

    class FakeGemini:
        async def chat(self, model, messages):
            return f"gemini:{model}:{messages[-1]['content']}"

    monkeypatch.setattr(main, "gemini_adapter", FakeGemini())
    monkeypatch.setattr(ollama_client, "_gemini_adapter", FakeGemini())

    conv = client.post("/api/conversations", json={"model": "phi4-mini:4b"}).json()
    cid = conv["id"]
    messages = [{"role": "user", "content": "gemini please"}]
    approval = main.store.create_cloud_approval(
        cid, "gemini-2.0-flash", messages,
        main._payload_hash("gemini-2.0-flash", messages),
        time.time() + 60, adapter="gemini")

    r = client.post("/api/cloud/approved", json={
        "approval_id": approval["id"], "conversation_id": cid})
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert body["adapter"] == "gemini"
    assert body["response"].startswith("gemini:")

    again = client.post("/api/cloud/approved", json={
        "approval_id": approval["id"], "conversation_id": cid})
    assert again.json()["ok"] is False
    assert "already used" in again.json()["error"].lower()


def test_cloud_approval_rate_limit_count(client):
    conv = client.post("/api/conversations", json={"model": "phi4-mini:4b"}).json()
    cid = conv["id"]
    for i in range(5):
        messages = [{"role": "user", "content": f"p{i}"}]
        main.store.create_cloud_approval(
            cid, "gpt-4o-mini", messages,
            main._payload_hash("gpt-4o-mini", messages),
            time.time() + 60)
    assert main.store.count_recent_cloud_approvals(cid, time.time() - 600) == 5


def test_cloud_approval_audit(client):
    conv = client.post("/api/conversations", json={"model": "phi4-mini:4b"}).json()
    cid = conv["id"]
    messages = [{"role": "user", "content": "audit me"}]
    approval = main.store.create_cloud_approval(
        cid, "gpt-4o-mini", messages,
        main._payload_hash("gpt-4o-mini", messages),
        time.time() + 60)

    r = client.get("/api/cloud/approvals")
    assert r.status_code == 200
    rows = r.json()["approvals"]
    match = next((a for a in rows if a["id"] == approval["id"]), None)
    assert match is not None
    assert match["status"] == "pending"
    assert match["adapter"] == "openai"
    assert "messages" not in match
    assert "payload_hash" not in match


def test_cloud_approval_expired(client):
    conv = client.post("/api/conversations", json={"model": "phi4-mini:4b"}).json()
    cid = conv["id"]
    messages = [{"role": "user", "content": "expired"}]
    approval = main.store.create_cloud_approval(
        cid, "gpt-4o-mini", messages,
        main._payload_hash("gpt-4o-mini", messages),
        time.time() - 1)
    r = client.post("/api/cloud/approved", json={
        "approval_id": approval["id"], "conversation_id": cid})
    assert r.status_code == 200
    assert r.json()["ok"] is False
    assert "expired" in r.json()["error"].lower()


def test_gemini_models_unconfigured(monkeypatch, client):
    import ollama_client

    monkeypatch.setattr(main, "gemini_adapter", None)
    monkeypatch.setattr(ollama_client, "_gemini_adapter", None)
    r = client.get("/api/cloud/models", params={"adapter": "gemini"})
    assert r.status_code == 200
    body = r.json()
    assert body["configured"] is False
    assert body["adapter"] == "gemini"


def test_gemini_chat_with_fake_adapter(monkeypatch, client):
    import ollama_client

    class FakeGemini:
        async def chat(self, model, messages):
            return f"gemini:{model}:{messages[-1]['content']}"

    monkeypatch.setattr(main, "gemini_adapter", FakeGemini())
    monkeypatch.setattr(ollama_client, "_gemini_adapter", FakeGemini())

    conv = client.post("/api/conversations", json={"model": "phi4-mini:4b"}).json()
    r = client.post("/api/cloud/chat", json={
        "conversation_id": conv["id"],
        "model": "gemini-2.0-flash",
        "adapter": "gemini",
        "messages": [{"role": "user", "content": "hello"}],
    })
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert body["response"].startswith("gemini:")


def test_gemini_adapter_parses_native_response():
    import asyncio
    import httpx
    import ollama_client

    seen: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        return httpx.Response(
            200,
            json={"candidates": [{"content": {"parts": [{"text": "OK"}]}}]},
        )

    adapter = ollama_client.GeminiAdapter.__new__(ollama_client.GeminiAdapter)
    adapter._api_key = "test-key"
    adapter._client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    try:
        out = asyncio.run(adapter.chat(
            "gemini-2.0-flash",
            [{"role": "system", "content": "be brief"},
             {"role": "user", "content": "ping"}]))
    finally:
        asyncio.run(adapter.close())

    assert out == "OK"
    assert seen["url"].startswith(
        "https://generativelanguage.googleapis.com/v1beta/models/"
        "gemini-2.0-flash:generateContent")
    assert "key=test-key" in seen["url"]


def test_gemini_adapter_reports_http_error():
    import asyncio
    import httpx
    import ollama_client

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": {"message": "bad key"}})

    adapter = ollama_client.GeminiAdapter.__new__(ollama_client.GeminiAdapter)
    adapter._api_key = "bad"
    adapter._client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    try:
        raised = False
        try:
            asyncio.run(adapter.chat("gemini-2.0-flash",
                                     [{"role": "user", "content": "x"}]))
        except ollama_client.CloudAdapterError as exc:
            raised = True
            assert "401" in str(exc)
        assert raised
    finally:
        asyncio.run(adapter.close())


def test_anthropic_models_unconfigured(monkeypatch, client):
    import ollama_client

    monkeypatch.setattr(main, "anthropic_adapter", None)
    monkeypatch.setattr(ollama_client, "_anthropic_adapter", None)
    r = client.get("/api/cloud/models", params={"adapter": "anthropic"})
    assert r.status_code == 200
    body = r.json()
    assert body["configured"] is False
    assert body["adapter"] == "anthropic"


def test_anthropic_chat_with_fake_adapter(monkeypatch, client):
    import ollama_client

    class FakeAnthropic:
        async def chat(self, model, messages):
            return f"anthropic:{model}:{messages[-1]['content']}"

    monkeypatch.setattr(main, "anthropic_adapter", FakeAnthropic())
    monkeypatch.setattr(ollama_client, "_anthropic_adapter", FakeAnthropic())

    conv = client.post("/api/conversations", json={"model": "phi4-mini:4b"}).json()
    r = client.post("/api/cloud/chat", json={
        "conversation_id": conv["id"],
        "model": "claude-3-5-haiku-latest",
        "adapter": "anthropic",
        "messages": [{"role": "user", "content": "hello"}],
    })
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert body["response"].startswith("anthropic:")


def test_cloud_chat_without_configuration_sends_nothing(monkeypatch, client):
    import ollama_client

    monkeypatch.setattr(main, "openai_adapter", None)
    monkeypatch.setattr(main, "anthropic_adapter", None)
    monkeypatch.setattr(main, "gemini_adapter", None)
    monkeypatch.setattr(ollama_client, "_openai_adapter", None)
    monkeypatch.setattr(ollama_client, "_anthropic_adapter", None)
    monkeypatch.setattr(ollama_client, "_gemini_adapter", None)

    r = client.post("/api/cloud/chat", json={
        "model": "gpt-4o-mini",
        "messages": [{"role": "user", "content": "hello"}],
    })
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is False
    assert "not configured" in body["error"].lower()


def test_settings_and_switches(client):
    put = client.put("/api/settings", json={"key": "theme", "value": "dark"})
    assert put.status_code == 200

    settings = client.get("/api/settings").json()["settings"]
    assert any(s["key"] == "theme" and s["value"] == "dark" for s in settings)

    switch = client.post("/api/switches",
                         json={"key": "web", "enabled": True})
    assert switch.status_code == 200
    switches = client.get("/api/switches").json()["switches"]
    assert any(s["key"] == "web" and s["enabled"] for s in switches)


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert "ollama_version" in body


def test_diagnostics_shape(client):
    r = client.get("/api/diagnostics")
    assert r.status_code == 200
    body = r.json()
    assert isinstance(body["free_ram_mb"], int)
    assert isinstance(body["cpu_load_percent"], (int, float))
    assert isinstance(body["ollama_models_installed"], list)
    assert isinstance(body["ollama_models_loaded"], list)
    assert isinstance(body["warning"], str)


def test_scope_get_and_validation(client):
    r = client.get("/api/scope")
    assert r.status_code == 200
    assert isinstance(r.json()["roots"], list)

    bad = client.post("/api/scope", json={"path": "D:\\__agentsys_missing__"})
    assert bad.status_code == 400
    assert "does not exist" in bad.json()["detail"]


def test_web_and_cloud_status(client):
    web = client.get("/api/web")
    assert web.status_code == 200
    assert set(web.json()) == {"enabled", "configured"}

    cloud = client.get("/api/cloud")
    assert cloud.status_code == 200
    body = cloud.json()
    assert body["adapter"] in {"openai", "anthropic", "gemini", "none"}
    assert len(body["adapters"]) == 3


def test_conversation_message_stats_roundtrip(client):
    conv = client.post("/api/conversations", json={"model": "phi4-mini:4b"}).json()
    cid = conv["id"]
    stats = {"elapsed_s": 1.5, "output_tokens": 12, "tokens_per_s": 8.0,
             "steps": [{"name": "get_datetime", "ok": True, "duration_ms": 3}]}
    main.store.add_message(cid, "user", "hello")
    main.store.add_message(cid, "assistant", "hi", model="phi4-mini:4b", stats=stats)

    r = client.get(f"/api/conversations/{cid}")
    assert r.status_code == 200
    messages = r.json()["messages"]
    assistant = next(m for m in messages if m["role"] == "assistant")
    assert assistant["stats"]["output_tokens"] == 12
    assert assistant["stats"]["steps"][0]["name"] == "get_datetime"


def test_reminders_crud_and_ics(client):
    due = time.time() + 3600
    created = client.post("/api/reminders",
                          json={"title": "Test reminder", "due_at": due})
    assert created.status_code == 200
    rid = created.json()["reminder"]["id"]

    listed = client.get("/api/reminders").json()["reminders"]
    assert any(r["id"] == rid for r in listed)

    ics = client.get("/api/reminders/ics")
    assert ics.status_code == 200
    assert "BEGIN:VCALENDAR" in ics.text
    assert "Test reminder" in ics.text

    toggled = client.post(f"/api/reminders/{rid}/toggle")
    assert toggled.status_code == 200
    assert toggled.json()["ok"] is True

    deleted = client.delete(f"/api/reminders/{rid}")
    assert deleted.status_code == 200
    assert deleted.json()["ok"] is True


def test_reminder_scheduler_marks_due(monkeypatch):
    # Avoid a real Windows toast during tests.
    monkeypatch.setattr(main.plyer.notification, "notify", lambda **_: None)
    due = time.time() - 5
    reminder = main.store.create_reminder("Due now", due)
    scheduler = main.ReminderScheduler(main.store)
    scheduler.start()
    try:
        deadline = time.monotonic() + 3.0
        notified = None
        while time.monotonic() < deadline:
            notified = main.store.get_reminder(reminder["id"])
            if notified and notified["notified_at"]:
                break
            time.sleep(0.1)
    finally:
        scheduler.stop()
    assert notified is not None
    assert notified["notified_at"] is not None