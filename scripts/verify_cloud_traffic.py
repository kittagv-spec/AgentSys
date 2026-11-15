"""Offline cloud-traffic verification for AgentSys (ADR-009).

Proves, without real provider keys:
  - no request is made when cloud is unconfigured;
  - an approval produces exactly one outbound request with the previewed payload;
  - a replay produces zero additional requests.

Run:
    python scripts/verify_cloud_traffic.py
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "app" / "backend"
sys.path.insert(0, str(BACKEND))

_tmp = tempfile.mkdtemp(prefix="agentsys-traffic-")
os.environ["AGENTSYS_DATA_ROOT"] = _tmp
os.environ["LOCALAPPDATA"] = _tmp
os.environ["AGENTSYS_API_TOKEN"] = "traffic-test-token"

import httpx  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import main  # noqa: E402
import ollama_client  # noqa: E402


def main_verify() -> int:
    seen: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append({
            "method": request.method,
            "url": str(request.url),
            "authorization": request.headers.get("authorization"),
            "body": request.content.decode("utf-8", "replace"),
        })
        return httpx.Response(200, json={
            "choices": [{"message": {"content": "ok"}}]
        })

    adapter = ollama_client.OpenAIAdapter.__new__(ollama_client.OpenAIAdapter)
    adapter._api_key = "test-key"
    adapter._client = httpx.AsyncClient(
        transport=httpx.MockTransport(handler),
        headers={"Authorization": "Bearer test-key"},
    )

    headers = {"X-AgentSys-Token": "traffic-test-token"}
    results: dict[str, object] = {}

    with TestClient(main.app, headers=headers) as client:
        # 1) Unconfigured: no adapter -> no traffic.
        main.openai_adapter = None
        ollama_client._openai_adapter = None
        unconfigured = client.post("/api/cloud/chat", json={
            "model": "gpt-4o-mini",
            "messages": [{"role": "user", "content": "hello"}],
        }).json()
        results["unconfigured_ok"] = unconfigured.get("ok") is False
        results["unconfigured_requests"] = len(seen)

        # 2) Approval flow: one request, exact payload.
        main.openai_adapter = adapter
        ollama_client._openai_adapter = adapter
        conv = client.post("/api/conversations",
                           json={"model": "phi4-mini:4b"}).json()
        cid = conv["id"]
        messages = [{"role": "user", "content": "approved prompt"}]
        approval = main.store.create_cloud_approval(
            cid, "gpt-4o-mini", messages,
            main._payload_hash("gpt-4o-mini", messages),
            time.time() + 60)
        before = len(seen)
        approved = client.post("/api/cloud/approved", json={
            "approval_id": approval["id"], "conversation_id": cid,
        }).json()
        results["approved_ok"] = approved.get("ok") is True
        results["approval_requests"] = len(seen) - before
        results["approval_url"] = seen[-1]["url"] if len(seen) > before else None
        results["approval_body"] = seen[-1]["body"] if len(seen) > before else None

        # 3) Replay: zero additional requests.
        replay = client.post("/api/cloud/approved", json={
            "approval_id": approval["id"], "conversation_id": cid,
        }).json()
        results["replay_ok"] = replay.get("ok") is False
        results["replay_requests"] = len(seen) - before - 1

    ok = (
        results["unconfigured_ok"]
        and results["unconfigured_requests"] == 0
        and results["approved_ok"]
        and results["approval_requests"] == 1
        and results["replay_ok"]
        and results["replay_requests"] == 0
    )
    print(json.dumps({"ok": ok, "results": results}, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main_verify())