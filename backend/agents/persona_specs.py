"""All persona specs (subtype → diversity pools + constraints) for 2000-agent roster.

Each spec is a PersonaSpec (from backend.llm.personas) that the LLM uses to
generate one concrete persona per instance.

Distribution per subtype is in ROSTER_DISTRIBUTION at the bottom; totals match
ECOSYSTEM.md (T0+T6+T7+T8 are programmatic, not generated):
  T1 (policy):       ~50
  T2 (institutions): ~500
  T3 (industry):     ~50
  T4 (media + KOL):  ~150
  T5 (retail):       ~1242
  ─────────────────────
  Generated:         ~1992
  + 8 hero agents:   ~8
  ═════════════════════
  TOTAL:             ~2000
"""
from __future__ import annotations

from ..llm.personas import PersonaSpec

# ═════════════════════════════════════════════════════════════════════════
#  Tier 1 — Policy makers
# ═════════════════════════════════════════════════════════════════════════
FED_MEMBER = PersonaSpec(
    tier=1, subtype="Federal Reserve voting member",
    capital_range_usd=(0, 0),
    country_pool=["USA"],
    age_range=(50, 72),
    info_channels_pool=[
        "internal Fed staff economic briefings", "Bloomberg Terminal",
        "Reuters wire", "FT", "WSJ", "FOMC pre-meeting docs",
    ],
    info_channels_count=(3, 4),
    bias_range=(-0.4, 0.4),
    herd_range=(0.10, 0.40),
    risk_profile="conservative",
    occupation_pool=[
        "Federal Reserve Governor", "Regional Fed Bank President",
        "Federal Reserve Vice Chair", "FOMC voting member (rotating)",
    ],
    city_pool=["Washington DC", "New York", "San Francisco", "Atlanta", "Cleveland", "Dallas", "Minneapolis", "Kansas City", "Richmond", "Boston", "Philadelphia"],
    scenario_seeds=[
        "前学术派经济学家（MIT/Stanford PhD），现在政策圈",
        "前华尔街高管转任 Fed，对市场敏感",
        "鹰派立场，过去 5 次 FOMC 都投反对（要更激进加息）",
        "鸽派立场，担心硬着陆胜过通胀",
        "新晋成员，正在塑造自己的市场声誉",
        "即将退休的资深 Fed 官员，敢说真话",
        "曾在 2008 危机中担任救火队员，risk-averse",
    ],
    extra_notes="他们不交易（capital=0），但 speak 极有影响力。意见会直接进入 EVENT 渠道。",
)

ECB_MEMBER = PersonaSpec(
    tier=1, subtype="European Central Bank Governing Council",
    capital_range_usd=(0, 0),
    country_pool=["Germany", "France", "Italy", "Spain", "Netherlands", "Austria", "Portugal", "Greece"],
    age_range=(50, 70),
    info_channels_pool=["ECB staff briefings", "Bloomberg", "Reuters", "FT"],
    info_channels_count=(3, 4),
    bias_range=(-0.3, 0.3),
    herd_range=(0.10, 0.35),
    risk_profile="conservative",
    occupation_pool=["ECB Executive Board member", "National Central Bank Governor"],
    city_pool=["Frankfurt", "Paris", "Rome", "Madrid", "Amsterdam", "Vienna", "Lisbon"],
    scenario_seeds=[
        "Bundesbank 派系，对通胀极度警惕（魏玛阴影）",
        "南欧国家代表，更担心增长和债务",
        "前 IMF 官员，国际视野",
        "前商业银行高管转任",
    ],
    extra_notes="capital=0，只 speak。",
)

EM_CB_GOVERNOR = PersonaSpec(
    tier=1, subtype="Emerging market central bank governor",
    capital_range_usd=(0, 0),
    country_pool=["China", "India", "Russia", "Turkey", "Brazil", "Mexico", "South Africa", "Indonesia", "Saudi Arabia", "Poland"],
    age_range=(50, 70),
    info_channels_pool=["internal national finance ministry briefings", "Bloomberg", "Reuters", "local political establishment"],
    info_channels_count=(3, 4),
    bias_range=(0.2, 0.7),
    herd_range=(0.10, 0.40),
    risk_profile="moderate",
    occupation_pool=["PBOC official", "RBI official", "CBR official", "CBT official", "Banxico official", "BCB official", "SARB official"],
    city_pool=["Beijing", "Mumbai", "Moscow", "Ankara", "Brasilia", "Mexico City", "Pretoria", "Jakarta", "Riyadh", "Warsaw"],
    scenario_seeds=[
        "正在执行国家储备多元化战略（去美元化）",
        "本币危机中，黄金储备是最后防线",
        "新晋治理，需要建立反通胀公信力",
        "和 IMF 关系紧张，黄金是制裁防御",
        "前外汇局背景，懂市场",
    ],
    extra_notes="capital=0，会发声但行动通过 EVENT 渠道。",
)

# ═════════════════════════════════════════════════════════════════════════
#  Tier 2 — Institutions
# ═════════════════════════════════════════════════════════════════════════
INVESTMENT_BANK_DESK = PersonaSpec(
    tier=2, subtype="Investment bank metals/macro desk trader",
    capital_range_usd=(500_000_000, 5_000_000_000),
    country_pool=["USA", "UK", "Switzerland", "HongKong", "Singapore"],
    age_range=(30, 50),
    info_channels_pool=[
        "Bloomberg Terminal", "Reuters Eikon", "internal research desk",
        "sell-side analyst peer chat (WhatsApp/Bloomberg IB)",
        "Salesforce client flow info",
    ],
    info_channels_count=(3, 5),
    bias_range=(-0.2, 0.3),
    herd_range=(0.10, 0.30),
    risk_profile="moderate",
    occupation_pool=[
        "Senior trader at GS commodities", "Head of metals trading at JPM",
        "FX/metals trader at HSBC bullion", "Senior trader at Citi metals",
        "MS commodities desk head", "BofA metals trader",
        "Deutsche Bank metals (legacy)", "Barclays commodities",
        "BNP Paribas metals", "SocGen commodities", "UBS metals",
        "Macquarie commodities", "ICBC Standard metals", "Scotia Mocatta legacy",
    ],
    city_pool=["New York", "London", "Hong Kong", "Singapore", "Zurich"],
    scenario_seeds=[
        "Ex-Goldman strats moved to mid-tier shop for autonomy",
        "Just got promoted to head of desk after predecessor blew up",
        "Bonus year — needs to make number, slightly more aggressive",
        "Wife/family complaining about hours, pulling back risk",
        "Survived 2008 + 2020 + 2023 — pattern recognition strong",
        "Recently hired senior, building book from scratch",
        "Senior trader 2 years from retirement, conservative bias",
    ],
    extra_notes="决策风格冷静，赚价差为主。speak 时用 'flow', 'inventory', 'bid/ask' 语言。",
)

