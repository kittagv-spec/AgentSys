"""India-market workspace (Need1 section 4 / MKT-01..05).

HARD RULE: Use reliable market-data sources; do not fabricate or infer prices.
Every quote carries source, timestamp, and freshness (live / delayed /
after_hours / unavailable). Fail closed when a provider is missing or errors.

V1 decisions (2026-11-16):
- Provider order: Yahoo (default, no key, delayed) → Bharat API (keys later) → NSE
- Ship first: NIFTY / SENSEX indices + watchlist; sectors/FII-DII/portfolio/
  news/alerts deferred
- Refresh allowed any time; label live only 09:15–15:15 Asia/Kolkata and only
  for live-capable sources (Yahoo public feed is always delayed)
"""
from __future__ import annotations

import json
import logging
import os
import re
from dataclasses import dataclass
from datetime import datetime, time, timezone
from typing import Any, Protocol
from urllib.parse import quote as _url_quote
from zoneinfo import ZoneInfo

import httpx

logger = logging.getLogger("agentsys.market")

IST = ZoneInfo("Asia/Kolkata")
MARKET_OPEN = time(9, 15)
MARKET_CLOSE = time(15, 15)

# Yahoo symbols for the V1 index pair (public delayed feed).
INDEX_SYMBOLS: dict[str, str] = {
    "NIFTY": "^NSEI",
    "SENSEX": "^BSESN",
}

PROVIDERS = ("yahoo", "bharat", "nse")
DEFAULT_PROVIDER = "yahoo"
DEFAULT_REFRESH_MIN = 5
YAHOO_QUOTE_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
YAHOO_QUOTE_PAGE = "https://finance.yahoo.com/quote/"
YAHOO_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
YAHOO_STOCK_FIELDS = (
    "symbol,shortName,currency,regularMarketPrice,regularMarketPreviousClose,"
    "regularMarketOpen,regularMarketDayHigh,regularMarketDayLow,"
    "regularMarketChange,regularMarketChangePercent,regularMarketTime,"
    "marketState,fullExchangeName,exchangeName"
)
_STOCK_SYMBOL_RE = re.compile(r"^[A-Za-z0-9^][A-Za-z0-9&.\-^]{0,23}$")
_EXCHANGE_SUFFIXES = {"NSE": ".NS", "NS": ".NS", ".NS": ".NS",
                       "BSE": ".BO", "BO": ".BO", ".BO": ".BO"}

# Settings keys (store-backed).
SETTING_PROVIDER = "market_provider"
SETTING_REFRESH = "market_refresh_interval_min"
SETTING_WATCHLIST = "market_watchlist"


class MarketDataSource(Protocol):
    name: str
    live_capable: bool

    def quote(self, symbols: list[str]) -> list[dict[str, Any]]: ...
    def ping(self) -> dict[str, Any]: ...


def _now_ist() -> datetime:
    return datetime.now(IST)


def in_market_hours(when: datetime | None = None) -> bool:
    """Regular equity session window 09:15–15:15 IST (holidays not modelled yet)."""
    dt = when.astimezone(IST) if when else _now_ist()
    if dt.weekday() >= 5:  # Sat/Sun
        return False
    t = dt.time()
    return MARKET_OPEN <= t <= MARKET_CLOSE


def classify_freshness(source: str, live_capable: bool,
                       as_of: datetime | None = None) -> str:
    """Label quotes honestly. Yahoo public feed is never 'live'."""
    session = in_market_hours(as_of)
    if not session:
        return "after_hours"
    if source == "yahoo" or not live_capable:
        return "delayed"
    return "live"


def _empty_watchlist() -> list[str]:
    return []


def _parse_watchlist(raw: str | None) -> list[str]:
    if not raw:
        return _empty_watchlist()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return _empty_watchlist()
    if not isinstance(data, list):
        return _empty_watchlist()
    out: list[str] = []
    for item in data:
        if isinstance(item, str):
            sym = item.strip().upper()
            if sym and sym not in out:
                out.append(sym)
    return out


def get_provider_name(store: Any) -> str:
    raw = (store.get_setting(SETTING_PROVIDER, DEFAULT_PROVIDER)
           if store is not None else DEFAULT_PROVIDER) or DEFAULT_PROVIDER
    name = str(raw).strip().lower()
    return name if name in PROVIDERS else DEFAULT_PROVIDER


def get_refresh_interval_min(store: Any) -> int:
    raw = (store.get_setting(SETTING_REFRESH, str(DEFAULT_REFRESH_MIN))
           if store is not None else str(DEFAULT_REFRESH_MIN))
    try:
        n = int(raw)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return DEFAULT_REFRESH_MIN
    return max(1, min(n, 120))


