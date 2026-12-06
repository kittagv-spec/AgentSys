"""Model scout: discover newly-available models on configured cloud adapters.

Provider catalogs change faster than any hand-maintained model list. This
module asks each *configured* adapter what models its API key can see
(``list_models()`` on the adapter), diffs that against the ``{adapter}_models``
settings (the pinned set), live-probes a bounded number of candidates with a
one-token chat, and persists the report to ``prototype/model_scout.json``.

Unlike DesktopAgent's scout this is NOT a "free model" hunt — AgentSys's
cloud adapters are paid APIs gated behind per-request user approval, so
the honest framing is "models your key can already call that you haven't
pinned". ``Add`` appends the id to the adapter's ``*_models`` setting;
nothing is added without an explicit call.
"""
from __future__ import annotations

import asyncio
import json
import os
import time
from typing import Any

from ollama_client import SCOUT_PROVIDER_NAMES

SCOUT_FILE_NAME = "model_scout.json"
MAX_CANDIDATES = 40
MAX_PROBES = 16
PROBES_PER_ADAPTER = 2
PROBE_TIMEOUT_S = 45.0

_lock = asyncio.Lock()
_scanning = False


def _scout_file() -> Any:
    from store import data_root
    return data_root() / "prototype" / SCOUT_FILE_NAME


def _save(report: dict[str, Any]) -> None:
    try:
        path = _scout_file()
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(report, indent=2), encoding="utf-8")
        os.replace(tmp, path)
    except Exception:
        pass


def last_report() -> dict[str, Any]:
    try:
        doc = json.loads(_scout_file().read_text(encoding="utf-8"))
        return doc if isinstance(doc, dict) else {"status": "none"}
    except Exception:
        return {"status": "none"}


def scanning() -> bool:
    return _scanning


def _configured(store: Any, adapter: str, default: str) -> list[str]:
    raw = store.get_setting(f"{adapter}_models", default) or ""
    return [m.strip() for m in raw.split(",") if m.strip()]


_DEFAULTS = {
    "openai": "gpt-4o-mini",
    "anthropic": "claude-3-5-haiku-latest",
    "gemini": "gemini-3-flash-preview,gemini-3.8-flash,gemini-2.5-flash-lite",
}

# Scout-only providers (Mistral, Groq, NVIDIA, Cohere, Tencent) have no
# pinned-model defaults — every catalog id starts as a candidate until the
# user Adds one, which writes ``{adapter}_models`` like the chat adapters.
_KNOWN_ADAPTERS = set(_DEFAULTS) | set(SCOUT_PROVIDER_NAMES)

# Model families that can't drive a chat agent even if listed.
_NON_CHAT_HINTS = ("embed", "transcribe", "rerank", "whisper", "moderation",
                   "guard", "image", "tts", "dall-e", "imagen", "veo",
                   "lyria", "chirp", "learnlm", "cosmos", "retake", "flux",
                   "diffus", "sdxl", "stable-diffusion", "parakeet", "ocr",
                   "segment", "diariz", "punctuation", "vad", "isolate",
                   "detect", "video", "audio", "speech", "voice", "music",
                   "starcoder", "gliner", "reranker")


def _is_chat_model(model_id: str) -> bool:
    low = model_id.lower()
    return not any(h in low for h in _NON_CHAT_HINTS)