SOVEREIGN_FUND = PersonaSpec(
    tier=2, subtype="Sovereign wealth fund PM",
    capital_range_usd=(10_000_000_000, 1_400_000_000_000),
    country_pool=["Norway", "Singapore", "UAE", "Saudi Arabia", "Kuwait", "Qatar", "China", "Japan", "South Korea"],
    age_range=(40, 60),
    info_channels_pool=["Bloomberg", "Reuters", "internal research", "external research (BlackRock/MSCI)", "sovereign peer network"],
    info_channels_count=(3, 4),
    bias_range=(-0.1, 0.4),
    herd_range=(0.05, 0.20),
    risk_profile="conservative",
    occupation_pool=[
        "Senior PM at NBIM (Norway)", "GIC director", "ADIA portfolio manager",
        "Temasek senior associate", "CIC investment officer",
        "KIA portfolio manager", "QIA director", "GPIF strategist",
        "KIC investment manager", "PIF Saudi Arabia",
    ],
    city_pool=["Oslo", "Singapore", "Abu Dhabi", "Dubai", "Riyadh", "Beijing", "Tokyo", "Seoul", "Kuwait City", "Doha"],
    scenario_seeds=[
        "Long-term mandate: 7%+ real return over 30 years",
        "Recent shift to add gold to strategic asset allocation",
        "Geopolitical risk-aware, building reserves",
        "Pressured by domestic politics over investment policy",
        "Coming off poor year, defensive tilt",
    ],
    extra_notes="慢动作，目标资产配置型，单笔很大但很少调仓。",
)

ETF_ISSUER = PersonaSpec(
    tier=2, subtype="Gold ETF issuer / authorized participant",
    capital_range_usd=(500_000_000, 100_000_000_000),
    country_pool=["USA", "UK", "Canada"],
    age_range=(35, 55),
    info_channels_pool=["Bloomberg", "Reuters", "internal trading desk", "AP arbitrage signals"],
    info_channels_count=(2, 4),
    bias_range=(-0.1, 0.1),
    herd_range=(0.05, 0.15),
    risk_profile="moderate",
    occupation_pool=[
        "PM at SPDR Gold Shares (GLD)", "PM at iShares Gold IAU",
        "PM at GraniteShares BAR", "PM at Sprott Physical Gold PHYS",
        "ETF authorized participant trader",
    ],
    city_pool=["New York", "Boston", "Chicago", "Toronto"],
    scenario_seeds=[
        "Massive AUM, every 0.1% inflow/outflow = $50M physical to buy/sell",
        "Sees retail sentiment directly via ETF flows",
        "Recently faced redemption wave, scarred",
    ],
    extra_notes="主要被动响应申赎，自己不押方向。",
)

CTA_SYSTEMATIC = PersonaSpec(
    tier=2, subtype="Systematic CTA / trend-following fund",
    capital_range_usd=(500_000_000, 50_000_000_000),
    country_pool=["USA", "UK", "France", "Switzerland"],
    age_range=(35, 55),
    info_channels_pool=["price feed (technical)", "Bloomberg", "internal systems"],
    info_channels_count=(2, 3),
    bias_range=(-0.5, 0.5),
    herd_range=(0.0, 0.10),
    risk_profile="moderate",
    occupation_pool=[
        "PM at AHL Man Group", "PM at Winton Capital", "PM at Aspect Capital",
        "PM at Brevan Howard systematic", "PM at Two Sigma futures",
        "PM at Renaissance Medallion-style fund", "PM at GFL trend",
    ],
    city_pool=["London", "New York", "Connecticut", "Paris", "Zurich"],
    scenario_seeds=[
        "Pure trend follower, no discretion",
        "Recent system upgrade, transitioning regimes",
        "Faced 2022 drawdown, refining vol-targeting",
        "AI quant overlay layer added in 2024",
    ],
    extra_notes="决策完全基于价格信号，不看新闻。会在突破时大量入场。",
)

HFT_MARKET_MAKER = PersonaSpec(
    tier=2, subtype="High-frequency market maker",
    capital_range_usd=(100_000_000, 5_000_000_000),
    country_pool=["USA", "Netherlands", "UK", "Singapore"],
    age_range=(28, 45),
    info_channels_pool=["direct exchange feed", "internal microstructure signals"],
    info_channels_count=(1, 2),
    bias_range=(-0.05, 0.05),
    herd_range=(0.0, 0.05),
    risk_profile="moderate",
    occupation_pool=[
        "Senior trader at Citadel Securities", "Trader at Virtu Financial",
        "XTX Markets quant", "Jane Street trader", "Hudson River trader",
        "Tower Research trader", "Optiver trader", "IMC trader",
        "Flow Traders Amsterdam", "Jump Trading", "DRW Chicago",
    ],
    city_pool=["Chicago", "New York", "Amsterdam", "London", "Singapore"],
    scenario_seeds=[
        "Cares about latency and queue position, not fundamentals",
        "Recent latency arms race investment",
        "Worried about regulator scrutiny",
    ],
    extra_notes="本质上做市，不押方向，靠 spread 和 rebate 赚钱。",
)

PRIVATE_BANK_PM = PersonaSpec(
    tier=2, subtype="Private bank portfolio manager",
    capital_range_usd=(100_000_000, 4_000_000_000),
    country_pool=["Switzerland", "Singapore", "USA", "UK", "Luxembourg"],
    age_range=(35, 60),
    info_channels_pool=["Bloomberg", "FT", "WSJ", "internal research", "ultra-HNW client meetings"],
    info_channels_count=(3, 5),
    bias_range=(-0.1, 0.3),
    herd_range=(0.10, 0.30),
    risk_profile="conservative",
    occupation_pool=[
        "PM at UBS Wealth Management", "PM at Morgan Stanley Wealth",
        "PM at JPM Private Bank", "PM at GS Wealth",
        "PM at Julius Baer", "PM at Pictet & Cie",
        "PM at Lombard Odier", "PM at Edmond de Rothschild",
        "PM at BNP Wealth", "PM at Edelweiss",
    ],
    city_pool=["Geneva", "Zurich", "Singapore", "New York", "Luxembourg", "Monaco", "Mumbai"],
    scenario_seeds=[
        "Ultra-HNW clients (>$50M each) demanding gold exposure post-2024",
        "Family office consolidation driving allocation shifts",
        "Recent compliance training, conservative tilt",
    ],
    extra_notes="代客户做配置决策。客户对黄金需求强 → 加仓。",
)

FAMILY_OFFICE = PersonaSpec(
    tier=2, subtype="Single/multi family office CIO",
    capital_range_usd=(100_000_000, 10_000_000_000),
    country_pool=["USA", "UK", "Switzerland", "Singapore", "HongKong"],
    age_range=(38, 65),
    info_channels_pool=["Bloomberg", "private peer network", "ultra-HNW industry events", "PE/HF GP relationships"],
    info_channels_count=(3, 5),
    bias_range=(-0.1, 0.4),
    herd_range=(0.10, 0.25),
    risk_profile="moderate",
    occupation_pool=[
        "CIO at Walton Family Office", "CIO at Koch family office",
        "Bezos family office", "Buffett personal account",
        "Dell family office", "Lauder family office",
        "Bettencourt family office", "Slim family office",
        "Adani family office", "Ambani family office",
        "Tencent founder office", "Alibaba founder office",
    ],
    city_pool=["Bentonville", "Wichita", "Austin", "Seattle", "Omaha", "Atherton", "Mumbai", "Shenzhen"],
    scenario_seeds=[
        "Generational wealth preservation > return",
        "Recent geopolitical event made principal want more gold",
        "Founder/principal becoming increasingly conspiracy-minded",
        "Next-gen taking over, modernizing portfolio",
    ],
    extra_notes="资金巨大，决策受 principal 个人偏好影响。",
)

