"""Tests for model_health (doctor) and model_scout (catalog discovery).

No network: adapters are fakes; store is an in-memory settings dict for the
unit tests, and the API tests run against adapters that are unconfigured in
the test environment (no Credential Manager keys -> zero outbound traffic).
"""

from __future__ import annotations

import asyncio
import os
import sys
import tempfile
import time
from pathlib import Path

import pytest

_BACKEND = Path(__file__).resolve().parent
sys.path.insert(0, str(_BACKEND))

_TMP = tempfile.mkdtemp(prefix="agentsys-modeldocs-")
os.environ.setdefault("AGENTSYS_DATA_ROOT", _TMP)
os.environ.setdefault("LOCALAPPDATA", _TMP)
os.environ.setdefault("AGENTSYS_API_TOKEN", "test-token")

import model_health  # noqa: E402
import model_scout  # noqa: E402


class FakeStore:
    """Duck-typed Store: only the settings surface is needed."""

    def __init__(self, settings: dict[str, str] | None = None) -> None:
        self.settings = dict(settings or {})

    def get_setting(self, key: str, default: str | None = None) -> str | None:
        return self.settings.get(key, default)

    def set_setting(self, key: str, value: str) -> None:
        self.settings[key] = value


class FakeAdapter:
    def __init__(self, models: list[str], fail_models: set[str] | None = None,
                 catalog: list[str] | None = None) -> None:
        self._models = models
        self._fail = fail_models or set()
        self._catalog = catalog if catalog is not None else list(models)
        self.chat_calls: list[str] = []

    async def chat(self, model: str, messages: list[dict]) -> str:
        self.chat_calls.append(model)
        if model in self._fail:
            raise RuntimeError("boom")
        return "pong"

    async def list_models(self) -> list[str]:
        return list(self._catalog)


@pytest.fixture(autouse=True)
def _clean_health_store():
    model_health._store.clear()
    yield
    model_health._store.clear()


# ------------------------------------------------------------- model_health


def test_health_unknown_by_default():
    assert model_health.status("openai:gpt-4o-mini")["state"] == "unknown"
    assert model_health.usable if hasattr(model_health, "usable") else True


def test_health_failed_and_stale():
    model_health._store["openai:x"] = {"ok": False, "error": "429",
                                       "checked_at": time.time()}
    assert model_health.status("openai:x")["state"] == "failed"
    model_health._store["openai:x"]["checked_at"] = time.time() - model_health.TTL_S - 1
    assert model_health.status("openai:x")["state"] == "stale"


def test_configured_models_reads_settings():
    store = FakeStore({"openai_models": "gpt-4o-mini, gpt-4o",
                       "gemini_models": "gemini-3-flash-preview",
                       "groq_models": "openai/gpt-oss-20b"})
    out = model_health.configured_models(store)
    assert out["openai"] == ["gpt-4o-mini", "gpt-4o"]
    assert out["gemini"] == ["gemini-3-flash-preview"]
    # anthropic falls back to its default when unset
    assert out["anthropic"] == ["claude-3-5-haiku-latest"]
    # scout-only providers read their own *_models settings, empty by default
    assert out["groq"] == ["openai/gpt-oss-20b"]
    assert out["mistral"] == []
    assert out["tencent"] == []


def test_probe_all_records_verdicts():
    store = FakeStore({
        "openai_models": "gpt-4o-mini,gpt-dead",
        "gemini_models": "gemini-ok",
    })
    adapters = {
        "openai": FakeAdapter(["gpt-4o-mini", "gpt-dead"], fail_models={"gpt-dead"}),
        "gemini": FakeAdapter(["gemini-ok"]),
        "anthropic": None,
    }
    results = asyncio.run(model_health.probe_all(store, adapters))
    assert results["openai:gpt-4o-mini"]["ok"] is True
    assert results["openai:gpt-dead"]["ok"] is False
    assert results["gemini:gemini-ok"]["ok"] is True
    assert "anthropic:claude-3-5-haiku-latest" not in results  # unconfigured
    assert model_health.status("openai:gpt-4o-mini")["state"] == "ok"
    assert model_health.status("openai:gpt-dead")["state"] == "failed"


def test_probe_all_skips_when_in_flight():
    store = FakeStore({"openai_models": "gpt-4o-mini"})
    model_health._probing = True
    try:
        assert asyncio.run(model_health.probe_all(store, {"openai": FakeAdapter([])})) == {}
    finally:
        model_health._probing = False


# -------------------------------------------------------------- model_scout


def test_scout_filters_non_chat_models():
    assert model_scout._is_chat_model("gemini-2.5-flash")
    assert not model_scout._is_chat_model("text-embedding-004")
    assert not model_scout._is_chat_model("gemini-2.5-flash-tts")
    assert not model_scout._is_chat_model("imagen-4.0")


def test_scout_add_model_appends_and_dedupes():
    store = FakeStore({"openai_models": "gpt-4o-mini"})
    out = model_scout.add_model(store, "openai", "gpt-5-mini")
    assert out["status"] == "added"
    assert store.settings["openai_models"] == "gpt-4o-mini,gpt-5-mini"
    again = model_scout.add_model(store, "openai", "gpt-5-mini")
    assert again["status"] == "already_pinned"
    with pytest.raises(ValueError):
        model_scout.add_model(store, "not-an-adapter", "x")


