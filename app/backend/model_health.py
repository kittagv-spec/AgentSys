"""Model doctor: live-probe configured cloud models and remember verdicts.

Cloud providers retire or degrade models without notice, and "key present"
is not "model works". This module sends a one-token ``ping`` through each
configured adapter for every model listed in the ``{adapter}_models``
settings, persists verdicts to ``prototype/model_health.json``, and lets
the UI show which cloud models are actually alive.

Semantics (same contract as DesktopAgent's model_health):
* ``ok``      — last probe succeeded.
* ``failed``  — last probe failed; surfaced as failed until the next probe
  succeeds or the record goes stale (``TTL_S``), so a transient 429 does
  not bench a model forever.
* ``unknown`` — never probed or stale; treated as usable.

Only cloud adapter models are probed. Local Ollama health is the daemon
check already performed by ``/api/models``; a CPU probe would take minutes.
"""
from __future__ import annotations

import asyncio
import json
import os
import time
from pathlib import Path
from typing import Any

from ollama_client import SCOUT_PROVIDER_NAMES

TTL_S = 6 * 3600
PROBE_TIMEOUT_S = 45.0
MAX_PROBES = 12

_store: dict[str, dict[str, Any]] = {}
_lock = asyncio.Lock()
_probing = False


def _health_file() -> Path:
    from store import data_root
    return data_root() / "prototype" / "model_health.json"


def _load() -> None:
    global _store
    try:
        doc = json.loads(_health_file().read_text(encoding="utf-8"))
        _store = doc if isinstance(doc, dict) else {}
    except Exception:
        _store = {}


def _save() -> None:
    try:
        path = _health_file()
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(_store, indent=2), encoding="utf-8")
        os.replace(tmp, path)
    except Exception:
        pass


_load()


def status(model_key: str) -> dict[str, Any]:
    """Public health view. ``model_key`` is ``adapter:model_id``."""
    rec = _store.get(model_key)
    if not rec:
        return {"state": "unknown", "detail": ""}
    age = time.time() - float(rec.get("checked_at", 0))
    if age > TTL_S:
        return {"state": "stale", "detail": rec.get("error", "")}
    if rec.get("ok"):
        return {"state": "ok", "detail": f"{rec.get('elapsed_s', '?')}s"}
    return {"state": "failed", "detail": rec.get("error", "")}


def all_status() -> dict[str, dict[str, Any]]:
    return {k: status(k) for k in _store}


def probing() -> bool:
    return _probing


async def _probe_one(adapter: Any, model: str) -> dict[str, Any]:
    started = time.perf_counter()
    try:
        await asyncio.wait_for(
            adapter.chat(model, [{"role": "user", "content": "ping"}]),
            timeout=PROBE_TIMEOUT_S,
        )
        return {"ok": True, "elapsed_s": round(time.perf_counter() - started, 2)}
    except Exception as exc:
        return {
            "ok": False,
            "error": f"{type(exc).__name__}: {str(exc)[:200]}",
            "elapsed_s": round(time.perf_counter() - started, 2),
        }


_DEFAULTS = {
    "openai": "gpt-4o-mini",
    "anthropic": "claude-3-5-haiku-latest",
    "gemini": "gemini-3-flash-preview,gemini-3.8-flash,gemini-2.5-flash-lite",
}


def configured_models(store: Any) -> dict[str, list[str]]:
    """adapter name -> model ids from the ``{adapter}_models`` settings."""
    out: dict[str, list[str]] = {}
    for adapter in (*_DEFAULTS, *SCOUT_PROVIDER_NAMES):
        raw = store.get_setting(f"{adapter}_models", _DEFAULTS.get(adapter, "")) or ""
        out[adapter] = [m.strip() for m in raw.split(",") if m.strip()]
    return out


async def probe_all(store: Any, adapters: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Probe every configured cloud model, persist verdicts, return results.

    ``adapters`` maps adapter name -> adapter instance (or None when the
    key isn't configured). Unconfigured adapters contribute nothing.
    """
    global _probing
    async with _lock:
        if _probing:
            return {}
        _probing = True
    try:
        targets: list[tuple[str, Any, str]] = []
        for adapter_name, models in configured_models(store).items():
            adapter = adapters.get(adapter_name)
            if adapter is None:
                continue
            for model in models[:MAX_PROBES]:
                targets.append((adapter_name, adapter, model))

        sem = asyncio.Semaphore(3)

        async def _one(name: str, adapter: Any, model: str):
            async with sem:
                result = await _probe_one(adapter, model)
            result["checked_at"] = time.time()
            return f"{name}:{model}", result

        pairs = await asyncio.gather(*(_one(*t) for t in targets))
        for key, result in pairs:
            _store[key] = result
        _save()
        return dict(pairs)
    finally:
        async with _lock:
            _probing = False


async def doctor_loop_once(store: Any, adapters: dict[str, Any]) -> None:
    """Startup/periodic entry point — safe to call repeatedly."""
    await probe_all(store, adapters)