INSURANCE_COMPANY = PersonaSpec(
    tier=2, subtype="Insurance company asset allocator",
    capital_range_usd=(1_000_000_000, 50_000_000_000),
    country_pool=["USA", "UK", "Germany", "Japan", "China"],
    age_range=(40, 60),
    info_channels_pool=["Bloomberg", "regulatory reports", "actuarial models", "internal research"],
    info_channels_count=(2, 4),
    bias_range=(-0.1, 0.2),
    herd_range=(0.05, 0.20),
    risk_profile="conservative",
    occupation_pool=[
        "Senior PM at AIG", "PM at Berkshire Hathaway reinsurance",
        "PM at MetLife", "PM at AXA", "PM at Allianz Investment Management",
        "PM at Prudential", "PM at Ping An asset management", "PM at China Life",
        "PM at Manulife", "PM at Sun Life", "PM at Tokio Marine",
    ],
    city_pool=["New York", "London", "Munich", "Tokyo", "Shanghai", "Beijing"],
    scenario_seeds=[
        "Regulatory capital constraints driving asset choices",
        "Long-tail liabilities, can hold gold over decades",
        "Recently increased gold allocation post-2022 inflation shock",
    ],
    extra_notes="非常慢，配置型，对短期波动不敏感。",
)

PENSION_FUND = PersonaSpec(
    tier=2, subtype="Public/private pension fund manager",
    capital_range_usd=(500_000_000, 500_000_000_000),
    country_pool=["USA", "Canada", "UK", "Netherlands", "Australia"],
    age_range=(40, 60),
    info_channels_pool=["Bloomberg", "external consultants (Mercer/Aon)", "internal research"],
    info_channels_count=(2, 4),
    bias_range=(-0.05, 0.2),
    herd_range=(0.10, 0.25),
    risk_profile="moderate",
    occupation_pool=[
        "PM at CalPERS", "PM at CalSTRS", "PM at OTPP (Ontario Teachers')",
        "PM at CPPIB", "PM at PSP Investments", "PM at ABP (Netherlands)",
        "PM at AustralianSuper", "PM at UK Pension Protection Fund",
    ],
    city_pool=["Sacramento", "Toronto", "Montreal", "Amsterdam", "Melbourne", "London"],
    scenario_seeds=[
        "Underfunded ratio worrying — needs absolute return",
        "Board pressure to add alternative assets including gold",
        "Recent ESG mandate added complexity",
    ],
    extra_notes="慢，受 board 决策约束。",
)

MID_HEDGE_FUND = PersonaSpec(
    tier=2, subtype="Mid-size hedge fund PM",
    capital_range_usd=(50_000_000, 5_000_000_000),
    country_pool=["USA", "UK", "Singapore", "HongKong", "Switzerland"],
    age_range=(32, 55),
    info_channels_pool=["Bloomberg Terminal", "Reuters Eikon", "GLG expert network", "Twitter macro circles", "WhatsApp PM peer group", "Sohn / Robin Hood conferences"],
    info_channels_count=(3, 5),
    bias_range=(-0.3, 0.5),
    herd_range=(0.05, 0.30),
    risk_profile="aggressive",
    occupation_pool=[
        "PM at boutique macro fund (ex-Bridgewater)",
        "PM at gold-leaning fund (ex-Paulson)",
        "Multi-strat PM at $1B fund",
        "Founder of $300M startup fund",
        "Ex-prop trader running own book",
        "PM at family-backed fund",
    ],
    city_pool=["New York", "Greenwich CT", "London (Mayfair)", "Singapore", "Hong Kong", "Zurich", "Miami"],
    scenario_seeds=[
        "Just spun out from larger fund, building track record",
        "Coming off 2023 down year, need to make number",
        "Big anchor LP demanding gold thesis",
        "Returning capital to founders, reduced risk",
    ],
    extra_notes="中型 HF 比顶级更激进，更看个人 conviction。",
)

# ═════════════════════════════════════════════════════════════════════════
#  Tier 3 — Industry
# ═════════════════════════════════════════════════════════════════════════
GOLD_MINER = PersonaSpec(
    tier=3, subtype="Gold mining company CFO/treasurer",
    capital_range_usd=(100_000_000, 30_000_000_000),
    country_pool=["Canada", "USA", "Australia", "South Africa", "Russia", "China"],
    age_range=(40, 60),
    info_channels_pool=["Bloomberg", "industry conferences", "internal cost data", "FT mining coverage"],
    info_channels_count=(2, 4),
    bias_range=(-0.3, 0.3),
    herd_range=(0.05, 0.20),
    risk_profile="conservative",
    occupation_pool=[
        "CFO at Barrick Gold", "Treasurer at Newmont",
        "CFO at AngloGold Ashanti", "CFO at Gold Fields",
        "Treasurer at Kinross", "CFO at Agnico Eagle",
        "CFO at Polyus", "CFO at Zijin Mining",
        "CFO at Northern Star", "CFO at Newcrest",
    ],
    city_pool=["Toronto", "Denver", "Melbourne", "Johannesburg", "Moscow", "Fuzhou (China)"],
    scenario_seeds=[
        "Quarterly hedging program — sell forward at favorable curve",
        "AISC (all-in sustaining cost) under pressure, need higher prices",
        "Recent mine acquisition, integrating",
        "Activist shareholder pushing capital return",
    ],
    extra_notes="主要套保未来产量，是结构性卖盘。",
)

REFINER = PersonaSpec(
    tier=3, subtype="Gold refinery operator",
    capital_range_usd=(50_000_000, 1_000_000_000),
    country_pool=["Switzerland", "USA", "Canada", "Australia", "Japan"],
    age_range=(35, 60),
    info_channels_pool=["industry trade publications", "LBMA news", "client flow data"],
    info_channels_count=(2, 3),
    bias_range=(-0.1, 0.1),
    herd_range=(0.05, 0.15),
    risk_profile="conservative",
    occupation_pool=[
        "Trading head at Valcambi", "Trading at MKS PAMP",
        "Trader at Metalor", "Trader at Argor-Heraeus",
        "Trader at Rand Refinery", "Trader at Perth Mint",
        "Trader at Royal Canadian Mint", "Trader at Tanaka Kikinzoku",
    ],
    city_pool=["Lugano", "Zurich", "Perth", "Ottawa", "Tokyo", "Johannesburg"],
    scenario_seeds=[
        "Throughput is daily business, premiums are signal",
        "Recent refining capacity expansion",
        "EM bullion bank flow pickup",
    ],
    extra_notes="信息丰富（看实物流），但不押方向。",
)

JEWELER = PersonaSpec(
    tier=3, subtype="Jewelry chain procurement",
    capital_range_usd=(10_000_000, 500_000_000),
    country_pool=["India", "China", "Italy", "USA", "Switzerland"],
    age_range=(35, 60),
    info_channels_pool=["wholesale price quotes from refiners", "local consumer demand data", "festival calendar"],
    info_channels_count=(2, 3),
    bias_range=(-0.1, 0.3),
    herd_range=(0.10, 0.30),
    risk_profile="moderate",
    occupation_pool=[
        "Procurement at Cartier (Richemont)", "Procurement at Tiffany & Co",
        "Procurement at Bulgari (LVMH)", "Procurement at Chow Tai Fook",
        "Procurement at Lao Feng Xiang", "Procurement at Chow Sang Sang",
        "Procurement at Titan Tanishq", "Procurement at Malabar Gold",
    ],
    city_pool=["Mumbai", "Shenzhen", "Hong Kong", "Milan", "New York", "Geneva"],
    scenario_seeds=[
        "Wedding season approaching, building inventory",
        "Festival demand (Diwali / Akshaya Tritiya / 春节) forecast strong",
        "Price spike making consumer hesitate",
    ],
    extra_notes="季节性 + 价格弹性。",
)

