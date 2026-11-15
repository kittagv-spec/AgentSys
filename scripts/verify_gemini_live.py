"""Live Gemini validation for AgentSys.

Reads the key from Windows Credential Manager (target AgentSys-Gemini) and
makes two native requests: list models, then one generateContent call. The
API key is never printed; only HTTP status and Google's error reason are.

Run:
    python scripts/verify_gemini_live.py
"""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app" / "backend"))

from ollama_client import _credential_manager_read  # noqa: E402

BASE = "https://generativelanguage.googleapis.com/v1beta"
CANDIDATES = ["gemini-3-flash-preview", "gemini-3.8-flash", "gemini-2.5-flash-lite"]


def call(url: str, body: bytes | None = None) -> dict:
    headers = {"x-goog-api-key": _credential_manager_read("AgentSys-Gemini") or "",
               "Content-Type": "application/json"}
    req = urllib.request.Request(url, data=body, headers=headers)
    timeout = float(__import__("os").environ.get("AGENTSYS_GEMINI_READ_TIMEOUT", "120"))
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return {"ok": True, "status": resp.status, "body": json.loads(resp.read())}
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", "replace")
        try:
            data = json.loads(raw)
        except ValueError:
            data = {"error": {"message": raw[:200]}}
        return {"ok": False, "status": exc.code, "body": data}
    except Exception as exc:  # network/DNS/TLS
        return {"ok": False, "status": 0, "body": {"error": {"message": str(exc)}}}


def reason(res: dict) -> str:
    err = res["body"].get("error", {})
    detail = err.get("details", [{}])
    if isinstance(detail, list) and detail:
        detail = detail[0]
    if not isinstance(detail, dict):
        detail = {}
    return f"{err.get('message', '')} [{detail.get('reason', '')}]".strip()


def main() -> int:
    if not _credential_manager_read("AgentSys-Gemini"):
        print(json.dumps({"ok": False, "error": "AgentSys-Gemini not in Credential Manager"}))
        return 2

    listing = call(f"{BASE}/models?pageSize=1")
    print("models:", listing["status"], "" if listing["ok"] else reason(listing))
    if not listing["ok"]:
        return 1

    last = None
    for model in CANDIDATES:
        gen = call(
            f"{BASE}/models/{model}:generateContent",
            json.dumps({
                "contents": [{"parts": [{"text": "Reply with exactly: OK"}]}],
                "generationConfig": {"maxOutputTokens": 32},
            }).encode(),
        )
        if not gen["ok"]:
            last = (model, gen)
            print("generateContent:", model, gen["status"], reason(gen))
            continue
        text = "".join(
            part.get("text", "")
            for cand in gen["body"].get("candidates", [])
            for part in cand.get("content", {}).get("parts", [])
        )
        ok = "OK" in text
        print(json.dumps({"ok": ok, "status": gen["status"],
                          "model": model, "response_preview": text[:120],
                          "finish_reason": (gen["body"].get("candidates") or [{}])[0].get("finishReason")},
                         indent=2))
        if ok:
            return 0
        last = (model, gen)

    if last:
        model, gen = last
        print(json.dumps({"ok": False, "model": model, "status": gen["status"],
                          "reason": reason(gen)}, indent=2))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())