"""Phase 9 tests: unified router, usage metering, key facility, market scaffold.

Coverage (Need1 sections 4, 6, 7):
- Router: policy resolution, local-first default, manual override wins,
  budget gate, cloud target-share check (CLOUD-02/03, ROUTE-01).
- Metering: record -> month_usage with labelled estimates (CLOUD-03).
- Key facility: Credential Manager write/read/delete round-trip on a TEST
  credential only (never the real AgentSys-* targets), API validation,
  and the no-secret-echo guarantee (CLOUD-01, ADD-07).
- Market scaffold: refuses without a configured source; no fabricated
  data anywhere (Need1 section 4 hard rule).

No network: cloud adapters are never invoked; Ollama is not contacted.
"""

from __future__ import annotations

import os
import sys
import tempfile
import time
from pathlib import Path

import pytest

_BACKEND = Path(__file__).resolve().parent
sys.path.insert(0, str(_BACKEND))

_TMP = tempfile.mkdtemp(prefix="agentsys-phase9-")
os.environ.setdefault("AGENTSYS_DATA_ROOT", _TMP)
os.environ.setdefault("LOCALAPPDATA", _TMP)
os.environ.setdefault("AGENTSYS_API_TOKEN", "test-token")

from fastapi.testclient import TestClient  # noqa: E402

import main  # noqa: E402
import market  # noqa: E402
import router as router_mod  # noqa: E402
import store as store_mod  # noqa: E402


# -- fixtures ------------------------------------------------------------------

@pytest.fixture()
def client():
    with TestClient(main.app, headers={"X-AgentSys-Token": "test-token"}) as c:
        yield c


class FakeStore:
    """Minimal store surface for pure router tests."""

    def __init__(self) -> None:
        self.settings: dict[str, str] = {}
        self.switches: dict[str, bool] = {}
        self.events: list[dict] = []

    def get_setting(self, key, default=None):
        return self.settings.get(key, default)

    def list_switches(self):
        return [{"key": k, "enabled": v} for k, v in self.switches.items()]

    def record_usage_event(self, event):
        self.events.append(event)

    def month_usage(self, adapter=None):
        month_start = time.mktime(
            time.strptime(time.strftime("%Y-%m-01"), "%Y-%m-%d"))
        rows = [e for e in self.events if e["ts"] >= month_start
                and (adapter is None or e["adapter"] == adapter)]
        return {"requests": len(rows),
                "cloud_requests": sum(1 for e in rows if e["adapter"]),
                "cost_usd_estimate": round(
                    sum(e["cost_usd_estimate"] or 0 for e in rows), 6),
                "cost_is_estimate": True}


# -- cost estimation (explicit estimates only) ---------------------------------

def test_estimate_cost_uses_price_table():
    c = router_mod.estimate_cost_usd("openai", "gpt-4o-mini", 1_000_000, 1_000_000)
    assert c == pytest.approx(0.75)  # 0.15 + 0.60


def test_estimate_cost_unknown_model_uses_default():
    c = router_mod.estimate_cost_usd("openai", "not-a-model", 1_000_000, 0)
    assert c == pytest.approx(0.50)


def test_estimate_cost_zero_tokens_is_zero():
    assert router_mod.estimate_cost_usd("anthropic", "claude-sonnet-4", 0, 0) == 0.0


# -- router policy -------------------------------------------------------------

def test_policy_defaults_are_local_first():
    r = router_mod.ModelRouter(FakeStore())
    p = r.policy_from_settings()
    assert p.cloud_enabled is False
    assert p.cloud_target_pct == 0
    assert p.monthly_budget_usd == 0.0


def test_policy_reads_settings_and_switches():
    fs = FakeStore()
    fs.settings["cloud_target_pct"] = "25"
    fs.settings["cloud_monthly_budget_usd"] = "5.0"
    fs.switches["cloud_enabled"] = True
    p = router_mod.ModelRouter(fs).policy_from_settings()
    assert p.cloud_target_pct == 25 and p.monthly_budget_usd == 5.0
    assert p.cloud_enabled is True


def test_policy_clamps_out_of_range_values():
    fs = FakeStore()
    fs.settings["cloud_target_pct"] = "150"
    fs.settings["cloud_monthly_budget_usd"] = "-3"
    p = router_mod.ModelRouter(fs).policy_from_settings()
    assert p.cloud_target_pct == 100 and p.monthly_budget_usd == 0.0


