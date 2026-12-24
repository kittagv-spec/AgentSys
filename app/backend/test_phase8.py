from __future__ import annotations
import sys
from pathlib import Path

import pytest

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


# -- get_stock_quote tool (Yahoo feed, mocked HTTP) ----------------------------

class _FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self._payload


class _FakeClient:
    def __init__(self, payload):
        self.payload = payload
        self.calls = []

    def get(self, url, params=None, **kwargs):
        self.calls.append((url, params))
        return _FakeResponse(self.payload)


def _quote_payload(symbol="SBICARD.NS"):
    return {"chart": {"result": [{
        "symbol": symbol,
        "meta": {
            "symbol": symbol,
            "shortName": "SBI Cards and Payment Services Limited",
            "currency": "INR",
            "regularMarketPrice": 540.35,
            "regularMarketPreviousClose": 536.95,
            "regularMarketOpen": 536.05,
            "regularMarketDayHigh": 542.30,
            "regularMarketDayLow": 534.40,
            "regularMarketChange": 3.4,
            "regularMarketChangePercent": 0.6332,
            "regularMarketTime": 1798097340,
            "marketState": "REGULAR",
            "fullExchangeName": "NSE",
        },
    }]}}


def test_stock_quote_returns_one_clean_payload():
    import market
    fake = _FakeClient(_quote_payload())
    quote = market.stock_quote("sbicard", exchange="NSE", client=fake)
    assert quote["symbol"] == "SBICARD.NS"
    assert quote["exchange"] == "NSE" and quote["currency"] == "INR"
    assert quote["price"] == 540.35
    assert quote["previous_close"] == 536.95
    assert quote["change"] == 3.4 and quote["change_percent"] == 0.63
    assert quote["open"] == 536.05
    assert quote["day_high"] == 542.3 and quote["day_low"] == 534.4
    assert quote["market_state"] == "REGULAR"
    assert "regular session" in quote["note"]
    assert quote["timestamp"].endswith("IST")
    assert quote["source_url"] == "https://finance.yahoo.com/quote/SBICARD.NS"
    assert "v8/finance/chart" in fake.calls[0][0]


def test_stock_quote_symbol_mapping_is_careful():
    import market
    assert market.normalise_stock_symbol("SBICARD") == "SBICARD"
    assert market.normalise_stock_symbol("sbicard") == "SBICARD"
    assert market.normalise_stock_symbol("SBICARD.NS") == "SBICARD.NS"
    assert market.normalise_stock_symbol("SBICARD.BO") == "SBICARD.BO"
    assert market.normalise_stock_symbol("SBICARD", "BSE") == "SBICARD.BO"
    assert market.normalise_stock_symbol("SBICARD", "nse") == "SBICARD.NS"
    assert market.normalise_stock_symbol("SBICARD", "NSE") == "SBICARD.NS"
    assert market.normalise_stock_symbol("M&M") == "M&M"
    assert market.normalise_stock_symbol("bajaj-auto.bo") == "BAJAJ-AUTO.BO"
    assert market.normalise_stock_symbol("^NSEI") == "^NSEI"
    for bad in ("", "SBICARD NSE", "SBICARD;DROP", "X" * 30):
        with pytest.raises(ValueError):
            market.normalise_stock_symbol(bad)
    with pytest.raises(ValueError):
        market.normalise_stock_symbol("SBICARD", "LSE")


def test_stock_quote_closed_market_and_missing_data():
    import market
    payload = _quote_payload()
    row = payload["chart"]["result"][0]
    row["meta"]["marketState"] = "CLOSED"
    # Change fields missing: the tool derives them from price and previous close.
    del row["meta"]["regularMarketChange"]
    del row["meta"]["regularMarketChangePercent"]
    quote = market.stock_quote("SBICARD", exchange="NSE", client=_FakeClient(payload))
    assert quote["change"] == 3.4 and quote["change_percent"] == 0.63
    assert "not in the regular session" in quote["note"]

    empty = _FakeClient({"chart": {"result": []}})
    with pytest.raises(ValueError):
        market.stock_quote("SBICARD", exchange="NSE", client=empty)
    no_price = _FakeClient({"chart": {"result": [
        {"symbol": "SBICARD.NS", "meta": {"symbol": "SBICARD.NS", "currency": "INR"}}]}})
    with pytest.raises(ValueError):
        market.stock_quote("SBICARD", exchange="NSE", client=no_price)


def test_get_stock_quote_tool_returns_payload_with_source(monkeypatch):
    import market
    import web_tools
    captured = {}
    real_stock_quote = market.stock_quote

    def fake_quote(symbol, exchange=None, client=None):
        captured["args"] = (symbol, exchange)
        return real_stock_quote("SBICARD", exchange="NSE", client=_FakeClient(_quote_payload()))

    monkeypatch.setattr(market, "stock_quote", fake_quote)
    assert "get_stock_quote" in web_tools.WEB_TOOLS
    spec = web_tools.WEB_TOOLS["get_stock_quote"]
    assert spec["parameters"]["required"] == ["symbol"]

    text, ok = web_tools.execute("get_stock_quote",
                                 {"symbol": "SBICARD", "exchange": "NSE"})
    assert ok is True
    assert "Stock quote for SBICARD.NS" in text
    assert '"price": 540.35' in text
    assert "Source: https://finance.yahoo.com/quote/SBICARD.NS" in text
    assert captured["args"] == ("SBICARD", "NSE")

    # Bad exchange and a failed feed return a user-presentable error, ok=False.
    bad, ok_bad = web_tools.execute("get_stock_quote",
                                    {"symbol": "SBICARD", "exchange": "LSE"})
    assert ok_bad is False and "exchange" in bad

    def failing_quote(symbol, exchange=None, client=None):
        raise ValueError("No quote found for 'NOPE.NS'.")

    # With no Tavily key, the fallback does not trigger.
    monkeypatch.setattr(web_tools, "get_env", lambda name: None)
    monkeypatch.setattr(market, "stock_quote", failing_quote)
    missing, ok_missing = web_tools.execute("get_stock_quote", {"symbol": "NOPE"})
    assert ok_missing is False and "No quote found" in missing


def test_get_stock_quote_tavily_fallback(monkeypatch):
    import market
    import web_tools

    def failing_quote(symbol, exchange=None, client=None):
        raise ValueError("No quote found for 'NOPE.NS'.")

    monkeypatch.setattr(market, "stock_quote", failing_quote)
    monkeypatch.setenv("TAVILY_API_KEY", "x")

    class Response:
        status_code = 200
        def raise_for_status(self): pass
        def json(self): return {"results": [
            {"title": "SBICARD price", "url": "https://example.com/sbicard",
             "content": "SBICARD price 540.35 INR"}]}

    monkeypatch.setattr(web_tools.httpx, "post", lambda *a, **k: Response())

    text, ok = web_tools.execute("get_stock_quote", {"symbol": "NOPE"})
    assert ok is True
    assert "Tavily fallback" in text
    assert "https://example.com/sbicard" in text
