"""India-market workspace scaffold (Need1 section 4 / MKT-01..05).

HARD RULE (Need1): "Use reliable market-data sources; do not fabricate or
infer prices." Until a data source is configured - an official NSE interface
or an NSE-authorised vendor - this module reports NOT CONFIGURED and never
returns synthetic, cached-as-live, or inferred prices.

The provider abstraction below is the seam for a real adapter once the user
decides the source (licensing implications are a recorded open decision).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


class MarketDataSource(Protocol):
    """A real market-data provider adapter (NSE/vendor). Not implemented yet."""

    name: str

    def quote(self, symbols: list[str]) -> list[dict[str, Any]]: ...
    def indices(self) -> list[dict[str, Any]]: ...
    def market_activity(self) -> dict[str, Any]: ...


@dataclass
class MarketStatus:
    configured: bool = False
    source_name: str | None = None
    authorisation: str | None = None   # e.g. "official NSE interface" / vendor
    refresh_interval_min: int | None = None
    message: str = ("No market-data source is configured. AgentSys does not "
                    "fabricate or infer market prices (Need1 section 4). "
                    "Configure an official NSE interface or an NSE-authorised "
                    "vendor in Settings to enable this workspace.")
    open_items: list[str] = field(default_factory=lambda: [
        "Choose the data source: official NSE interface vs NSE-authorised vendor "
        "(licensing/subscription implications - recorded open decision)",
        "Configure provider credentials and connectivity test",
        "Set refresh interval and market-hours policy (Asia/Kolkata)",
    ])


def status() -> dict[str, Any]:
    """Current market-workspace status. Honest absence, never synthetic data."""
    return {
        "configured": False,
        "source_name": None,
        "authorisation": None,
        "refresh_interval_min": None,
        "message": MarketStatus().message,
        "open_items": MarketStatus().open_items,
        "note": "Any future data must carry source, timestamp, and "
                "live/delayed/stale status; estimates must be labelled.",
    }


def quotes() -> dict[str, Any]:
    """Refuse to serve quotes without a configured source (fail closed)."""
    return {"error": "not_configured",
            "message": MarketStatus().message,
            "data": []}