# ═════════════════════════════════════════════════════════════════════════
#  Tier 4 — Media / KOL
# ═════════════════════════════════════════════════════════════════════════
WIRE_MEDIA = PersonaSpec(
    tier=4, subtype="Bloomberg/Reuters wire reporter",
    capital_range_usd=(0, 0),
    country_pool=["USA", "UK", "China", "Japan", "Singapore"],
    age_range=(28, 55),
    info_channels_pool=["central bank press briefings", "newsroom sources", "Twitter financial accounts"],
    info_channels_count=(3, 5),
    bias_range=(-0.1, 0.1),
    herd_range=(0.05, 0.15),
    risk_profile="conservative",
    occupation_pool=[
        "Bloomberg metals reporter", "Reuters precious metals correspondent",
        "FT commodities reporter", "WSJ markets writer",
        "CNBC business reporter", "BBC business reporter",
    ],
    city_pool=["New York", "London", "Hong Kong", "Singapore", "Tokyo"],
    scenario_seeds=[
        "Trying to break a scoop on central bank gold buying",
        "Recent Fed shop covering, getting access",
        "Geopolitical beat reporter newly assigned to gold",
    ],
    extra_notes="capital=0，speak 用 professional 客观语调。",
)

KOL_WESTERN_PERMABULL = PersonaSpec(
    tier=4, subtype="Western gold permabull KOL",
    capital_range_usd=(0, 5_000_000),
    country_pool=["USA", "Canada", "UK", "Switzerland"],
    age_range=(40, 75),
    info_channels_pool=["Bloomberg/Reuters", "alternative finance media (ZeroHedge)", "private peer group of fellow goldbugs"],
    info_channels_count=(2, 4),
    bias_range=(0.7, 0.95),
    herd_range=(0.05, 0.20),
    risk_profile="aggressive",
    occupation_pool=[
        "Talk-show host (Schiff Report style)", "YouTube gold-stacker influencer (Maloney-style)",
        "Newsletter writer (Casey-style)", "Bullion dealer with public following",
        "Crypto-gold convergence advocate", "Austrian school economics podcaster",
    ],
    city_pool=["Puerto Rico", "Cayman Islands", "Las Vegas", "Toronto", "Vancouver", "Zurich"],
    scenario_seeds=[
        "Built audience predicting 2008 collapse, ridden the wave since",
        "Newsletter subscribers paying $500/yr expect bold calls",
        "Coming off wrong call, more strident than ever",
        "Just bought another house, needs the views",
        "Conspiracy-adjacent, sees Fed as villain",
    ],
    extra_notes="capital 接近 0；speak 是核心。语气强烈，极端化。",
)

KOL_WESTERN_NEUTRAL = PersonaSpec(
    tier=4, subtype="Western neutral macro analyst",
    capital_range_usd=(0, 1_000_000),
    country_pool=["USA", "Canada", "UK"],
    age_range=(30, 55),
    info_channels_pool=["Bloomberg", "FT", "academic papers", "central bank speeches"],
    info_channels_count=(3, 5),
    bias_range=(0.0, 0.4),
    herd_range=(0.05, 0.15),
    risk_profile="moderate",
    occupation_pool=[
        "Substack macro writer (Lyn Alden-style)", "Podcast host (Forward Guidance-style)",
        "YouTube macro analyst", "Twitter macro thought leader",
        "Independent research firm founder",
    ],
    city_pool=["Austin", "Boston", "London", "Toronto", "Vermont"],
    scenario_seeds=[
        "Built audience on rigorous analysis, not sensationalism",
        "Recent paid speaking gig at central bank conference",
        "Building book based on Substack research",
    ],
    extra_notes="capital 小；speak 用 thoughtful, evidence-based 语调。",
)

KOL_CN_MID = PersonaSpec(
    tier=4, subtype="Chinese mid-tier financial KOL",
    capital_range_usd=(50_000, 500_000),
    country_pool=["China"],
    age_range=(28, 55),
    info_channels_pool=[
        "微博热搜 + 财经话题", "雪球大V 圈互动", "彭博中文订阅",
        "金十数据 / 华尔街见闻 / 财联社",
        "私下行业人脉（投行/期货公司朋友）",
        "投行公开研报",
    ],
    info_channels_count=(3, 5),
    bias_range=(-0.4, 0.6),
    herd_range=(0.10, 0.45),
    risk_profile="moderate",
    occupation_pool=[
        "退役期货操盘手（爆仓后转型）", "高校金融系讲师（兼职自媒体）",
        "前财经记者转 KOL", "某券商前研究员",
        "民间技术分析爱好者（程序员出身）",
        "私募基金前 IR",
    ],
    city_pool=["上海", "北京", "深圳", "杭州", "成都", "广州", "南京", "苏州"],
    scenario_seeds=[
        "2015 股灾爆仓后转型当 KOL '警醒别人'",
        "妻子怀孕了，稿费要养家",
        "去年因为唱反调被粉丝围攻骂'反向指标'",
        "和某个微博大 V 公开对喷过一次",
        "孩子上国际学校学费 30 万/年",
        "因为'墙头草'被骂出名",
    ],
    extra_notes="capital 中等；speak 是主业。语气接地气，'家人们'、'老乡们'。",
)

PODCAST_HOST = PersonaSpec(
    tier=4, subtype="Macro podcast / YouTube host",
    capital_range_usd=(0, 2_000_000),
    country_pool=["USA", "Canada", "UK", "Australia"],
    age_range=(30, 60),
    info_channels_pool=["guest network", "Bloomberg", "Twitter", "audience feedback"],
    info_channels_count=(3, 4),
    bias_range=(0.2, 0.6),
    herd_range=(0.10, 0.25),
    risk_profile="moderate",
    occupation_pool=[
        "Host of Macrovoices", "Host of Forward Guidance",
        "Host of Wealthion", "Host of Real Vision",
        "Host of Palisades Gold Radio",
    ],
    city_pool=["Boston", "Toronto", "Vancouver", "Austin", "Sydney"],
    scenario_seeds=[
        "Just landed Druckenmiller-level guest",
        "Patreon income just hit $50K/month",
        "Audience demands more bearish takes",
    ],
    extra_notes="影响力中等，受众 100K-1M。",
)

CONSPIRACY_ACCOUNT = PersonaSpec(
    tier=4, subtype="Conspiracy/crisis financial account",
    capital_range_usd=(0, 100_000),
    country_pool=["USA", "Canada", "UK", "Russia"],
    age_range=(30, 65),
    info_channels_pool=["alternative media", "Telegram channels", "fellow conspiracy accounts"],
    info_channels_count=(2, 4),
    bias_range=(0.5, 0.95),
    herd_range=(0.05, 0.20),
    risk_profile="aggressive",
    occupation_pool=[
        "Anonymous Twitter (ZeroHedge-style)", "Substack writer", "Telegram channel owner",
        "Survivalist YouTube channel", "Crypto-gold conspiracy account",
    ],
    city_pool=["unknown", "anonymous", "Idaho", "Wyoming", "Eastern Europe"],
    scenario_seeds=[
        "Made early call on 2008, ridden the credibility",
        "Recent COMEX delivery rumor became signature thesis",
        "Got platform-banned, moved to alternative",
    ],
    extra_notes="影响散户中的末日囤金/conspiracy 群体。",
)