def test_scout_add_model_allows_scout_providers():
    store = FakeStore()
    out = model_scout.add_model(store, "groq", "openai/gpt-oss-20b")
    assert out["status"] == "added"
    assert store.settings["groq_models"] == "openai/gpt-oss-20b"
    out = model_scout.add_model(store, "mistral", "mistral-small-latest")
    assert out["status"] == "added"
    assert store.settings["mistral_models"] == "mistral-small-latest"


def test_scout_scan_spans_scout_providers():
    store = FakeStore()
    adapters = {
        "openai": FakeAdapter(["gpt-4o-mini"], catalog=["gpt-4o-mini", "gpt-5"]),
        "groq": FakeAdapter([], catalog=["openai/gpt-oss-20b", "llama-3.3-70b",
                                         "whisper-large-v3"]),
        "mistral": FakeAdapter([], catalog=["mistral-small-latest",
                                            "codestral-latest",
                                            "mistral-embed"]),
        "nvidia": None,
    }
    report = asyncio.run(model_scout.scan(store, adapters))
    providers = report["providers"]
    assert providers["groq"]["ok"] is True
    assert providers["mistral"]["ok"] is True
    assert providers["nvidia"]["ok"] is False  # unconfigured

    keys = {c["key"] for c in report["candidates"]}
    assert "groq:openai/gpt-oss-20b" in keys
    assert "mistral:codestral-latest" in keys
    assert "groq:whisper-large-v3" not in keys      # non-chat filtered
    assert "mistral:mistral-embed" not in keys      # non-chat filtered

    probed = [c for c in report["candidates"] if c["probe"]["ok"] is not None]
    adapters_probed = {c["adapter"] for c in probed}
    # Every configured provider with candidates gets probe coverage.
    assert {"openai", "groq", "mistral"} <= adapters_probed


def test_scout_scan_diffs_and_probes_across_adapters():
    store = FakeStore({
        "openai_models": "gpt-4o-mini",
        "gemini_models": "gemini-3-flash-preview",
    })
    adapters = {
        "openai": FakeAdapter(
            ["gpt-4o-mini"],
            catalog=["gpt-4o-mini", "gpt-5", "gpt-5-mini", "gpt-5-nano",
                     "o4-mini", "o3", "chatgpt-4o-latest", "gpt-4.1",
                     "gpt-4.1-mini", "gpt-4.1-nano"]),
        "gemini": FakeAdapter(
            ["gemini-3-flash-preview"],
            catalog=["gemini-3-flash-preview", "gemini-3.5-flash",
                     "gemini-2.5-pro", "gemini-embedding-001"]),
        "anthropic": None,
    }
    report = asyncio.run(model_scout.scan(store, adapters))
    assert report["status"] == "done"
    assert report["providers"]["openai"]["ok"] is True
    assert report["providers"]["anthropic"]["ok"] is False

    keys = {c["key"] for c in report["candidates"]}
    assert "openai:gpt-4o-mini" not in keys          # already pinned
    assert "openai:gpt-5" in keys
    assert "gemini:gemini-3.5-flash" in keys
    assert "gemini:gemini-embedding-001" not in keys  # non-chat filtered

    # The probe sample must span adapters, not just the largest catalog.
    probed = [c for c in report["candidates"] if c["probe"]["ok"] is not None]
    adapters_probed = {c["adapter"] for c in probed}
    assert "openai" in adapters_probed and "gemini" in adapters_probed
    assert all(c["probe"]["ok"] is True for c in probed)  # fakes never fail

    # Report persisted and readable.
    assert model_scout.last_report()["status"] == "done"


def test_scout_scan_when_already_running():
    model_scout._scanning = True
    try:
        out = asyncio.run(model_scout.scan(FakeStore(), {}))
        assert out["status"] == "already_running"
    finally:
        model_scout._scanning = False


# ------------------------------------------------------------- API surface


def test_api_endpoints_exist_and_doctor_runs_empty():
    from fastapi.testclient import TestClient
    import main

    client = TestClient(main.app)
    token = os.environ["AGENTSYS_API_TOKEN"]
    headers = {"X-AgentSys-Token": token}

    r = client.get("/api/models/health", headers=headers)
    assert r.status_code == 200
    assert "health" in r.json()

    r = client.get("/api/models/scout", headers=headers)
    assert r.status_code == 200

    # With no adapters configured in the test env this is a no-op pass.
    r = client.post("/api/models/doctor", headers=headers)
    assert r.status_code == 200
    assert r.json()["status"] == "done"

    # Scout add rejects unknown keys.
    r = client.post("/api/models/scout/add", headers=headers,
                    json={"adapter": "openai", "model": "nope"})
    assert r.status_code in (400, 404)

    # Scout providers are valid adapter names (404 = not in report, not 422).
    r = client.post("/api/models/scout/add", headers=headers,
                    json={"adapter": "groq", "model": "nope"})
    assert r.status_code in (400, 404)
