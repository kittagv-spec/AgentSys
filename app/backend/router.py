"""Unified model routing (Need1 sections 6-7 / CLOUD-02/03, ROUTE-01/02).

Design rules (per ADR-009 and Need1):
- Local Ollama is the DEFAULT for ordinary work (CLOUD-05).
- Cloud is used only when: an adapter is configured AND the configured cloud
  target percentage allows it AND the monthly budget has remaining room AND
  (for chat/agent content) the existing one-time payload approval is granted.
- Manual override always wins (explicit user choice beats policy targets).
- Every routed request is metered (provider, model, tokens, cost estimate).
  Cost numbers are ESTIMATES from an approximate price table and are labelled
  as estimates everywhere they surface (PRINC-04).
- Percentages are targets, not guarantees (documented behaviour).
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4

# Approximate USD per 1M tokens (input, output) - ESTIMATES only, refreshed by
# hand. Providers bill differently (caching, tiers); never present as exact.
PRICE_TABLE_USD_PER_MTOK: dict[str, dict[str, tuple[float, float]]] = {
    "openai": {"gpt-4o-mini": (0.15, 0.60), "gpt-4o": (2.50, 10.00),
               "gpt-5-mini": (0.25, 2.00), "default": (0.50, 1.50)},
    "anthropic": {"claude-sonnet-4": (3.00, 15.00), "claude-haiku-4": (0.80, 4.00),
                  "default": (3.00, 15.00)},
    "gemini": {"gemini-2.0-flash": (0.10, 0.40), "gemini-2.5-flash": (0.30, 2.50),
               "default": (0.15, 1.00)},
}


@dataclass
class RouteDecision:
    provider: str            # "local" or an adapter name ("openai", ...)
    model: str
    reason: str              # human-readable, surfaced to the UI (PRINC-02)
    allowed: bool            # False = cloud requested but policy/budget denies
    adapter: str | None = None


@dataclass
class RoutingPolicy:
    cloud_target_pct: int = 0        # 0 = local-first, no automatic cloud
    monthly_budget_usd: float = 0.0  # 0 = no budget gate
    cloud_enabled: bool = False      # master cloud switch (default OFF)


def estimate_cost_usd(adapter: str, model: str,
                      prompt_tokens: int, output_tokens: int) -> float:
    table = PRICE_TABLE_USD_PER_MTOK.get(adapter, PRICE_TABLE_USD_PER_MTOK["openai"])
    pin, pout = table.get(model, table["default"])
    return round((prompt_tokens * pin + output_tokens * pout) / 1_000_000, 6)


class ModelRouter:
    """Policy router over the configured providers. Storage-backed metering."""

    def __init__(self, store: Any) -> None:
        self.store = store  # Store (usage_events) - duck-typed for tests

    # -- policy -----------------------------------------------------------
    def policy_from_settings(self) -> RoutingPolicy:
        def _int(name: str, default: int) -> int:
            raw = self.store.get_setting(name)
            try:
                return int(raw) if raw not in (None, "") else default
            except (TypeError, ValueError):
                return default

        def _float(name: str, default: float) -> float:
            raw = self.store.get_setting(name)
            try:
                return float(raw) if raw not in (None, "") else default
            except (TypeError, ValueError):
                return default

        switches = {s.get("key"): bool(s.get("enabled")) for s in self.store.list_switches()}
        return RoutingPolicy(
            cloud_target_pct=max(0, min(100, _int("cloud_target_pct", 0))),
            monthly_budget_usd=max(0.0, _float("cloud_monthly_budget_usd", 0.0)),
            cloud_enabled=bool(switches.get("cloud_enabled", False)),
        )

    # -- metering ---------------------------------------------------------
    def record(self, *, conversation_id: str | None, provider: str, model: str,
               adapter: str | None, prompt_tokens: int | None,
               output_tokens: int | None) -> dict[str, Any]:
        cost = None
        if adapter and prompt_tokens is not None and output_tokens is not None:
            cost = estimate_cost_usd(adapter, model, prompt_tokens, output_tokens)
        event = {"id": uuid4().hex, "conversation_id": conversation_id,
                 "provider": provider, "model": model, "adapter": adapter,
                 "prompt_tokens": prompt_tokens, "output_tokens": output_tokens,
                 "cost_usd_estimate": cost, "ts": time.time()}
        self.store.record_usage_event(event)
        return event

    def month_usage(self, adapter: str | None = None) -> dict[str, Any]:
        """Month-to-date request count and cost estimate (explicit estimate)."""
        return self.store.month_usage(adapter)

    # -- routing ----------------------------------------------------------
    def route(self, *, request_provider: str | None, request_model: str | None,
              adapters_configured: dict[str, bool]) -> RouteDecision:
        """Resolve the provider for one request.

        request_provider/request_model: explicit user selection (manual
        override). adapters_configured: adapter name -> key present.
        """
        policy = self.policy_from_settings()
        if request_provider in ("local", "ollama", "", None) and request_model:
            return RouteDecision("local", request_model, "manual local selection",
                                 True)
        if (request_provider in adapters_configured
                and adapters_configured.get(request_provider) and request_model):
            # Manual override wins, but budget still applies (CLOUD-03).
            blocked = self._budget_exceeded(policy, request_provider)
            if blocked:
                return RouteDecision("local", request_model or "",
                                     "manual cloud selection blocked: monthly "
                                     "budget exhausted; falling back to local",
                                     False, request_provider)
            return RouteDecision(request_provider, request_model,
                                 "manual cloud selection", True, request_provider)

        # Automatic routing: local-first default.
        if request_model:
            return RouteDecision("local", request_model, "local-first default", True)
        if not policy.cloud_enabled or policy.cloud_target_pct == 0:
            return RouteDecision("local", "", "local-first default "
                                 "(cloud policy off or target 0%)", True)
        if not any(adapters_configured.values()):
            return RouteDecision("local", "", "no cloud adapter configured", True)
        # Target share check (targets, not guarantees - documented).
        usage = self.month_usage()
        total = usage.get("requests", 0)
        cloud_reqs = usage.get("cloud_requests", 0)
        if total > 0 and (cloud_reqs / total) * 100 >= policy.cloud_target_pct:
            return RouteDecision("local", "", "cloud target share reached; "
                                 "staying local", True)
        for adapter, configured in adapters_configured.items():
            if configured and not self._budget_exceeded(policy, adapter):
                return RouteDecision(adapter, "", f"cloud policy route "
                                     f"({policy.cloud_target_pct}% target)",
                                     True, adapter)
        return RouteDecision("local", "", "cloud blocked by budget; staying local",
                             True)

    def _budget_exceeded(self, policy: RoutingPolicy, adapter: str) -> bool:
        if policy.monthly_budget_usd <= 0:
            return False
        usage = self.month_usage(adapter)
        return usage.get("cost_usd_estimate", 0.0) >= policy.monthly_budget_usd
