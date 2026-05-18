"""Social layer — peer follow graph + cluster sensing.

M3 Peer Graph: each agent has explicit `follows` list. When agent X speaks/trades,
              a PEER_ACTION event is fanned out to all of X's followers.
M4 Cluster:   each agent belongs to 1+ clusters (tribes). Periodically (every N ticks)
              a digest of cluster behavior is pushed to all members.
"""
from __future__ import annotations

import logging
from collections import Counter
from dataclasses import dataclass, field
from typing import Iterable

log = logging.getLogger(__name__)


@dataclass
class Cluster:
    id: str
    name: str
    members: set[str] = field(default_factory=set)


class SocialGraph:
    def __init__(self):
        # follows[A] = set of agent_ids that A follows
        self.follows: dict[str, set[str]] = {}
        # followers[B] = set of agent_ids that follow B
        self.followers: dict[str, set[str]] = {}
        # clusters
        self.clusters: dict[str, Cluster] = {}
        self.cluster_of: dict[str, set[str]] = {}   # agent_id -> set[cluster_id]

    # ─── Peer graph ──────────────────────────────────────────────
    def add_follow(self, follower_id: str, target_id: str) -> None:
        if follower_id == target_id:
            return
        self.follows.setdefault(follower_id, set()).add(target_id)
        self.followers.setdefault(target_id, set()).add(follower_id)

    def get_followers(self, target_id: str) -> set[str]:
        return self.followers.get(target_id, set())

    def get_follows(self, follower_id: str) -> set[str]:
        return self.follows.get(follower_id, set())

    # ─── Clusters ────────────────────────────────────────────────
    def define_cluster(self, cluster_id: str, name: str, member_ids: Iterable[str]) -> None:
        c = Cluster(id=cluster_id, name=name, members=set(member_ids))
        self.clusters[cluster_id] = c
        for mid in c.members:
            self.cluster_of.setdefault(mid, set()).add(cluster_id)

    def get_cluster_members(self, cluster_id: str) -> set[str]:
        c = self.clusters.get(cluster_id)
        return c.members if c else set()

    def get_clusters_of(self, agent_id: str) -> set[str]:
        return self.cluster_of.get(agent_id, set())


# ─────────────────────────────────────────────────────────────────────────
#  Cluster digest
# ─────────────────────────────────────────────────────────────────────────
def compute_cluster_digest(cluster: Cluster, states: dict, recent_actions: dict[str, str]) -> dict:
    """Aggregate stats for one cluster.

    Args:
        cluster:        the cluster
        states:         dict[agent_id -> AgentState]
        recent_actions: dict[agent_id -> last action string ('buy'/'sell'/'hold'/'speak')]
    Returns:
        dict with summary fields the prompt can render.
    """
    member_states = [states[m] for m in cluster.members if m in states]
    if not member_states:
        return {"cluster_id": cluster.id, "cluster_name": cluster.name, "size": 0, "summary": "empty"}

    sentiments = [s.sentiment for s in member_states]
    avg_sent = sum(sentiments) / len(sentiments) if sentiments else 0.0
    bullish = sum(1 for s in sentiments if s > 0.2)
    bearish = sum(1 for s in sentiments if s < -0.2)
    neutral = len(sentiments) - bullish - bearish

    # Recent action distribution
    actions = [recent_actions.get(m, "hold") for m in cluster.members]
    action_counts = Counter(actions)
    n = len(actions)
    pct_buy = action_counts.get("buy", 0) / n if n else 0
    pct_sell = action_counts.get("sell", 0) / n if n else 0
    pct_hold = action_counts.get("hold", 0) / n if n else 0

    summary = (
        f"{cluster.name}: {bullish}/{len(sentiments)} 看多, "
        f"{bearish}/{len(sentiments)} 看空, "
        f"avg sentiment {avg_sent:+.2f}, "
        f"最近行动 buy={pct_buy:.0%} sell={pct_sell:.0%} hold={pct_hold:.0%}"
    )

    return {
        "cluster_id": cluster.id,
        "cluster_name": cluster.name,
        "size": len(cluster.members),
        "avg_sentiment": avg_sent,
        "pct_buy": pct_buy,
        "pct_sell": pct_sell,
        "pct_hold": pct_hold,
        "summary": summary,
    }


# ─────────────────────────────────────────────────────────────────────────
#  v0 hero peer graph + clusters (hand-wired for the 8 starter heroes)
# ─────────────────────────────────────────────────────────────────────────
def build_v0_social_graph(agents) -> SocialGraph:
    g = SocialGraph()

    # 1) Peer follow edges based on each agent's `follows` field
    for a in agents:
        for target in a.follows:
            g.add_follow(a.id, target)

    # 2) Extra hand-wired edges for v0
    extras = [
        # Paulson watches Schiff (he already does via follows, but explicit)
        ("T2-PAULSON-GOLD", "T4-KOL-SCHIFF"),
        # Brad follows the institutional traders too (watches big money via Reddit/CNBC)
        ("T5-FOMO-3421", "T2-PAULSON-GOLD"),
        # Bridgewater watches GS for liquidity color
        ("T2-BRIDGEWATER", "T2-GS-COMMODITY"),
        # 王阿姨 sees what Brad does indirectly (via her info diet — abstracted as a follow)
        ("T5-CN-DAMA-0807", "T2-GS-COMMODITY"),
    ]
    for follower, target in extras:
        g.add_follow(follower, target)

    # 3) Clusters
    g.define_cluster(
        "FOMO-US",
        "FOMO 散户 (美国)",
        ["T5-FOMO-3421"],
    )
    g.define_cluster(
        "CN-DAMA-WX",
        "中国大妈微信群",
        ["T5-CN-DAMA-0807"],
    )
    g.define_cluster(
        "CONTRARIAN",
        "怀疑论者圈",
        ["T5-CONTRARIAN-0042"],
    )
    g.define_cluster(
        "MACRO-HF",
        "宏观对冲基金",
        ["T2-BRIDGEWATER", "T2-PAULSON-GOLD"],
    )
    g.define_cluster(
        "BULLION-DESK",
        "做市桌（投行金属）",
        ["T2-GS-COMMODITY", "T2-HSBC-COMMODITY"],
    )

    return g
