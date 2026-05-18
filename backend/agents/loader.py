"""Load generated persona JSON files → Agent dataclass instances.

Generated personas live at:  configs/agents/personas/{subtype_key}/{idx:04d}.json
"""
from __future__ import annotations

import json
import logging
import random
from dataclasses import replace
from pathlib import Path

from ..config import PROJECT_ROOT
from .agent import Agent
from .persona_specs import (
    ALL_PERSONA_SPECS,
    ROSTER_DISTRIBUTION,
    SUBTYPE_CHANNELS,
    is_info_only_subtype,
)

log = logging.getLogger(__name__)

PERSONAS_DIR = PROJECT_ROOT / "configs" / "agents" / "personas"

FIRST_NAMES = [
    "Amelia", "Marcus", "Sofia", "Daniel", "Priya", "Kenji", "Mei", "Omar",
    "Elena", "Thomas", "Nadia", "Victor", "Aisha", "Lars", "Camille", "Ravi",
    "Yuki", "Grace", "Hassan", "Marta", "Julian", "Iris", "Noah", "Leila",
]
LAST_NAMES = [
    "Bennett", "Voss", "Dubois", "Chen", "Patel", "Morgan", "Kowalski",
    "Singh", "Okafor", "Romano", "Tanaka", "Miller", "Ibrahim", "Garcia",
    "Nakamura", "Foster", "Rossi", "Khan", "Novak", "Wang", "Andersen",
]