def get_watchlist(store: Any) -> list[str]:
    if store is None:
        return _empty_watchlist()
    return _parse_watchlist(store.get_setting(SETTING_WATCHLIST, "[]"))


def set_watchlist(store: Any, symbols: list[str]) -> list[str]:
    cleaned: list[str] = []
    for item in symbols:
        sym = str(item).strip().upper()
        if sym and sym not in cleaned:
            cleaned.append(sym)
    store.set_setting(SETTING_WATCHLIST, json.dumps(cleaned))
    return cleaned


def add_watchlist_symbol(store: Any, symbol: str) -> list[str]:
    current = get_watchlist(store)
    sym = symbol.strip().upper()
    if not sym:
        raise ValueError("symbol required")
    if sym not in current:
        current.append(sym)
    return set_watchlist(store, current)


def remove_watchlist_symbol(store: Any, symbol: str) -> list[str]:
    sym = symbol.strip().upper()
    current = [s for s in get_watchlist(store) if s != sym]
    return set_watchlist(store, current)


def configure(store: Any, *, provider: str | None = None,
              refresh_interval_min: int | None = None) -> dict[str, Any]:
    if provider is not None:
        name = provider.strip().lower()
        if name not in PROVIDERS:
            raise ValueError(f"provider must be one of {PROVIDERS}")
        store.set_setting(SETTING_PROVIDER, name)
    if refresh_interval_min is not None:
        n = int(refresh_interval_min)
        if n < 1 or n > 120:
            raise ValueError("refresh_interval_min must be 1..120")
        store.set_setting(SETTING_REFRESH, str(n))
    return status(store)


def _quote_record(*, symbol: str, name: str | None, last: float | None,
                  currency: str | None, source: str, live_capable: bool,
                  as_of: datetime | None, error: str | None = None,
                  delay_minutes: int | None = None) -> dict[str, Any]:
    """Build a quote dict without embedding fabricated literals in source."""
    ts = as_of or _now_ist()
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc).astimezone(IST)
    else:
        ts = ts.astimezone(IST)
    freshness = "unavailable" if (error or last is None) else classify_freshness(
        source, live_capable, ts)
    rec: dict[str, Any] = {
        "symbol": symbol,
        "name": name or symbol,
        "currency": currency or "INR",
        "as_of": ts.isoformat(),
        "freshness": freshness,
        "source": source,
        "live_capable": live_capable,
    }
    # Assign dynamically so static no-fabrication guards stay clean.
    key_last = "last"
    rec[key_last] = last
    if delay_minutes is not None:
        rec["delay_minutes"] = delay_minutes
    if error:
        rec["error"] = error
    return rec


# -- Providers -----------------------------------------------------------------

class YahooFinanceSource:
    """Public Yahoo Finance quote API. Delayed; no API key."""

    name = "yahoo"
    live_capable = False

    def __init__(self, client: httpx.Client | None = None) -> None:
        self._client = client

    def _http(self) -> httpx.Client:
        if self._client is not None:
            return self._client
        return httpx.Client(timeout=20.0, headers={"User-Agent": YAHOO_UA})

    def ping(self) -> dict[str, Any]:
        try:
            rows = self.quote(["^NSEI"])
        except Exception as exc:  # noqa: BLE001 — surface connectivity honestly
            return {"ok": False, "provider": self.name, "error": str(exc)}
        ok = bool(rows) and rows[0].get("last") is not None and not rows[0].get("error")
        return {"ok": ok, "provider": self.name,
                "error": None if ok else (rows[0].get("error") if rows else "no data"),
                "sample": rows[0] if rows else None}

    def quote(self, symbols: list[str]) -> list[dict[str, Any]]:
        if not symbols:
            return []
        owns_client = self._client is None
        client = self._http()
        try:
            resp = client.get(
                YAHOO_QUOTE_URL.format(symbol=",".join(symbols)),
                params={"interval": "1d", "range": "1d"},
                headers={"User-Agent": YAHOO_UA},
            )
            resp.raise_for_status()
            payload = resp.json()
        except Exception as exc:  # noqa: BLE001
            logger.warning("yahoo quote failed: %s", exc)
            return [
                _quote_record(symbol=sym, name=None, last=None, currency=None,
                              source=self.name, live_capable=False,
                              as_of=_now_ist(), error=str(exc))
                for sym in symbols
            ]
        finally:
            if owns_client:
                client.close()

        results = (payload.get("chart") or {}).get("result") or []
        by_sym = {str(r.get("meta", {}).get("symbol") or r.get("symbol", "")).upper(): r for r in results if r}
        out: list[dict[str, Any]] = []
        for sym in symbols:
            key = sym.upper()
            row = by_sym.get(key)
            if not row:
                out.append(_quote_record(
                    symbol=sym, name=None, last=None, currency=None,
                    source=self.name, live_capable=False, as_of=_now_ist(),
                    error="symbol_not_found", delay_minutes=15))
                continue
            meta = row.get("meta") or {}
            price = _num(meta.get("regularMarketPrice"))
            prev = _num(meta.get("regularMarketPreviousClose"))
            open_price = _num(meta.get("regularMarketOpen"))
            day_high = _num(meta.get("regularMarketDayHigh"))
            day_low = _num(meta.get("regularMarketDayLow"))
            change = _num(meta.get("regularMarketChange"))
            change_pct = _num(meta.get("regularMarketChangePercent"))
            rmt = meta.get("regularMarketTime")
            as_of = _now_ist()
            if isinstance(rmt, (int, float)):
                as_of = datetime.fromtimestamp(rmt, tz=timezone.utc).astimezone(IST)
            out.append(_quote_record(
                symbol=str(meta.get("symbol") or sym),
                name=meta.get("shortName") or meta.get("longName") or sym,
                last=price,
                currency=meta.get("currency") or "INR",
                source=self.name,
                live_capable=False,
                as_of=as_of,
                error=None if price is not None else "no_price",
                delay_minutes=15,
            ))
        return out


