"""Real order book — limit + market matching, real cash/position validation.

This is where "agents lose real money" mechanically happens.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Literal, Optional

log = logging.getLogger(__name__)


@dataclass
class Order:
    order_id: str
    agent_id: str
    side: Literal["buy", "sell"]
    order_type: Literal["limit", "market"]
    size_oz: float
    limit_price: Optional[float]
    tick: int


@dataclass
class Trade:
    trade_id: str
    buyer_id: str
    seller_id: str
    price: float
    size_oz: float
    tick: int


class OrderBook:
    def __init__(self, initial_price: float = 3245.0):
        self.bids: list[Order] = []   # sorted desc by limit_price
        self.asks: list[Order] = []   # sorted asc by limit_price
        self.last_price: float = initial_price
        self.trades: list[Trade] = []
        self._next_order_id = 1
        self._next_trade_id = 1

    # ─── Inspection ───────────────────────────────────────────────
    def best_bid(self) -> Optional[float]:
        return self.bids[0].limit_price if self.bids else None

    def best_ask(self) -> Optional[float]:
        return self.asks[0].limit_price if self.asks else None

    def mid_price(self) -> float:
        b, a = self.best_bid(), self.best_ask()
        if b is not None and a is not None:
            return (b + a) / 2
        if b is not None:
            return b
        if a is not None:
            return a
        return self.last_price

    def depth(self) -> tuple[int, int]:
        return (len(self.bids), len(self.asks))

    # ─── Order management ──────────────────────────────────────────
    def cancel_orders_by_agent(self, agent_id: str) -> int:
        before = len(self.bids) + len(self.asks)
        self.bids = [o for o in self.bids if o.agent_id != agent_id]
        self.asks = [o for o in self.asks if o.agent_id != agent_id]
        return before - len(self.bids) - len(self.asks)

    def submit(
        self,
        side: Literal["buy", "sell"],
        agent_id: str,
        agent_state,                 # agents.state.AgentState
        size_oz: float,
        order_type: Literal["limit", "market"] = "market",
        limit_price: Optional[float] = None,
        tick: int = 0,
    ) -> tuple[list[Trade], str]:
        """Validate, match, apply state changes. Returns (trades, reason)."""
        if size_oz <= 0:
            return [], "size_le_0"

        # Resource sizing: clamp to what the agent can actually do
        if side == "buy":
            ref = limit_price if (order_type == "limit" and limit_price) else self.last_price
            max_affordable = (agent_state.cash_usd * 0.99) / ref if ref > 0 else 0
            if size_oz > max_affordable:
                size_oz = max_affordable
            if size_oz <= 0:
                return [], "insufficient_cash"
        else:
            if size_oz > agent_state.position_oz:
                size_oz = agent_state.position_oz
            if size_oz <= 0:
                return [], "no_position"

        order = Order(
            order_id=f"O{self._next_order_id}",
            agent_id=agent_id,
            side=side,
            order_type=order_type,
            size_oz=size_oz,
            limit_price=limit_price,
            tick=tick,
        )
        self._next_order_id += 1

        if order_type == "market":
            trades = self._match_market(order, tick)
        else:
            trades = self._match_limit_then_rest(order, tick)
        return trades, "ok"

    # ─── Matching internals ────────────────────────────────────────
    def _match_market(self, order: Order, tick: int) -> list[Trade]:
        """Market order: walk the opposite book until filled. If empty book, drift price."""
        filled: list[Trade] = []
        remaining = order.size_oz

        if order.side == "buy":
            skipped: list[Order] = []
            while remaining > 0 and self.asks:
                best = self.asks[0]
                if best.agent_id == order.agent_id:
                    # Skip own ask — would be a self-trade. Defer it then restore.
                    skipped.append(self.asks.pop(0))
                    continue
                fill = min(remaining, best.size_oz)
                self._record_trade(filled, buyer=order.agent_id, seller=best.agent_id, price=best.limit_price, size=fill, tick=tick)
                self.last_price = best.limit_price
                remaining -= fill
                best.size_oz -= fill
                if best.size_oz <= 1e-6:
                    self.asks.pop(0)
            # Restore skipped own-orders to the book
            for s in skipped:
                self.asks.append(s)
            self.asks.sort(key=lambda o: o.limit_price)
            if remaining > 0:
                impact_bp = min(50.0, remaining * 0.5)
                self.last_price *= (1 + impact_bp / 10000)
                log.debug("buy market unfilled %s oz → price drift +%.2fbp", remaining, impact_bp)
        else:
            skipped = []
            while remaining > 0 and self.bids:
                best = self.bids[0]
                if best.agent_id == order.agent_id:
                    skipped.append(self.bids.pop(0))
                    continue
                fill = min(remaining, best.size_oz)
                self._record_trade(filled, buyer=best.agent_id, seller=order.agent_id, price=best.limit_price, size=fill, tick=tick)
                self.last_price = best.limit_price
                remaining -= fill
                best.size_oz -= fill
                if best.size_oz <= 1e-6:
                    self.bids.pop(0)
            for s in skipped:
                self.bids.append(s)
            self.bids.sort(key=lambda o: o.limit_price, reverse=True)
            if remaining > 0:
                impact_bp = min(50.0, remaining * 0.5)
                self.last_price *= (1 - impact_bp / 10000)
                log.debug("sell market unfilled %s oz → price drift -%.2fbp", remaining, impact_bp)

        return filled

    def _match_limit_then_rest(self, order: Order, tick: int) -> list[Trade]:
        """Limit order: match what crosses, rest remainder on the book."""
        filled: list[Trade] = []

        if order.side == "buy":
            skipped: list[Order] = []
            while order.size_oz > 0 and self.asks and self.asks[0].limit_price <= order.limit_price:
                best = self.asks[0]
                if best.agent_id == order.agent_id:
                    skipped.append(self.asks.pop(0))
                    continue
                fill = min(order.size_oz, best.size_oz)
                self._record_trade(filled, buyer=order.agent_id, seller=best.agent_id, price=best.limit_price, size=fill, tick=tick)
                self.last_price = best.limit_price
                order.size_oz -= fill
                best.size_oz -= fill
                if best.size_oz <= 1e-6:
                    self.asks.pop(0)
            for s in skipped:
                self.asks.append(s)
            self.asks.sort(key=lambda o: o.limit_price)
            if order.size_oz > 1e-6:
                self.bids.append(order)
                self.bids.sort(key=lambda o: o.limit_price, reverse=True)
        else:
            skipped = []
            while order.size_oz > 0 and self.bids and self.bids[0].limit_price >= order.limit_price:
                best = self.bids[0]
                if best.agent_id == order.agent_id:
                    skipped.append(self.bids.pop(0))
                    continue
                fill = min(order.size_oz, best.size_oz)
                self._record_trade(filled, buyer=best.agent_id, seller=order.agent_id, price=best.limit_price, size=fill, tick=tick)
                self.last_price = best.limit_price
                order.size_oz -= fill
                best.size_oz -= fill
                if best.size_oz <= 1e-6:
                    self.bids.pop(0)
            for s in skipped:
                self.bids.append(s)
            self.bids.sort(key=lambda o: o.limit_price, reverse=True)
            if order.size_oz > 1e-6:
                self.asks.append(order)
                self.asks.sort(key=lambda o: o.limit_price)

        return filled

    def _record_trade(self, filled: list[Trade], *, buyer: str, seller: str, price: float, size: float, tick: int):
        tr = Trade(
            trade_id=f"T{self._next_trade_id}",
            buyer_id=buyer, seller_id=seller, price=price, size_oz=size, tick=tick,
        )
        self._next_trade_id += 1
        filled.append(tr)
        self.trades.append(tr)

    # ─── Settlement: apply trades to agent states ──────────────────
    def settle(self, trades: list[Trade], states: dict) -> None:
        """Apply trade effects on cash & position for both sides."""
        for t in trades:
            buyer = states.get(t.buyer_id)
            seller = states.get(t.seller_id)
            if buyer:
                buyer.buy(t.size_oz, t.price)
            if seller:
                seller.sell(t.size_oz, t.price)