def persona_to_agent(data: dict, subtype_key: str, idx: int) -> Agent:
    """Convert one generated persona JSON dict → Agent."""
    spec = ALL_PERSONA_SPECS[subtype_key]
    name = data.get("name") or f"{subtype_key}-{idx:04d}"
    age = int(data.get("age") or sum(spec.age_range) // 2)
    city = data.get("city") or (spec.city_pool[0] if spec.city_pool else "Unknown")
    occupation = data.get("occupation") or (spec.occupation_pool[0] if spec.occupation_pool else "")
    capital_usd = float(data.get("capital_usd") or 0)
    risk = data.get("risk_profile") or spec.risk_profile
    herd = float(data.get("herd_susceptibility") or sum(spec.herd_range) / 2)
    bias = float(data.get("bias_signed") or sum(spec.bias_range) / 2)
    life_event = data.get("life_event") or ""
    voice_sample = data.get("voice_sample") or ""
    info_diet = data.get("info_diet") or []
    info_diet_str = ", ".join(
        f"{ch.get('channel', '?')} ({ch.get('when', '')})"
        for ch in info_diet if isinstance(ch, dict)
    )

    # Compose persona prompt embedding the full life story
    persona_prompt = f"""你是 {name}，{age} 岁，{city}，{occupation}。

【你的真实背景】
{life_event}

【你的信息接收习惯】
{info_diet_str}

【你的性格】
- 风险偏好：{risk}
- 从众系数 (herd susceptibility)：{herd:.2f}（0=完全独立思考，1=完全跟大流）
- 立场偏好 (bias)：{bias:+.2f}（负=空头，正=多头）

【你的语气样本】
"{voice_sample}"

【角色行为规则】
- 你看到信息、看到 follow 的人的动作、看到部落的整体氛围后做决策
- 你的决策必须符合你的人设（资金量、风险偏好、信息源、人生处境）
- speak 的时候用你的真实语气（不要写成 AI 助手）"""

    # Pick LLM model tier based on impact: institutional + KOL high impact → PRO
    return Agent(
        id=f"{subtype_key}-{idx:04d}",
        name=name,
        tier=spec.tier,
        subtype=spec.subtype,
        persona_prompt=persona_prompt,
        age=age,
        city=city,
        occupation=occupation,
        risk_profile=risk,
        herd_susceptibility=herd,
        bias_signed=bias,
        thinking_interval_min=_thinking_interval_for(spec.tier, herd),
        stop_loss_pct=_stop_loss_for(risk),
        take_profit_pct=_take_profit_for(risk),
        initial_capital_usd=capital_usd if not is_info_only_subtype(subtype_key) else 0,
        subscribed_channels=list(SUBTYPE_CHANNELS.get(subtype_key, [])),
        follows=[],   # populated later by social graph
        market_maker=False,
    )


def _synthetic_persona(subtype_key: str, idx: int) -> dict:
    """Deterministic non-LLM fallback for missing persona files.

    Cached LLM personas remain the source of truth. This fills gaps so the
    simulation always has the full 1992 generated roster without spending API
    calls at startup.
    """
    spec = ALL_PERSONA_SPECS[subtype_key]
    rng = random.Random(f"{subtype_key}:{idx}:aureum-fallback")
    first = rng.choice(FIRST_NAMES)
    last = rng.choice(LAST_NAMES)
    country = rng.choice(spec.country_pool or ["Global"])
    city = rng.choice(spec.city_pool or [country])
    occupation = rng.choice(spec.occupation_pool or [spec.subtype])
    age = rng.randint(spec.age_range[0], spec.age_range[1])
    cap_lo, cap_hi = spec.capital_range_usd
    if cap_hi <= cap_lo:
        capital_usd = cap_lo
    else:
        capital_usd = int(rng.uniform(cap_lo, cap_hi))
    ch_min, ch_max = spec.info_channels_count
    channel_pool = list(spec.info_channels_pool or ["market price feed"])
    channel_count = min(len(channel_pool), rng.randint(ch_min, ch_max))
    channels = rng.sample(channel_pool, channel_count) if channel_count else []
    seed = rng.choice(spec.scenario_seeds or ["最近开始重新评估黄金在组合里的作用"])
    bias = rng.uniform(spec.bias_range[0], spec.bias_range[1])
    herd = rng.uniform(spec.herd_range[0], spec.herd_range[1])
    name = f"{first} {last}"

    return {
        "name": name,
        "age": age,
        "country": country,
        "city": city,
        "occupation": occupation,
        "capital_usd": capital_usd,
        "risk_profile": spec.risk_profile,
        "herd_susceptibility": round(herd, 3),
        "bias_signed": round(bias, 3),
        "info_diet": [
            {
                "channel": ch,
                "when": rng.choice([
                    "pre-market scan",
                    "commute check",
                    "lunch break",
                    "after close review",
                    "late-night social feed",
                ]),
                "weight": round(1 / max(1, len(channels)), 2),
            }
            for ch in channels
        ],
        "life_event": (
            f"{seed}。这名 agent 按 {subtype_key} 的资金、城市、信息源和风险偏好生成，"
            f"{name} 会根据实时新闻、价格和社交反馈做出独立决策。"
        ),
        "voice_sample": (
            f"I'm {name} in {city}. I watch {', '.join(channels[:3]) or 'the tape'} "
            f"and size gold exposure from my own constraints, not from a script."
        ),
        "_seed": f"{subtype_key}-{idx:04d}",
        "_tier": spec.tier,
        "_subtype": spec.subtype,
        "_source": "synthetic_fallback",
    }


def _dedupe_agent_id(agent: Agent, subtype_key: str, idx: int, used_ids: set[str], target_count: int) -> Agent:
    """Keep generated ids unique while preserving the subtype-prefix convention."""
    if agent.id not in used_ids:
        used_ids.add(agent.id)
        return agent

    candidate_idx = target_count + idx
    while True:
        candidate = f"{subtype_key}-{candidate_idx:04d}"
        if candidate not in used_ids:
            used_ids.add(candidate)
            log.warning("agent id conflict: %s remapped to %s", agent.id, candidate)
            return replace(agent, id=candidate)
        candidate_idx += target_count


def _thinking_interval_for(tier: int, herd: float) -> int:
    """How often (in ticks/sim-minutes) the agent routinely re-decides."""
    base = {1: 90, 2: 60, 3: 120, 4: 30, 5: 30}.get(tier, 60)
    # Higher herd = more frequent checks (follows the crowd)
    return max(10, int(base * (1.0 - herd * 0.5)))


def _stop_loss_for(risk: str) -> float:
    return {"conservative": 0.20, "moderate": 0.12, "aggressive": 0.08}.get(risk, 0.15)


def _take_profit_for(risk: str) -> float:
    return {"conservative": 0.30, "moderate": 0.22, "aggressive": 0.15}.get(risk, 0.25)


def load_all_generated(
    max_per_subtype: int | None = None,
    *,
    fill_missing: bool = True,
    reserved_ids: set[str] | None = None,
) -> list[Agent]:
    """Read generated JSON personas and fill missing slots deterministically."""
    if not PERSONAS_DIR.exists():
        log.warning("Personas dir not found: %s — returning empty roster", PERSONAS_DIR)
        if not fill_missing:
            return []
    agents: list[Agent] = []
    used_ids = set(reserved_ids or set())
    fallback_count = 0
    conflict_count = 0
    for subtype_key in ROSTER_DISTRIBUTION:
        sub_dir = PERSONAS_DIR / subtype_key
        target_count = ROSTER_DISTRIBUTION[subtype_key]
        if max_per_subtype:
            target_count = min(target_count, max_per_subtype)
        for idx in range(target_count):
            f = sub_dir / f"{idx:04d}.json"
            try:
                if f.exists():
                    data = json.loads(f.read_text())
                elif fill_missing:
                    data = _synthetic_persona(subtype_key, idx)
                    fallback_count += 1
                else:
                    continue
                agent = persona_to_agent(data, subtype_key, idx)
                before = agent.id
                agent = _dedupe_agent_id(agent, subtype_key, idx, used_ids, target_count)
                if agent.id != before:
                    conflict_count += 1
                agents.append(agent)
            except Exception as e:
                log.warning("[%s] load failed for %s: %s", subtype_key, f, e)
    log.info(
        "loaded %d generated agents (%d fallback, %d id remaps)",
        len(agents), fallback_count, conflict_count,
    )
    return agents


def persona_count_on_disk() -> dict[str, int]:
    """How many personas are actually saved per subtype (vs distribution target)."""
    out: dict[str, int] = {}
    for subtype_key in ROSTER_DISTRIBUTION:
        sub_dir = PERSONAS_DIR / subtype_key
        out[subtype_key] = len(list(sub_dir.glob("*.json"))) if sub_dir.exists() else 0
    return out
