from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Optional

import httpx


@dataclass
class MarketSnapshot:
    price: float
    daily_return: float
    source: str
    asof_epoch: float


class LiveMarketDataProvider:
    def __init__(self, ttl_seconds: int = 45, timeout_seconds: float = 2.5) -> None:
        self.ttl_seconds = ttl_seconds
        self.timeout_seconds = timeout_seconds
        self._cache: dict[str, MarketSnapshot] = {}

    def _fetch_yahoo_chart(self, symbol: str) -> Optional[MarketSnapshot]:
        # Yahoo chart endpoint is keyless and returns recent close history.
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
        params = {
            "interval": "1d",
            "range": "5d",
            "includePrePost": "false",
            "events": "div,splits",
        }
        with httpx.Client(timeout=self.timeout_seconds) as client:
            response = client.get(url, params=params)
            response.raise_for_status()
            payload = response.json()

        results = payload.get("chart", {}).get("result", [])
        if not results:
            return None
        close_series = results[0].get("indicators", {}).get("quote", [{}])[0].get("close", [])
        closes = [float(value) for value in close_series if value is not None]
        if len(closes) < 2:
            return None

        previous_close = closes[-2]
        latest_close = closes[-1]
        if previous_close <= 0:
            return None

        return MarketSnapshot(
            price=latest_close,
            daily_return=(latest_close - previous_close) / previous_close,
            source="yahoo",
            asof_epoch=time.time(),
        )

    def get_snapshot(self, symbol: str) -> Optional[MarketSnapshot]:
        key = symbol.strip().upper()
        now = time.time()
        cached = self._cache.get(key)
        if cached and now - cached.asof_epoch <= self.ttl_seconds:
            return cached

        try:
            snapshot = self._fetch_yahoo_chart(key)
        except Exception:
            snapshot = None

        if snapshot:
            self._cache[key] = snapshot
            return snapshot

        return cached
