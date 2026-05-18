"""Real-time gold price feed via yfinance.

Polls XAU/USD (or GC=F futures) at configurable cadence; caches latest.
"""
from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass
from datetime import datetime, timezone

import yfinance as yf

log = logging.getLogger(__name__)


@dataclass
class PriceTick:
    price: float
    timestamp: datetime
    source: str


class PriceFeed:
    def __init__(self, ticker: str = "GC=F", refresh_seconds: int = 60):
        self.ticker = ticker
        self.refresh_seconds = refresh_seconds
        self.latest: PriceTick | None = None
        self._last_fetch_ts: float = 0.0

    def fetch_sync(self) -> PriceTick | None:
        """yfinance is sync; we offload to a thread."""
        try:
            t = yf.Ticker(self.ticker)
            # fast_info is much faster than .history
            info = getattr(t, "fast_info", None)
            price = None
            if info is not None:
                price = getattr(info, "last_price", None) or info.get("lastPrice") if isinstance(info, dict) else None
            if price is None:
                # Fallback: most recent 1-min bar
                hist = t.history(period="1d", interval="1m")
                if not hist.empty:
                    price = float(hist["Close"].iloc[-1])
            if price is None:
                return None
            return PriceTick(
                price=float(price),
                timestamp=datetime.now(timezone.utc),
                source=self.ticker,
            )
        except Exception as e:
            log.warning("price_feed fetch failed: %s", e)
            return None

    async def get_latest(self, force: bool = False) -> PriceTick | None:
        """Return latest price, refreshing from yfinance if cache stale."""
        now = time.time()
        if not force and self.latest is not None and (now - self._last_fetch_ts) < self.refresh_seconds:
            return self.latest
        tick = await asyncio.to_thread(self.fetch_sync)
        if tick is not None:
            self.latest = tick
            self._last_fetch_ts = now
        return self.latest
