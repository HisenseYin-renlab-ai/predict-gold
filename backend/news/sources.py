"""News source registry — each source maps to one or more UI channels (ECOSYSTEM.md §3.5).

The channel IDs here MUST match `ui/data/simulation.js > CHANNELS` so the frontend
spread-graph can light up correctly when an event flows through.

Channel IDs (from UI):
  EVENT, BLOOMBERG, REUTERS, FT-WSJ, INST, CNBC, KOL-WEST,
  RD-GOLD, CN-MEDIA, WB-XHS, WX-GROUP, FOMO
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class NewsSource:
    id: str
    name: str
    kind: Literal[
        "rss",
        "reddit_json",
        "nitter_rss",
        "scrape",
        "sina_json",        # 新浪财经 feed.mix.sina.com.cn — result.data[]
        "eastmoney_json",   # 东方财富快讯 newsapi.eastmoney.com — news[]
        "jin10_jsonp",      # 金十数据 flash_newest.js — `var newest = [...]`
    ]
    url: str
    channel_id: str        # UI channel
    latency_min: int       # how long after real event we consider this delivered
    distortion: float      # 0 = accurate, 1 = full noise
    amplification: float   # emotion multiplier
    refresh_seconds: int = 120
    enabled: bool = True
    keywords_required: tuple[str, ...] = ()   # only keep items matching at least one
    keywords_block: tuple[str, ...] = ()


# Lowercase keywords to filter for gold-relevant news.
# Tightened to avoid false positives like "billions of dollars" / "6000万美元拿下世界杯版权"
# that the bare "dollar" / "美元" terms used to match. USD strength is still captured
# via dxy / dollar index / 美元指数 / 美元走强 etc.
GOLD_KEYWORDS = (
    # Gold (primary)
    "gold", "xau", "bullion", "spot gold", "gold etf",
    "黄金", "金价", "金条", "现货黄金", "金市",
    # Monetary policy / Fed
    "fed", "fomc", "federal reserve", "powell", "yellen", "bessent", "warsh", "miran",
    "美联储", "鲍威尔", "耶伦", "贝森特",
    "rate cut", "rate hike", "interest rate", "rate decision",
    "降息", "加息", "降准", "利率决议",
    "qe", "quantitative easing", "balance sheet",
    # Inflation / yields / safe haven
    "inflation", "cpi", "ppi", "stagflation",
    "通胀", "通货膨胀", "滞涨", "避险",
    "yields", "treasury", "国债",
    # USD strength specifically (NOT generic "dollar" / "美元")
    "dxy", "dollar index", "美元指数", "美元走强", "美元走弱",
    "dollar weakness", "dollar strength",
    # Geopolitical hotspots that historically move gold
    "geopolitical", "ukraine", "iran", "israel", "middle east",
    "地缘政治", "中东", "伊朗", "以色列", "乌克兰",
    # Central banks
    "central bank", "央行", "pboc", "ecb", "boj", "中国人民银行",
)

# Coarse-block list for noisy Chinese sources that aggregate sports / entertainment
# alongside finance. Cheap pre-filter before the keyword include-list runs.
CN_NOISE_BLOCK = (
    "世界杯", "演唱会", "电影", "票房", "篮球", "足球", "奥运", "综艺", "明星",
)


SOURCES: list[NewsSource] = [
    # ─── Tier 1: Official / Policy ─────────────────────────────────
    NewsSource(
        id="fed-press",
        name="Federal Reserve press releases",
        kind="rss",
        url="https://www.federalreserve.gov/feeds/press_all.xml",
        channel_id="EVENT",
        latency_min=0,
        distortion=0.0,
        amplification=1.0,
        refresh_seconds=300,
    ),
    NewsSource(
        id="fed-statements",
        name="Federal Reserve monetary policy statements",
        kind="rss",
        url="https://www.federalreserve.gov/feeds/press_monetary.xml",
        channel_id="EVENT",
        latency_min=0,
        distortion=0.0,
        amplification=1.2,
        refresh_seconds=600,
    ),

    # ─── Tier 2: Wire services ─────────────────────────────────────
    # Reuters killed their public RSS in 2025 (401/404). Bloomberg + MarketWatch
    # cover the same wire-speed slot.
    NewsSource(
        id="bloomberg-markets",
        name="Bloomberg markets",
        kind="rss",
        url="https://feeds.bloomberg.com/markets/news.rss",
        channel_id="BLOOMBERG",
        latency_min=2,
        distortion=0.05,
        amplification=1.1,
        refresh_seconds=180,
        keywords_required=GOLD_KEYWORDS,
    ),
    NewsSource(
        id="marketwatch-top",
        name="MarketWatch top stories (Dow Jones)",
        kind="rss",
        url="https://feeds.content.dowjones.io/public/rss/mw_topstories",
        channel_id="REUTERS",
        latency_min=3,
        distortion=0.08,
        amplification=1.1,
        refresh_seconds=180,
        keywords_required=GOLD_KEYWORDS,
    ),

    # ─── Tier 3: Mainstream financial media ────────────────────────
    NewsSource(
        id="cnbc-markets",
        name="CNBC markets",
        kind="rss",
        url="https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=10000664",
        channel_id="CNBC",
        latency_min=10,
        distortion=0.15,
        amplification=1.3,
        refresh_seconds=180,
        keywords_required=GOLD_KEYWORDS,
    ),
    NewsSource(
        id="ft-markets",
        name="FT markets",
        kind="rss",
        url="https://www.ft.com/markets?format=rss",
        channel_id="FT-WSJ",
        latency_min=5,
        distortion=0.05,
        amplification=1.0,
        refresh_seconds=300,
        keywords_required=GOLD_KEYWORDS,
    ),

    # ─── Tier 4: Social / forums ───────────────────────────────────
    NewsSource(
        id="reddit-gold",
        name="r/Gold",
        kind="reddit_json",
        url="https://www.reddit.com/r/Gold/new.json?limit=25",
        channel_id="RD-GOLD",
        latency_min=5,
        distortion=0.4,
        amplification=2.0,
        refresh_seconds=300,
    ),
    NewsSource(
        id="reddit-wallstreetsilver",
        name="r/WallStreetSilver",
        kind="reddit_json",
        url="https://www.reddit.com/r/Wallstreetsilver/new.json?limit=25",
        channel_id="RD-GOLD",
        latency_min=5,
        distortion=0.5,
        amplification=2.5,
        refresh_seconds=300,
    ),

    # ─── Tier 5: Chinese sources ───────────────────────────────────
    # 华尔街见闻 RSS was retired (the /apiv1/content/rss endpoint returns JSON 71404).
    # Replaced with three live mainland feeds that map to the personas we model:
    #   - 新浪财经 → mainstream urban readers
    #   - 东方财富快讯 → 散户/中国大妈 (the app they actually open)
    #   - 金十数据 → 中文 wire-flash (translated Reuters/Bloomberg, very fast)
    NewsSource(
        id="sina-finance",
        name="新浪财经 (markets roll)",
        kind="sina_json",
        # pageid=384 lid=2519 → 国际/市场 roll; carries explicit 黄金/白银 headlines.
        url="https://feed.mix.sina.com.cn/api/roll/get?pageid=384&lid=2519&num=50",
        channel_id="CN-MEDIA",
        latency_min=15,
        distortion=0.15,
        amplification=1.2,
        refresh_seconds=300,
        keywords_required=GOLD_KEYWORDS,
        keywords_block=CN_NOISE_BLOCK,
    ),
    NewsSource(
        id="eastmoney-kuaixun",
        name="东方财富 快讯",
        kind="eastmoney_json",
        url="https://newsapi.eastmoney.com/kuaixun/v2/api/list?column=102&limit=50",
        channel_id="CN-MEDIA",
        latency_min=10,
        distortion=0.2,
        amplification=1.4,            # retail-amplified
        refresh_seconds=240,
        keywords_required=GOLD_KEYWORDS,
        keywords_block=CN_NOISE_BLOCK,
    ),
    NewsSource(
        id="jin10-flash",
        name="金十数据 快讯",
        kind="jin10_jsonp",
        url="https://www.jin10.com/flash_newest.js",
        channel_id="CN-MEDIA",
        latency_min=2,
        distortion=0.05,
        amplification=1.0,
        refresh_seconds=120,
        keywords_required=GOLD_KEYWORDS,
        keywords_block=CN_NOISE_BLOCK,
    ),
]


def by_channel(channel_id: str) -> list[NewsSource]:
    return [s for s in SOURCES if s.channel_id == channel_id and s.enabled]


def all_enabled() -> list[NewsSource]:
    return [s for s in SOURCES if s.enabled]
