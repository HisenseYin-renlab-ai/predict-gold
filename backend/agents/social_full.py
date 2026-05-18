"""Programmatic social graph for the full 2000-agent roster.

Uses a SUBTYPE_AFFINITY matrix to wire follows + clusters at scale.
Power-law distribution: KOLs get many followers; retail follows few.
"""
from __future__ import annotations

import logging
import random
from collections import defaultdict

from .agent import Agent
from .social import SocialGraph

log = logging.getLogger(__name__)


# Subtype → list of (target_subtype, prob, max_follows_from_target)
# Read: "If you are X, you might follow some agents of subtype Y with probability P,
#        picking up to N of them."
SUBTYPE_FOLLOW_AFFINITY: dict[str, list[tuple[str, float, int]]] = {
    # ─── T1 — only follow each other + wire media ─────────────────
    "T1-FED-MEMBER":          [("T1-FED-MEMBER", 0.30, 5), ("T4-WIRE-MEDIA", 0.20, 3)],
    "T1-ECB-MEMBER":          [("T1-ECB-MEMBER", 0.30, 5), ("T4-WIRE-MEDIA", 0.20, 3)],
    "T1-EM-CB-GOVERNOR":      [("T1-EM-CB-GOVERNOR", 0.20, 3), ("T4-WIRE-MEDIA", 0.15, 2)],

    # ─── T2 — institutional peers + wire ──────────────────────────
    "T2-INVESTMENT-BANK":     [("T2-INVESTMENT-BANK", 0.30, 8), ("T2-MID-HF", 0.15, 3), ("T4-WIRE-MEDIA", 0.50, 5)],
    "T2-SOVEREIGN-FUND":      [("T2-SOVEREIGN-FUND", 0.40, 5), ("T2-INVESTMENT-BANK", 0.20, 3), ("T2-MID-HF", 0.10, 2)],
    "T2-ETF-ISSUER":          [("T2-INVESTMENT-BANK", 0.30, 3), ("T2-HFT", 0.20, 2)],
    "T2-CTA-SYSTEMATIC":      [("T2-CTA-SYSTEMATIC", 0.20, 2)],   # mostly isolated
    "T2-HFT":                 [("T2-HFT", 0.30, 4), ("T2-INVESTMENT-BANK", 0.10, 2)],
    "T2-PRIVATE-BANK":        [("T2-INVESTMENT-BANK", 0.40, 4), ("T2-FAMILY-OFFICE", 0.30, 3)],
    "T2-FAMILY-OFFICE":       [("T2-MID-HF", 0.30, 3), ("T2-PRIVATE-BANK", 0.30, 3), ("T2-FAMILY-OFFICE", 0.15, 2)],
    "T2-INSURANCE":           [("T2-INSURANCE", 0.20, 2), ("T2-INVESTMENT-BANK", 0.20, 2)],
    "T2-PENSION":             [("T2-PENSION", 0.20, 2), ("T2-INVESTMENT-BANK", 0.20, 2)],
    "T2-MID-HF":              [("T2-MID-HF", 0.30, 6), ("T2-INVESTMENT-BANK", 0.30, 4), ("T4-WIRE-MEDIA", 0.30, 3), ("T4-KOL-WEST-NEUTRAL", 0.20, 2)],

    # ─── T3 — industry niche ──────────────────────────────────────
    "T3-GOLD-MINER":          [("T3-GOLD-MINER", 0.30, 5), ("T2-INVESTMENT-BANK", 0.10, 2)],
    "T3-REFINER":             [("T3-GOLD-MINER", 0.20, 2), ("T3-REFINER", 0.30, 3)],
    "T3-JEWELER":             [("T3-JEWELER", 0.30, 3), ("T3-REFINER", 0.10, 1)],

    # ─── T4 — media follow each other ─────────────────────────────
    "T4-WIRE-MEDIA":          [("T4-WIRE-MEDIA", 0.30, 5), ("T1-FED-MEMBER", 0.10, 2)],
    "T4-KOL-WEST-PERMABULL":  [("T4-KOL-WEST-PERMABULL", 0.40, 5), ("T4-CONSPIRACY", 0.30, 3), ("T4-KOL-WEST-NEUTRAL", 0.10, 1)],
    "T4-KOL-WEST-NEUTRAL":    [("T4-KOL-WEST-NEUTRAL", 0.30, 4), ("T4-WIRE-MEDIA", 0.20, 2)],
    "T4-KOL-CN-MID":          [("T4-KOL-CN-MID", 0.30, 4)],
    "T4-PODCAST":             [("T4-KOL-WEST-PERMABULL", 0.40, 3), ("T4-KOL-WEST-NEUTRAL", 0.30, 2), ("T4-WIRE-MEDIA", 0.30, 2)],
    "T4-CONSPIRACY":          [("T4-KOL-WEST-PERMABULL", 0.50, 3), ("T4-CONSPIRACY", 0.40, 3)],

    # ─── T5 — retail follow KOLs + each other ─────────────────────
    "T5-FOMO":                [("T4-KOL-WEST-PERMABULL", 0.40, 3), ("T4-KOL-WEST-NEUTRAL", 0.10, 1), ("T4-PODCAST", 0.20, 2), ("T5-FOMO", 0.10, 3)],
    "T5-DIE-HARD-KOL":        [("T4-KOL-WEST-PERMABULL", 0.95, 2), ("T5-DIE-HARD-KOL", 0.10, 2)],
    "T5-CN-DAMA":             [("T4-KOL-CN-MID", 0.30, 2), ("T5-CN-DAMA", 0.20, 4)],
    "T5-STACKER":             [("T4-KOL-WEST-PERMABULL", 0.70, 3), ("T4-CONSPIRACY", 0.40, 2), ("T5-STACKER", 0.10, 2)],
    "T5-CONTRARIAN":          [("T4-KOL-WEST-PERMABULL", 0.80, 3), ("T4-KOL-WEST-NEUTRAL", 0.40, 2)],   # watches them to fade
    "T5-DCA-PASSIVE":         [],   # passive — follows almost nobody
    "T5-RUMOR-BELIEVER":      [("T4-CONSPIRACY", 0.50, 2), ("T5-RUMOR-BELIEVER", 0.20, 3)],
    "T5-CRYPTO-GOLD":         [("T4-KOL-WEST-NEUTRAL", 0.30, 2), ("T4-KOL-WEST-PERMABULL", 0.20, 1), ("T5-CRYPTO-GOLD", 0.15, 2)],
    "T5-MINER-SPEC":          [("T4-PODCAST", 0.30, 2), ("T4-KOL-WEST-PERMABULL", 0.20, 1), ("T5-MINER-SPEC", 0.20, 3)],
    "T5-FUTURES-GAMBLE":      [("T4-PODCAST", 0.15, 1), ("T5-FUTURES-GAMBLE", 0.20, 3)],
    "T5-IN-WEDDING":          [],
    "T5-FX-CRISIS":           [],
    "T5-OPTIONS-DEGEN":       [("T5-OPTIONS-DEGEN", 0.30, 3), ("T4-PODCAST", 0.10, 1)],
    "T5-COSTCO-GOLD":         [("T4-WIRE-MEDIA", 0.20, 1)],
    "T5-ROBINHOOD-GOLD":      [("T4-PODCAST", 0.20, 1), ("T5-ROBINHOOD-GOLD", 0.30, 3)],
}


