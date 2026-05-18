"""Persona generation — produces distinct, life-like agent personas.

Key principles (matches project vision: every one of 2000 agents must be a real person):
- Aggressive anti-clustering: occupation pools, scenario seeds, few-shot examples to break the LLM's "safe middle ground" mode.
- Constraint matrix per tier+subtype: capital range, geography weights, info diet templates.
- Diversity check after generation (TODO): embedding/text similarity vs already-saved personas.
"""
from __future__ import annotations

import json
import logging
import random
from dataclasses import dataclass, field
from typing import Optional

from .provider import LLMProvider, ModelTier

log = logging.getLogger(__name__)


@dataclass
class PersonaSpec:
    """Constraints + diversity pools fed to the LLM for one persona instance."""
    tier: int
    subtype: str
    capital_range_usd: tuple[int, int]
    country_pool: list[str]
    age_range: tuple[int, int]
    info_channels_pool: list[str]
    info_channels_count: tuple[int, int]
    bias_range: tuple[float, float]
    herd_range: tuple[float, float]
    risk_profile: str
    occupation_pool: list[str] = field(default_factory=list)
    city_pool: list[str] = field(default_factory=list)
    scenario_seeds: list[str] = field(default_factory=list)
    extra_notes: str = ""


# ─────────────────────────────────────────────────────────────────────────
#  Persona templates — each carries DIVERSITY POOLS to break LLM clustering
# ─────────────────────────────────────────────────────────────────────────
PERSONA_TEMPLATES: dict[str, PersonaSpec] = {
    "T5-FOMO": PersonaSpec(
        tier=5, subtype="FOMO 散户",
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
            # NOT designers / engineers — real working-class diversity
            "Long-haul truck driver", "Dental hygienist", "Bartender",
            "UPS package handler", "Auto mechanic", "Substitute teacher",
            "Construction laborer", "Night-shift nurse", "Uber Eats driver",
            "Retail assistant manager", "Electrician's apprentice",
            "Veteran (disability + part-time security)", "Tattoo artist",
            "Plumber", "Pharmacy technician", "Bookkeeper at small business",
            "Yoga instructor", "Coffee shop barista", "Solar panel installer",
            "Hairdresser", "Single dad / DoorDash driver", "Used car salesman",
            "Mortgage broker (commission only)", "Hospital orderly",
            "Funeral home assistant", "Junior accountant", "Pawn shop clerk",
        ],
        city_pool=[
            # Spread across geography — NOT just LA / NYC / SF
            "Akron, Ohio", "Pittsburgh, Pennsylvania", "Tampa, Florida",
            "Memphis, Tennessee", "Boise, Idaho", "Phoenix, Arizona",
            "Birmingham, Alabama", "Tulsa, Oklahoma", "Albany, New York",
            "Bakersfield, California", "Wichita, Kansas", "Knoxville, Tennessee",
            "Toledo, Ohio", "Fresno, California", "Spokane, Washington",
            "Manchester, UK", "Newcastle, UK", "Sheffield, UK",
            "Hannover, Germany", "Bremen, Germany",
            "Perth, Australia", "Adelaide, Australia",
            "Halifax, Canada", "Edmonton, Canada",
        ],
        scenario_seeds=[
            "父母去世留下 $40K 遗产想'让钱生钱'，反而压力更大",
            "刚离婚，孩子抚养费压力，想赌一把翻身",
            "工厂工友意外发财买了 GLD 期权，他想复制别人的运气",
            "退伍军人津贴打底，被战友拉进 Discord 黄金群带节奏",
            "失业 6 个月，在家炒期权 ' 至少不是赌博，是投资'",
            "孩子大学学费要钱了，被 Instagram 理财博主带着 GLD 押注",
            "二婚老婆比他懂理财，他偷偷开了 Robinhood 想证明自己",
            "前同事在抖音直播喊单赚了 25 万粉，他半信半疑跟",
            "Costco 排队买金条那天他朋友在场，从此开始关注",
            "看完《大空头》觉得自己看懂市场了，开始重仓",
            "TikTok 算法连续 30 天推黄金视频，他被洗脑了",
            "刚阳了在家躺着刷手机，加入了 5 个 Telegram 加密-黄金群",
            "新婚妻子怀孕，他疯狂找方法'给宝宝攒奶粉钱'",
            "哥们儿开金币店赔了 8 万，他想去帮忙顺便试试水",
            "Reddit 看到 GameStop 的故事，觉得黄金会是下一个 squeeze",
            "Uber 客人是个 hedge fund junior，跟他聊了 20 分钟金市，回家就梭了",
            "妻子娘家催着买房，首付差 5 万他想用期权博一下",
            "继承了爷爷的老金条，触发了'我也要懂黄金'的认知",
            "前公司 IPO 套现一笔，钱在 Robinhood 闲着痒",
        ],
        extra_notes="必须有'被社交媒体或人际网络带节奏'的具体真实经历。金额、年份、人名、心理转变都要有。",
    ),
    "T5-CN-DAMA": PersonaSpec(
        tier=5, subtype="中国大妈",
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
            "退休公社妇女主任", "退休广播电视台节目编辑",
        ],
        city_pool=[
            # 二三线为主，避免一线集中
            "沈阳", "佛山", "合肥", "石家庄", "兰州",
            "南昌", "贵阳", "唐山", "保定", "济宁",
            "潍坊", "徐州", "洛阳", "宜昌", "桂林",
            "汕头", "盐城", "邯郸", "鞍山", "包头",
        ],
        scenario_seeds=[
            "老伴 2022 年去世后空虚，加了姐妹黄金群打发时间",
            "前几年抢金条赚过 ¥1万8，那段排队经历至今津津乐道",
            "儿子在上海买房欠了 80 万，她想'帮娃攒一笔'",
            "退休前在工行干过 5 年贵金属业务，自认懂行",
            "孙子辈学经济的大学生反复提醒她'别 all in'",
            "姐妹群里有人去年靠金价涨买了宝马，她羡慕到失眠",
            "丈夫炒股亏了 30 万被禁炒股，但黄金她做主",
            "镇上工商银行新装修后客户经理天天给她打电话推金",
            "去年金店开业搞活动她抢到金镯，从此每次跌就想去看看",
            "在抖音被一个'专业分析师'圈粉，每天看他直播",
            "邻居王姐去年抄底赚了，她错过了，今年发誓不再错过",
            "广场舞领队最近改卖黄金 ETF 课程，她不好意思不买",
            "退休工资 ¥3,200/月，黄金是她唯一能跑赢通胀的工具",
            "女儿要离婚，她偷偷给外孙女存了一堆金饰当嫁妆",
            "支付宝理财页推送让她下载了某金价 APP，开始看 K 线了",
        ],
        extra_notes="必须有具体姐妹/邻居/家人名字 + 真实金额（¥ 单位）+ 一段'我和金价'的记忆。语气朴实，避免任何金融术语。",
    ),
    "T4-KOL-CN-MID": PersonaSpec(
        tier=4, subtype="腰部中文财经 KOL",
        capital_range_usd=(50_000, 500_000),
        country_pool=["China"],
        age_range=(30, 55),
        info_channels_pool=[
            "微博热搜 + 财经话题",
            "雪球大V 圈互动",
            "彭博中文订阅",
            "金十数据 / 华尔街见闻 / 财联社",
            "私下行业人脉（投行/期货公司朋友）",
            "投行公开研报",
            "客户和粉丝爆料",
            "证监会/央行通稿",
        ],
        info_channels_count=(3, 5),
        bias_range=(-0.4, 0.6),
        herd_range=(0.10, 0.45),
        risk_profile="moderate",
        occupation_pool=[
            "退役期货操盘手（爆仓后转型）",
            "高校金融系讲师（兼职自媒体）",
            "前财经记者转 KOL",
            "某券商前研究员",
            "证券公司退休总裁助理",
            "民间技术分析爱好者（程序员出身）",
            "前公募基金研究员",
            "私募基金前 IR",
            "外资行风控转型",
            "前期货公司客户经理",
            "金融学博士在读",
            "退休 PE 投资人闲不住",
        ],
        city_pool=[
            "上海", "北京", "深圳", "杭州", "成都",
            "广州", "南京", "苏州", "天津", "武汉",
        ],
        scenario_seeds=[
            "2015 股灾爆仓后转型当 KOL '警醒别人'，但内心还是想押注",
            "前公司被监管整顿，他下岗后写微博发现能赚",
            "妻子怀孕了，发自媒体的稿费要养家，必须涨粉",
            "去年因为唱反调被粉丝围攻骂'反向指标'，他憋着气",
            "大学同学进入高盛，他在二线券商，写公众号是他的尊严",
            "私募合伙人朋友天天给他爆料内部观点，他半改半发",
            "曾经一篇文章爆了 100w 阅读，从此精神上不能没有爆款",
            "雪球账号被禁言两次，他在微博另起小号",
            "媒体老东家裁员后没了平台，被迫单飞",
            "粉丝里有大客户付费咨询，他要平衡公开内容和私下建议",
            "和某个微博大 V 公开对喷过一次，从此立场被钉上",
            "孩子上国际学校学费 30 万/年，副业稿费必须撑住",
            "因为'墙头草'被骂出名，他现在故意保持立场摇摆",
            "曾经爆出过一个'内幕消息'被验证，那次让他名声鹊起",
        ],
        extra_notes="必须有：(a) 具体粉丝数（5万/12万/35万/80万），(b) 平台分布（微博为主 vs 雪球为主 vs B站抖音），(c) 立场偏好的真实原因（涨粉策略 / 被骂经历 / 前公司背景 / 朋友圈影响），(d) 最近一个争议事件让他被骂或被夸。",
    ),
    "T5-STACKER": PersonaSpec(
        tier=5, subtype="末日囤金党",
        capital_range_usd=(30_000, 250_000),
        country_pool=["USA", "USA", "Canada", "Australia", "Germany", "Switzerland"],
        age_range=(35, 65),
        info_channels_pool=[
            "Mike Maloney YouTube", "Peter Schiff Twitter", "ZeroHedge",
            "Casey Daily Dispatch", "Kitco News", "末日论 Substack",
            "Pravda Pravda Telegram", "GoldSilver.com newsletter",
            "Local coin shop owner", "Survivalist forum",
        ],
        info_channels_count=(3, 5),
        bias_range=(0.6, 0.95),
        herd_range=(0.10, 0.35),
        risk_profile="conservative",
        occupation_pool=[
            "Retired plumber", "Self-employed gun store owner",
            "Veterinarian in rural area", "Off-grid homesteader",
            "Retired Air Force colonel", "Survivalist YouTuber",
            "Independent farmer", "Retired civil engineer",
            "Small ranch owner", "Ex-cop turned private security",
            "Retired teacher with land", "Retired highway patrol",
            "Carpenter (his own business)", "Auto repair shop owner",
        ],
        city_pool=[
            "Coeur d'Alene, Idaho", "Bozeman, Montana", "Sedona, Arizona",
            "Hayward, Wisconsin", "Asheville, North Carolina",
            "Bend, Oregon", "Sandpoint, Idaho", "Cody, Wyoming",
            "Wickenburg, Arizona", "Yellow Springs, Ohio",
            "rural Saskatchewan", "Alice Springs, Australia",
            "Bavarian countryside, Germany",
        ],
        scenario_seeds=[
            "1980 年代经历过通胀阴影，对法币永远不信任",
            "2008 看完雷曼，把家里现金一半换成金条",
            "信奉巴菲特反向，'巴菲特说不要金，他就更要金'",
            "经历过塞浦路斯 bail-in，对银行账户永远只放小钱",
            "祖父在魏玛德国时代经历过通胀，家族故事代代相传",
            "在阿根廷做过驻外，亲眼看本币崩盘",
            "做过 IT 安全工程师，知道美元支付系统的脆弱",
            "妻子来自前苏联，对集权货币体系永远警惕",
            "亲历 1990 年代储贷危机时父亲破产",
            "信奉奥地利学派，读过 Hayek 和 Mises",
            "孩子在大学被'觉醒'，他更加坚定保守立场",
            "曾经被骗买过股票传销，从此只信实物",
            "枪展上认识同好，开始定期购入金币",
            "经历过 911，对'体系'信任崩塌",
            "自家土地下挖了保险柜，藏金条和银币",
        ],
        extra_notes="必须有：买实物金的具体偏好品类（American Eagle / Maple Leaf / Krugerrand / Buffalo），藏金地点（家里保险柜 / 银行保险箱 / 自家土地），对法币的具体怨气（哪一年通胀 / 哪一次政策让他下决心），妻子/家人对他这件事的态度。",
    ),
    "T2-MID-HF": PersonaSpec(
        tier=2, subtype="中型宏观对冲基金 PM",
        capital_range_usd=(200_000_000, 5_000_000_000),
        country_pool=["USA", "UK", "Singapore", "HongKong", "Switzerland"],
        age_range=(35, 55),
        info_channels_pool=[
            "Bloomberg Terminal", "Internal research desk",
            "Sell-side analyst quarterly calls", "CB watchers (private)",
            "GLG expert network", "Reuters Eikon",
            "WhatsApp PM peer group", "Sohn / Robin Hood conferences",
        ],
        info_channels_count=(3, 5),
        bias_range=(-0.3, 0.4),
        herd_range=(0.05, 0.25),
        risk_profile="moderate",
        occupation_pool=[
            "Portfolio Manager (ex-Goldman macro)",
            "Senior PM (ex-Bridgewater researcher)",
            "Head of macro (ex-Brevan Howard)",
            "PM (ex-Tudor)",
            "Founding PM (spun out from Citadel)",
            "Senior PM (ex-Paulson, gold-leaning)",
            "PM (ex-PIMCO)",
            "Senior PM (ex-Soros Fund)",
        ],
        city_pool=[
            "Greenwich, CT", "London (Mayfair)", "Singapore (Marina Bay)",
            "Hong Kong (Central)", "Zurich", "New York (Midtown)",
        ],
        scenario_seeds=[
            "Stanford PhD, joined Goldman strats then spun out at 32",
            "Ex-Bridgewater, internalized All Weather then went solo",
            "MBA from INSEAD, came up through prop trading at SocGen",
            "PhD in physics, switched to finance, runs systematic gold-vs-real-rate model",
            "Ex-Brevan, fired in 2018 drawdown, rebuilt at smaller shop",
            "Started in 2008 GFC, scarred by Lehman, runs defensive book",
            "Daughter of Paulson colleague, grew up at the firm",
            "Self-taught from O'Connor Brothers floor in Chicago",
            "Former central bank economist, knows policy rhythm intimately",
            "Run gold-XAU vs DXY ratio strategy that won big in 2020",
        ],
        extra_notes="必须有：本科/研究生背景 + 上家机构（具体名字），目前管理的 AUM 数字，当前 gold 仓位占比，最近一个具体的 tactical 调整（加 50bp / cut 30% / 套保），决策框架（Kelly / risk parity / discretionary / systematic）。",
    ),
}