# -- routing decisions (local-first default; override wins; budget gate) -------

def test_route_manual_local_wins():
    r = router_mod.ModelRouter(FakeStore())
    d = r.route(request_provider="local", request_model="phi4-mini:4b",
                adapters_configured={"openai": True})
    assert d.provider == "local" and d.allowed


def test_route_manual_cloud_override_wins_when_configured():
    r = router_mod.ModelRouter(FakeStore())
    d = r.route(request_provider="openai", request_model="gpt-4o-mini",
                adapters_configured={"openai": True})
    assert d.provider == "openai" and d.adapter == "openai" and d.allowed


def test_route_manual_cloud_unconfigured_falls_back_local():
    r = router_mod.ModelRouter(FakeStore())
    d = r.route(request_provider="openai", request_model="gpt-4o-mini",
                adapters_configured={"openai": False})
    assert d.provider == "local"


def test_route_budget_gate_blocks_manual_cloud():
    fs = FakeStore()
    fs.settings["cloud_monthly_budget_usd"] = "5.0"
    fs.events.append({"adapter": "openai", "cost_usd_estimate": 5.01,
                      "ts": time.time()})
    r = router_mod.ModelRouter(fs)
    d = r.route(request_provider="openai", request_model="gpt-4o-mini",
                adapters_configured={"openai": True})
    assert not d.allowed and "budget" in d.reason.lower()


def test_route_no_budget_means_no_gate():
    fs = FakeStore()
    fs.events.append({"adapter": "openai", "cost_usd_estimate": 999.0,
                      "ts": time.time()})
    r = router_mod.ModelRouter(fs)
    d = r.route(request_provider="openai", request_model="gpt-4o-mini",
                adapters_configured={"openai": True})
    assert d.allowed


def test_route_automatic_defaults_local_when_policy_off():
    r = router_mod.ModelRouter(FakeStore())
    d = r.route(request_provider=None, request_model=None,
                adapters_configured={"openai": True})
    assert d.provider == "local" and "local" in d.reason.lower()


def test_route_target_share_reached_stays_local():
    fs = FakeStore()
    fs.settings["cloud_target_pct"] = "25"
    fs.switches["cloud_enabled"] = True
    # 75/75 cloud requests = 100% >= 25% target -> stay local.
    fs.events.extend({"adapter": "openai", "cost_usd_estimate": 0.0,
                      "ts": time.time()} for _ in range(75))
    fs.events.extend({"adapter": None, "cost_usd_estimate": None,
                      "ts": time.time()} for _ in range(75))
    d = router_mod.ModelRouter(fs).route(
        request_provider=None, request_model=None,
        adapters_configured={"openai": True})
    assert d.provider == "local" and "target" in d.reason.lower()


def test_route_under_target_routes_cloud():
    fs = FakeStore()
    fs.settings["cloud_target_pct"] = "25"
    fs.switches["cloud_enabled"] = True
    fs.events.extend({"adapter": None, "cost_usd_estimate": None,
                      "ts": time.time()} for _ in range(10))
    d = router_mod.ModelRouter(fs).route(
        request_provider=None, request_model=None,
        adapters_configured={"openai": True})
    assert d.provider == "openai" and d.adapter == "openai" and d.allowed


# -- metering ------------------------------------------------------------------

def test_record_and_month_usage(tmp_path):
    os.environ["AGENTSYS_DATA_ROOT"] = str(tmp_path)
    os.environ["LOCALAPPDATA"] = str(tmp_path)
    s = store_mod.Store()
    try:
        r = router_mod.ModelRouter(s)
        r.record(conversation_id=None, provider="openai", model="gpt-4o-mini",
                 adapter="openai", prompt_tokens=1000, output_tokens=500)
        r.record(conversation_id=None, provider="local", model="phi4-mini:4b",
                 adapter=None, prompt_tokens=None, output_tokens=None)
        usage = r.month_usage()
        assert usage["requests"] == 2
        assert usage["cloud_requests"] == 1
        assert usage["cost_is_estimate"] is True
        # 1000 in * 0.15/1M + 500 out * 0.60/1M = 0.00045 USD (per-Mtok table).
        assert usage["cost_usd_estimate"] == pytest.approx(0.00045)
        per_adapter = r.month_usage("openai")
        assert per_adapter["requests"] == 1
    finally:
        s.close()