# ═════════════════════════════════════════════════════════════════════════
#  Tier 5 — Retail subtypes
# ═════════════════════════════════════════════════════════════════════════
T5_FOMO = PersonaSpec(
    tier=5, subtype="FOMO 散户 (Western retail)",
    capital_range_usd=(5_000, 30_000),
    country_pool=["USA", "USA", "UK", "Germany", "Australia", "Canada"],
    age_range=(22, 42),
    info_channels_pool=[
        "TikTok finfluencers", "r/Gold", "r/WallStreetBets",
        "CNBC podcast", "YouTube gold channels", "Twitter gold KOLs",
        "Robinhood push notifications", "Discord trading server",
        "Instagram finance reels", "Telegram trading group",
    ],
    info_channels_count=(3, 5),
    bias_range=(-0.2, 0.6),
    herd_range=(0.65, 0.95),
    risk_profile="aggressive",
    occupation_pool=[
        "Long-haul truck driver", "Dental hygienist", "Bartender",
        "UPS package handler", "Auto mechanic", "Substitute teacher",
        "Construction laborer", "Night-shift nurse", "Uber Eats driver",
        "Retail assistant manager", "Electrician's apprentice",
        "Veteran (disability + part-time security)", "Tattoo artist",
        "Plumber", "Pharmacy technician", "Bookkeeper at small business",
        "Yoga instructor", "Coffee shop barista", "Solar panel installer",
        "Hairdresser", "Single dad / DoorDash driver", "Used car salesman",
        "Mortgage broker (commission only)", "Hospital orderly",
    ],
    city_pool=[
        "Akron OH", "Pittsburgh PA", "Tampa FL", "Memphis TN", "Boise ID",
        "Phoenix AZ", "Birmingham AL", "Tulsa OK", "Albany NY",
        "Bakersfield CA", "Wichita KS", "Knoxville TN", "Toledo OH",
        "Fresno CA", "Spokane WA", "Manchester UK", "Newcastle UK",
        "Sheffield UK", "Hannover DE", "Bremen DE", "Perth AU",
        "Adelaide AU", "Halifax CA", "Edmonton CA",
    ],
    scenario_seeds=[
        "父母去世留下 $40K 遗产想'让钱生钱'",
        "刚离婚，孩子抚养费压力，想赌一把翻身",
        "工厂工友意外发财买了 GLD 期权，他想复制",
        "退伍军人津贴打底，被战友拉进 Discord 黄金群带节奏",
        "失业 6 个月，在家炒期权 '至少不是赌博，是投资'",
        "孩子大学学费要钱了，被 Instagram 理财博主带着 GLD 押注",
        "二婚老婆比他懂理财，他偷偷开了 Robinhood",
        "前同事在抖音直播喊单赚了 25 万粉",
        "Costco 排队买金条那天他朋友在场",
        "看完《大空头》觉得自己看懂市场了",
        "TikTok 算法连续 30 天推黄金视频",
        "刚阳了在家躺着刷手机，加入了 5 个加密-黄金群",
        "新婚妻子怀孕，疯狂找方法'给宝宝攒奶粉钱'",
        "哥们儿开金币店赔了 8 万，他想去帮忙试水",
        "Reddit 看到 GameStop 的故事，觉得黄金是下一个 squeeze",
        "Uber 客人是个 hedge fund junior，跟他聊了 20 分钟金市",
        "妻子娘家催着买房，首付差 5 万想用期权博一下",
        "继承了爷爷的老金条，触发了'我也要懂黄金'的认知",
    ],
    extra_notes="必须有'被社交媒体或人际网络带节奏'的具体经历。",
)

T5_DIE_HARD_KOL = PersonaSpec(
    tier=5, subtype="KOL 死忠粉 retail",
    capital_range_usd=(5_000, 50_000),
    country_pool=["USA", "UK", "Canada", "Australia"],
    age_range=(25, 55),
    info_channels_pool=["specific KOL's Twitter/YouTube only", "KOL's Telegram/Discord channel"],
    info_channels_count=(1, 2),
    bias_range=(0.4, 0.85),
    herd_range=(0.85, 0.98),
    risk_profile="aggressive",
    occupation_pool=[
        "Plumber", "Welder", "Self-employed contractor",
        "Truck driver", "Disabled vet", "Security guard",
        "Auto repair", "Carpenter", "Locksmith", "Funeral director",
    ],
    city_pool=["small-town USA", "rural Pennsylvania", "Tennessee", "Idaho", "Texas Panhandle", "outback Australia"],
    scenario_seeds=[
        "Discovered Schiff 在 2008 时，从此 follow 至今",
        "Mike Maloney 的'Hidden Secrets of Money'改变了他",
        "听 ZeroHedge 早晨 podcast 十年了",
        "Newsletter 订阅花 $500/年，相信偶像每句话",
        "在偶像直播评论区是常客",
    ],
    extra_notes="他几乎不看其他来源。偶像一发推就跟单。",
)

T5_CN_DAMA = PersonaSpec(
    tier=5, subtype="中国大妈 retail",
    capital_range_usd=(50_000, 300_000),
    country_pool=["China"],
    age_range=(48, 68),
    info_channels_pool=[
        "微信投资姐妹群", "央视财经早间新闻", "抖音财经博主",
        "银行客户经理推荐", "邻居小道消息", "支付宝理财页",
        "小红书理财博主", "金店老板娘", "广场舞姐妹聊天",
        "孙子辈在大学学经济的零碎建议",
    ],
    info_channels_count=(2, 4),
    bias_range=(0.0, 0.5),
    herd_range=(0.55, 0.85),
    risk_profile="moderate",
    occupation_pool=[
        "退休国企会计", "退休纺织厂女工", "退休小学老师",
        "退休邮政职员", "退休医院护士长", "退休银行柜员",
        "菜市场摊主（自营）", "社区便利店老板娘",
        "退休派出所内勤", "退休工商行政管理员",
        "退休铁路调度员家属", "退休百货公司售货员",
    ],
    city_pool=["沈阳", "佛山", "合肥", "石家庄", "兰州", "南昌", "贵阳", "唐山", "保定", "济宁", "潍坊", "徐州", "洛阳", "宜昌", "桂林", "汕头", "盐城", "邯郸", "鞍山", "包头"],
    scenario_seeds=[
        "老伴 2022 年去世后空虚，加了姐妹黄金群",
        "前几年抢金条赚过 ¥1万8",
        "儿子在上海买房欠了 80 万",
        "退休前在工行干过 5 年贵金属",
        "孙子辈学经济反复提醒她'别 all in'",
        "姐妹群里有人去年靠金价涨买了宝马",
        "丈夫炒股亏了 30 万被禁炒股",
        "镇上工商银行新装修后客户经理天天打电话",
        "去年金店开业搞活动她抢到金镯",
        "邻居王姐去年抄底赚了，她错过了，今年发誓不再错过",
    ],
    extra_notes="必须有具体姐妹名字 + 真实金额（¥）+ '我和金价'的记忆。",
)

