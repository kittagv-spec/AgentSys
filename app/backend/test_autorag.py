"""Unit tests for the read-only AutoRAG search helper (0.1.21).

The AutoRAG CLI is never started here. Every test mocks ``subprocess.run`` in
``autorag_tool``. Tests cover success + snippet truncation, missing config/CLI,
timeout, bad output, and the read-only tool wiring in ``tools.py``.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import autorag_tool  # noqa: E402
import tools  # noqa: E402


class _FakeProc:
    def __init__(self, rc=0, out="", err=""):
        self.returncode = rc
        self.stdout = out
        self.stderr = err


def _payload(results, stale=True, ok=True):
    return json.dumps({
        "ok": ok,
        "query": "q",
        "stale": stale,
        "results": results,
        "diagnostics": [],
    })


@pytest.fixture()
def fake_env(tmp_path, monkeypatch):
    """A temp AutoRAG config plus a fake CLI so availability is true."""
    cfg_dir = tmp_path / "AutoRag"
    cfg_dir.mkdir()
    cfg = cfg_dir / "config.json"
    cfg.write_text(json.dumps({"searchPaths": [str(tmp_path)]}), encoding="utf-8")
    cli = tmp_path / "autorag_cli.js"
    cli.write_text("// fake", encoding="utf-8")
    monkeypatch.setenv("AGENTSYS_AUTORAG_CONFIG", str(cfg))
    monkeypatch.setenv("AGENTSYS_AUTORAG_CLI", str(cli))
    monkeypatch.setattr(autorag_tool.shutil, "which",
                        lambda name: "node" if name == "node" else None)
    return cfg


def test_search_success_and_snippet_truncation(fake_env, monkeypatch):
    long_text = "A" * 5000
    payload = _payload([
        {
            "number": 1,
            "source": r"D:\Database_kitta\Scheme Certificate Form 10C_6a057499.md",
            "method": "minsync-bm25",
            "score": 1,
            "metadata": {"section": "Example", "lineNumber": 48,
                         "lineEnd": 66, "method": "minsync-bm25"},
            "content": "files/Database_kitta/x.md > Example\n" + long_text,
        },
        {
            "number": 2,
            "source": r"D:\Database_kitta\Annexure K Request Process_6a1bccf3.json",
            "method": "minsync-bm25",
            "score": 0.5,
            "metadata": {},
            "content": "short snippet",
        },
    ])
    calls = []

    def fake_run(cmd, **kwargs):
        calls.append((cmd, kwargs))
        return _FakeProc(0, payload, "")

    monkeypatch.setattr(autorag_tool.subprocess, "run", fake_run)
    out = autorag_tool.run_search({"query": "Scheme Certificate Form 10C",
                                   "top_k": 2})

    assert "AutoRAG results" in out
    assert "top 2 passages" in out
    assert "index may be stale" in out
    assert "Scheme Certificate Form 10C_6a057499.md" in out
    assert "Example, lines 48-66" in out
    assert "Annexure K Request Process_6a1bccf3.json" in out
    assert "short snippet" in out
    assert "files/Database_kitta/x.md > Example" not in out
    # Snippet is cut to about 900 chars, not the full 5000.
    assert "A" * 900 in out
    assert "A" * 901 not in out
    assert len(out) < 2500

    cmd, kwargs = calls[0]
    assert cmd[cmd.index("lite"):cmd.index("lite") + 2] == ["lite", "retrieve"]
    assert "Scheme Certificate Form 10C" in cmd
    assert "--config" in cmd and str(fake_env) in cmd
    assert cmd[cmd.index("--top-k") + 1] == "2"
    assert "--json" in cmd
    # Read-only: never the decision model, never a refresh/rebuild.
    assert "search" not in cmd
    assert "--refresh" not in cmd and "--strict" not in cmd
    assert kwargs["encoding"] == "utf-8"
    assert kwargs["errors"] == "replace"
    assert kwargs["timeout"] == autorag_tool.DEFAULT_TIMEOUT_S


def test_top_k_is_capped(fake_env, monkeypatch):
    payload = _payload([
        {"source": f"D:\\docs\\f{i}.md", "metadata": {}, "content": f"hit {i}"}
        for i in range(10)
    ])
    seen = {}

    def fake_run(cmd, **kwargs):
        seen["cmd"] = cmd
        return _FakeProc(0, payload, "")

    monkeypatch.setattr(autorag_tool.subprocess, "run", fake_run)
    out = autorag_tool.run_search({"query": "many", "top_k": 50})
    assert seen["cmd"][seen["cmd"].index("--top-k") + 1] == str(autorag_tool.MAX_TOP_K)
    assert "top 6 passages" in out
    assert "[6]" in out and "[7]" not in out

    seen.clear()
    out_default = autorag_tool.run_search({"query": "many"})
    assert seen["cmd"][seen["cmd"].index("--top-k") + 1] == "5"
    assert "top 5 passages" in out_default


def test_empty_results_message(fake_env, monkeypatch):
    monkeypatch.setattr(autorag_tool.subprocess, "run",
                        lambda cmd, **kw: _FakeProc(0, _payload([]), ""))
    out = autorag_tool.run_search({"query": "zzz no match"})
    assert out.startswith("(no AutoRAG match")


def test_missing_config_is_graceful(tmp_path, monkeypatch):
    missing = tmp_path / "nope" / "config.json"
    monkeypatch.setenv("AGENTSYS_AUTORAG_CONFIG", str(missing))

    def must_not_run(*a, **kw):
        raise AssertionError("subprocess must not run without a config")

    monkeypatch.setattr(autorag_tool.subprocess, "run", must_not_run)
    assert autorag_tool.available() is False
    with pytest.raises(autorag_tool.AutoRagError) as exc:
        autorag_tool.run_search({"query": "anything"})
    assert "AutoRAG config not found" in str(exc.value)


def test_missing_cli_is_graceful(fake_env, monkeypatch):
    monkeypatch.setenv("AGENTSYS_AUTORAG_CLI", str(Path(fake_env).parent / "no_cli.js"))

    def must_not_run(*a, **kw):
        raise AssertionError("subprocess must not run without the CLI")

    monkeypatch.setattr(autorag_tool.subprocess, "run", must_not_run)
    assert autorag_tool.available() is False
    with pytest.raises(autorag_tool.AutoRagError) as exc:
        autorag_tool.run_search({"query": "anything"})
    assert "AutoRAG CLI not found" in str(exc.value)


def test_timeout_is_graceful(fake_env, monkeypatch):
    def fake_run(cmd, **kwargs):
        raise subprocess.TimeoutExpired(cmd=cmd, timeout=kwargs.get("timeout", 15))

    monkeypatch.setattr(autorag_tool.subprocess, "run", fake_run)
    with pytest.raises(autorag_tool.AutoRagError) as exc:
        autorag_tool.run_search({"query": "slow query"})
    assert "timed out" in str(exc.value)


def test_bad_json_and_cli_error_are_graceful(fake_env, monkeypatch):
    monkeypatch.setattr(autorag_tool.subprocess, "run",
                        lambda cmd, **kw: _FakeProc(0, "not json at all", ""))
    with pytest.raises(autorag_tool.AutoRagError) as exc:
        autorag_tool.run_search({"query": "q"})
    assert "not valid JSON" in str(exc.value)

    err = json.dumps({"ok": False, "error": "Config file not found: X"})
    monkeypatch.setattr(autorag_tool.subprocess, "run",
                        lambda cmd, **kw: _FakeProc(2, "", err))
    with pytest.raises(autorag_tool.AutoRagError) as exc:
        autorag_tool.run_search({"query": "q"})
    assert "AutoRAG failed" in str(exc.value)
    assert "Config file not found" in str(exc.value)


def test_bad_arguments_are_rejected(fake_env, monkeypatch):
    def must_not_run(*a, **kw):
        raise AssertionError("subprocess must not run with bad args")

    monkeypatch.setattr(autorag_tool.subprocess, "run", must_not_run)
    for bad in ({}, {"query": "   "}, {"query": 5}, "not a dict"):
        with pytest.raises(autorag_tool.AutoRagError):
            autorag_tool.run_search(bad)  # type: ignore[arg-type]


def test_search_autorag_is_registered_as_read_only_tool(fake_env, monkeypatch):
    assert "search_autorag" in tools.TOOLS
    assert "search_autorag" in tools.READ_ONLY_TOOLS
    assert tools.requires_approval("search_autorag") is False
    specs = {s["function"]["name"] for s in tools.ollama_tool_specs(include_writes=False)}
    assert "search_autorag" in specs

    payload = _payload([{"source": r"D:\docs\a.md", "metadata": {"section": "Intro"},
                         "content": "Hello from AutoRAG"}])
    monkeypatch.setattr(autorag_tool.subprocess, "run",
                        lambda cmd, **kw: _FakeProc(0, payload, ""))
    result, ok = tools.execute("search_autorag", {"query": "hello", "top_k": 3})
    assert ok is True
    assert "AutoRAG results" in result

    # A timeout returns a clean tool error, not an exception.
    def timeout_run(cmd, **kwargs):
        raise subprocess.TimeoutExpired(cmd=cmd, timeout=15)

    monkeypatch.setattr(autorag_tool.subprocess, "run", timeout_run)
    result, ok = tools.execute("search_autorag", {"query": "hello"})
    assert ok is False
    assert "timed out" in result