def test_month_usage_empty_is_zeroed(tmp_path):
    os.environ["AGENTSYS_DATA_ROOT"] = str(tmp_path)
    os.environ["LOCALAPPDATA"] = str(tmp_path)
    s = store_mod.Store()
    try:
        usage = router_mod.ModelRouter(s).month_usage()
        assert usage["requests"] == 0
        assert usage["cost_usd_estimate"] == 0.0
        assert usage["cost_is_estimate"] is True
    finally:
        s.close()


# -- key facility API ----------------------------------------------------------

def test_keys_endpoint_never_echoes_secrets(client):
    resp = client.get("/api/keys")
    assert resp.status_code == 200
    body = resp.json()
    targets = {t["adapter"]: t for t in body["targets"]}
    assert set(targets) == {"openai", "anthropic", "gemini"}
    for target in targets.values():
        assert isinstance(target["configured"], bool)
        assert "credential_target" in target  # target NAME only, never a key
    raw = resp.text
    assert "sk-" not in raw and "api_key" not in raw.replace("api_key\"", "")


def test_key_store_rejects_unknown_adapter(client):
    resp = client.post("/api/keys", json={"adapter": "deepseek",
                                          "api_key": "sk-abcdefghijkl"})
    assert resp.status_code == 422


def test_key_store_rejects_short_key(client):
    resp = client.post("/api/keys", json={"adapter": "openai", "api_key": "sk"})
    assert resp.status_code == 422


def test_key_delete_unknown_adapter_404(client):
    assert client.delete("/api/keys/nonsense").status_code == 404


def test_credential_manager_round_trip():
    """CredWriteW -> CredRead -> CredDelete on a TEST target only.

    Never touches the real AgentSys-OpenAI/Anthropic/Gemini credentials.
    """
    import ollama_client as oc
    target = "AgentSys-Test-RoundTrip"
    secret = "test-secret-not-a-real-key-0123456789"
    try:
        assert oc._credential_manager_write(target, secret) is True
        assert oc._credential_manager_read(target) == secret
        assert oc._credential_manager_delete(target) is True
        assert oc._credential_manager_read(target) is None
    finally:
        oc._credential_manager_delete(target)  # cleanup even on failure


def test_credential_manager_delete_missing_is_false():
    import ollama_client as oc
    assert oc._credential_manager_delete(
        "AgentSys-Test-NoSuchCredential-xyz") is False


# -- metering hook through the API --------------------------------------------

def test_meter_hook_records_usage_event(tmp_path, monkeypatch):
    os.environ["AGENTSYS_DATA_ROOT"] = str(tmp_path)
    os.environ["LOCALAPPDATA"] = str(tmp_path)

    class FakeAdapter:
        last_usage = {"prompt_tokens": 100, "output_tokens": 50}

    s = store_mod.Store()
    try:
        monkeypatch.setattr(main, "model_router", router_mod.ModelRouter(s))
        before = router_mod.ModelRouter(s).month_usage("openai")["requests"]
        main._meter_cloud_request("openai", FakeAdapter(), "gpt-4o-mini", None)
        after = router_mod.ModelRouter(s).month_usage("openai")["requests"]
        assert after == before + 1
    finally:
        s.close()


def test_meter_hook_swallows_adapter_without_usage():
    class BrokenAdapter:  # no last_usage at all
        pass

    # Must not raise into the chat path.
    main._meter_cloud_request("openai", BrokenAdapter(), "gpt-4o-mini", None)


# -- router policy API ---------------------------------------------------------

def test_router_status_defaults(client):
    resp = client.get("/api/router")
    assert resp.status_code == 200
    body = resp.json()
    assert body["policy"]["cloud_enabled"] is False
    assert body["policy"]["cloud_target_pct"] == 0
    assert body["usage"]["cost_is_estimate"] is True
    assert "estimate" in body["note"].lower()


