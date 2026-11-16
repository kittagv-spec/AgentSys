from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))


def test_web_search_allowlist_and_sources(monkeypatch):
    import web_tools
    class Response:
        status_code = 200
        def raise_for_status(self): pass
        def json(self): return {"results": [{"title": "Example", "url": "https://docs.example.com/a", "content": "A result"}]}
    monkeypatch.setenv("TAVILY_API_KEY", "x")
    monkeypatch.setenv("AGENTSYS_WEB_ALLOWED_DOMAINS", "example.com")
    monkeypatch.setattr(web_tools.httpx, "post", lambda *a, **k: Response())
    result = web_tools._run_web_search({"query": "test", "domains": ["example.com"]})
    assert "Sources:" in result and "[1] https://docs.example.com/a" in result


def test_web_search_rejects_domain_outside_allowlist(monkeypatch):
    import web_tools
    monkeypatch.setenv("TAVILY_API_KEY", "x")
    monkeypatch.setenv("AGENTSYS_WEB_ALLOWED_DOMAINS", "example.com")
    try:
        web_tools._run_web_search({"query": "test", "domains": ["other.example"]})
    except web_tools.ToolError as exc:
        assert "allowlist" in str(exc)
    else:
        raise AssertionError("outside-domain search was not rejected")
