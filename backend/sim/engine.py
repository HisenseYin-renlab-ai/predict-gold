"""Main simulation engine — orchestrates all 6 mechanisms each tick.

Per tick:
  1. Refresh real gold price (yfinance, cached)
  2. Poll real news → route to channel subscribers' inboxes (M2)
  3. Run market-maker auto-quote (NO LLM for MMs)
  4. Check reflexivity from sim price history (M5) → emit synthetic news
  5. Compute cluster digests if interval reached (M4) → push to members
  6. Check decision triggers per non-MM agent
  7. Run LLM decisions concurrently
  8. Apply decisions → orders → trades → settle wallets
  9. Fan-out speech / large trades to followers' inboxes (M3 peer action)
  10. Update sim price; record tick state
"""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Optional

from ..agents import (
    Agent,
    AgentState,
    EventType,
    HERO_AGENTS,
    Inbox,
    InboxEvent,
    SocialGraph,
    build_v0_social_graph,
    compute_cluster_digest,
)
from ..agents.decision import Decision, decide, should_decide
from ..agents.loader import load_all_generated, persona_count_on_disk
from ..agents.social_full import build_full_social_graph
from ..config import settings
from ..llm import LLMProvider, ModelTier, build_provider
from ..market import OrderBook, PriceFeed, ReflexivityMonitor, Trade
from ..news import NewsFetcher, NewsItem

log = logging.getLogger(__name__)


@dataclass
class TickRecord:
    tick: int
    real_price: Optional[float]
    sim_price: float
    news_count: int
    triggered_count: int
    trades_count: int
    reflexivity_triggered: bool = False
    decisions: list[Decision] = field(default_factory=list)
    trades: list[Trade] = field(default_factory=list)