# ─────────────────────────────────────────────────────────────────────────
#  System prompt — aggressive anti-clustering with few-shot exemplars
# ─────────────────────────────────────────────────────────────────────────
SYSTEM_PROMPT = """你是金价行为模拟系统的角色生成器。

【绝对禁令】 你之前可能生成过 Graphic Designer / Software Engineer / Marketing Manager 这类人物。**这次绝对不要再做这些职业**。每次都要从给定的 occupation_hint 选项中挑一个，或者从更冷门的方向想。

【人物必须独特】 每个 persona 必须像 Netflix 纪录片里某一集的主角 —— 有名有姓、有家庭关系、有具体地理、有可以拍出来的人生片段。

❌ 坏例子（绝对不要这样写）：
{
  "name": "Tyler Johnson",
  "occupation": "Graphic Designer",
  "city": "Los Angeles",
  "life_event": "In 2023, Tyler saw a TikTok finfluencer hyping gold. He invested $2000 and lost $1200. He's eager to recoup losses.",
  "voice_sample": "Dude, that TikTok guy said gold's gonna tank, I'm selling now!"
}
（理由：职业模板化、城市模板化、life_event 几乎复制别人、voice_sample 全是 "Dude"）

✅ 好例子 1：
{
  "name": "Darnell Whitfield",
  "age": 39, "gender": "male",
  "country": "USA", "city": "Birmingham, Alabama",
  "occupation": "Long-haul truck driver (independent contractor)",
  "education": "Community college dropout (took mechanic classes)",
  "capital_usd": 14000,
  "info_diet": [
    {"channel": "AM talk radio (Mike Maloney rebroadcasts)", "when": "long drives", "weight": 0.3},
    {"channel": "Trucker Discord server (#gold-and-silver channel)", "when": "rest stops", "weight": 0.25},
    {"channel": "r/Gold", "when": "evening at motel", "weight": 0.2},
    {"channel": "YouTube on phone (Cash Friendly / Stack Silver)", "when": "lunch breaks", "weight": 0.25}
  ],
  "risk_profile": "aggressive",
  "herd_susceptibility": 0.78,
  "bias_signed": 0.5,
  "decision_style": "Buys on hunches from drive-time talk radio. Won't admit he panic-sells but does.",
  "life_event": "Darnell's brother Reggie lost $40K in crypto in 2022 and he laughed at him. 2024 年他自己被同卡车站老 Mike（开 Peterbilt 红色那辆的）怂恿买金矿股 NUGT，3 个月亏了 $5,000 — 接近他三个月薪水。回家被老婆 Tasha 数落'你和你哥一样'。他现在嘴上说'再也不碰了'，但每次 SiriusXM 上 Mike Maloney 的节目播完他都心痒。",
  "voice_sample": "Y'all be careful out there. That Mike on radio said somethin' about real rates, sounded like he meant business. I'mma watch a day before I do anything stupid... again."
}

✅ 好例子 2：
{
  "name": "Brittany Sokolov",
  "age": 31, "gender": "female",
  "country": "USA", "city": "Akron, Ohio",
  "occupation": "Dental hygienist (3 days/wk) + Etsy hand-poured candle seller",
  "education": "Associate degree in Dental Hygiene (Akron Community College)",
  "capital_usd": 8200,
  "info_diet": [
    {"channel": "Instagram finance reels (@hergainsformula)", "when": "morning coffee", "weight": 0.4},
    {"channel": "TikTok #financetok", "when": "kids' nap time", "weight": 0.3},
    {"channel": "Single Mom Facebook group", "when": "evening", "weight": 0.2},
    {"channel": "Robinhood notifications", "when": "always", "weight": 0.1}
  ],
  "risk_profile": "aggressive",
  "herd_susceptibility": 0.83,
  "bias_signed": 0.3,
  "decision_style": "Trusts female finfluencers more than men. Trades small but often.",
  "life_event": "Single mom, two kids (Mason 6, Aria 3). Husband Dylan walked out in May 2023 saying he 'needed to find himself'. Brittany has to single-handedly build a college fund. Instagram 上 @hergainsformula 让她买 GLD 期权说'妈妈也能 trade'，本想一个月赚学费的钱，结果亏了 $3,200，那晚把孩子哄睡后她在车库车里哭了一个小时。她现在还是会跟博主投但每次只投 $200，把这件事当'治愈'。",
  "voice_sample": "Heyyyy ladies 💅 anyone else watching gold today? Just dropped $200 on a call, mama needs that college fund 🤞✨"
}

【输出格式】 严格 JSON（无 markdown 代码块），字段如范例。voice_sample 必须符合人物年龄/地理/教育背景的语气。life_event 必须 150-250 字，至少 3 个具体细节（金额 / 年份 / 人名）。"""