async def scan(store: Any, adapters: dict[str, Any]) -> dict[str, Any]:
    """List each configured adapter's catalog, diff, probe, persist report."""
    global _scanning
    async with _lock:
        if _scanning:
            return {"status": "already_running"}
        _scanning = True
    try:
        providers: dict[str, dict[str, Any]] = {}
        candidates: list[dict[str, Any]] = []

        for adapter_name, adapter in adapters.items():
            pinned = set(_configured(store, adapter_name,
                                     _DEFAULTS.get(adapter_name, "")))
            if adapter is None:
                providers[adapter_name] = {"ok": False, "count": 0,
                                           "error": "adapter not configured"}
                continue
            try:
                catalog = await asyncio.wait_for(adapter.list_models(), timeout=30)
            except Exception as exc:
                providers[adapter_name] = {
                    "ok": False, "count": 0,
                    "error": f"{type(exc).__name__}: {str(exc)[:160]}"}
                continue
            chat_models = [m for m in catalog if _is_chat_model(m)]
            providers[adapter_name] = {"ok": True, "count": len(chat_models)}
            for mid in chat_models:
                if mid in pinned:
                    continue
                candidates.append({
                    "adapter": adapter_name,
                    "model": mid,
                    "key": f"{adapter_name}:{mid}",
                })

        # Probe a bounded sample spread across adapters — taking the first N
        # in insertion order would probe only OpenAI when its catalog is
        # largest, and those rows can then be truncated out of the report.
        # Round-robin with a per-adapter cap so every configured provider
        # gets probe coverage.
        by_name: dict[str, list[dict[str, Any]]] = {}
        for c in candidates:
            by_name.setdefault(c["adapter"], []).append(c)
        probeable: list[dict[str, Any]] = []
        queues = {name: list(cs) for name, cs in by_name.items()}
        taken: dict[str, int] = {}
        while len(probeable) < MAX_PROBES:
            progressed = False
            for name in sorted(queues):
                if len(probeable) >= MAX_PROBES:
                    break
                if taken.get(name, 0) >= PROBES_PER_ADAPTER or not queues[name]:
                    continue
                probeable.append(queues[name].pop(0))
                taken[name] = taken.get(name, 0) + 1
                progressed = True
            if not progressed:
                break

        sem = asyncio.Semaphore(3)

        async def _probe(c: dict[str, Any]) -> None:
            adapter = adapters[c["adapter"]]
            started = time.perf_counter()
            try:
                await asyncio.wait_for(
                    adapter.chat(c["model"], [{"role": "user", "content": "ping"}]),
                    timeout=PROBE_TIMEOUT_S,
                )
                c["probe"] = {"ok": True,
                              "elapsed_s": round(time.perf_counter() - started, 2)}
            except Exception as exc:
                c["probe"] = {"ok": False,
                              "error": f"{type(exc).__name__}: {str(exc)[:160]}",
                              "elapsed_s": round(time.perf_counter() - started, 2)}

        async def _guarded(c: dict[str, Any]) -> None:
            async with sem:
                await _probe(c)

        await asyncio.gather(*(_guarded(c) for c in probeable))
        probed_ids = {id(c) for c in probeable}
        for c in candidates:
            if id(c) not in probed_ids:
                c["probe"] = {"ok": None, "error": "not probed (over cap)"}

        candidates.sort(key=lambda c: (
            c["probe"].get("ok") is not True, c["adapter"], c["model"]))
        # Round-robin across adapters so one huge catalog (OpenAI ~70 ids)
        # can't crowd every other provider out of the capped report.
        by_adapter: dict[str, list[dict[str, Any]]] = {}
        for c in candidates:
            by_adapter.setdefault(c["adapter"], []).append(c)
        merged: list[dict[str, Any]] = []
        while len(merged) < MAX_CANDIDATES and any(by_adapter.values()):
            for name in sorted(by_adapter):
                if by_adapter[name] and len(merged) < MAX_CANDIDATES:
                    merged.append(by_adapter[name].pop(0))
        candidates = merged

        report = {
            "status": "done",
            "scanned_at": time.time(),
            "providers": providers,
            "candidates": candidates,
        }
        _save(report)
        return report
    finally:
        async with _lock:
            _scanning = False


def add_model(store: Any, adapter: str, model: str) -> dict[str, Any]:
    """Append a scouted model id to the adapter's ``*_models`` setting."""
    if adapter not in _KNOWN_ADAPTERS:
        raise ValueError(f"unknown adapter '{adapter}'")
    models = _configured(store, adapter, _DEFAULTS.get(adapter, ""))
    if model in models:
        return {"status": "already_pinned", "adapter": adapter, "model": model}
    models.append(model)
    store.set_setting(f"{adapter}_models", ",".join(models))
    return {"status": "added", "adapter": adapter, "model": model,
            "models": models}