class SimulationEngine:
    def __init__(
        self,
        agents: Optional[list[Agent]] = None,
        initial_price: float = 3245.0,
        cluster_digest_every_n_ticks: int = 3,
        load_generated_roster: bool = True,
    ):
        if agents is not None:
            self.agents: list[Agent] = agents
        elif load_generated_roster:
            generated = load_all_generated(reserved_ids={a.id for a in HERO_AGENTS})
            counts_on_disk = persona_count_on_disk()
            total_on_disk = sum(counts_on_disk.values())
            log.info(
                "roster: %d heroes + %d generated (%d cached on disk) = %d agents",
                len(HERO_AGENTS), len(generated), total_on_disk, len(HERO_AGENTS) + len(generated),
            )
            self.agents = list(HERO_AGENTS) + generated
        else:
            self.agents = list(HERO_AGENTS)
        unique_agent_ids = {a.id for a in self.agents}
        if len(unique_agent_ids) != len(self.agents):
            raise RuntimeError(
                f"duplicate agent ids in roster: {len(self.agents)} agents but {len(unique_agent_ids)} unique ids"
            )
        self.tick_num: int = 0
        self.initial_price = initial_price

        # State + inbox per agent.
        # Stagger initial decision triggers so we don't fire 2000 LLM calls on tick 1.
        import random as _r
        _r0 = _r.Random(7)
        self.states: dict[str, AgentState] = {}
        for a in self.agents:
            s = AgentState(
                agent_id=a.id,
                cash_usd=a.initial_capital_usd,
                initial_capital_usd=a.initial_capital_usd,
            )
            # Spread last_decision_tick across [-thinking_interval, 0] so triggers stagger
            s.last_decision_tick = -_r0.randint(0, a.thinking_interval_min)
            self.states[a.id] = s
        self.inboxes: dict[str, Inbox] = {a.id: Inbox(a.id) for a in self.agents}
        # Last action tag per agent — drives cluster digest
        self.recent_actions: dict[str, str] = {a.id: "hold" for a in self.agents}

        # Channel subscribers
        self.channel_subscribers: dict[str, list[str]] = {}
        for a in self.agents:
            for ch in a.subscribed_channels:
                self.channel_subscribers.setdefault(ch, []).append(a.id)

        # Infrastructure
        self.llm: LLMProvider = build_provider()
        self.price_feed = PriceFeed(ticker=settings.yfinance_ticker)
        self.news_fetcher = NewsFetcher()
        self.book = OrderBook(initial_price=initial_price)
        self.sim_price = initial_price
        self.reflexivity = ReflexivityMonitor()
        # Use full graph generator for large rosters; v0 hand-wired for small heroes-only
        if len(self.agents) > 50:
            self.social = build_full_social_graph(self.agents)
        else:
            self.social = build_v0_social_graph(self.agents)
        self.cluster_digest_every_n = cluster_digest_every_n_ticks

        # History
        self.tick_records: list[TickRecord] = []
        self.real_price_history: list[Optional[float]] = []
        self.sim_price_history: list[float] = [initial_price]
        # Recent real news (for UI ticker) — capped most-recent
        self.recent_news_items: list[NewsItem] = []

        # Seed market makers with starting inventory so they have both sides
        for a in self.agents:
            if a.market_maker:
                cost = 5000 * initial_price
                if self.states[a.id].cash_usd >= cost:
                    self.states[a.id].buy(5000, initial_price)

    # ─────────────────────────────────────────────────────────────
    # Async setup — sync sim_price to real on startup
    # ─────────────────────────────────────────────────────────────
    async def setup(self) -> None:
        tick = await self.price_feed.get_latest(force=True)
        if tick is not None:
            log.info("setup: syncing sim price %.2f → real %.2f", self.sim_price, tick.price)
            self.sim_price = tick.price
            self.book.last_price = tick.price
            self.sim_price_history = [tick.price]
            # Repost MM seed inventory at new price (no-op cash adjustment)
            # (we don't re-buy; inventory cost basis stays old, that's fine for sim)

    # ─────────────────────────────────────────────────────────────
    # News routing (M2)
    # ─────────────────────────────────────────────────────────────
    def _route_news_to_inboxes(self, news: list[NewsItem]) -> int:
        # Track for UI display (most recent 50)
        if news:
            self.recent_news_items.extend(news)
            self.recent_news_items = self.recent_news_items[-50:]
        delivered = 0
        for item in news:
            subs = self.channel_subscribers.get(item.channel_id, [])
            if not subs:
                continue
            importance = self._compute_importance(item)
            ev = InboxEvent(
                type=EventType.NEWS,
                tick=self.tick_num,
                importance=importance,
                title=item.title,
                payload={
                    "channel": item.channel_id,
                    "source": item.source_id,
                    "summary": item.summary,
                    "url": item.url,
                },
            )
            for sid in subs:
                self.inboxes[sid].push(ev)
                delivered += 1
        return delivered

    @staticmethod
    def _compute_importance(item: NewsItem) -> float:
        title = (item.title or "").lower()
        critical = ("fed", "fomc", "cpi", "powell", "inflation", "war", "ukraine", "iran", "rate cut", "rate hike")
        high = ("yield", "treasury", "dollar", "dxy", "gold", "central bank", "金价", "ecb", "boj")
        score = 0.35
        if any(k in title for k in critical):
            score = 0.85
        elif any(k in title for k in high):
            score = 0.60
        if item.channel_id == "RD-GOLD":
            score = min(score, 0.45)
        return score

    # ─────────────────────────────────────────────────────────────
    # Reflexivity (M5)
    # ─────────────────────────────────────────────────────────────
    def _check_reflexivity_and_emit(self) -> bool:
        ev = self.reflexivity.check(self.sim_price_history, self.tick_num)
        if ev is None:
            return False
        # Distribute synthetic news event to subscribers of the listed channels
        for channel_id in ev.suggested_channels:
            subs = self.channel_subscribers.get(channel_id, [])
            for sid in subs:
                self.inboxes[sid].push(InboxEvent(
                    type=EventType.REFLEXIVITY,
                    tick=self.tick_num,
                    importance=min(0.95, 0.55 + ev.magnitude_pct / 5),
                    title=ev.headline,
                    payload={
                        "channel": channel_id,
                        "source": "(reflexivity)",
                        "direction": ev.direction,
                        "magnitude_pct": ev.magnitude_pct,
                        "summary": f"Sim price moved {ev.magnitude_pct:.2f}% over {ev.window_ticks} ticks.",
                    },
                ))
        return True

    # ─────────────────────────────────────────────────────────────
    # Cluster digest (M4)
    # ─────────────────────────────────────────────────────────────
    def _push_cluster_digests(self) -> int:
        pushed = 0
        for cluster_id, cluster in self.social.clusters.items():
            digest = compute_cluster_digest(cluster, self.states, self.recent_actions)
            if digest["size"] == 0:
                continue
            ev = InboxEvent(
                type=EventType.CLUSTER_VIBE,
                tick=self.tick_num,
                importance=0.45 + abs(digest.get("avg_sentiment", 0.0)) * 0.3,
                title=f"[{digest['cluster_name']}] vibe update",
                payload={
                    "channel": f"CLUSTER:{cluster_id}",
                    "source": "(cluster digest)",
                    "summary": digest["summary"],
                    "avg_sentiment": digest.get("avg_sentiment", 0.0),
                    "pct_buy": digest.get("pct_buy", 0),
                    "pct_sell": digest.get("pct_sell", 0),
                },
            )
            for mid in cluster.members:
                self.inboxes[mid].push(ev)
                pushed += 1
        return pushed

    # ─────────────────────────────────────────────────────────────
    # Market maker auto-quote (no LLM)
    # ─────────────────────────────────────────────────────────────
    def _run_market_makers(self) -> None:
        mid = self.book.mid_price()
        for a in self.agents:
            if not a.market_maker:
                continue
            state = self.states[a.id]
            self.book.cancel_orders_by_agent(a.id)
            spread_half = mid * 0.0008
            bid = mid - spread_half
            ask = mid + spread_half
            self.book.submit("buy", a.id, state, 200, "limit", bid, self.tick_num)
            self.book.submit("sell", a.id, state, 200, "limit", ask, self.tick_num)

    # ─────────────────────────────────────────────────────────────
    # Decision phase
    # ─────────────────────────────────────────────────────────────
    async def _run_decisions(self) -> tuple[list[Decision], list[Agent]]:
        triggered: list[Agent] = []
        for a in self.agents:
            if a.market_maker:
                continue   # MMs only auto-quote, no LLM
            ok, _reason = should_decide(
                a, self.states[a.id], self.inboxes[a.id],
                self.tick_num, self.book.last_price,
            )
            if ok:
                triggered.append(a)

        if not triggered:
            return [], []

        # Safety cap: never run more than MAX decisions per tick (avoids runaway LLM cost
        # + lets the LLM concurrency pool finish within reasonable tick budget).
        MAX_DECISIONS_PER_TICK = 80
        if len(triggered) > MAX_DECISIONS_PER_TICK:
            # Prioritize: hero agents always run; then sample the rest weighted by inbox importance.
            import random as _r2
            hero_ids = {a.id for a in HERO_AGENTS}
            heroes_in_triggered = [a for a in triggered if a.id in hero_ids]
            non_heroes = [a for a in triggered if a.id not in hero_ids]
            remaining_budget = max(0, MAX_DECISIONS_PER_TICK - len(heroes_in_triggered))
            sampled = _r2.sample(non_heroes, min(remaining_budget, len(non_heroes)))
            triggered = heroes_in_triggered + sampled
            log.info("tick=%s triggered=%s (capped from %s)", self.tick_num, len(triggered), len(non_heroes) + len(heroes_in_triggered))
        else:
            log.info("tick=%s triggered=%s agents", self.tick_num, len(triggered))

        tasks = [
            decide(
                a, self.states[a.id], self.inboxes[a.id],
                sim_price=self.book.last_price,
                real_price=self.real_price_history[-1] if self.real_price_history else None,
                current_tick=self.tick_num,
                provider=self.llm,
            )
            for a in triggered
        ]
        decisions = await asyncio.gather(*tasks, return_exceptions=False)
        return decisions, triggered

    def _apply_decision(self, agent: Agent, decision: Decision) -> tuple[list[Trade], str]:
        state = self.states[agent.id]
        state.last_decision_tick = self.tick_num
        state.decision_count += 1
        state.sentiment = max(-1.0, min(1.0, decision.sentiment_after))
        self.recent_actions[agent.id] = decision.action

        if decision.action == "buy":
            if agent.initial_capital_usd <= 0:
                return [], "info_agent_cant_trade"
            trades, reason = self.book.submit(
                "buy", agent.id, state, decision.size_oz,
                decision.order_type, decision.limit_price, self.tick_num,
            )
            self.book.settle(trades, self.states)
            self._fan_out_trade(agent, decision, trades)
            return trades, reason
        if decision.action == "sell":
            if agent.initial_capital_usd <= 0:
                return [], "info_agent_cant_trade"
            trades, reason = self.book.submit(
                "sell", agent.id, state, decision.size_oz,
                decision.order_type, decision.limit_price, self.tick_num,
            )
            self.book.settle(trades, self.states)
            self._fan_out_trade(agent, decision, trades)
            return trades, reason
        if decision.action == "speak":
            state.last_speak_tick = self.tick_num
            self._fan_out_speak(agent, decision)
            return [], "speak_ok"
        return [], "hold"

    # ─────────────────────────────────────────────────────────────
    # M3 Peer fan-out: speech & noteworthy trades go to followers
    # ─────────────────────────────────────────────────────────────
    def _fan_out_speak(self, agent: Agent, decision: Decision) -> None:
        if not decision.speak_text:
            return
        followers = self.social.get_followers(agent.id)
        if not followers:
            return
        for fid in followers:
            self.inboxes[fid].push(InboxEvent(
                type=EventType.PEER_ACTION,
                tick=self.tick_num,
                importance=0.70,
                title=f"{agent.name} 发声: {decision.speak_text[:100]}",
                payload={
                    "channel": f"PEER:{agent.id}",
                    "source": agent.id,
                    "actor_id": agent.id,
                    "actor_name": agent.name,
                    "actor_tier": agent.tier,
                    "action": "speak",
                    "speak_text": decision.speak_text,
                    "reasoning": decision.reasoning,
                    "summary": decision.speak_text,
                },
            ))

    def _fan_out_trade(self, agent: Agent, decision: Decision, trades: list[Trade]) -> None:
        if not trades:
            return
        total_oz = sum(t.size_oz for t in trades)
        avg_price = sum(t.price * t.size_oz for t in trades) / total_oz if total_oz else 0
        followers = self.social.get_followers(agent.id)
        if not followers:
            return
        # Only fan out "interesting" trades — for retail >1oz, for institutions >100oz
        threshold = 100.0 if agent.tier <= 3 else 1.0
        if total_oz < threshold:
            return
        for fid in followers:
            self.inboxes[fid].push(InboxEvent(
                type=EventType.PEER_ACTION,
                tick=self.tick_num,
                importance=0.55,
                title=f"{agent.name} 刚 {decision.action.upper()} {total_oz:.2f} oz @ ${avg_price:,.2f}",
                payload={
                    "channel": f"PEER:{agent.id}",
                    "source": agent.id,
                    "actor_id": agent.id,
                    "actor_name": agent.name,
                    "actor_tier": agent.tier,
                    "action": decision.action,
                    "size_oz": total_oz,
                    "price": avg_price,
                    "summary": f"{agent.name} {decision.action} {total_oz:.2f} oz",
                },
            ))

    # ─────────────────────────────────────────────────────────────
    # Main tick
    # ─────────────────────────────────────────────────────────────
    async def run_tick(self) -> TickRecord:
        self.tick_num += 1

        # 1. Real price
        tick_price = await self.price_feed.get_latest()
        real_price = tick_price.price if tick_price else None
        self.real_price_history.append(real_price)

        # 2. News — handled by independent background task; engine just reports count
        news_items: list[NewsItem] = []   # placeholder for tick record stats

        # 3. Reflexivity (from previous tick's price move)
        reflex_triggered = self._check_reflexivity_and_emit()

        # 4. Cluster digest periodically
        if self.tick_num % self.cluster_digest_every_n == 0:
            self._push_cluster_digests()

        # 5. Market maker auto-quote
        self._run_market_makers()

        # 6-7. Decisions
        decisions, triggered = await self._run_decisions()

        # 8-9. Apply decisions + peer fan-out
        all_trades: list[Trade] = []
        for d, a in zip(decisions, triggered):
            trades, _reason = self._apply_decision(a, d)
            all_trades.extend(trades)

        # 10. Update sim price
        self.sim_price = self.book.last_price
        self.sim_price_history.append(self.sim_price)

        record = TickRecord(
            tick=self.tick_num,
            real_price=real_price,
            sim_price=self.sim_price,
            news_count=len(news_items),
            triggered_count=len(triggered),
            trades_count=len(all_trades),
            reflexivity_triggered=reflex_triggered,
            decisions=list(decisions),
            trades=list(all_trades),
        )
        self.tick_records.append(record)
        log.info(
            "tick=%s real=%s sim=%.2f news=%d triggered=%d trades=%d reflex=%s",
            self.tick_num,
            f"{real_price:.2f}" if real_price else "N/A",
            self.sim_price,
            len(news_items),
            len(triggered),
            len(all_trades),
            "Y" if reflex_triggered else "n",
        )
        return record

    async def aclose(self) -> None:
        await self.news_fetcher.aclose()
        if hasattr(self.llm, "aclose"):
            await self.llm.aclose()