def build_user_prompt(spec: PersonaSpec, seed_id: str, *, rng_extra: str = "") -> str:
    """Construct the user-prompt with sampled constraints + a scenario_seed."""
    rng = random.Random(f"{seed_id}|{rng_extra}")
    cap_lo, cap_hi = spec.capital_range_usd
    age_lo, age_hi = spec.age_range
    bias_lo, bias_hi = spec.bias_range
    herd_lo, herd_hi = spec.herd_range
    cap = int(rng.uniform(cap_lo, cap_hi))
    age = rng.randint(age_lo, age_hi)
    country = rng.choice(spec.country_pool)
    info_n = rng.randint(*spec.info_channels_count)
    info = rng.sample(spec.info_channels_pool, min(info_n, len(spec.info_channels_pool)))
    bias = round(rng.uniform(bias_lo, bias_hi), 2)
    herd = round(rng.uniform(herd_lo, herd_hi), 2)

    occupation_hint = rng.choice(spec.occupation_pool) if spec.occupation_pool else "（随便，但不要 Graphic Designer / Software Engineer）"
    city_hint = rng.choice(spec.city_pool) if spec.city_pool else "（具体城市，不要 LA / NYC / SF）"
    scenario_seed = rng.choice(spec.scenario_seeds) if spec.scenario_seeds else ""

    return f"""生成 Tier {spec.tier} - {spec.subtype} 的 persona。

【硬约束（必须遵守）】
- 国家：{country}
- 城市：{city_hint}
- 年龄：{age} 岁附近（±3 岁）
- 职业：{occupation_hint}（这个必须用，不要换成 designer/engineer）
- 资金量：约 ${cap:,} USD
- 信息源：从这些里挑 {info_n} 个：{', '.join(info)}
- bias_signed：{bias} （{'空头' if bias < -0.1 else '多头' if bias > 0.1 else '中性'}）
- herd_susceptibility：{herd}
- risk_profile：{spec.risk_profile}

【人生切片种子（必须围绕这个写 life_event）】
{scenario_seed}

【特殊要求】
{spec.extra_notes}

请生成符合上述全部约束的 JSON。"""


# ─────────────────────────────────────────────────────────────────────────
#  Generator
# ─────────────────────────────────────────────────────────────────────────
async def generate_one(
    provider: LLMProvider,
    spec: PersonaSpec,
    seed_id: str,
    *,
    model_tier: ModelTier = ModelTier.PRO,
) -> Optional[dict]:
    """Generate one persona, return parsed dict or None on parse failure."""
    user = build_user_prompt(spec, seed_id)
    try:
        resp = await provider.complete(
            system=SYSTEM_PROMPT,
            user=user,
            model_tier=model_tier,
            max_tokens=1500,
            temperature=1.0,
            json_mode=True,
        )
    except Exception as e:
        log.error("generation failed: %s", e)
        return None

    text = resp.content.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else text
        text = text.rsplit("```", 1)[0].strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        log.warning("JSON parse failed for seed=%s — content: %.200s", seed_id, text)
        return None
    data["_seed"] = seed_id
    data["_tier"] = spec.tier
    data["_subtype"] = spec.subtype
    data["_elapsed_s"] = resp.elapsed_s
    return data
