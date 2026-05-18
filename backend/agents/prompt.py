"""LLM prompt builders for agent decisions.

The system prompt = persona (stable).
The user prompt = current situation (market + inbox).
"""
from __future__ import annotations

from .agent import Agent
from .inbox import EventType, Inbox
from .state import AgentState


def build_system_prompt(agent: Agent) -> str:
    return f"""{agent.persona_prompt}

【输出格式（必须严格 JSON，无 markdown 代码块）】
{{
  "action": "buy" | "sell" | "hold" | "speak",
  "size_oz": 浮点数（仅 buy/sell 时；按你的资金量+风险偏好+信息强度合理决定），
  "order_type": "market" | "limit"（默认 market）,
  "limit_price": 浮点数（仅 limit 时）,
  "speak_text": 字符串（仅 speak；用你的真实语气，1-2 句）,
  "reasoning": 第一人称 1-2 句话，符合你的语气，说明为什么这么做,
  "sentiment_after": -1 到 1（你做完决定后的情绪）
}}

注意：
- 你的资金/持仓是真的，**会真的扣钱、真的亏盈**
- 如果新闻不重要、市场无显著变化、你的策略不要求行动 → action = "hold"
- 信息型 agent（capital=0）不能 buy/sell，只能 speak 或 hold
"""


def build_user_prompt(
    agent: Agent,
    state: AgentState,
    inbox: Inbox,
    *,
    sim_price: float,
    real_price: float | None,
    current_tick: int,
) -> str:
    lines: list[str] = []

    # ─── Market snapshot ─────────────────────────────────────────
    lines.append("【市场快照】")
    lines.append(f"- 当前模拟金价：${sim_price:,.2f}")
    if real_price is not None:
        diff_pct = (sim_price - real_price) / real_price * 100
        lines.append(f"- 真实金价对照：${real_price:,.2f}  (模拟与真实相差 {diff_pct:+.2f}%)")

    # ─── Position ────────────────────────────────────────────────
    lines.append("")
    lines.append("【你的财务状况（真金白银，会真的扣）】")
    lines.append(f"- 现金：${state.cash_usd:,.2f}")
    lines.append(f"- 持仓：{state.position_oz:.2f} oz" + (f" @ 平均成本 ${state.avg_cost_per_oz:,.2f}" if state.position_oz > 0 else ""))
    if state.position_oz > 0:
        upl = state.unrealized_pnl(sim_price)
        lines.append(f"- 浮动盈亏：${upl:+,.2f}")
    lines.append(f"- 累计已实现盈亏：${state.realized_pnl:+,.2f}")
    lines.append(f"- 总资产：${state.total_value(sim_price):,.2f}  (相对初始 {state.total_return_pct(sim_price)*100:+.2f}%)")
    if state.last_decision_tick >= 0:
        lines.append(f"- 上次决策：{current_tick - state.last_decision_tick} ticks 前")

    # ─── Recent inbox events ─────────────────────────────────────
    recent = inbox.recent(n=15)
    if recent:
        lines.append("")
        lines.append("【你刚收到的信息（按时间顺序）】")
        for e in recent[-12:]:
            age = max(0, current_tick - e.tick)
            tag = {
                EventType.NEWS: "📰",
                EventType.PEER_ACTION: "👥",
                EventType.CLUSTER_VIBE: "🌊",
                EventType.REFLEXIVITY: "🔁",
                EventType.SELF_TRADE: "💰",
                EventType.PRICE_MOVE: "📈",
            }.get(e.type, "•")
            channel = e.payload.get("channel", "")
            line = f"  {tag} [{age}min ago"
            if channel:
                line += f" · {channel}"
            line += f"] {e.title}"
            lines.append(line)
            summary = e.payload.get("summary", "")
            if summary:
                lines.append(f"      {summary[:180]}{'...' if len(summary) > 180 else ''}")
    else:
        lines.append("")
        lines.append("【你刚收到的信息】（暂无新信息）")

    # ─── Decision constraints reminder ───────────────────────────
    lines.append("")
    lines.append(f"【你的硬约束】risk={agent.risk_profile}, herd={agent.herd_susceptibility:.2f}, bias={agent.bias_signed:+.2f}")
    lines.append("请决策，返回 JSON。")

    return "\n".join(lines)
