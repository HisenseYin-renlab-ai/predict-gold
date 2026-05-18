"""Unified inbox — the heart of agent perception.

All inputs to an agent (news, peer actions, cluster vibe, reflexivity, self-trades)
land here as typed events. The decision layer reads from here.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class EventType(str, Enum):
    NEWS = "news"              # broadcast channel message
    PEER_ACTION = "peer_action" # someone I follow did X
    CLUSTER_VIBE = "cluster_vibe"  # tribe aggregate
    REFLEXIVITY = "reflexivity" # price-derived event
    SELF_TRADE = "self_trade"  # own fill
    PRICE_MOVE = "price_move"  # explicit price-level signal


@dataclass
class InboxEvent:
    type: EventType
    tick: int                    # arrival/delivery tick (after latency)
    importance: float            # 0..1
    title: str
    payload: dict = field(default_factory=dict)


class Inbox:
    def __init__(self, agent_id: str, max_size: int = 250):
        self.agent_id = agent_id
        self.events: list[InboxEvent] = []
        self.max_size = max_size

    def push(self, event: InboxEvent) -> None:
        self.events.append(event)
        if len(self.events) > self.max_size:
            self.events.pop(0)

    def recent(self, n: int = 15) -> list[InboxEvent]:
        return self.events[-n:]

    def since_tick(self, tick: int) -> list[InboxEvent]:
        return [e for e in self.events if e.tick > tick]

    def has_important_since(self, tick: int, threshold: float = 0.4) -> bool:
        return any(e.tick > tick and e.importance >= threshold for e in self.events)

    def max_importance_since(self, tick: int) -> float:
        relevant = [e.importance for e in self.events if e.tick > tick]
        return max(relevant) if relevant else 0.0