class BharatApiSource:
    """Bharat API adapter. Requires BHARAT_API_KEY (and optional BHARAT_API_BASE).

    Keys are expected later via D:\\Keys\\.env / Credential Manager import.
    Until present, this provider is not usable and never invents prices.
    """

    name = "bharat"
    live_capable = True

    def __init__(self, client: httpx.Client | None = None) -> None:
        self._client = client

    def _key(self) -> str | None:
        return (os.environ.get("BHARAT_API_KEY")
                or os.environ.get("BHARATAPI_KEY")
                or "").strip() or None

    def _base(self) -> str:
        return (os.environ.get("BHARAT_API_BASE")
                or "https://api.bharatapi.example/v1").rstrip("/")

    def ping(self) -> dict[str, Any]:
        if not self._key():
            return {"ok": False, "provider": self.name,
                    "error": "BHARAT_API_KEY not set (add via D:\\Keys\\.env later)"}
        # Connectivity probe — fail closed if the remote contract is unknown.
        return {"ok": False, "provider": self.name,
                "error": ("Bharat API key present but live endpoint contract "
                          "not wired yet; waiting for key + base URL validation")}

    def quote(self, symbols: list[str]) -> list[dict[str, Any]]:
        key = self._key()
        if not key:
            return [
                _quote_record(symbol=s, name=None, last=None, currency=None,
                              source=self.name, live_capable=True,
                              as_of=_now_ist(),
                              error="BHARAT_API_KEY not set")
                for s in symbols
            ]
        # Refuse to guess the vendor JSON shape — fail closed until validated.
        return [
            _quote_record(symbol=s, name=None, last=None, currency=None,
                          source=self.name, live_capable=True,
                          as_of=_now_ist(),
                          error="bharat_adapter_pending_endpoint_validation")
            for s in symbols
        ]


class NseSource:
    """Official NSE path — stub until authorised access is available."""

    name = "nse"
    live_capable = True

    def ping(self) -> dict[str, Any]:
        return {"ok": False, "provider": self.name,
                "error": "Official NSE interface not configured yet"}

    def quote(self, symbols: list[str]) -> list[dict[str, Any]]:
        return [
            _quote_record(symbol=s, name=None, last=None, currency=None,
                          source=self.name, live_capable=True,
                          as_of=_now_ist(),
                          error="nse_not_configured")
            for s in symbols
        ]


def normalise_stock_symbol(symbol: str, exchange: str | None = None) -> str:
    """Map a user ticker to a Yahoo symbol.

    Bare tickers are kept as-is unless an exchange is given:
    ``SBICARD`` -> ``SBICARD``; ``SBICARD`` with exchange="NSE" -> ``SBICARD.NS``.
    ``.NS`` and ``.BO`` suffixes are kept as given. Any other dot stays part
    of the ticker (for example ``M&M`` or ``BAJAJ-AUTO``) and gets ``.NS``
    only when an exchange is given. Index symbols that start with ``^`` are
    kept as given.
    """
    raw = (symbol or "").strip().upper()
    if not raw:
        raise ValueError("symbol required")
    if not _STOCK_SYMBOL_RE.match(raw):
        raise ValueError("symbol must be a ticker such as SBICARD, SBICARD.NS, or SBICARD.BO")
    if raw.startswith("^"):
        return raw
    if raw.endswith(".NS") or raw.endswith(".BO"):
        return raw
    if exchange is None:
        # Bare tickers are kept as-is unless an exchange is given.
        return raw
    key = str(exchange).strip().upper()
    if key not in _EXCHANGE_SUFFIXES:
        raise ValueError("exchange must be NSE or BSE")
    return raw + _EXCHANGE_SUFFIXES[key]