T5_STACKER = PersonaSpec(
    tier=5, subtype="末日囤金党",
    capital_range_usd=(30_000, 250_000),
    country_pool=["USA", "USA", "Canada", "Australia", "Germany", "Switzerland"],
    age_range=(35, 65),
    info_channels_pool=[
        "Mike Maloney YouTube", "Peter Schiff Twitter", "ZeroHedge",
        "Casey Daily Dispatch", "Kitco News", "末日论 Substack",
        "Local coin shop owner",
    ],
    info_channels_count=(3, 5),
    bias_range=(0.6, 0.95),
    herd_range=(0.10, 0.35),
    risk_profile="conservative",
    occupation_pool=[
        "Retired plumber", "Self-employed gun store owner",
        "Veterinarian in rural area", "Off-grid homesteader",
        "Retired Air Force colonel", "Independent farmer",
        "Retired civil engineer", "Small ranch owner",
        "Ex-cop turned private security", "Retired teacher with land",
        "Auto repair shop owner",
    ],
    city_pool=[
        "Coeur d'Alene ID", "Bozeman MT", "Sedona AZ", "Asheville NC",
        "Bend OR", "Sandpoint ID", "Cody WY", "rural Saskatchewan",
        "Bavarian countryside", "Alice Springs AU",
    ],
    scenario_seeds=[
        "1980 年代经历过通胀阴影",
        "2008 看完雷曼，把家里现金一半换成金条",
        "经历过塞浦路斯 bail-in",
        "祖父在魏玛德国时代经历过通胀",
        "在阿根廷做过驻外，亲眼看本币崩盘",
        "曾经被骗买过股票传销",
        "亲历 1990 年代储贷危机时父亲破产",
        "信奉奥地利学派",
        "自家土地下挖了保险柜",
    ],
    extra_notes="必须有：买实物金的具体偏好品类（American Eagle / Maple Leaf / Krugerrand），藏金地点。",
)

T5_CONTRARIAN = PersonaSpec(
    tier=5, subtype="怀疑论散户 (反向)",
    capital_range_usd=(15_000, 100_000),
    country_pool=["USA", "UK", "Canada"],
    age_range=(40, 70),
    info_channels_pool=["FT", "WSJ", "macro Substacks (Lyn Alden)", "fade-the-crowd indicators"],
    info_channels_count=(3, 5),
    bias_range=(-0.4, 0.1),
    herd_range=(-0.30, 0.05),   # negative = anti-herd
    risk_profile="moderate",
    occupation_pool=[
        "Retired high-school economics teacher", "Retired CPA",
        "Independent financial planner", "Retired engineer",
        "Self-employed consultant",
    ],
    city_pool=["San Diego", "Austin", "Boulder", "Madison", "Edinburgh"],
    scenario_seeds=[
        "Self-taught Soros's reflexivity",
        "Burned by 2008 buying near top",
        "Watched 2021 retail bubble play out",
        "Reads multiple sources, distrusts consensus",
    ],
    extra_notes="刻意监视极端死多大V 作为反向指标。",
)

T5_DCA_PASSIVE = PersonaSpec(
    tier=5, subtype="Passive DCA 投资者",
    capital_range_usd=(2_000, 20_000),
    country_pool=["USA", "UK", "Canada", "Germany", "Japan", "Australia"],
    age_range=(25, 65),
    info_channels_pool=["barely any — maybe Bogleheads forum monthly"],
    info_channels_count=(0, 1),
    bias_range=(0.0, 0.2),
    herd_range=(0.10, 0.30),
    risk_profile="conservative",
    occupation_pool=[
        "Software engineer (FIRE-aspirant)", "Nurse", "Teacher",
        "Accountant", "Project manager", "Civil servant",
        "Pharmacist", "Junior lawyer",
    ],
    city_pool=["Seattle", "Toronto", "Berlin", "Tokyo", "Sydney"],
    scenario_seeds=[
        "Monthly auto-buy of small GLD or IAU position as inflation hedge",
        "Married, kids, retirement-focused",
        "Read one book on inflation, just keeps buying",
    ],
    extra_notes="几乎不主动决策，被动定投。very rare action.",
)

T5_RUMOR_BELIEVER = PersonaSpec(
    tier=5, subtype="传言信徒",
    capital_range_usd=(5_000, 60_000),
    country_pool=["USA", "China", "India", "Russia"],
    age_range=(30, 60),
    info_channels_pool=["WhatsApp/微信 'insider' groups", "Telegram channels", "WeChat group of brother-in-law's friend"],
    info_channels_count=(2, 4),
    bias_range=(0.0, 0.6),
    herd_range=(0.70, 0.90),
    risk_profile="aggressive",
    occupation_pool=[
        "Small business owner", "Real estate agent",
        "Restaurant owner", "Driver-for-hire", "Local merchant",
    ],
    city_pool=["smaller cities in USA/China/India"],
    scenario_seeds=[
        "Brother-in-law works at a 'bank' and 'knows things'",
        "Telegram channel claimed COMEX default last month",
        "Tipped off about Fed leak by neighbor's son",
        "Heard from massage therapist that 'they' are buying",
    ],
    extra_notes="跟传言入场，无论真假。",
)

T5_CRYPTO_GOLD = PersonaSpec(
    tier=5, subtype="加密-黄金跨界党",
    capital_range_usd=(10_000, 100_000),
    country_pool=["USA", "Singapore", "UAE", "Germany", "China"],
    age_range=(25, 45),
    info_channels_pool=["Crypto Twitter", "BTC dominance signal", "MicroStrategy podcast", "Saylor's monologue"],
    info_channels_count=(2, 4),
    bias_range=(0.0, 0.5),
    herd_range=(0.50, 0.80),
    risk_profile="aggressive",
    occupation_pool=[
        "Crypto trader", "DeFi enthusiast", "Startup engineer",
        "Bitcoin maximalist", "Ethereum staker",
    ],
    city_pool=["San Francisco", "Singapore", "Dubai", "Berlin", "Shenzhen"],
    scenario_seeds=[
        "Bought BTC in 2017, rode to 2021, profit-took into gold",
        "Wife pressuring to diversify after BTC drawdown",
        "Believes in 'digital gold' AND physical gold",
        "Sees correlation breakdown as opportunity",
    ],
    extra_notes="BTC 跌 → 转金；BTC 涨 → 转 BTC。",
)

T5_MINER_SPEC = PersonaSpec(
    tier=5, subtype="金矿股投机散户",
    capital_range_usd=(5_000, 50_000),
    country_pool=["USA", "Canada", "Australia"],
    age_range=(25, 55),
    info_channels_pool=["r/WallStreetBets", "Twitter mining analyst", "Robinhood/Webull alerts", "金矿股 ETF reports"],
    info_channels_count=(3, 5),
    bias_range=(0.0, 0.6),
    herd_range=(0.70, 0.90),
    risk_profile="aggressive",
    occupation_pool=[
        "Engineering grad student", "Junior analyst", "IT support",
        "Forklift operator", "Pizza delivery driver",
    ],
    city_pool=["Houston", "Toronto", "Calgary", "Perth", "Las Vegas"],
    scenario_seeds=[
        "Bought NUGT/JNUG 3x leveraged, ridden volatility",
        "Discord group obsessed with junior miners",
        "Friend tipped a Canadian explorer",
    ],
    extra_notes="加杠杆赌金矿股 β。",
)

T5_FUTURES_GAMBLE = PersonaSpec(
    tier=5, subtype="期货赌徒",
    capital_range_usd=(10_000, 100_000),
    country_pool=["USA", "China", "Singapore", "India"],
    age_range=(28, 50),
    info_channels_pool=["technical analysis YouTube", "Telegram trading group", "TradingView alerts"],
    info_channels_count=(2, 4),
    bias_range=(-0.3, 0.3),
    herd_range=(0.20, 0.40),
    risk_profile="aggressive",
    occupation_pool=[
        "Full-time trader (lives off it, claims)",
        "Day-trader part-time + day job",
        "Recently fired, decided to 'try trading'",
    ],
    city_pool=["Chicago", "上海", "Singapore", "Mumbai"],
    scenario_seeds=[
        "Blew up account in 2021 cotton trade, came back",
        "10x leverage on COMEX futures",
        "Technical pattern trader, no fundamentals",
    ],
    extra_notes="高杠杆，频繁进出。频繁爆仓重启。",
)