# Cluster definitions: {cluster_id: {name, subtypes_to_include, max_size, count}}
# count = how many such cluster instances to create
CLUSTER_DEFS = [
    # WeChat-group style: small (5-15) clusters of CN-DAMA
    {"name": "中国大妈微信群", "id_prefix": "CL-DAMA-WX", "subtypes": ["T5-CN-DAMA"], "size": (5, 15), "count": 15},
    # Reddit r/Gold-style: large cluster of US retail
    {"name": "Reddit r/Gold subscribers", "id_prefix": "CL-RD-GOLD", "subtypes": ["T5-FOMO", "T5-STACKER", "T5-MINER-SPEC", "T5-OPTIONS-DEGEN"], "size": (200, 200), "count": 1},
    # Twitter follower cluster around big KOLs
    {"name": "KOL 死忠圈", "id_prefix": "CL-KOL-DIEHARD", "subtypes": ["T5-DIE-HARD-KOL"], "size": (15, 30), "count": 8},
    # Macro HF peer group
    {"name": "Macro HF peer group", "id_prefix": "CL-MACRO-HF", "subtypes": ["T2-MID-HF"], "size": (10, 25), "count": 6},
    # Bullion bank trading floor
    {"name": "Bullion desk", "id_prefix": "CL-BULLION", "subtypes": ["T2-INVESTMENT-BANK"], "size": (8, 15), "count": 6},
    # Stacker / 末日 sub-forum
    {"name": "末日囤金圈", "id_prefix": "CL-STACKER", "subtypes": ["T5-STACKER", "T4-CONSPIRACY", "T5-RUMOR-BELIEVER"], "size": (30, 60), "count": 3},
    # Indian wedding aunt network
    {"name": "印度家族黄金 WhatsApp 群", "id_prefix": "CL-IN-WEDDING", "subtypes": ["T5-IN-WEDDING"], "size": (5, 12), "count": 4},
    # FX-crisis local networks
    {"name": "货币危机本地圈", "id_prefix": "CL-FX-CRISIS", "subtypes": ["T5-FX-CRISIS"], "size": (10, 20), "count": 2},
    # Crypto Twitter / Telegram gold-crypto bridge
    {"name": "Crypto-Gold Twitter", "id_prefix": "CL-CRYPTO-GOLD", "subtypes": ["T5-CRYPTO-GOLD"], "size": (20, 40), "count": 2},
    # 雪球 / 微博 中文财经圈
    {"name": "雪球财经讨论圈", "id_prefix": "CL-CN-XQ", "subtypes": ["T4-KOL-CN-MID"], "size": (10, 25), "count": 2},
]


