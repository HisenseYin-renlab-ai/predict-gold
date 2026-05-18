"""Decision orchestration — trigger logic + LLM call + JSON parsing."""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from typing import Optional

from ..llm import LLMProvider, ModelTier
from .agent import Agent
from .inbox import Inbox
from .prompt import build_system_prompt, build_user_prompt
from .state import AgentState

log = logging.getLogger(__name__)


@dataclass
class Decision:
    agent_id: str
    action: str                          # buy | sell | hold | speak
    size_oz: float = 0.0
    order_type: str = "market"
    limit_price: Optional[float] = None
    speak_text: str = ""
    reasoning: str = ""
    sentiment_after: float = 0.0
    raw_response: str = ""
    elapsed_s: float = 0.0


def should_decide(
    agent: Agent,
    state: AgentState,
    inbox: Inbox,
    current_tick: int,
    current_price: float,
) -> tuple[bool, str]:
    """Return (should_run_llm, reason)."""
    # 1. Important inbox event since last decision
    if inbox.has_important_since(state.last_decision_tick, threshold=0.5):
        return True, "important_news"

    # 2. Routine thinking interval
    if current_tick - state.last_decision_tick >= agent.thinking_interval_min:
        return True, "interval"

    # 3. Position-based: stop loss / take profit
    if state.position_oz > 0 and state.avg_cost_per_oz > 0:
        pnl_pct = (current_price - state.avg_cost_per_oz) / state.avg_cost_per_oz
        if pnl_pct <= -agent.stop_loss_pct:
            return True, "stop_loss"
        if pnl_pct >= agent.take_profit_pct:
            return True, "take_profit"

    return False, ""


async def decide(
    agent: Agent,
    state: AgentState,
    inbox: Inbox,
    *,
    sim_price: float,
    real_price: float | None,
    current_tick: int,
    provider: LLMProvider,
    model_tier: ModelTier | None = None,
) -> Decision:
    """Single-agent decision call. Always returns a Decision (hold on parse failure).

    Default model selection by tier:
      T1-T4 (policy/institutions/industry/media): PRO (Sonnet — quality)
      T5    (retail):                              LITE (Haiku — speed/cost)
    """
    if model_tier is None:
        model_tier = ModelTier.LITE if agent.tier >= 5 else ModelTier.PRO

    system = build_system_prompt(agent)
    user = build_user_prompt(
        agent, state, inbox,
        sim_price=sim_price, real_price=real_price, current_tick=current_tick,
    )

    try:
        resp = await provider.complete(
            system=system,
            user=user,
            model_tier=model_tier,
            max_tokens=700,
            temperature=0.85,
            json_mode=True,
        )
    except Exception as e:
        log.warning("decide LLM failed for %s: %s", agent.id, e)
        return Decision(agent_id=agent.id, action="hold", reasoning=f"(llm_error: {e})")

    text = resp.content.strip()
    # Strip markdown fences if any
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else text
        text = text.rsplit("```", 1)[0].strip()

    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        log.warning("decide JSON parse failed %s: %.200s", agent.id, text)
        return Decision(agent_id=agent.id, action="hold", reasoning="(parse_error)", raw_response=text)

    return Decision(
        agent_id=agent.id,
        action=str(data.get("action", "hold")).lower(),
        size_oz=float(data.get("size_oz") or 0.0),
        order_type=str(data.get("order_type") or "market").lower(),
        limit_price=(float(data["limit_price"]) if data.get("limit_price") is not None else None),
        speak_text=str(data.get("speak_text") or "").strip(),
        reasoning=str(data.get("reasoning") or "").strip(),
        sentiment_after=float(data.get("sentiment_after") or state.sentiment),
        raw_response=text,
        elapsed_s=resp.elapsed_s,
    )