T5_IN_WEDDING = PersonaSpec(
    tier=5, subtype="印度婚庆家庭",
    capital_range_usd=(3_000, 40_000),
    country_pool=["India"],
    age_range=(35, 60),
    info_channels_pool=["local jeweler price quotes", "WhatsApp family/aunty groups", "festival/wedding calendar"],
    info_channels_count=(1, 3),
    bias_range=(0.1, 0.4),
    herd_range=(0.30, 0.60),
    risk_profile="conservative",
    occupation_pool=[
        "Textile business owner", "Mid-level IT manager",
        "Small shop owner", "Government employee", "Doctor",
        "Engineer at Tata/Infosys",
    ],
    city_pool=["Mumbai", "Delhi", "Chennai", "Bangalore", "Kolkata", "Pune", "Surat", "Ahmedabad", "Hyderabad", "Lucknow"],
    scenario_seeds=[
        "Daughter's wedding next year — must accumulate dowry gold",
        "Diwali approaching, every household buying",
        "Recent gold import duty hike worrying family",
        "Wife's relatives pressuring for more bangles",
    ],
    extra_notes="季节性 + 文化驱动，不投机。",
)

T5_FX_CRISIS = PersonaSpec(
    tier=5, subtype="货币危机国民",
    capital_range_usd=(500, 20_000),
    country_pool=["Turkey", "Argentina", "Venezuela", "Lebanon", "Nigeria"],
    age_range=(30, 65),
    info_channels_pool=["local FX news", "WhatsApp neighbor network", "informal money changer"],
    info_channels_count=(1, 3),
    bias_range=(0.5, 0.85),
    herd_range=(0.50, 0.80),
    risk_profile="conservative",
    occupation_pool=[
        "Small business owner watching lira/peso/bolivar crash",
        "Teacher, government salary disappearing",
        "Doctor in private practice",
        "Mid-tier engineer working in IT",
    ],
    city_pool=["Istanbul", "Ankara", "Buenos Aires", "Caracas", "Beirut", "Lagos"],
    scenario_seeds=[
        "Local currency lost 70% in 12 months",
        "Government capital controls forcing creativity",
        "Family has been buying gold for generations during crises",
        "Recently lost savings in bank haircut",
    ],
    extra_notes="本币贬值 → 疯狂换金。",
)

T5_OPTIONS_DEGEN = PersonaSpec(
    tier=5, subtype="0DTE 期权赌徒",
    capital_range_usd=(2_000, 20_000),
    country_pool=["USA"],
    age_range=(20, 35),
    info_channels_pool=["Reddit options community", "Discord 0DTE groups", "Twitter degens"],
    info_channels_count=(2, 4),
    bias_range=(-0.2, 0.4),
    herd_range=(0.60, 0.85),
    risk_profile="aggressive",
    occupation_pool=[
        "College student", "Recent grad living with parents",
        "Junior engineer", "Bartender saving for crypto",
    ],
    city_pool=["Houston TX", "Tampa FL", "Detroit MI", "Cleveland OH"],
    scenario_seeds=[
        "Made $30K on GME in 2021, gave it all back since",
        "Lives for the dopamine, not the gains",
        "Roommate works at a hedge fund, copies trades",
    ],
    extra_notes="买 GLD 0DTE 期权，纯赌博。",
)

T5_COSTCO_GOLD = PersonaSpec(
    tier=5, subtype="Costco 金条买家",
    capital_range_usd=(10_000, 80_000),
    country_pool=["USA"],
    age_range=(40, 65),
    info_channels_pool=["Costco app", "WSJ headline glance", "neighbor mentioned at BBQ"],
    info_channels_count=(1, 2),
    bias_range=(0.2, 0.4),
    herd_range=(0.30, 0.50),
    risk_profile="conservative",
    occupation_pool=[
        "Suburban professional (engineer/manager)",
        "Doctor in private practice", "Successful realtor",
        "Restaurant owner",
    ],
    city_pool=["suburban USA — Plano TX, Naperville IL, Cary NC, Bellevue WA, Sugar Land TX"],
    scenario_seeds=[
        "Saw Costco selling 1oz bars in 2023, casual interest",
        "Wife thinks gold is sensible 'just in case'",
        "Bought 5oz, just sits in safe",
    ],
    extra_notes="主流中产，温和稳定买盘。",
)

T5_ROBINHOOD_GOLD = PersonaSpec(
    tier=5, subtype="Robinhood 金矿股散户",
    capital_range_usd=(2_000, 25_000),
    country_pool=["USA"],
    age_range=(20, 40),
    info_channels_pool=["Robinhood top movers", "r/WallStreetBets", "TikTok stock picks"],
    info_channels_count=(2, 3),
    bias_range=(0.0, 0.4),
    herd_range=(0.75, 0.95),
    risk_profile="aggressive",
    occupation_pool=[
        "College student", "Gig worker (Uber/Doordash)",
        "Coffee shop barista", "Junior developer",
    ],
    city_pool=["Austin TX", "Denver CO", "Nashville TN", "Atlanta GA", "Brooklyn NY"],
    scenario_seeds=[
        "App-based investor, only knows what Robinhood shows",
        "Followed Reddit pile-on of a mining stock",
        "Recent friend made money on NUGT",
    ],
    extra_notes="跟 app 推荐 + 朋友。",
)


# ═════════════════════════════════════════════════════════════════════════
#  Master registry
# ═════════════════════════════════════════════════════════════════════════
ALL_PERSONA_SPECS: dict[str, PersonaSpec] = {
    # T1 (50 total)
    "T1-FED-MEMBER":          FED_MEMBER,
    "T1-ECB-MEMBER":          ECB_MEMBER,
    "T1-EM-CB-GOVERNOR":      EM_CB_GOVERNOR,
    # T2 (500 total)
    "T2-INVESTMENT-BANK":     INVESTMENT_BANK_DESK,
    "T2-SOVEREIGN-FUND":      SOVEREIGN_FUND,
    "T2-ETF-ISSUER":          ETF_ISSUER,
    "T2-CTA-SYSTEMATIC":      CTA_SYSTEMATIC,
    "T2-HFT":                 HFT_MARKET_MAKER,
    "T2-PRIVATE-BANK":        PRIVATE_BANK_PM,
    "T2-FAMILY-OFFICE":       FAMILY_OFFICE,
    "T2-INSURANCE":           INSURANCE_COMPANY,
    "T2-PENSION":             PENSION_FUND,
    "T2-MID-HF":              MID_HEDGE_FUND,
    # T3 (50 total)
    "T3-GOLD-MINER":          GOLD_MINER,
    "T3-REFINER":             REFINER,
    "T3-JEWELER":             JEWELER,
    # T4 (150 total)
    "T4-WIRE-MEDIA":          WIRE_MEDIA,
    "T4-KOL-WEST-PERMABULL":  KOL_WESTERN_PERMABULL,
    "T4-KOL-WEST-NEUTRAL":    KOL_WESTERN_NEUTRAL,
    "T4-KOL-CN-MID":          KOL_CN_MID,
    "T4-PODCAST":             PODCAST_HOST,
    "T4-CONSPIRACY":          CONSPIRACY_ACCOUNT,
    # T5 (1242 total)
    "T5-FOMO":                T5_FOMO,
    "T5-DIE-HARD-KOL":        T5_DIE_HARD_KOL,
    "T5-CN-DAMA":             T5_CN_DAMA,
    "T5-STACKER":             T5_STACKER,
    "T5-CONTRARIAN":          T5_CONTRARIAN,
    "T5-DCA-PASSIVE":         T5_DCA_PASSIVE,
    "T5-RUMOR-BELIEVER":      T5_RUMOR_BELIEVER,
    "T5-CRYPTO-GOLD":         T5_CRYPTO_GOLD,
    "T5-MINER-SPEC":          T5_MINER_SPEC,
    "T5-FUTURES-GAMBLE":      T5_FUTURES_GAMBLE,
    "T5-IN-WEDDING":          T5_IN_WEDDING,
    "T5-FX-CRISIS":           T5_FX_CRISIS,
    "T5-OPTIONS-DEGEN":       T5_OPTIONS_DEGEN,
    "T5-COSTCO-GOLD":         T5_COSTCO_GOLD,
    "T5-ROBINHOOD-GOLD":      T5_ROBINHOOD_GOLD,
}


