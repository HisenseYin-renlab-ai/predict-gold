"""State → UI-shape JSON serializer.

Matches the data contract from `ui/data/simulation.js` so React components
work without modification.
"""
from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ..sim.engine import SimulationEngine, TickRecord


# ── Static config — mirrors simulation.js TIERS / CHANNELS / CHANNEL_EDGES ──
TIERS_UI = [
    {"id": 0, "name": "Environment",   "nameZh": "市场环境",   "count": 50,   "color": "#7c8794"},
    {"id": 1, "name": "Policy",        "nameZh": "政策制定",   "count": 50,   "color": "#c4a878"},
    {"id": 2, "name": "Institutions",  "nameZh": "大机构",     "count": 500,  "color": "#d4a572"},
    {"id": 3, "name": "Industry",      "nameZh": "产业链",     "count": 50,   "color": "#b08d52"},
    {"id": 4, "name": "Media & KOL",   "nameZh": "媒体与大V",  "count": 150,  "color": "#e0b88a"},
    {"id": 5, "name": "Retail",        "nameZh": "散户群体",   "count": 1100, "color": "#8a7654"},
    {"id": 6, "name": "Event Source",  "nameZh": "事件源",     "count": 30,   "color": "#9a6644"},
    {"id": 7, "name": "Hidden Flows",  "nameZh": "暗流",       "count": 20,   "color": "#564a36"},
    {"id": 8, "name": "Mechanisms",    "nameZh": "机制",       "count": 50,   "color": "#403828"},
]

CHANNELS_UI = [
    {"id": "EVENT",     "label": "Event",          "labelZh": "事件源",     "type": "source",    "x": 0.50, "y": 0.10},
    {"id": "BLOOMBERG", "label": "Bloomberg",      "labelZh": "彭博终端",   "type": "wire",      "x": 0.22, "y": 0.32},
    {"id": "REUTERS",   "label": "Reuters",        "labelZh": "路透",       "type": "wire",      "x": 0.42, "y": 0.34},
    {"id": "FT-WSJ",    "label": "FT · WSJ",       "labelZh": "FT·WSJ",     "type": "tier1",     "x": 0.62, "y": 0.32},
    {"id": "INST",      "label": "Inst. Desks",    "labelZh": "机构交易桌", "type": "cluster",   "x": 0.82, "y": 0.34},
    {"id": "CNBC",      "label": "CNBC",           "labelZh": "CNBC",       "type": "tv",        "x": 0.15, "y": 0.60},
    {"id": "KOL-WEST",  "label": "KOLs",           "labelZh": "西方大V",    "type": "kol",       "x": 0.38, "y": 0.62},
    {"id": "RD-GOLD",   "label": "r/Gold",         "labelZh": "Reddit·论坛","type": "forum",     "x": 0.60, "y": 0.62},
    {"id": "CN-MEDIA",  "label": "财新·一财",       "labelZh": "财新·一财",  "type": "cn-media",  "x": 0.84, "y": 0.62},
    {"id": "WB-XHS",    "label": "Weibo · 小红书",  "labelZh": "微博·小红书","type": "cn-social", "x": 0.20, "y": 0.86},
    {"id": "WX-GROUP",  "label": "WeChat",         "labelZh": "微信群",     "type": "private",   "x": 0.50, "y": 0.88},
    {"id": "FOMO",      "label": "Retail · FOMO",  "labelZh": "散户·追涨",  "type": "retail",    "x": 0.80, "y": 0.88},
]

CHANNEL_EDGES_UI = [
    ["EVENT", "BLOOMBERG", 0],
    ["EVENT", "REUTERS", 1],
    ["BLOOMBERG", "INST", 0],
    ["REUTERS", "FT-WSJ", 4],
    ["REUTERS", "CNBC", 8],
    ["FT-WSJ", "CN-MEDIA", 45],
    ["CNBC", "KOL-WEST", 12],
    ["CNBC", "FOMO", 6],
    ["KOL-WEST", "RD-GOLD", 25],
    ["KOL-WEST", "FOMO", 18],
    ["RD-GOLD", "FOMO", 5],
    ["CN-MEDIA", "WB-XHS", 30],
    ["WB-XHS", "WX-GROUP", 120],
    ["WX-GROUP", "FOMO", 60],
    ["INST", "KOL-WEST", 0],
]


def hero_to_ui(agent, state, current_price: float) -> dict[str, Any]:
    return {
        "id": agent.id,
        "tier": agent.tier,
        "name": agent.name,
        "role": agent.subtype,
        "bias": agent.bias_signed,
        "capital": agent.initial_capital_usd if agent.initial_capital_usd > 0 else None,
        "sentiment": state.sentiment,
        "activity": min(1.0, state.decision_count / 5.0),
        "cash_usd": state.cash_usd,
        "position_oz": state.position_oz,
        "avg_cost": state.avg_cost_per_oz,
        "unrealized_pnl": state.unrealized_pnl(current_price),
        "realized_pnl": state.realized_pnl,
        "total_value": state.total_value(current_price),
        "return_pct": state.total_return_pct(current_price) * 100,
        "decision_count": state.decision_count,
    }


