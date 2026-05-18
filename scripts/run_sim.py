#!/usr/bin/env python3
"""End-to-end simulation run — 8 hero agents, real news, real price, N ticks.

Demonstrates the full loop: real-world inputs → 2000-agent-style decisions
(8 here in v0) → real wallets → order book → emergent sim price.

Run: .venv/bin/python3 scripts/run_sim.py [--ticks N]
"""
from __future__ import annotations

import argparse
import asyncio
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.sim import SimulationEngine  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
# tame httpx noise
logging.getLogger("httpx").setLevel(logging.WARNING)


def print_header(text: str) -> None:
    bar = "━" * 70
    print(f"\n{bar}\n  {text}\n{bar}")


def print_agent_table(engine: SimulationEngine, current_price: float) -> None:
    print(f"\n  {'agent':<28} {'cash':>12} {'oz':>8} {'avg':>10} {'upl':>10} {'realPL':>10} {'total':>12} {'return':>8}")
    print(f"  {'-'*28} {'-'*12} {'-'*8} {'-'*10} {'-'*10} {'-'*10} {'-'*12} {'-'*8}")
    for a in engine.agents:
        s = engine.states[a.id]
        upl = s.unrealized_pnl(current_price)
        total = s.total_value(current_price)
        ret_pct = s.total_return_pct(current_price) * 100
        print(
            f"  {a.name[:28]:<28} "
            f"${s.cash_usd:>11,.0f} "
            f"{s.position_oz:>8.1f} "
            f"${s.avg_cost_per_oz:>9,.0f} "
            f"${upl:>+9,.0f} "
            f"${s.realized_pnl:>+9,.0f} "
            f"${total:>11,.0f} "
            f"{ret_pct:>+7.2f}%"
        )


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ticks", type=int, default=5)
    ap.add_argument("--initial-price", type=float, default=3245.0)
    args = ap.parse_args()

    print_header("🥇 AUREUM Gold Market Digital Twin — v0 Run")
    engine = SimulationEngine(initial_price=args.initial_price)
    await engine.setup()    # sync sim price to real

    print(f"\n  Agents: {len(engine.agents)}  ·  Provider: {engine.llm.name}  ·  Ticks: {args.ticks}")
    print(f"  Initial sim price: ${engine.book.last_price:,.2f}")
    print(f"  Peer edges: {sum(len(v) for v in engine.social.follows.values())}  ·  Clusters: {len(engine.social.clusters)}")

    print_header("Starting state (agents)")
    print_agent_table(engine, engine.book.last_price)

    for i in range(args.ticks):
        rec = await engine.run_tick()
        print_header(f"Tick {rec.tick}  ·  real=${rec.real_price or 0:,.2f}  sim=${rec.sim_price:,.2f}  news={rec.news_count}  triggered={rec.triggered_count}  trades={rec.trades_count}")

        if rec.decisions:
            print("\n  ▼ Decisions this tick:\n")
            for d in rec.decisions:
                agent_name = next((a.name for a in engine.agents if a.id == d.agent_id), d.agent_id)
                act_emoji = {"buy": "🟢", "sell": "🔴", "hold": "⚪", "speak": "💬"}.get(d.action, "?")
                print(f"   {act_emoji} {agent_name:<28} {d.action.upper():<6} ", end="")
                if d.action in ("buy", "sell"):
                    print(f"{d.size_oz:>6.2f} oz  ({d.order_type})", end="")
                elif d.action == "speak":
                    txt = d.speak_text.replace("\n", " ")[:80]
                    print(f' "{txt}"', end="")
                print()
                if d.reasoning:
                    print(f"      💭 {d.reasoning[:140]}")

        if rec.trades:
            print("\n  ▼ Trades:")
            for t in rec.trades[-8:]:
                print(f"      {t.buyer_id[:20]} ← {t.seller_id[:20]}   {t.size_oz:.2f} oz @ ${t.price:,.2f}")
            if len(rec.trades) > 8:
                print(f"      ... +{len(rec.trades)-8} more")

    print_header("Final state")
    print_agent_table(engine, engine.sim_price)

    # Summary
    print()
    real_changes = [r.real_price for r in engine.tick_records if r.real_price]
    print(f"  📊 Real price:  {real_changes[0]:.2f} → {real_changes[-1]:.2f}  (Δ {(real_changes[-1]-real_changes[0])/real_changes[0]*100:+.2f}%)" if real_changes else "")
    sim_prices = [r.sim_price for r in engine.tick_records]
    if sim_prices:
        first_sim = args.initial_price
        last_sim = sim_prices[-1]
        print(f"  📊 Sim price:   {first_sim:.2f} → {last_sim:.2f}  (Δ {(last_sim-first_sim)/first_sim*100:+.2f}%)")
    total_trades = sum(len(r.trades) for r in engine.tick_records)
    print(f"  📊 Total trades: {total_trades}")

    await engine.aclose()


if __name__ == "__main__":
    asyncio.run(main())