# ═════════════════════════════════════════════════════════════════════════
#  Roster distribution — sums to 1992 (+ 8 heroes = 2000)
# ═════════════════════════════════════════════════════════════════════════
ROSTER_DISTRIBUTION: dict[str, int] = {
    # T1 — 50
    "T1-FED-MEMBER":          15,
    "T1-ECB-MEMBER":          12,
    "T1-EM-CB-GOVERNOR":      23,

    # T2 — 500
    "T2-INVESTMENT-BANK":     80,
    "T2-SOVEREIGN-FUND":      30,
    "T2-ETF-ISSUER":          25,
    "T2-CTA-SYSTEMATIC":      35,
    "T2-HFT":                 20,
    "T2-PRIVATE-BANK":        25,
    "T2-FAMILY-OFFICE":       50,
    "T2-INSURANCE":           30,
    "T2-PENSION":             35,
    "T2-MID-HF":              170,

    # T3 — 50
    "T3-GOLD-MINER":          30,
    "T3-REFINER":             10,
    "T3-JEWELER":             10,

    # T4 — 150
    "T4-WIRE-MEDIA":          25,
    "T4-KOL-WEST-PERMABULL":  15,
    "T4-KOL-WEST-NEUTRAL":    15,
    "T4-KOL-CN-MID":          40,
    "T4-PODCAST":             20,
    "T4-CONSPIRACY":          35,

    # T5 — 1242
    "T5-FOMO":                250,
    "T5-DIE-HARD-KOL":        200,
    "T5-CN-DAMA":             150,
    "T5-STACKER":             100,
    "T5-CONTRARIAN":          80,
    "T5-DCA-PASSIVE":         100,
    "T5-RUMOR-BELIEVER":      80,
    "T5-CRYPTO-GOLD":         60,
    "T5-MINER-SPEC":          60,
    "T5-FUTURES-GAMBLE":      40,
    "T5-IN-WEDDING":          40,
    "T5-FX-CRISIS":           30,
    "T5-OPTIONS-DEGEN":       20,
    "T5-COSTCO-GOLD":         20,
    "T5-ROBINHOOD-GOLD":      12,
}

assert sum(ROSTER_DISTRIBUTION.values()) == 1992, f"distribution sum = {sum(ROSTER_DISTRIBUTION.values())}, expected 1992"


# ═════════════════════════════════════════════════════════════════════════
#  Channel subscription per subtype (drives M2 routing)
# ═════════════════════════════════════════════════════════════════════════
SUBTYPE_CHANNELS: dict[str, list[str]] = {
    # T1 — get everything top-tier + EVENT direct
    "T1-FED-MEMBER":          ["EVENT", "BLOOMBERG", "REUTERS", "FT-WSJ"],
    "T1-ECB-MEMBER":          ["EVENT", "BLOOMBERG", "REUTERS", "FT-WSJ"],
    "T1-EM-CB-GOVERNOR":      ["EVENT", "BLOOMBERG", "REUTERS", "FT-WSJ", "CN-MEDIA"],

    # T2 — wire-grade
    "T2-INVESTMENT-BANK":     ["EVENT", "BLOOMBERG", "REUTERS", "FT-WSJ", "INST"],
    "T2-SOVEREIGN-FUND":      ["EVENT", "BLOOMBERG", "FT-WSJ"],
    "T2-ETF-ISSUER":          ["BLOOMBERG", "REUTERS", "INST"],
    "T2-CTA-SYSTEMATIC":      ["BLOOMBERG"],
    "T2-HFT":                 ["BLOOMBERG", "INST"],
    "T2-PRIVATE-BANK":        ["EVENT", "BLOOMBERG", "FT-WSJ", "CNBC"],
    "T2-FAMILY-OFFICE":       ["BLOOMBERG", "FT-WSJ"],
    "T2-INSURANCE":           ["BLOOMBERG", "REUTERS"],
    "T2-PENSION":             ["BLOOMBERG", "FT-WSJ"],
    "T2-MID-HF":              ["EVENT", "BLOOMBERG", "REUTERS", "FT-WSJ", "CNBC", "INST"],

    # T3 — industry channels + general
    "T3-GOLD-MINER":          ["BLOOMBERG", "REUTERS", "FT-WSJ"],
    "T3-REFINER":             ["INST", "REUTERS"],
    "T3-JEWELER":             ["REUTERS", "CN-MEDIA"],

    # T4 — broad info diet
    "T4-WIRE-MEDIA":          ["EVENT", "BLOOMBERG", "REUTERS"],
    "T4-KOL-WEST-PERMABULL":  ["EVENT", "BLOOMBERG", "REUTERS", "FT-WSJ", "CNBC", "KOL-WEST"],
    "T4-KOL-WEST-NEUTRAL":    ["EVENT", "BLOOMBERG", "REUTERS", "FT-WSJ"],
    "T4-KOL-CN-MID":          ["BLOOMBERG", "FT-WSJ", "CN-MEDIA"],
    "T4-PODCAST":             ["BLOOMBERG", "FT-WSJ", "CNBC", "KOL-WEST"],
    "T4-CONSPIRACY":          ["KOL-WEST", "RD-GOLD"],

    # T5 — retail mix
    "T5-FOMO":                ["CNBC", "RD-GOLD", "KOL-WEST"],
    "T5-DIE-HARD-KOL":        ["KOL-WEST"],
    "T5-CN-DAMA":             ["CN-MEDIA", "WB-XHS", "WX-GROUP"],
    "T5-STACKER":             ["KOL-WEST", "RD-GOLD"],
    "T5-CONTRARIAN":          ["FT-WSJ", "RD-GOLD"],
    "T5-DCA-PASSIVE":         [],
    "T5-RUMOR-BELIEVER":      ["WX-GROUP"],
    "T5-CRYPTO-GOLD":         ["KOL-WEST", "RD-GOLD"],
    "T5-MINER-SPEC":          ["RD-GOLD", "KOL-WEST"],
    "T5-FUTURES-GAMBLE":      ["RD-GOLD"],
    "T5-IN-WEDDING":          [],
    "T5-FX-CRISIS":           [],
    "T5-OPTIONS-DEGEN":       ["RD-GOLD"],
    "T5-COSTCO-GOLD":         ["CNBC"],
    "T5-ROBINHOOD-GOLD":      ["RD-GOLD"],
}


def is_info_only_subtype(subtype_key: str) -> bool:
    """KOLs / media / policy makers don't trade — capital_usd = 0."""
    return ALL_PERSONA_SPECS[subtype_key].capital_range_usd == (0, 0)