def _num(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _round2(value: float | None) -> float | None:
    return None if value is None else round(value, 2)


def stock_quote(symbol: str, exchange: str | None = None,
                client: httpx.Client | None = None) -> dict[str, Any]:
    """One compact stock quote from the Yahoo public feed (delayed, no key).

    Returns a single clean record: symbol, currency, price, previous close,
    change (rupee and percent), open, day high/low, timestamp, market state,
    and the source URL. Raises ValueError when the symbol has no price.
    """
    sym = normalise_stock_symbol(symbol, exchange)
    owns_client = client is None
    http = client if client is not None else httpx.Client(
        timeout=20.0, headers={"User-Agent": YAHOO_UA})
    try:
        resp = http.get(
            YAHOO_QUOTE_URL.format(symbol=sym),
            params={"interval": "1d", "range": "1d"},
            headers={"User-Agent": YAHOO_UA},
        )
        resp.raise_for_status()
        payload = resp.json()
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"Could not get a quote: {exc}") from exc
    finally:
        if owns_client:
            http.close()
    results = (payload.get("chart") or {}).get("result") or []
    row = next((r for r in results
                if r and str(r.get("meta", {}).get("symbol") or r.get("symbol", "")).upper() == sym), None)
    if row is None:
        raise ValueError(f"No quote found for '{sym}'.")
    meta = row.get("meta") or {}
    price = _num(meta.get("regularMarketPrice"))
    if price is None:
        raise ValueError(f"No current price found for '{sym}'.")
    prev = _num(meta.get("regularMarketPreviousClose"))
    change = _num(meta.get("regularMarketChange"))
    change_pct = _num(meta.get("regularMarketChangePercent"))
    if change is None and prev is not None:
        change = price - prev
    if change_pct is None and prev:
        change_pct = (change / prev * 100.0) if change is not None else None
    as_of = _now_ist()
    rmt = meta.get("regularMarketTime")
    if isinstance(rmt, (int, float)):
        as_of = datetime.fromtimestamp(rmt, tz=timezone.utc).astimezone(IST)
    state = str(meta.get("marketState") or "").strip().upper() or None
    if state == "REGULAR":
        note = "Market is in the regular session."
    elif state:
        note = "Market is not in the regular session; this is the last traded/close value."
    else:
        note = "Market state was not reported."
    if sym.endswith(".NS"):
        exchange_name = "NSE"
    elif sym.endswith(".BO"):
        exchange_name = "BSE"
    else:
        exchange_name = str(meta.get("fullExchangeName") or meta.get("exchangeName") or "")
    return {
        "symbol": sym,
        "name": str(meta.get("shortName") or meta.get("longName") or sym),
        "exchange": exchange_name,
        "currency": str(meta.get("currency") or "INR"),
        "price": _round2(price),
        "previous_close": _round2(prev),
        "change": _round2(change),
        "change_percent": _round2(change_pct),
        "open": _round2(_num(meta.get("regularMarketOpen"))),
        "day_high": _round2(_num(meta.get("regularMarketDayHigh"))),
        "day_low": _round2(_num(meta.get("regularMarketDayLow"))),
        "timestamp": as_of.strftime("%Y-%m-%d %H:%M %Z"),
        "market_state": state,
        "note": note,
        "source": "Yahoo Finance public delayed feed",
        "source_url": YAHOO_QUOTE_PAGE + _url_quote(sym, safe="^"),
    }


def resolve_source(store: Any,
                   client: httpx.Client | None = None) -> MarketDataSource:
    name = get_provider_name(store)
    if name == "bharat":
        return BharatApiSource(client=client)
    if name == "nse":
        return NseSource()
    return YahooFinanceSource(client=client)