def agent_to_roster_ui(agent, state) -> dict[str, Any]:
    """Compact identity record for binding every cosmos dot to a real agent."""
    return {
        "id": agent.id,
        "tier": agent.tier,
        "name": agent.name,
        "role": agent.subtype,
        "city": agent.city,
        "occupation": agent.occupation,
        "bias": agent.bias_signed,
        "capital": agent.initial_capital_usd if agent.initial_capital_usd > 0 else None,
        "sentiment": state.sentiment,
        "activity": min(1.0, state.decision_count / 5.0),
        "subscribedChannels": agent.subscribed_channels,
        "persona": agent.persona_prompt[:520],
    }


def compute_sentiment_buckets(engine) -> dict[str, float]:
    sentiments = [s.sentiment for s in engine.states.values()]
    n = len(sentiments)
    if n == 0:
        return {"fomo": 0, "fear": 0, "faith": 0, "skeptic": 0, "neutral": 1}
    fomo = sum(1 for s in sentiments if s > 0.5) / n
    fear = sum(1 for s in sentiments if s < -0.45) / n
    faith = sum(1 for s in sentiments if 0.15 < s <= 0.5) / n
    skeptic = sum(1 for s in sentiments if -0.45 <= s < -0.15) / n
    neutral = max(0.0, 1.0 - fomo - fear - faith - skeptic)
    return {"fomo": fomo, "fear": fear, "faith": faith, "skeptic": skeptic, "neutral": neutral}


def compute_live_prediction(engine, rec=None) -> dict[str, Any]:
    """Lightweight live forecast signal derived from current sim state.

    This is intentionally not a pre-scripted event. It updates from real-time decisions,
    sentiment, matched order flow, and sim-vs-real divergence.
    """
    cur_price = engine.book.last_price
    real_price = engine.real_price_history[-1] if engine.real_price_history else None
    decisions = list(rec.decisions) if rec is not None else []
    recent_decisions = decisions or [
        d
        for record in engine.tick_records[-3:]
        for d in record.decisions
    ]
    buy = sum(1 for d in recent_decisions if d.action == "buy")
    sell = sum(1 for d in recent_decisions if d.action == "sell")
    speak = sum(1 for d in recent_decisions if d.action == "speak")
    n = max(1, len(recent_decisions))
    action_pressure = (buy - sell) / n
    avg_sentiment = (
        sum(s.sentiment for s in engine.states.values()) / max(1, len(engine.states))
    )
    divergence = 0.0
    if real_price:
        divergence = max(-0.03, min(0.03, (cur_price - real_price) / real_price))

    expected_move_pct = (
        action_pressure * 0.18
        + avg_sentiment * 0.10
        - divergence * 25.0
        + min(0.04, speak / n * 0.03)
    )
    expected_move_pct = max(-0.45, min(0.45, expected_move_pct))
    confidence = max(0.10, min(0.92, 0.30 + abs(action_pressure) * 0.35 + min(0.20, n / 200)))
    if expected_move_pct > 0.06:
        direction, label_zh, label = "bullish", "偏多", "bullish"
    elif expected_move_pct < -0.06:
        direction, label_zh, label = "bearish", "偏空", "bearish"
    else:
        direction, label_zh, label = "neutral", "震荡", "range-bound"
    return {
        "direction": direction,
        "label": label,
        "labelZh": label_zh,
        "expectedMovePct": expected_move_pct,
        "confidence": confidence,
        "horizonTicks": 5,
        "inputs": {
            "buy": buy,
            "sell": sell,
            "speak": speak,
            "decisionCount": len(recent_decisions),
            "avgSentiment": avg_sentiment,
            "simRealDivergencePct": divergence * 100,
        },
    }


