"""Read-only web tools for the AgentSys agent loop.

Enabled only when the user's Web switch is on (default OFF). Search uses the
Tavily API; the key is read at call time from .env files (never logged):
  1. %LOCALAPPDATA%\\AgentSys\\prototype\\.env   (AgentSys-owned)
  2. D:\\AgentSys\\.env                          (repo-local)
  3. %USERPROFILE%\\.continue\\.env              (user's existing key store)
  4. process environment variables

fetch_page reads a public URL and extracts text. SSRF guard: local and
private-network addresses are refused. Nothing here ever writes to disk.
"""

from __future__ import annotations

from datetime import datetime
import ipaddress
import os
import socket
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import httpx

MAX_SEARCH_RESULTS = 5
MAX_SNIPPET_CHARS = 600
MAX_FETCH_BYTES = 300 * 1024
MAX_PAGE_TEXT_CHARS = 8_000


def allowed_domains() -> set[str]:
    raw = os.environ.get("AGENTSYS_WEB_ALLOWED_DOMAINS", "")
    return {part.strip().lower().lstrip(".") for part in raw.split(",") if part.strip()}


def _domain_allowed(host: str | None) -> bool:
    allow = allowed_domains()
    if not allow:
        return True
    host = (host or "").lower().rstrip(".")
    return any(host == domain or host.endswith("." + domain) for domain in allow)

TAVILY_ENDPOINT = "https://api.tavily.com/search"
USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AgentSys/0.1 "
              "(local personal agent)")


class ToolError(Exception):
    """User-presentable tool failure."""


# -- .env loading ---------------------------------------------------------------

_env_cache: dict[str, str] | None = None


def _env_candidates() -> list[Path]:
    base = os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))
    return [
        Path(base) / "AgentSys" / "prototype" / ".env",
        Path(r"D:\AgentSys\.env"),
        Path(r"D:\Keys\.env"),
        Path.home() / ".continue" / ".env",
    ]


def _load_env_files() -> dict[str, str]:
    global _env_cache
    if _env_cache is None:
        found: dict[str, str] = {}
        for path in _env_candidates():
            try:
                if not path.is_file():
                    continue
                for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    key, _, value = line.partition("=")
                    key = key.strip()
                    value = value.strip().strip('"').strip("'")
                    if key and key not in found:
                        found[key] = value
            except OSError:
                continue
        _env_cache = found
    return _env_cache


def get_env(name: str) -> str | None:
    return os.environ.get(name) or _load_env_files().get(name) or None


def web_configured() -> bool:
    return bool(get_env("TAVILY_API_KEY"))


# -- search ----------------------------------------------------------------------

def _run_web_search(args: dict) -> str:
    query = args.get("query")
    if not isinstance(query, str) or not query.strip():
        raise ToolError("A search 'query' string is required.")
    requested_domains = args.get("domains")
    if requested_domains is not None and (not isinstance(requested_domains, list)
                                           or not all(isinstance(d, str) for d in requested_domains)):
        raise ToolError("'domains' must be a list of host names.")
    domains = sorted({d.strip().lower().lstrip(".") for d in (requested_domains or []) if d.strip()})
    configured = allowed_domains()
    if configured:
        domains = sorted(set(domains) & configured) if domains else sorted(configured)
        if requested_domains and not domains:
            raise ToolError("The requested domains are outside the approved web allowlist.")
    key = get_env("TAVILY_API_KEY")
    if not key:
        raise ToolError(
            "TAVILY_API_KEY is not set. Add it to "
            "%LOCALAPPDATA%\\AgentSys\\prototype\\.env, D:\\Keys\\.env, "
            "or D:\\AgentSys\\.env to enable web search.")
    try:
        r = httpx.post(
            TAVILY_ENDPOINT,
            json={"api_key": key, "query": query.strip(),
                  "search_depth": "basic", "max_results": MAX_SEARCH_RESULTS,
                  **({"include_domains": domains} if domains else {})},
            headers={"User-Agent": USER_AGENT},
            timeout=20.0,
        )
        if r.status_code in (401, 403):
            raise ToolError("Tavily rejected the API key (check TAVILY_API_KEY).")
        if r.status_code == 432 or r.status_code == 429:
            raise ToolError("Tavily quota exceeded or rate limited.")
        r.raise_for_status()
        data = r.json()
    except httpx.HTTPError as exc:
        raise ToolError(f"Web search failed: {exc}") from exc
    except ValueError as exc:
        raise ToolError("Tavily returned an unreadable response.") from exc

    results = data.get("results") or []
    if not results:
        return f'No search results found for "{query.strip()}".'
    now_local = datetime.now().astimezone()
    lines = [f'Web search results for "{query.strip()}":',
             f"Today is {now_local.strftime('%A, %d %B %Y, %H:%M %Z')}. "
             "Snippets can be old; check any date in the text and prefer the newest result."]
    sources: list[str] = []
    for i, item in enumerate(results[:MAX_SEARCH_RESULTS], 1):
        title = (item.get("title") or "").strip()
        url = (item.get("url") or "").strip()
        content = (item.get("content") or "").strip()
        published = (item.get("published_date") or "").strip()
        lines.append(f"[{i}] {title}")
        if url:
            lines.append(f"   Source: {url}")
            sources.append(url)
        if published:
            lines.append(f"   Published: {published}")
        if content:
            snippet = content[:MAX_SNIPPET_CHARS]
            lines.append(f"   {snippet} [{i}]")
    if sources:
        lines.append("Sources:")
        lines.extend(f"[{i}] {url}" for i, url in enumerate(sources, 1))
    return "\n".join(lines)