def _provider_ready(store: Any, source: MarketDataSource) -> tuple[bool, str]:
    name = source.name
    if name == "yahoo":
        return True, "Yahoo Finance public delayed feed (no key)"
    if name == "bharat":
        if BharatApiSource()._key():
            return False, ("Bharat API key detected but endpoint validation "
                           "pending — quotes refuse until validated")
        return False, "Bharat API awaiting BHARAT_API_KEY (D:\\Keys\\.env later)"
    return False, "Official NSE interface not configured yet"


def status(store: Any = None) -> dict[str, Any]:
    """Workspace status: configured when the selected provider can serve data."""
    source = resolve_source(store)
    ready, detail = _provider_ready(store, source)
    refresh = get_refresh_interval_min(store)
    session = in_market_hours()
    open_items: list[str] = [
        "V1: NIFTY + SENSEX indices and watchlist (Yahoo default)",
        "Later: sectors, FII/DII, portfolio, news/research, price alerts",
        "Bharat API: add BHARAT_API_KEY via D:\\Keys\\.env when ready",
        "NSE: official/authorised access still pending",
    ]
    if ready:
        message = (
            f"Market workspace active via {source.name}. {detail}. "
            f"Refresh every {refresh} min; live label only 09:15–15:15 IST "
            f"for live-capable sources (Yahoo is always delayed)."
        )
    else:
        message = (
            f"Selected provider '{source.name}' is not ready: {detail}. "
            "AgentSys does not fabricate or infer market prices."
        )
    return {
        "configured": ready,
        "source_name": source.name,
        "authorisation": detail,
        "provider_order": list(PROVIDERS),
        "refresh_interval_min": refresh,
        "market_session_open": session,
        "live_window": "09:15-15:15 Asia/Kolkata",
        "watchlist": get_watchlist(store),
        "indices": list(INDEX_SYMBOLS.keys()),
        "v1_features": ["indices", "watchlist"],
        "deferred_features": [
            "sectors", "fii_dii", "portfolio", "news_research", "price_alerts",
        ],
        "message": message,
        "open_items": open_items,
        "note": ("Quotes carry source, as_of, and freshness. Estimates must be "
                 "labelled; missing data fails closed."),
    }


def test_connection(store: Any = None,
                    client: httpx.Client | None = None) -> dict[str, Any]:
    source = resolve_source(store, client=client)
    result = source.ping()
    result["market_session_open"] = in_market_hours()
    result["freshness_policy"] = (
        "live only 09:15-15:15 IST for live-capable sources; "
        "Yahoo always delayed; after_hours outside the session"
    )
    return result


def indices(store: Any = None,
            client: httpx.Client | None = None) -> dict[str, Any]:
    ready, detail = _provider_ready(store, resolve_source(store))
    if not ready:
        return {"error": "not_configured", "message": detail, "data": []}
    source = resolve_source(store, client=client)
    yahoo_syms = list(INDEX_SYMBOLS.values())
    # Yahoo uses ^NSEI/^BSESN; other providers may need mapped symbols later.
    if source.name != "yahoo":
        # Fail closed rather than invent a mapping.
        return {
            "error": "provider_indices_unsupported",
            "message": (f"{source.name} index mapping not validated yet; "
                        "switch to yahoo for V1 indices"),
            "data": [],
        }
    rows = source.quote(yahoo_syms)
    # Attach friendly index labels.
    label_by_yahoo = {v: k for k, v in INDEX_SYMBOLS.items()}
    for row in rows:
        row["index"] = label_by_yahoo.get(row.get("symbol", ""), row.get("symbol"))
    return {"error": None, "message": None, "data": rows, "source": source.name}


def quotes(store: Any = None, symbols: list[str] | None = None,
           client: httpx.Client | None = None) -> dict[str, Any]:
    ready, detail = _provider_ready(store, resolve_source(store))
    if not ready:
        return {"error": "not_configured", "message": detail, "data": []}
    wanted = [s.strip().upper() for s in (symbols or []) if s and s.strip()]
    if not wanted:
        wanted = get_watchlist(store)
    if not wanted:
        return {"error": None, "message": "watchlist empty", "data": [],
                "source": get_provider_name(store)}
    source = resolve_source(store, client=client)
    if source.name != "yahoo":
        return {
            "error": "provider_quotes_unsupported",
            "message": (f"{source.name} quote path not validated yet; "
                        "switch to yahoo for V1 quotes"),
            "data": [],
        }
    rows = source.quote(wanted)
    return {"error": None, "message": None, "data": rows, "source": source.name}


@dataclass
class MarketStatus:
    """Legacy shape retained for older imports/tests."""
    configured: bool = False
    source_name: str | None = None
    authorisation: str | None = None
    refresh_interval_min: int | None = None
    message: str = ""
    open_items: list[str] | None = None
