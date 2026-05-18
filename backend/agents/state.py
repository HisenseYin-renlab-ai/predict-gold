"""Per-agent runtime state: real money, real positions, real P&L.

Critical: this is where "agents lose real money when they make bad calls" happens.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class AgentState:
    agent_id: str
    cash_usd: float
    position_oz: float = 0.0
    avg_cost_per_oz: float = 0.0
    realized_pnl: float = 0.0
    sentiment: float = 0.0
    last_decision_tick: int = -999
    last_speak_tick: int = -999
    decision_count: int = 0
    trades_count: int = 0
    initial_capital_usd: float = 0.0   # set at startup, used for total return

    def total_value(self, current_price: float) -> float:
        return self.cash_usd + self.position_oz * current_price

    def unrealized_pnl(self, current_price: float) -> float:
        if self.position_oz == 0:
            return 0.0
        return self.position_oz * (current_price - self.avg_cost_per_oz)

    def total_return_pct(self, current_price: float) -> float:
        if self.initial_capital_usd <= 0:
            return 0.0
        return (self.total_value(current_price) - self.initial_capital_usd) / self.initial_capital_usd

    def buy(self, oz: float, price: float) -> tuple[bool, str]:
        """Execute buy. Returns (success, reason)."""
        if oz <= 0:
            return False, "size_le_0"
        cost = oz * price
        if cost > self.cash_usd + 1e-6:
            return False, "insufficient_cash"
        new_total = self.position_oz + oz
        if new_total > 0:
            self.avg_cost_per_oz = (
                self.position_oz * self.avg_cost_per_oz + oz * price
            ) / new_total
        self.position_oz = new_total
        self.cash_usd -= cost
        self.trades_count += 1
        return True, "ok"

    def sell(self, oz: float, price: float) -> tuple[bool, str]:
        """Execute sell. Returns (success, reason). Realizes P&L."""
        if oz <= 0:
            return False, "size_le_0"
        if oz > self.position_oz + 1e-6:
            return False, "insufficient_position"
        proceeds = oz * price
        self.realized_pnl += oz * (price - self.avg_cost_per_oz)
        self.position_oz -= oz
        if self.position_oz <= 1e-6:
            self.position_oz = 0.0
            self.avg_cost_per_oz = 0.0
        self.cash_usd += proceeds
        self.trades_count += 1
        return True, "ok"

    def summary(self, current_price: float) -> str:
        return (
            f"cash=${self.cash_usd:,.0f}  oz={self.position_oz:.2f}  "
            f"@avg=${self.avg_cost_per_oz:,.2f}  upl=${self.unrealized_pnl(current_price):+,.0f}  "
            f"realPL=${self.realized_pnl:+,.0f}  total=${self.total_value(current_price):,.0f}  "
            f"({self.total_return_pct(current_price)*100:+.2f}%)"
        )