# -- page fetch ------------------------------------------------------------------

class _TextExtractor(HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "iframe", "template"}
    BREAK = {"p", "div", "li", "tr", "h1", "h2", "h3", "h4", "br", "section", "article"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag in self.SKIP:
            self._skip_depth += 1
        elif tag in self.BREAK:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in self.SKIP:
            if self._skip_depth:
                self._skip_depth -= 1
        elif tag in self.BREAK:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self._skip_depth:
            self.parts.append(data)


def _assert_public_http(url: str) -> None:
    parts = urlsplit(url.strip())
    if parts.scheme not in ("http", "https"):
        raise ToolError("Only http(s) URLs can be fetched.")
    host = parts.hostname
    if not host:
        raise ToolError("The URL has no hostname.")
    if not _domain_allowed(host):
        raise ToolError(f"The domain '{host}' is outside the approved web allowlist.")
    port = parts.port or (443 if parts.scheme == "https" else 80)
    try:
        infos = socket.getaddrinfo(host, port)
    except OSError as exc:
        raise ToolError(f"Cannot resolve host '{host}': {exc}") from exc
    for info in infos:
        try:
            ip = ipaddress.ip_address(info[4][0])
        except ValueError:
            continue
        if (ip.is_private or ip.is_loopback or ip.is_link_local
                or ip.is_reserved or ip.is_multicast or ip.is_unspecified):
            raise ToolError(
                "Refusing to fetch local or private network addresses.")


def _run_stock_quote(args: dict) -> str:
    symbol = args.get("symbol")
    if not isinstance(symbol, str) or not symbol.strip():
        raise ToolError(
            "A 'symbol' string is required (for example SBICARD, SBICARD.NS, "
            "or SBICARD.BO).")
    exchange = args.get("exchange")
    if exchange is not None and (not isinstance(exchange, str)
                                 or exchange.strip().upper() not in ("NSE", "BSE")):
        raise ToolError("'exchange' must be 'NSE' or 'BSE'.")
    import json
    import market
    try:
        quote = market.stock_quote(symbol, exchange=exchange)
    except (ValueError, Exception) as exc:  # noqa: BLE001
        key = get_env("TAVILY_API_KEY")
        if key:
            try:
                r = httpx.post(
                    TAVILY_ENDPOINT,
                    json={"api_key": key,
                          "query": f"{symbol} share price previous close day high low",
                          "search_depth": "basic",
                          "max_results": MAX_SEARCH_RESULTS},
                    headers={"User-Agent": USER_AGENT},
                    timeout=20.0,
                )
                r.raise_for_status()
                data = r.json()
                results = data.get("results") or []
                if results:
                    lines = [f"Tavily fallback for {symbol} "
                            "(Yahoo quote unavailable):"]
                    for i, item in enumerate(results[:MAX_SEARCH_RESULTS], 1):
                        title = (item.get("title") or "").strip()
                        url = (item.get("url") or "").strip()
                        content = (item.get("content") or "").strip()
                        snippet = content[:MAX_SNIPPET_CHARS]
                        lines.append(f"[{i}] {title}")
                        if url:
                            lines.append(f"   Source: {url}")
                        if snippet:
                            lines.append(f"   {snippet} [{i}]")
                    return "\n".join(lines)
            except Exception:  # noqa: BLE001
                pass
        if isinstance(exc, ValueError):
            raise ToolError(str(exc)) from exc
        raise ToolError(f"Could not get a quote: {exc}") from exc
    return "\n".join([
        f"Stock quote for {quote['symbol']} (single source: Yahoo Finance, "
        "public delayed feed):",
        json.dumps(quote, ensure_ascii=False),
        f"Source: {quote['source_url']}",
    ])


def _run_fetch_page(args: dict) -> str:
    url = args.get("url")
    if not isinstance(url, str) or not url.strip():
        raise ToolError("A 'url' string is required.")
    url = url.strip()
    _assert_public_http(url)
    try:
        r = httpx.get(url, headers={"User-Agent": USER_AGENT},
                      timeout=20.0, follow_redirects=True)
        r.raise_for_status()
    except httpx.HTTPError as exc:
        raise ToolError(f"Could not fetch {url}: {exc}") from exc
    ctype = (r.headers.get("content-type") or "").lower()
    if "html" in ctype:
        parser = _TextExtractor()
        parser.feed(r.text)
        text = "\n".join(p.strip() for p in "\n".join(parser.parts).splitlines()
                         if p.strip())
    elif ctype.startswith("text/"):
        text = r.text
    else:
        raise ToolError(f"'{url}' returned '{ctype}', not readable text.")
    if len(r.content) > MAX_FETCH_BYTES:
        text += f"\n... [page truncated, over {MAX_FETCH_BYTES} bytes]"
    if not text.strip():
        raise ToolError(f"'{url}' contained no readable text.")
    if len(text) > MAX_PAGE_TEXT_CHARS:
        text = text[:MAX_PAGE_TEXT_CHARS] + f"\n... [truncated at {MAX_PAGE_TEXT_CHARS} chars]"
    return f"Content of {url}:\n{text}"


def execute(name: str, args: Any) -> tuple[str, bool]:
    """Run a web tool with backend-side validation. Returns (result, ok).

    Mirrors tools.execute so the agent loop can dispatch to either registry.
    """
    spec = WEB_TOOLS.get(name)
    if spec is None:
        return f"Unknown web tool '{name}'.", False
    if args is None or isinstance(args, str):
        try:
            import json
            args = json.loads(args) if args else {}
        except ValueError:
            return "Tool arguments were not valid JSON.", False
    if not isinstance(args, dict):
        return "Tool arguments must be a JSON object.", False
    try:
        return spec["run"](args), True
    except ToolError as exc:
        return str(exc), False
    except Exception as exc:  # noqa: BLE001 — never leak tool crashes to the model loop
        return f"Web tool '{name}' failed: {exc}", False


# -- registry ---------------------------------------------------------------------

WEB_TOOLS: dict[str, dict] = {
    "web_search": {
        "description": ("Search the public internet (Tavily). Use for anything "
                        "needing current or external information: prices, news, "
                        "facts, weather. For a stock or share price, call "
                        "get_stock_quote first."),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "The search query."},
                "domains": {"type": "array", "items": {"type": "string"}, "description": "Optional domains, limited by the configured allowlist."}},
            "required": ["query"],
        },
        "run": _run_web_search,
    },
    "fetch_page": {
        "description": ("Fetch a specific public web page URL and return its "
                        "readable text. Use after web_search when a result "
                        "needs more detail."),
        "parameters": {
            "type": "object",
            "properties": {"url": {"type": "string",
                                   "description": "Full http(s) URL."}},
            "required": ["url"],
        },
        "run": _run_fetch_page,
    },
    "get_stock_quote": {
        "description": ("Get one clean quote for an NSE or BSE stock from the "
                        "Yahoo Finance feed (no API key). Use this first for any "
                        "stock or share price question. Returns symbol, currency, "
                        "price, previous close, change (rupee and percent), open, "
                        "day high/low, timestamp, market state, and source URL. "
                        "Give symbol as a ticker such as SBICARD (defaults to NSE), "
                        "SBICARD.NS, or SBICARD.BO."),
        "parameters": {
            "type": "object",
            "properties": {
                "symbol": {"type": "string",
                           "description": ("Stock ticker, e.g. SBICARD, SBICARD.NS, "
                                           "or SBICARD.BO.")},
                "exchange": {"type": "string", "enum": ["NSE", "BSE"],
                             "description": ("Exchange for a bare ticker. "
                                             "Default NSE.")},
            },
            "required": ["symbol"],
        },
        "run": _run_stock_quote,
    },
}