def test_router_policy_round_trip(client):
    resp = client.post("/api/router/policy", json={
        "cloud_enabled": True, "cloud_target_pct": 25,
        "cloud_monthly_budget_usd": 5.0})
    assert resp.status_code == 200
    body = resp.json()
    assert body["policy"]["cloud_enabled"] is True
    assert body["policy"]["cloud_target_pct"] == 25
    assert body["policy"]["monthly_budget_usd"] == 5.0

    # Restored to defaults so other tests / the app see the OFF default.
    client.post("/api/router/policy", json={
        "cloud_enabled": False, "cloud_target_pct": 0,
        "cloud_monthly_budget_usd": 0.0})


def test_router_policy_validates_ranges(client):
    assert client.post("/api/router/policy",
                       json={"cloud_target_pct": 101}).status_code == 422
    assert client.post("/api/router/policy",
                       json={"cloud_monthly_budget_usd": -1}).status_code == 422


# -- market V1: Yahoo default, fail closed for Bharat/NSE, no fabrication ------

def test_market_status_yahoo_default_configured(client):
    resp = client.get("/api/markets/status")
    assert resp.status_code == 200
    body = resp.json()
    assert body["configured"] is True
    assert body["source_name"] == "yahoo"
    assert body["provider_order"] == ["yahoo", "bharat", "nse"]
    assert "indices" in body["v1_features"]
    assert "watchlist" in body["v1_features"]
    assert body["open_items"]


def test_market_quotes_empty_watchlist_ok(client):
    resp = client.get("/api/markets/quotes")
    assert resp.status_code == 200
    body = resp.json()
    assert body["data"] == []


def test_market_bharat_fail_closed(client):
    assert client.post("/api/markets/config",
                       json={"provider": "bharat"}).status_code == 200
    st = client.get("/api/markets/status").json()
    assert st["configured"] is False
    assert client.get("/api/markets/indices").status_code == 409
    client.post("/api/markets/config", json={"provider": "yahoo"})


def test_market_watchlist_round_trip(client):
    assert client.post("/api/markets/watchlist",
                       json={"symbol": "tcs.ns"}).json()["symbols"] == ["TCS.NS"]
    assert client.get("/api/markets/watchlist").json()["symbols"] == ["TCS.NS"]
    assert client.delete("/api/markets/watchlist/TCS.NS").json()["symbols"] == []


def test_market_freshness_yahoo_never_live():
    from datetime import datetime
    from zoneinfo import ZoneInfo
    ist = ZoneInfo("Asia/Kolkata")
    midday = datetime(2026, 11, 16, 12, 0, tzinfo=ist)  # Monday
    assert market.classify_freshness("yahoo", False, midday) == "delayed"
    evening = datetime(2026, 11, 16, 18, 0, tzinfo=ist)
    assert market.classify_freshness("yahoo", False, evening) == "after_hours"
    assert market.classify_freshness("bharat", True, midday) == "live"


def test_market_yahoo_indices_use_http_not_literals():
    """Quotes must come from the provider response, never hard-coded levels."""
    class FakeResp:
        def raise_for_status(self):
            return None

        def json(self):
            return {"chart": {"result": [
                {"symbol": "^NSEI", "meta": {"symbol": "^NSEI", "shortName": "NIFTY 50",
                 "regularMarketPrice": 123.0, "regularMarketTime": 1700000000,
                 "currency": "INR"}},
                {"symbol": "^BSESN", "meta": {"symbol": "^BSESN", "shortName": "SENSEX",
                 "regularMarketPrice": 456.0, "regularMarketTime": 1700000000,
                 "currency": "INR"}},
            ]}}

    class FakeClient:
        def get(self, *a, **k):
            return FakeResp()

        def close(self):
            return None

    rows = market.YahooFinanceSource(client=FakeClient()).quote(["^NSEI", "^BSESN"])
    assert rows[0]["last"] == 123.0 and rows[1]["last"] == 456.0
    assert rows[0]["source"] == "yahoo"
    assert rows[0]["freshness"] in {"delayed", "after_hours"}


def test_market_module_has_no_synthetic_price_data():
    """Static guard: no hard-coded index levels or price literals."""
    source = Path(market.__file__).read_text(encoding="utf-8")
    forbidden = ["nifty = ", "sensex = ", '"_price_x":', "'price':",
                 '"last_price"', "24500", "81000"]
    for needle in forbidden:
        assert needle not in source, f"possible fabricated data: {needle}"