def build_full_social_graph(agents: list[Agent], seed: int = 13) -> SocialGraph:
    """Generate a realistic ~10K-edge social graph over the full roster."""
    rng = random.Random(seed)
    g = SocialGraph()

    # Index agents by subtype (extract the subtype key from id prefix like "T5-FOMO-0001")
    by_subtype: dict[str, list[Agent]] = defaultdict(list)
    for a in agents:
        # Subtype key = id without the trailing -NNNN
        parts = a.id.rsplit("-", 1)
        if len(parts) == 2 and parts[1].isdigit():
            by_subtype[parts[0]].append(a)
        else:
            # Hero agent — bind by their literal id
            by_subtype[a.id].append(a)

    # ─── 1. Subtype-affinity follows ────────────────────────────────
    edge_count = 0
    for follower_subtype, affinity_list in SUBTYPE_FOLLOW_AFFINITY.items():
        followers = by_subtype.get(follower_subtype, [])
        if not followers:
            continue
        for f in followers:
            for target_subtype, prob, max_follows in affinity_list:
                # With probability `prob`, pick up to max_follows from target_subtype
                if rng.random() > prob:
                    continue
                target_pool = by_subtype.get(target_subtype, [])
                if not target_pool:
                    continue
                k = rng.randint(1, max_follows)
                picks = rng.sample(target_pool, min(k, len(target_pool)))
                for t in picks:
                    if t.id == f.id:
                        continue
                    g.add_follow(f.id, t.id)
                    edge_count += 1

    # ─── 2. Hero-targeted follows: pop retail follows specific hero KOLs ───
    # Brad already follows Schiff, etc. — augment by having KOL-like heroes
    # collect more followers from retail subtypes.
    hero_kols = ["T4-KOL-SCHIFF"]   # the one info-only hero in seed
    for hero_id in hero_kols:
        if hero_id not in {a.id for a in agents}:
            continue
        # 30% of FOMO + 60% of DIE-HARD-KOL + 50% of STACKER follow this hero
        for f in by_subtype.get("T5-FOMO", []):
            if rng.random() < 0.30:
                g.add_follow(f.id, hero_id)
                edge_count += 1
        for f in by_subtype.get("T5-DIE-HARD-KOL", []):
            if rng.random() < 0.60:
                g.add_follow(f.id, hero_id)
                edge_count += 1
        for f in by_subtype.get("T5-STACKER", []):
            if rng.random() < 0.50:
                g.add_follow(f.id, hero_id)
                edge_count += 1
        # Contrarians fade this hero
        for f in by_subtype.get("T5-CONTRARIAN", []):
            if rng.random() < 0.70:
                g.add_follow(f.id, hero_id)
                edge_count += 1

    # ─── 3. Clusters ───────────────────────────────────────────────
    cluster_count = 0
    for cdef in CLUSTER_DEFS:
        eligible: list[Agent] = []
        for st in cdef["subtypes"]:
            eligible.extend(by_subtype.get(st, []))
        if not eligible:
            continue
        for i in range(cdef["count"]):
            size = rng.randint(*cdef["size"])
            size = min(size, len(eligible))
            members = rng.sample(eligible, size)
            cluster_id = f"{cdef['id_prefix']}-{i:02d}"
            g.define_cluster(cluster_id, f"{cdef['name']} #{i:02d}", [m.id for m in members])
            cluster_count += 1
            # Cluster members also weakly follow each other (peer effect)
            for m in members:
                # Each member follows 1-3 random other members in same cluster
                peers = [x for x in members if x.id != m.id]
                k = min(rng.randint(1, 3), len(peers))
                for p in rng.sample(peers, k):
                    g.add_follow(m.id, p.id)
                    edge_count += 1

    log.info("social graph: %d follow-edges, %d clusters", edge_count, cluster_count)
    return g