def serialize_init(engine) -> dict[str, Any]:
    """Sent once when a WS client connects — full static config + initial state.

    Hero payload caps to ~50 agents (hand-named + most active) so the init message
    stays small even with 2000 agents. UI then sees the rest via tick deltas when
    they decide/trade/speak.
    """
    cur_price = engine.book.last_price
    from ..agents import HERO_AGENTS as _HEROES
    hero_id_set = {h.id for h in _HEROES}
    top_active = sorted(engine.agents, key=lambda a: engine.states[a.id].decision_count, reverse=True)[:40]
    selected_ids = hero_id_set | {a.id for a in top_active}
    heroes_payload = [
        hero_to_ui(a, engine.states[a.id], cur_price)
        for a in engine.agents
        if a.id in selected_ids
    ]
    return {
        "type": "init",
        "tiers": TIERS_UI,
        "channels": CHANNELS_UI,
        "channelEdges": CHANNEL_EDGES_UI,
        "startTime": int(time.time() * 1000),
        "tickMs": 60_000,
        "tick": engine.tick_num,
        "price": cur_price,
        "realPrice": engine.real_price_history[-1] if engine.real_price_history else None,
        "heroes": heroes_payload,
        "agentRoster": [
            agent_to_roster_ui(a, engine.states[a.id])
            for a in engine.agents
        ],
        "totalAgents": len(engine.agents),
        "priceHistory": [{"tick": i, "price": p} for i, p in enumerate(engine.sim_price_history[-300:])],
        "realPriceHistory": [p for p in engine.real_price_history[-300:] if p is not None],
        "sentimentBuckets": compute_sentiment_buckets(engine),
        "prediction": compute_live_prediction(engine),
        "recentNews": [
            {
                "id": item.item_id,
                "title": item.title,
                "summary": item.summary[:200],
                "source": item.source_id,
                "channel": item.channel_id,
                "publishedAt": item.published_at.isoformat() if item.published_at else None,
            }
            for item in engine.recent_news_items[-12:]
        ],
        # social structure summary (omit massive follows dict — too big with 2000)
        "social": {
            "clusters": {
                c.id: {"id": c.id, "name": c.name, "size": len(c.members)}
                for c in engine.social.clusters.values()
            },
            "totalEdges": sum(len(v) for v in engine.social.follows.values()),
        },
    }


def serialize_tick(engine, rec) -> dict[str, Any]:
    """Sent on every tick — latest state snapshot."""
    cur_price = engine.book.last_price
    now_ms = int(time.time() * 1000)

    # Hero ids → names for trade/decision display
    agent_index = {a.id: a for a in engine.agents}

    # Hero payload selection: limit to keep tick message under ~100KB.
    # Always include: hand-named HERO_AGENTS (the 8) + agents that decided/traded this tick.
    # Plus top-30 by decision_count to spotlight active ones in the cosmos.
    from ..agents import HERO_AGENTS as _HEROES
    hero_id_set = {h.id for h in _HEROES}
    active_ids = set()
    for d in rec.decisions:
        active_ids.add(d.agent_id)
    for t in rec.trades:
        active_ids.add(t.buyer_id)
        active_ids.add(t.seller_id)
    # Top by decision_count (most-active agents)
    top_active = sorted(engine.agents, key=lambda a: engine.states[a.id].decision_count, reverse=True)[:30]
    selected_ids = hero_id_set | active_ids | {a.id for a in top_active}
    heroes_payload = [
        hero_to_ui(a, engine.states[a.id], cur_price)
        for a in engine.agents
        if a.id in selected_ids
    ]

    # Recent real news (for UI ticker) — last 12
    recent_news = [
        {
            "id": item.item_id,
            "title": item.title,
            "summary": item.summary[:200],
            "url": item.url,
            "source": item.source_id,
            "channel": item.channel_id,
            "publishedAt": item.published_at.isoformat() if item.published_at else None,
            "seenAt": item.seen_at.isoformat() if item.seen_at else None,
        }
        for item in engine.recent_news_items[-12:]
    ]

    return {
        "type": "tick",
        "tick": rec.tick,
        "now": now_ms,
        "price": cur_price,
        "realPrice": rec.real_price,
        "priceHistory": [{"tick": i, "price": p} for i, p in enumerate(engine.sim_price_history[-300:])],
        "realPriceHistory": [p for p in engine.real_price_history[-300:] if p is not None],
        "heroes": heroes_payload,
        "totalAgents": len(engine.agents),
        "recentNews": recent_news,
        "trades": [
            {
                "ts": now_ms,
                "tick": t.tick,
                "buyer_id": t.buyer_id,
                "seller_id": t.seller_id,
                "buyer_name": agent_index[t.buyer_id].name if t.buyer_id in agent_index else t.buyer_id,
                "seller_name": agent_index[t.seller_id].name if t.seller_id in agent_index else t.seller_id,
                "size": t.size_oz,
                "price": t.price,
            }
            for t in rec.trades
        ],
        "decisions": [
            {
                "agent_id": d.agent_id,
                "agent_name": agent_index[d.agent_id].name if d.agent_id in agent_index else d.agent_id,
                "agent_role": agent_index[d.agent_id].subtype if d.agent_id in agent_index else "",
                "tier": agent_index[d.agent_id].tier if d.agent_id in agent_index else 0,
                "action": d.action,
                "size_oz": d.size_oz,
                "speak_text": d.speak_text,
                "reasoning": d.reasoning,
                "sentiment_after": d.sentiment_after,
                "elapsed_s": d.elapsed_s,
            }
            for d in rec.decisions
        ],
        "reflexivityTriggered": rec.reflexivity_triggered,
        "stats": {
            "news_count": rec.news_count,
            "triggered_count": rec.triggered_count,
            "trades_count": rec.trades_count,
        },
        "sentimentBuckets": compute_sentiment_buckets(engine),
        "prediction": compute_live_prediction(engine, rec),
    }
