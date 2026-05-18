"""Reflexivity monitor — when sim price moves significantly, generate a synthetic
news event that re-enters the channel network and triggers more decisions.

This is Soros's reflexivity loop made explicit:
  price moves → "Gold rallies/plunges X%" headline → media reacts → more decisions
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

log = logging.getLogger(__name__)


@dataclass
class ReflexivityEvent:
    direction: str            # "up" | "down"
    magnitude_pct: float      # absolute change %
    window_ticks: int
    headline: str
    suggested_channels: list[str]   # which channels carry this synthetic story
    tick: int


class ReflexivityMonitor:
    def __init__(
        self,
        window_ticks: int = 5,
        threshold_pct: float = 0.012,    # 1.2% move in window
        cooldown_ticks: int = 4,         # don't re-emit too fast
    ):
        self.window = window_ticks
        self.threshold = threshold_pct
        self.cooldown = cooldown_ticks
        self._last_emit_tick: int = -999

    def check(self, sim_price_history: list[float], current_tick: int) -> ReflexivityEvent | None:
        if current_tick - self._last_emit_tick < self.cooldown:
            return None
        if len(sim_price_history) < self.window + 1:
            return None
        old = sim_price_history[-self.window - 1]
        new = sim_price_history[-1]
        if old <= 0:
            return None
        change = (new - old) / old
        if abs(change) < self.threshold:
            return None

        self._last_emit_tick = current_tick
        direction = "up" if change > 0 else "down"
        pct = abs(change) * 100

        # Headline by direction + magnitude
        if direction == "up":
            if pct >= 2.5:
                headline = f"Gold spikes {pct:.1f}% — breaking out"
            else:
                headline = f"Gold rallies {pct:.1f}% in {self.window}min"
        else:
            if pct >= 2.5:
                headline = f"Gold plunges {pct:.1f}% — panic emerges"
            else:
                headline = f"Gold dips {pct:.1f}% in {self.window}min"

        log.info("REFLEXIVITY: %s (price %.2f → %.2f, %+.2f%%)", headline, old, new, change * 100)

        # Reflexivity events flow through the same channels as real news:
        # institutional first, then mainstream, then social. Use multiple channels.
        suggested = ["BLOOMBERG", "CNBC", "RD-GOLD"] if direction == "up" else ["BLOOMBERG", "CNBC", "RD-GOLD", "FT-WSJ"]

        return ReflexivityEvent(
            direction=direction,
            magnitude_pct=pct,
            window_ticks=self.window,
            headline=headline,
            suggested_channels=suggested,
            tick=current_tick,
        )
