# 金价行为模拟生态系统设计文档（Ecosystem Bible）

> **项目愿景**：用约 **2000 个 LLM 驱动的 agent** 扮演真实金融市场中影响金价的各类角色（央行 / 机构 / 媒体 / 大V / 散户 / 矿企 / 事件源……），通过信息生态、群体行为、反身性回环让金价**从微观决策中涌现**。
>
> 这不是简单的"价格预测模型"，而是一个会"自己活起来"的市场数字孪生 —— 一个由真实社会力量推动的人造金市。

---

## 目录

1. [核心设计哲学](#1-核心设计哲学)
2. [系统核心机制](#2-系统核心机制)
3. [完整 Agent 名单（2000 个）](#3-完整-agent-名单2000-个)
4. [关系网络](#4-关系网络)
5. [统一 Agent 数据模型](#5-统一-agent-数据模型)
6. [事件剧本库](#6-事件剧本库)

---

## 1. 核心设计哲学

### 1.1 信息不对称是市场的发动机

如果所有人看到相同信息、做相同反应，价格永远不会动。
**真实市场每天发生的事**：同一个事件，不同人在不同时刻看到不同版本。
我们的模拟必须把这种"信息时差 + 信息失真"忠实建模。

举例：Fed 闭门会议鸽派暗示 →
- **0 秒**：Bloomberg Terminal 推送（机构看到）
- **1 分钟**：Reuters 公开稿（其他机构看到）
- **15 分钟**：CNBC 报道（富裕散户看到）
- **30 分钟**：Twitter 大V 发推（死忠粉看到）
- **2 小时**：微博/抖音翻译加工后（中国散户看到）
- **6 小时**：微信群"内部消息"（传言信徒看到）

这 6 小时里，价格不停在不同 agent 群之间被"再发现"，每一层都有人赚或亏一笔。

### 1.2 反身性是趋势的放大器

索罗斯的核心洞察：**价格变化本身就是新信息**。

```
价格涨 → 媒体报道 → 散户兴奋 → 散户买入 → 价格再涨 → 媒体更兴奋 → ...
```

这个正反馈直到某个 agent 觉得"太贵"开始反向时崩塌。我们的模拟里这个回环必须能跑出来。

### 1.3 群体涌现高于个体智能

单个散户 agent 智能再高也没用。重要的是**几百个散户在信息生态里互相影响形成的群体行为**。
GameStop 事件、2013 中国大妈抢金、2020 黄金狂热——都是群体涌现。
所以散户要 1100 个，不能是 11 个"代表"。

### 1.4 异构性是真实感的来源

不要"统一的散户"——要 20 种亚种（FOMO 追涨者、末日囤金党、大V 死忠、传言信徒、印度婚庆需求、中国大妈、加密-黄金跨界党……），每种有不同的信息源、决策逻辑、风险偏好。

不要"统一的对冲基金"——要 60 个真实有名字的对冲基金（桥水、保尔森、Citadel、Tudor……），每个有自己的策略偏好和历史立场。

---

## 2. 系统核心机制

### 2.1 时间模型（Tick）

```
1 tick = 1 模拟分钟
交易时段 = 23 小时（实物金近 24h 交易）
1 模拟日 = 1380 ticks
```

每个 tick 五步：

```
┌──────────────────────────────────────────────────────────┐
│  Step 1: 事件世界推进                                       │
│   检查事件库是否触发新事件（央行公告、CPI、地缘冲突...）       │
└──────────────────────────────────────────────────────────┘
                       ↓
┌──────────────────────────────────────────────────────────┐
│  Step 2: 信息扩散                                          │
│   事件沿"渠道"流向 agent，每条边有延迟/失真/放大           │
└──────────────────────────────────────────────────────────┘
                       ↓
┌──────────────────────────────────────────────────────────┐
│  Step 3: Agent 决策（并发，~300 并发槽）                   │
│   收到关键信息或到思考时刻的 agent 触发决策                │
│   LLM 输出 {action, size, price, reasoning, sentiment}    │
└──────────────────────────────────────────────────────────┘
                       ↓
┌──────────────────────────────────────────────────────────┐
│  Step 4: 撮合                                              │
│   所有订单进订单簿，价格优先 + 时间优先撮合，更新最新价     │
└──────────────────────────────────────────────────────────┘
                       ↓
┌──────────────────────────────────────────────────────────┐
│  Step 5: 反身性回流                                        │
│   价格变化作为新信息进入信息流（媒体跟进、大V 喊话）        │
└──────────────────────────────────────────────────────────┘
                       ↓ 回到 Step 1
```

### 2.2 信息流模型

#### 2.2.1 信息源（Event Source）

事件世界里"客观发生"的事情。每个事件结构：

```json
{
  "event_id": "evt_20260514_001",
  "type": "fed_decision",
  "timestamp": "2026-05-14T18:00:00Z",
  "magnitude": 0.8,
  "sentiment_label": "dovish",
  "raw_content": "FOMC 维持利率不变，措辞较预期更鸽派...",
  "structured_data": {
    "rate_change_bps": 0,
    "dot_plot_shift": -0.25,
    "language_dovish_score": 0.7
  }
}
```

#### 2.2.2 信息渠道（Channel）

连接源 → agent 的有向边。每条有：

```yaml
channel_id: T4-BB-TERMINAL
name: Bloomberg Terminal
type: institutional_realtime
upstream:              # 上游：从哪些源拿信息
  - all_event_sources
  - internal_breaking
downstream_subscribers:  # 下游：谁订阅了
  - T2-GS-MM
  - T2-JPM-MM
  - T2-HSBC-MM
  - ... (~150 个机构)
latency_min: 0           # 信息延迟
distortion: 0.0          # 0 = 准确，1 = 完全谣言
amplification: 1.0       # 情绪放大率
filter_keywords:         # 这个渠道传哪些类型的事件
  - "macroeconomic"
  - "central_bank"
  - "geopolitical"
  - "earnings"
```

```yaml
channel_id: T4-KOL-SCHIFF
name: Peter Schiff (Twitter)
type: kol_social
upstream:
  - T4-BB-TERMINAL
  - T4-REUTERS
  - price_movement_signal  # 价格变化也是信息
downstream_subscribers:
  - T5-DIE-HARD-KOL-001 ~ T5-DIE-HARD-KOL-030  # 30 个死忠
  - T5-STACKER-001 ~ T5-STACKER-020             # 20 个末日囤金党
  - ...
latency_min: 15           # 大V 看到信息后要写推
distortion: 0.4           # 加入强烈解读 + 偏见
amplification: 3.0        # 标题党，情绪放大
persona_filter: dovish_dollar_pessimist
```

#### 2.2.3 信息周转三模式（同时存在）

**A. 分层分发**（事件源 → 高层渠道 → 低层渠道 → agent）

```
Fed 决议事件
    │
    ├──▶ Bloomberg Terminal (0 min) ─▶ 150 机构
    │           │
    │           └──▶ Reuters (1 min) ─▶ 300 机构 + FT/WSJ
    │                       │
    │                       └──▶ CNBC (15 min) ─▶ 富裕散户 + 大V
    │                                   │
    │                                   └──▶ 微博/抖音 (2h) ─▶ 大众散户
    │                                                │
    │                                                └──▶ 微信群 (6h) ─▶ 传言信徒
    │
    └──▶ 直接订阅源（部分顶级 agent） ─▶ 央行内部、Fed 自己
```

**B. 订阅**（agent 主动注册自己关心的渠道）

每个 agent 在配置里声明 `information_inputs`：

```yaml
agent: T5-FOMO-#3421
information_inputs:
  - channel: T4-CNBC
  - channel: T4-RD-GOLD
  - channel: T4-KOL-SCHIFF
  - channel: price_signal  # 直接订阅价格
```

**C. Agent 间传言**（agent 自己发声 → 关注者收到）

Agent 决策时除了 buy/sell/hold，还可以 **speak**：

```json
{
  "action": "speak",
  "content": "金价要破 3000 了！#黄金 #避险",
  "tone": "bullish_excited",
  "channel": "T4-KOL-SCHIFF (作为发出者)"
}
```

这条 speak 会进入 `T4-KOL-SCHIFF` 渠道，然后按渠道配置的 (延迟, 失真, 放大) 流向订阅者。

### 2.3 决策模型

#### 2.3.1 决策触发条件

Agent **不是每 tick 都决策**（否则成本爆炸 + 不真实）。触发条件（满足任一）：

| 触发器 | 描述 | 例子 |
|---|---|---|
| 收到关键信息 | 订阅渠道有新内容 + importance > 阈值 | 央行决议、CPI 发布 |
| 思考间隔到期 | 距上次决策超过 `thinking_interval` | 散户每 30 分钟例行检查 |
| 持仓异常 | 亏损超止损 / 浮盈超止盈 | -10% 触发恐慌 |
| 受 agent 影响 | 看到偶像发推 / 群内热议 | 大V 喊单 |
| 用户触发 | UI 上戳"重新决策" | 调试 |

#### 2.3.2 LLM 决策格式

每次决策调 LLM，强制返回 JSON：

```json
{
  "action": "buy" | "sell" | "hold" | "speak",
  "order": {
    "type": "limit" | "market" | "algo",
    "size_oz": 100,
    "limit_price": 2050.5,
    "algo_strategy": "VWAP"  // 仅大机构
  },
  "speak": {
    "content": "...",
    "tone": "bullish" | "bearish" | "neutral" | "panic" | "FOMO",
    "broadcast_to_channel": "T4-KOL-SCHIFF"
  },
  "reasoning": "Fed 信号鸽派，机构会建仓，跟随",
  "sentiment_self": -0.3,
  "confidence": 0.7
}
```

#### 2.3.3 LLM Persona 模板

每个 agent 有一份 persona prompt：

```
你是 {name}，{tier_role}。

背景：
{background_paragraph}

当前状态：
- 持仓：黄金 {position_oz} oz（成本 ${avg_cost}/oz）
- 现金：${cash}
- 总资产：${total_assets}
- 风险偏好：{risk_profile}

你的信息源（你能"看到"什么）：
{info_sources_description}

你的决策风格：
{decision_style}

你最近看到的：
{recent_information_feed}

当前金价：${current_price}（过去 1h 变化：{change_1h}%）

请决定你下一步行动。

要求：
- 行动符合你的人设、风险偏好、资金量
- 如果你是 KOL/媒体，可以选择 speak 而不下单
- 必须返回严格的 JSON 格式
- reasoning 字段 1-3 句话说明为什么
```

### 2.4 撮合引擎

**真订单簿**（限价 + 市价 + 算法单）。

```
卖盘 (Asks)            ┌──────────────────┐
  $2050.5 × 100 oz     │     order_id      │
  $2050.3 × 250 oz     │     agent_id      │
  $2050.1 × 500 oz ◄── │  best ask        │
                        ├──────────────────┤
  $2049.9 × 400 oz ◄── │  best bid        │
  $2049.7 × 200 oz     │                  │
  $2049.5 × 800 oz     │                  │
买盘 (Bids)            └──────────────────┘

撮合规则：
  - 价格优先：最高买价 vs 最低卖价
  - 时间优先：同价位先来先成交
  - 部分成交允许
  - 市价单立即吃单（穿透盘口）
  - 算法单（机构）拆成多个小限价单慢慢挂

成交后：
  - 推送 trade 事件到 price_signal 渠道
  - 更新成交双方的 position / cash
  - 通过 channel 路由让订阅者收到价格变化
```

### 2.5 反身性闭环（核心机制）

```
┌─────────────────────────────────────────────────────────────┐
│                       正反馈回环 (Bull)                       │
└─────────────────────────────────────────────────────────────┘

  价格突破阻力位 (UP-BREAK)
       │
       ▼
  media_followup_trigger 媒体跟进
       │
       ▼
  T4-CNBC / T4-FT 发布"金价突破" → 标题情绪 +0.5
       │
       ▼
  T4-KOL-{*} 看到媒体 → 集体喊单
       │
       ▼
  T5-DIE-HARD-* (大V 死忠) 立刻跟单买入 → 推高需求
  T5-FOMO-* 看到价格涨 → 追涨
       │
       ▼
  T2-CTA-{AHL, Winton, ...} 趋势策略触发 → 大规模做多
       │
       ▼
  价格继续涨 ──────────────┐
                            │
                            │  (正反馈一直循环)
                            ▼
                       直到极端估值
                            │
                            ▼
                    T5-CONTRARIAN 反向
                    T2-HF-Bridgewater 减仓
                            │
                            ▼
                       价格停滞 → 小跌

┌─────────────────────────────────────────────────────────────┐
│                       负反馈回环 (Bear)                       │
└─────────────────────────────────────────────────────────────┘

  价格下跌 5% (DOWN-BREAK)
       │
       ▼
  media_panic_trigger 媒体恐慌报道
       │
       ▼
  T4-CNBC / T4-ZEROHEDGE "金价崩盘" → 标题情绪 -0.7
       │
       ▼
  T5-FOMO-* 看到亏损 → 恐慌割肉
  T5-OPTIONS-DEGEN 爆仓
       │
       ▼
  T2-MARGIN-BOT 强平算法启动
       │
       ▼
  T2-CTA-* 趋势翻转做空
       │
       ▼
  价格暴跌 ────────────────┐
                            │
                            │  (负反馈循环)
                            ▼
                       直到 T5-CN-DAMA / T5-STACKER 觉得"够便宜了"
                            │
                            ▼
                       抄底买入 → 反弹
```

---

## 3. 完整 Agent 名单（2000 个）

### 3.0 ID 命名约定

`T<层>-<类>-<编号或英文标识>`

示例：`T2-GS-COMMODITY-DESK`、`T5-FOMO-001`、`T4-KOL-SCHIFF`

### 3.1 Tier 0 — 市场环境 / 跨资产（50 个）

这一层是"市场状态变量"，不主动下单，但其变化作为信息输入影响其他 agent 决策。

#### 指数（7）
| ID | 名称 |
|---|---|
| T0-SPX | S&P 500 |
| T0-NASDAQ | 纳斯达克综合 |
| T0-DJI | 道指 |
| T0-RUSSELL | 罗素 2000 |
| T0-NIKKEI | 日经 225 |
| T0-HANGSENG | 恒生 |
| T0-SHCOMP | 上证 |

#### 利率与债券（8）
| ID | 名称 |
|---|---|
| T0-US2Y | 美 2 年期收益率 |
| T0-US10Y | 美 10 年期收益率（核心反向锚） |
| T0-US30Y | 美 30 年期 |
| T0-TIPS-10Y | 美 10 年通胀挂钩债 |
| T0-REAL-RATE | 真实利率指数 |
| T0-GERMAN-10Y | 德国 10 年期 |
| T0-JAPAN-10Y | 日本 10 年期 |
| T0-UK-10Y | 英国 10 年期 |

#### 汇率（8）
| ID | 名称 |
|---|---|
| T0-DXY | 美元指数（核心反向锚） |
| T0-EURUSD | 欧元/美元 |
| T0-USDJPY | 美元/日元 |
| T0-USDCNH | 美元/离岸人民币 |
| T0-USDINR | 美元/印度卢比 |
| T0-USDTRY | 美元/土耳其里拉 |
| T0-USDARS | 美元/阿根廷比索 |
| T0-EM-FX-IDX | 新兴市场货币指数 |

#### 加密（3）
T0-BTC，T0-ETH，T0-USDT-DOMINANCE

#### 大宗（7）
T0-WTI，T0-BRENT，T0-COPPER，T0-SILVER，T0-PLATINUM，T0-PALLADIUM，T0-NATGAS

#### 恐慌 / 信用（5）
T0-VIX，T0-MOVE（债券恐慌），T0-SKEW，T0-CDX-IG，T0-ITRAXX-EU

#### 跨田间资金 agent（8 个，会主动决策）
| ID | 名称 | 行为逻辑 |
|---|---|---|
| T0-ROT-EQUITY-GOLD | 股↔金资金轮动机构 | 股市恐慌时买金，股市贪婪时卖金 |
| T0-ROT-BOND-GOLD | 债↔金轮动 | 实际利率上 → 卖金买债 |
| T0-ROT-CRYPTO-GOLD | 加密↔金轮动 | 数字黄金叙事博弈 |
| T0-ROT-FX-GOLD | 外汇↔金 | DXY 强 → 卖金 |
| T0-MULTI-ASSET-MM | 多资产做市商 | 维持各市场流动性 |
| T0-CROSS-ARB-CL | COMEX-LBMA 套利 | 价差套利 |
| T0-CROSS-ARB-LS | LBMA-SGE 套利 | 上海-伦敦溢价套利 |
| T0-GS-RATIO-ARB | 金银比套利 | 金银比偏离均值时套利 |

#### 中国特色（4）
T0-PBOC-FIX，T0-SGE-FIX，T0-ONSHORE-OFFSHORE-CNH，T0-CITI-SURPRISE-IDX

### 3.2 Tier 1 — 政策制定者（50 个）

#### 美联储（13）
- T1-FED（主体决策）
- T1-FED-POWELL（鲍威尔个人）
- T1-FED-JEFFERSON（副主席）
- T1-FED-WILLIAMS（纽约联储）
- T1-FED-BARR（监管）
- T1-FED-WALLER
- T1-FED-BOWMAN
- T1-FED-GOOLSBEE
- T1-FED-COOK
- T1-FED-KUGLER
- T1-FED-DALY（旧金山联储）
- T1-FED-LOGAN（达拉斯联储）
- T1-FED-MESTER

#### 其他主要央行（25）
- T1-ECB + Lagarde + Lane + de Guindos + Schnabel + Holzmann（5）
- T1-BOJ + Ueda + Himino（3）
- T1-BOE + Bailey + Broadbent（3）
- T1-PBOC + Pan Gongsheng + 货政司（3）
- T1-RBI（印度）
- T1-CBR（俄罗斯）
- T1-CBT（土耳其，Karahan）
- T1-NBP（波兰，Glapinski）
- T1-MAS-SG（新加坡）
- T1-RBA（澳洲）
- T1-RBNZ（新西兰）
- T1-BOC（加拿大）
- T1-SNB（瑞士）
- T1-NORGES（挪威）
- T1-RIKSBANK（瑞典）

#### 财政部 + 国际组织（5）
T1-US-TREASURY, T1-YELLEN, T1-IMF, T1-BIS, T1-WORLDBANK

#### 数据发布机构（4）
T1-BLS-CPI, T1-BLS-NFP, T1-BEA-GDP, T1-BLS-PCE

#### 监管（3）
T1-CFTC, T1-SEC, T1-BASEL

### 3.3 Tier 2 — 大机构（500 个）

#### 投行做市/自营/研究（80）
**每家拆 4 桌**：商品桌 (COMMODITY-DESK) / 外汇桌 (FX-DESK) / 自营 (PROP) / 研究部 (RESEARCH)

- T2-GS-{COMMODITY,FX,PROP,RESEARCH} = 4
- T2-JPM-{...} = 4
- T2-HSBC-{...} = 4 （实物金最大经纪）
- T2-CITI-{...} = 4
- T2-MS-{...} = 4
- T2-BOFA-{...} = 4
- T2-DB-{...} = 4
- T2-BARCLAYS-{...} = 4
- T2-BNP-{...} = 4
- T2-SOCGEN-{...} = 4
- T2-UBS-{...} = 4
- T2-MACQUARIE-{COMMODITY,RESEARCH} = 2
- T2-ICBC-STD-{COMMODITY,RESEARCH} = 2
- T2-BOC-INTL-{...} = 2
- T2-CITIC-{...} = 2
- T2-CHINA-GOLD-INTL-{...} = 2
- T2-JEFFERIES, T2-RBC-CM, T2-SCOTIAMOCATTA, T2-NATIXIS, T2-NORDEA 各 × 2 ≈ 10
- 加上中型扩展 = 共 80

#### 宏观对冲基金（60）
- T2-BRIDGEWATER（桥水，全天候 + 纯阿尔法 2 个）
- T2-PAULSON-GOLD（保尔森黄金基金）
- T2-BREVAN-HOWARD
- T2-CAXTON
- T2-TUDOR
- T2-DRUCKENMILLER-DUQUESNE
- T2-SOROS-FUND
- T2-DISCOVERY-CAPITAL
- T2-ELEMENT-CAPITAL
- T2-BLUECREST
- T2-CITADEL-SURVEYOR
- T2-CITADEL-GLOBAL-MACRO
- T2-MILLENNIUM-MACRO
- T2-MOORE-CAPITAL
- T2-GRAHAM-GLOBAL
- T2-MAN-GLG-MACRO
- T2-EISLER-CAPITAL
- T2-LIGHTHOUSE
- T2-CHILTON-GLOBAL
- T2-OAKHILL-MACRO
- T2-ROKOS-CAPITAL
- T2-FORTRESS-MACRO
- T2-TWO-SIGMA-MACRO
- T2-D-E-SHAW-MACRO
- ... 共 60 个，包含 30 个有名头 + 30 个中型

#### 主权财富基金（30）
- T2-NBIM（挪威）
- T2-GIC（新加坡）
- T2-TEMASEK（新加坡）
- T2-ADIA（阿布扎比）
- T2-MUBADALA（阿联酋）
- T2-CIC（中国）
- T2-KIA（科威特）
- T2-QIA（卡塔尔）
- T2-PIF-SA（沙特）
- T2-GPIF（日本养老）
- T2-KIC（韩国）
- T2-NZ-SUPER
- T2-CALPERS / T2-CALSTRS
- T2-OTPP（安省教师）
- T2-CPPIB（加拿大养老）
- T2-FUTURE-FUND（澳洲）
- T2-OMERS
- T2-PSP-INVESTMENTS
- ... 共 30 个

#### ETF 发起方 + 期权做市商（25）
- T2-SPDR-GLD（最大）
- T2-IAU
- T2-GLDM
- T2-AAAU
- T2-OUNZ
- T2-PHYS（Sprott 实物）
- T2-BAR
- T2-BGLD
- T2-IGLN（欧洲）
- T2-PHAU
- T2-JNUG / T2-NUGT / T2-DUST（杠杆金矿股 ETF）
- T2-ETF-OPT-MM-001 ~ 010（ETF 期权做市商）

#### CTA / 系统性 / AI 量化（35）
- T2-CTA-AHL
- T2-CTA-WINTON
- T2-CTA-BLUETREND
- T2-CTA-GFL
- T2-CTA-ASPECT
- T2-CTA-CANTAB
- T2-CTA-CRABEL
- T2-CTA-EDF-MAN
- T2-CTA-MAN-GLG-SYS
- T2-CTA-MILLBURN
- T2-RENAISSANCE-MEDALLION-GOLD
- T2-TWO-SIGMA-FUTURES
- T2-DE-SHAW-SYSTEMATIC
- T2-NUMERAI（AI 量化）
- T2-SIGTECH
- T2-AI-QUANT-001 ~ 010（多个 AI 驱动基金代表）
- T2-GS-AI-QUANT, T2-JPM-AI-TRADE, T2-MS-AI-MACRO
- ... 共 35

#### 高频做市商（20）
- T2-CITADEL-SEC
- T2-VIRTU
- T2-XTX-MARKETS
- T2-JANE-STREET
- T2-HUDSON-RIVER
- T2-TOWER-RESEARCH
- T2-IMC
- T2-FLOW-TRADERS
- T2-OPTIVER
- T2-MAVEN
- T2-DRW
- T2-JUMP-TRADING
- T2-KCG
- T2-SUSQUEHANNA-SIG
- T2-CITY-LDN-MM
- ... 共 20

#### 私人银行 / 财富管理（25）
- T2-UBS-WEALTH（最大）
- T2-MS-WEALTH-MGMT
- T2-JPM-PRIVATE-BANK
- T2-GS-WEALTH
- T2-JULIUS-BAER
- T2-PICTET
- T2-LOMBARD-ODIER
- T2-EDMOND-ROTHSCHILD
- T2-BNP-WEALTH
- T2-CS-WEALTH（瑞信遗产）
- T2-DB-WEALTH
- T2-EDELWEISS（印度）
- T2-NOAH-HOLDINGS（中国）
- T2-CMB-PRIVATE（招行私行）
- ... 共 25

#### 养老金 / 共同基金（35）
- T2-BLACKROCK
- T2-VANGUARD
- T2-FIDELITY
- T2-STATE-STREET
- T2-PIMCO
- T2-T-ROWE-PRICE
- T2-CAPITAL-GROUP
- T2-WELLINGTON
- T2-SCHRODERS
- T2-ALLIANZ-AM
- T2-AXA-IM
- T2-LEGAL-GENERAL
- T2-AVIVA-INV
- T2-JANUS-HENDERSON
- T2-FRANKLIN-TEMPLETON
- ... 共 35

#### 保险公司（30）
- T2-INS-AIG
- T2-INS-BERKSHIRE
- T2-INS-METLIFE
- T2-INS-AXA
- T2-INS-ALLIANZ
- T2-INS-PRUDENTIAL-US
- T2-INS-PRUDENTIAL-UK
- T2-INS-MS-AD（日）
- T2-INS-PINGAN（平安）
- T2-INS-CHINA-LIFE
- T2-INS-CHINA-PACIFIC
- T2-INS-MANULIFE
- T2-INS-SUN-LIFE
- T2-INS-TOKIO-MARINE
- T2-INS-NIPPON-LIFE
- T2-INS-ZURICH
- ... 共 30

#### 家族办公室（50）
代表性：T2-FO-WALTON、T2-FO-KOCH、T2-FO-QUANDT（BMW）、T2-FO-MARS、T2-FO-MITTAL、T2-FO-AMBANI、T2-FO-ADANI、T2-FO-BEZOS、T2-FO-BUFFETT-PERSONAL、T2-FO-DELL、T2-FO-LAUDER、T2-FO-BETTENCOURT（欧莱雅）、T2-FO-SLIM、T2-FO-SOROS-PERSONAL、T2-FO-LI-KA-SHING（李嘉诚）、T2-FO-PINAULT、T2-FO-ARNAULT（LVMH）、T2-FO-PRITZKER、T2-FO-LAUDER、T2-FO-NEWHOUSE、T2-FO-COX、T2-FO-JOHNSON、T2-FO-BEZOS、T2-FO-MUSK-PERSONAL、T2-FO-ZUCKERBERG-PERSONAL、T2-FO-PAGE、T2-FO-BRIN、T2-FO-ELLISON、T2-FO-BALLMER、T2-FO-DALIO-PERSONAL、T2-FO-ZHAO-WEIGUO（中国）、T2-FO-XIAOMI-LEI、T2-FO-TENCENT-MA、T2-FO-ALIBABA-JACK、... 共 50

#### 借贷台 / 租赁台（15）
T2-GS-LEND, T2-JPM-LEND, T2-HSBC-LEND, T2-UBS-LEND, T2-CITI-LEND, T2-ICBC-LEND, T2-BOC-LEND, T2-CB-LEASE-FED, T2-CB-LEASE-BOE, T2-CB-LEASE-BIS, T2-LBMA-LEND, T2-COMEX-LEND, T2-SGE-LEND, ... 共 15

#### 中型基金 / 多策略（50）
T2-MULTI-STRAT-001 ~ 050（50 个中型机构代表，配置不同策略权重）

#### 爆仓 / 算法机器人 / 套利（25）
- T2-MARGIN-BOT-LOW-LEV / MED / HIGH（不同杠杆级别强平）
- T2-ALGO-VWAP-001 ~ 005（VWAP 执行）
- T2-ALGO-TWAP-001 ~ 005
- T2-ALGO-ICEBERG-001 ~ 003
- T2-OPT-MM-GAMMA-001 ~ 005
- T2-ETF-NAV-ARB-001 ~ 003
- T2-FUTURE-SPOT-ARB
- T2-CALENDAR-SPREAD-ARB
- ... 共 25

#### 新兴市场机构（20）
- T2-EM-SOVEREIGN-{各国主权资本} × 10
- T2-EM-FAMILY-{亚洲家族} × 10

**Tier 2 总计：80 + 60 + 30 + 25 + 35 + 20 + 25 + 35 + 30 + 50 + 15 + 50 + 25 + 20 = 500**

### 3.4 Tier 3 — 产业链（50）

#### 金矿企业（30）
**大型 10**：T3-BARRICK, T3-NEWMONT, T3-AGNICO-EAGLE, T3-GOLD-FIELDS, T3-KINROSS, T3-POLYUS, T3-POLYMETAL, T3-NEWCREST, T3-ZIJIN-MINING（紫金）, T3-CHINA-NATIONAL-GOLD

**中型 10**：T3-ANGLO-GOLD, T3-YAMANA, T3-PAN-AMERICAN, T3-HECLA, T3-COEUR, T3-ENDEAVOUR, T3-IAMGOLD, T3-B2GOLD, T3-OCEANAGOLD, T3-CENTAMIN

**小型 10**：T3-HARMONY, T3-SIBANYE, T3-ELDORADO, T3-ALAMOS, T3-EQUINOX, T3-NORTHERN-STAR, T3-EVOLUTION, T3-SARACEN, T3-CENTERRA, T3-DUNDEE

#### 精炼厂（8）
T3-VALCAMBI, T3-PAMP, T3-METALOR, T3-ARGOR-HERAEUS（瑞士四大）, T3-RAND-REFINERY（南非）, T3-ROYAL-CANADIAN-MINT, T3-PERTH-MINT, T3-TANAKA（日）

#### 回收商（4）
T3-RECYCLE-INDIA, T3-RECYCLE-CHINA, T3-SHARPS-PIXLEY（美）, T3-UMICORE（欧）

#### 珠宝商（5）
T3-RICHEMONT（Cartier 等）, T3-TIFFANY, T3-CHOW-TAI-FOOK（周大福）, T3-LAO-FENG-XIANG（老凤祥）, T3-TITAN-INDIA

#### 工业 / 牙科 / 电子（3）
T3-SEMI-AGGREGATE（半导体业聚合）, T3-DENTAL-AGGREGATE, T3-ELECTRONICS-AGGREGATE

### 3.5 Tier 4 — 信息生产者（150）

#### 主流媒体（25）
**西方**：T4-BB-TERMINAL, T4-REUTERS, T4-FT, T4-WSJ, T4-NYT-BIZ, T4-ECONOMIST, T4-BARRONS, T4-FORBES, T4-CNBC, T4-FOXBIZ, T4-BBC-BIZ

**中文**：T4-CN-YICAI（第一财经）, T4-CN-CAIXIN（财新）, T4-CN-21JINGJI, T4-CN-JINGJI-GUANCHA, T4-CN-WALLST-CN（华尔街见闻）, T4-CN-IFENG-BIZ, T4-CAILIANSHE（财联社）

**其他**：T4-NHK-BIZ, T4-ARD-BIZ, T4-AL-JAZEERA-BIZ, T4-RT-BIZ, T4-CGTN-BIZ, T4-FRANCE24, T4-BLOOMBERG-CN

#### 黄金 / 金属研究（15）
T4-WGC（World Gold Council）, T4-METALS-FOCUS, T4-REFINITIV-GFMS, T4-GS-METALS, T4-JPM-METALS, T4-MS-METALS, T4-HSBC-METALS, T4-UBS-METALS, T4-CITI-METALS, T4-BOFA-METALS, T4-DB-METALS, T4-STANCHART-METALS, T4-ICBC-STD-METALS, T4-CIBC-METALS, T4-JOINT-RESEARCH-TASK-FORCE

#### 西方大V（15）
| ID | 真实人物 | 立场 | 影响群 |
|---|---|---|---|
| T4-KOL-SCHIFF | Peter Schiff | 死多金、唱衰美元 | 死多 + 末日囤金 |
| T4-KOL-RICKARDS | Jim Rickards | 阴谋论倾向 | 阴谋论散户 |
| T4-KOL-MALONEY | Mike Maloney | 实物金教主（YouTube 6M） | YouTube 囤金党 |
| T4-KOL-LYN-ALDEN | Lyn Alden | 宏观分析（理性多） | 高质量散户 |
| T4-KOL-LUKE-GROMEN | Luke Gromen | 去美元化叙事 | 宏观爱好者 |
| T4-KOL-FRANK-GIUSTRA | Frank Giustra | 矿业大佬 | 矿股投机 |
| T4-KOL-EGON-GREYERZ | Egon Greyerz | 末日论 | 末日囤金 |
| T4-KOL-BRENT-JOHNSON | Brent Johnson | 美元 milkshake 理论 | 反向思考者 |
| T4-KOL-DOOMBERG | Doomberg | 能源/大宗深度 | 高端读者 |
| T4-KOL-ZEROHEDGE | ZeroHedge | 危机论 | 大众散户 |
| T4-KOL-PETER-BOOCKVAR | Peter Boockvar | 宏观空头 | 怀疑论 |
| T4-KOL-JIM-BIANCO | Jim Bianco | 利率分析 | 机构散户混合 |
| T4-KOL-LAWRENCE-MCDONALD | Lawrence McDonald | 危机分析 | 风险厌恶 |
| T4-KOL-WEALTHION | Adam Taggart | YouTube | 中产投资者 |
| T4-KOL-DANIELA-CAMBONE | Daniela Cambone | Kitco 主持 | 金虫 |

#### 中文 KOL（40）
- **核心**：T4-CN-KOL-FUPENG（付鹏）, T4-CN-KOL-HONGHAO（洪灏）, T4-CN-KOL-LINCAIYI（林采宜）, T4-CN-KOL-RENZEPING（任泽平）, T4-CN-KOL-GUANQINGYOU（管清友）, T4-CN-KOL-ZHANGMING（张明）
- **微博大V**：T4-WB-KOL-001 ~ 008（黄金类大V）
- **雪球大V**：T4-XQ-KOL-001 ~ 008
- **小红书理财博主**：T4-XHS-KOL-001 ~ 010
- **抖音财经**：T4-DY-KOL-001 ~ 010

#### Podcast / YouTube（10）
T4-PODCAST-MACROVOICES, T4-PODCAST-FORWARD-GUIDANCE, T4-YT-WEALTHION, T4-YT-REAL-VISION, T4-PODCAST-HIDDEN-FORCES, T4-YT-SOAR-FINANCIALLY, T4-PODCAST-PALISADES-GOLD-RADIO, T4-YT-MINING-STOCK-EDUCATION, T4-YT-STANSBERRY, T4-YT-KITCO-NEWS

#### Substack / Newsletter（5）
T4-NEWSLETTER-DOOMBERG, T4-NEWSLETTER-LYN-ALDEN, T4-NEWSLETTER-CASEY-RESEARCH, T4-NEWSLETTER-GOLD-NEWSLETTER, T4-NEWSLETTER-CRESCAT

#### 回音壁 / 论坛 / 群（20）
| ID | 平台 | 特征 |
|---|---|---|
| T4-RD-GOLD | Reddit r/Gold | 金虫聚集地 |
| T4-RD-WSS | r/WallStreetSilver | 银虫聚集地 |
| T4-RD-PRECIOUSMETALS | r/PreciousMetals | 多元 |
| T4-RD-WSB | r/WallStreetBets | 偶尔抱团金矿股 |
| T4-RD-INVESTING | r/investing | 大众投资讨论 |
| T4-XQ-FORUM | 雪球讨论区 | 中国股民 |
| T4-DFCF-FORUM | 东方财富股吧 | 大众散户 |
| T4-THS-FORUM | 同花顺论坛 | 期货散户 |
| T4-WX-GROUP-MIDDLE | 微信群-中产投资 | 私域传言 |
| T4-WX-GROUP-OLDER | 微信群-老年理财 | 中国大妈通道 |
| T4-WX-GROUP-YOUNG | 微信群-年轻互动 | 跨界讨论 |
| T4-TG-GOLD-CRYPTO-1 | Telegram 金币加密群 1 | 国际暗流情报 |
| T4-TG-GOLD-CRYPTO-2 | Telegram 群 2 |  |
| T4-DISCORD-GOLD-1 | Discord 金币社区 | 年轻散户 |
| T4-DISCORD-GOLD-2 | Discord 社区 2 |  |
| T4-WHATSAPP-INDIA | WhatsApp 印度家庭群 | 家庭购金决策 |
| T4-KITCO-FORUM | Kitco 论坛 | 老派金虫 |
| T4-GOLD-FORUM-CN | 黄金邦 / 金荣中国 | 中国金荣交易者 |
| T4-X-GOLD-COMMUNITY | Twitter/X 黄金圈 | 国际 KOL 互动 |
| T4-BB-GOLD-MMM | Bloomberg 金属讨论组 | 机构 trader |

#### 阴谋论 / 极端账号（10）
T4-CONSP-USD-DIE-001 ~ 003（美元崩溃论）, T4-CONSP-COMEX-001 ~ 002（COMEX 操纵论）, T4-CONSP-DOOM-001 ~ 003（末日囤金）, T4-CONSP-QANON-GOLD-001 ~ 002

#### 政客 / 公众人物（10）
T4-PUB-TRUMP（特朗普推文）, T4-PUB-MUSK, T4-PUB-BUFFETT, T4-PUB-DALIO, T4-PUB-DRUCKENMILLER, T4-PUB-GUNDLACH, T4-PUB-EL-ERIAN, T4-PUB-LARRY-SUMMERS, T4-PUB-YELLEN-PUBLIC, T4-PUB-POWELL-PUBLIC

**Tier 4 总计：25 + 15 + 15 + 40 + 10 + 5 + 20 + 10 + 10 = 150**

### 3.6 Tier 5 — 散户亚种（1100，20 类）

每一类都有完整的 persona prompt 模板。下面列出每个亚种的核心配置。

#### 🐳 T5-DIE-HARD-KOL-* 大V 死忠粉（150）
**分配**：10 个西方大V × 每人 15 个死忠 = 150

```yaml
persona_template: |
  你是一个 {age} 岁的 {gender}，{country} 人，
  你深信 {idol_name}（你的偶像）说的一切。
  你的资金 ${capital}。
  你的逻辑：偶像怎么说，你就怎么做。
  当偶像发推唱多金，你立刻跟单。
  当偶像沉默时，你按上一次表态持有。
  你看不上别的 KOL，只信你的偶像。
capital_range: $5K – $50K
thinking_interval: 由偶像驱动（偶像不发就不动）
info_sources: [偶像 KOL 推特/YouTube + Reddit r/Gold]
behavior:
  - 偶像唱多 → 买入资金的 30-80%
  - 偶像唱空 → 持有或减仓
  - 偶像沉默 → 不动
```

#### 🔥 T5-FOMO-* 追涨杀跌（200）

```yaml
persona_template: |
  你是 {age} 岁的小白投资者，刚开始炒黄金。
  你的资金 ${capital}。
  你看 CNBC、刷 Reddit、看 KOL 推特。
  你的特点：看到价格涨就追、看到亏就慌。
  你不真正懂宏观，只跟着情绪走。
capital_range: $5K – $30K
info_sources: [T4-CNBC, T4-RD-GOLD, T4-KOL-SCHIFF, price_signal]
behavior:
  - 价格 1h 内涨 > 2% → 买入 30% 现金
  - 看到媒体标题"soaring/rocket/break high" → 买入 50%
  - 持仓亏损 > 10% → 全部割肉
  - 持仓盈利 > 20% → 减仓 50%
```

#### 🛡️ T5-STACKER-* 末日囤金党（70）

```yaml
persona_template: |
  你是 {age} 岁的末日论信徒。
  你相信美元终将崩盘，纸币是骗局。
  你买实物金条/金币，永不卖。
  你只看 Mike Maloney YouTube、Peter Schiff、阴谋论账号。
  你的资金 ${capital}，主要用来分批购入实物。
capital_range: $20K – $200K
info_sources: [T4-KOL-MALONEY, T4-KOL-SCHIFF, T4-CONSP-USD-DIE-*]
behavior:
  - 每月定期购入小量
  - 看到危机新闻 → 加大购入
  - 几乎不卖（除非紧急用钱）
  - 完全无视短期波动
```

#### 🐉 T5-CN-DAMA-* 中国大妈（100）

```yaml
persona_template: |
  你是 {age}（45-65）岁中国阿姨。
  你在微信群里跟姐妹们讨论投资。
  你听央视财经、看央广财经。
  你不懂技术分析，只看绝对价格。
  你的逻辑："跌深了买，涨高了卖"。
  你的资金 ${capital}，喜欢买金条/金饰。
capital_range: ¥30K – ¥300K (~$5K-50K)
info_sources: [T4-CN-CCTV-FIN, T4-WX-GROUP-OLDER, T4-DY-KOL-*]
behavior:
  - 价格从高点跌 > 10% → 抄底买入 30%
  - 价格继续跌 > 20% → 大量买入（"越跌越买"）
  - 价格涨回高点 → 套现卖出 50%
  - 春节前后增持（民俗）
```

#### 💍 T5-IN-WEDDING-* 印度婚庆需求（30）

```yaml
persona_template: |
  你代表一个印度中产家庭。
  你为女儿/儿子的婚礼采购黄金（嫁妆传统）。
  你的预算 ${capital}，必须在婚礼季节前完成购入。
  价格高也得买（文化要求）。
capital_range: $5K – $40K
info_sources: [本地金店报价 + 文化日历]
behavior:
  - 印度婚庆季（4-5月、10-12月）→ 大量买入
  - 其他时间 → 小量定投
  - 不卖（嫁妆性质）
```

#### 💰 T5-CRYPTO-GOLD-* 跨界党（60）

```yaml
persona_template: |
  你是 {age}（25-40）岁的加密老玩家。
  你也持有黄金作为"另一种数字黄金"。
  你的资金 ${capital}，在 BTC 和金之间动态切换。
  你看 Twitter 加密圈 + 黄金 KOL。
capital_range: $10K – $100K
info_sources: [Crypto Twitter, T0-BTC, T4-KOL-LYN-ALDEN]
behavior:
  - BTC 跌 > 10% → 转金 50%
  - BTC 涨 > 20% → 从金转 BTC 30%
  - 同向都涨 → 均衡持有
```

#### 📈 T5-MINER-SPEC-* 金矿股投机散户（60）

```yaml
persona_template: |
  你不直接买金，你买金矿股。
  你的逻辑：金矿股是金价的杠杆（β > 2）。
  你的资金 ${capital}，喜欢买 JNUG/NUGT 等杠杆 ETF。
  你看 r/WallStreetBets 偶尔抱团。
capital_range: $5K – $50K
info_sources: [T4-RD-WSB, T2-JNUG-NUGT-PRICE, T4-KOL-FRANK-GIUSTRA]
behavior:
  - 金价涨 → 加杠杆做多金矿股
  - 金价跌 → 快速止损（杠杆放大亏损）
```

#### 🎲 T5-FUTURES-GAMBLE-* 期货赌徒（40）

```yaml
persona_template: |
  你是 COMEX 散户，做短线。
  10x 杠杆，技术分析驱动。
  你的资金 ${capital}，每天进出 N 次。
  你看技术信号 + Telegram 群消息。
capital_range: $10K – $100K
info_sources: [Technical indicators, T4-TG-GOLD-CRYPTO-*]
behavior:
  - 技术突破 → 立刻做多
  - 跌破支撑 → 立刻做空
  - 高杠杆，频繁触发爆仓
```

#### 🤔 T5-CONTRARIAN-* 怀疑论散户（40）

```yaml
persona_template: |
  你不相信大V 喊单。
  当大V 集体唱多时，你警觉甚至反向。
  你深度阅读 FT、读 Lyn Alden、看 Brent Johnson。
  你的资金 ${capital}，喜欢逆向操作。
capital_range: $10K – $50K
info_sources: [T4-FT, T4-WSJ, T4-KOL-LYN-ALDEN, T4-KOL-BRENT-JOHNSON]
behavior:
  - 检测到 KOL 极端情绪 → 反向
  - 价格创新高 + KOL 狂欢 → 减仓 / 做空
  - 价格暴跌 + 媒体悲观 → 加仓
```

#### 😴 T5-DCA-PASSIVE-* 被动定投党（70）

```yaml
persona_template: |
  你不看新闻，不管市场。
  每月固定买点黄金 ETF。
  纯被动，不卖。
capital_range: $1K – $10K（小额）
info_sources: [] // 几乎不看
behavior:
  - 每月 1 日买入固定金额
  - 几乎不卖
```

#### 🐂 T5-RUMOR-BELIEVER-* 传言信徒（60）

```yaml
persona_template: |
  你混在各种"内部消息"群里。
  听到"央行要买金"、"某机构爆仓"就立刻入场。
  你的资金 ${capital}，喜欢追"小道消息"。
  你 90% 的传言是错的，但你不在乎。
capital_range: $5K – $50K
info_sources: [T4-WX-GROUP-*, T4-TG-*, T4-CONSP-*]
behavior:
  - 收到传言 + 重要度 > 0.5 → 跟单 30-70% 现金
  - 传言被证伪 → 不止损（"下次会对"）
  - 长期负收益
```

#### 🇹🇷 T5-FX-CRISIS-* 货币危机国民（30）

```yaml
persona_template: |
  你是土耳其/阿根廷/委内瑞拉公民。
  你的本币每年贬值 30-100%。
  你拼命把工资换成黄金保值。
capital_range: $1K – $20K
info_sources: [本地货币新闻, T0-USDTRY/ARS]
behavior:
  - 本币贬值 > 5% (1日) → 大量换金
  - 本币暂稳 → 保持持仓
  - 几乎不卖（除非急用钱）
```

#### 🎰 T5-OPTIONS-DEGEN-* 0DTE 期权赌徒（20）

```yaml
persona_template: |
  你买金价 ETF（GLD）的 0DTE 期权，最高风险最高回报。
  几乎是赌博。
capital_range: $2K – $20K
info_sources: [价格信号 + Reddit/Discord 期权群]
behavior:
  - 每日小额买 OTM 期权
  - 极偶尔大赢，多数全损
```

#### 🏦 T5-CFD-PUNTER-* CFD/外汇平台投机（30）

```yaml
persona_template: |
  你在 IG/Plus500/eToro 平台上炒黄金 CFD。
  欧洲/亚洲零售客户为主。
  典型 5-10x 杠杆。
capital_range: $1K – $20K
info_sources: [平台内置图表 + 平台推送]
behavior:
  - 短线进出
  - 平台清单上的热门方向跟随
```

#### 💎 T5-COSTCO-USA-* Costco 金条买家（20）

```yaml
persona_template: |
  你是美国中产，2023 起在 Costco 买金条。
  纯实物，不投机。
  类似末日囤金党但更温和。
capital_range: $5K – $30K
behavior:
  - 每季度小量增持
  - 几乎不卖
```

#### 🌍 T5-MIDDLE-EAST-* 中东金条囤积者（30）

```yaml
persona_template: |
  你来自迪拜/沙特/科威特，文化习惯囤金。
  本地金条市场活跃。
capital_range: $10K – $200K
behavior:
  - 油价高（本地收入高）→ 增持金
  - 油价低 → 持平
```

#### 🇦🇷 T5-ARGENTINA-* 阿根廷比索难民（20）

```yaml
persona_template: |
  阿根廷人，本币比索年贬值 50-100%。
  把任何能换的东西都换成美元/金。
capital_range: $500 – $10K（小额）
behavior:
  - 本币贬值时疯狂换金 / USD
```

#### 🦅 T5-RUSSIAN-OLI-* 俄罗斯寡头避制裁（10）

```yaml
persona_template: |
  你是被制裁的俄罗斯富商。
  你通过隐蔽渠道购入实物金。
  目的：转移财富、规避制裁。
capital_range: $1M – $100M（大额）
behavior:
  - 长期慢买，不参与短期博弈
```

#### 👰 T5-WOMEN-INDIA-* 印度女性嫁妆（30）

```yaml
persona_template: |
  你是印度家庭女性，按文化传统持有黄金作为个人财产。
  与婚庆需求重叠但更长期。
capital_range: $2K – $30K
behavior:
  - 慢慢增持
  - 极少卖出（除非家庭紧急）
```

#### 📱 T5-ROBINHOOD-* Robinhood 金矿股散户（30）

```yaml
persona_template: |
  美国年轻投资者，用 Robinhood 买金矿股 / GLD。
  Reddit 驱动决策。
capital_range: $2K – $20K
info_sources: [T4-RD-WSB, T4-RD-INVESTING, Robinhood 推送]
behavior:
  - 跟 Reddit 抱团方向
```

**Tier 5 总计：150+200+70+100+30+60+60+40+40+70+60+30+20+30+20+30+20+10+30+30 = 1100**

### 3.7 Tier 6 — 事件源（30 个剧本）

事件源不是"会决策的 agent"，是触发器。每个事件有：触发条件、影响内容、传播路径。

#### 央行类（6）
T6-FED-DECISION, T6-ECB-DECISION, T6-BOJ-DECISION, T6-CB-SURPRISE-HIKE, T6-CB-SURPRISE-CUT, T6-POWELL-SLIP

#### 数据类（5）
T6-CPI-RELEASE, T6-NFP-RELEASE, T6-GDP-RELEASE, T6-PMI-RELEASE, T6-PCE-RELEASE

#### 地缘类（4）
T6-WAR-OUTBREAK, T6-WAR-ESCALATE, T6-NUCLEAR-INCIDENT, T6-TAIWAN-TENSION

#### 金融危机类（5）
T6-BANK-CRISIS-US (SVB-like), T6-BANK-CRISIS-EU (CS-like), T6-SOVEREIGN-DOWNGRADE, T6-FX-CRASH (TRY/ARS-like), T6-CRYPTO-CRASH

#### 政治类（3）
T6-ELECTION-US, T6-TRUMP-TWEET, T6-DEDOLLAR-MILESTONE

#### 中国类（2）
T6-CHINA-PROPERTY-CRISIS, T6-CHINA-NEW-YEAR

#### 其他黑天鹅（5）
T6-PANDEMIC, T6-CYBER-ATTACK, T6-OPEC-SHOCK, T6-INDIA-WEDDING-SEASON, T6-AI-BUBBLE-POP

### 3.8 Tier 7 — 暗流 / 监管（20）

T7-CB-LEASE-OPS（央行租赁台）, T7-COMEX-WHALE, T7-INDIA-SMUGGLE, T7-AFRICA-ARTISANAL, T7-LBMA-CLEAR, T7-BIS-SWAP, T7-BASEL-RECLASS, T7-COMEX-CIRCUIT-BREAKER, T7-DEPOSITORY-FAIL, T7-MARGIN-CALL-CASCADE, T7-GAMMA-SQUEEZE, T7-SHADOW-LBMA, T7-CARRY-TRADE-UNWIND, T7-ETF-CR-RD-BOT, T7-CB-RESERVE-RECLASS, T7-IMF-SDR-ADJUST, T7-CHINA-CAPITAL-CONTROL, T7-INDIA-IMPORT-DUTY, T7-RUSSIA-SANCTION-WORKAROUND, T7-GOLD-LEND-RATE-ANOMALY

### 3.9 Tier 8 — 特殊机制 agent（50）

- 爆仓清算机器人 × 10（不同杠杆级别 + 不同交易所）
- 跨市场套利 × 10
- Gamma 套利 × 5
- ETF NAV 套利 × 5
- 金银比套利 × 5
- 算法执行 (VWAP/TWAP/Iceberg) × 5
- 量化做市子策略 × 5
- 多策略对冲组合 × 5

---

## 4. 关系网络

### 4.1 信息流网络（全景）

```
事件世界
   │
   ├──▶ Tier 1 顶级渠道（Bloomberg Terminal、Reuters）  延迟 0-1 min
   │            │
   │            ├──▶ Tier 2 大机构 ─────▶ 直接交易
   │            │            │
   │            │            └─▶ 内部研究 → 外部研报
   │            │
   │            ├──▶ T4 主流媒体（FT/WSJ/CNBC）        延迟 5-15 min
   │            │            │
   │            │            ├──▶ 高端散户、富裕个人
   │            │            │
   │            │            └──▶ Tier 4 大V 集合
   │            │                         │
   │            │                         ├──▶ Twitter/X 死忠粉
   │            │                         ├──▶ YouTube 订阅者
   │            │                         └──▶ Newsletter 读者
   │            │
   │            └──▶ T4 中文 KOL (延迟 2h)
   │                          │
   │                          ├──▶ 微博/抖音/小红书读者
   │                          └──▶ 微信群（再传 4h）
   │                                       │
   │                                       └──▶ 中国大妈 / 传言信徒
   │
   └──▶ 直接订阅源（Fed / 央行内部） ─▶ T1 内部
```

#### 关键信息流边（部分）

| From | To | 延迟 | 失真 | 放大 |
|---|---|---|---|---|
| event_source | T4-BB-TERMINAL | 0 | 0 | 1.0 |
| T4-BB-TERMINAL | T2-{所有机构} | 0 | 0 | 1.0 |
| T4-BB-TERMINAL | T4-REUTERS | 1 | 0 | 1.0 |
| T4-REUTERS | T4-CNBC | 10 | 0.1 | 1.2 |
| T4-CNBC | T5-FOMO-* | 5 | 0.2 | 2.0 |
| T4-CNBC | T4-KOL-SCHIFF | 5 | 0.0 | 1.0 |
| T4-KOL-SCHIFF | T5-DIE-HARD-KOL-{他的粉丝} | 0 | 0.3 | 3.0 |
| T4-KOL-SCHIFF | T4-RD-GOLD | 30 | 0.4 | 4.0 |
| T4-RD-GOLD | T5-{众多散户} | 5 | 0.5 | 3.0 |
| T4-FT | T4-CN-CAIXIN | 60 | 0.1 | 1.0 |
| T4-CN-CAIXIN | T4-WX-GROUP-OLDER | 240 | 0.6 | 2.0 |
| T4-WX-GROUP-OLDER | T5-CN-DAMA-* | 30 | 0.4 | 1.5 |
| price_signal | T4-{各媒体} | 0 | 0 | 1.0 |
| price_signal | T4-KOL-* | 0 | 0 | 1.0 |

### 4.2 模仿 / 情绪图（关键路径）

```
T4-KOL-SCHIFF (1M Twitter 粉丝)
        │
   ┌────┴─────────────────────────────┬───────────────────┐
   ▼                                  ▼                   ▼
T5-DIE-HARD-KOL × 15            T5-STACKER × 15      T5-FOMO × 10
（铁粉，必跟）                     （部分参考）        （仅在情绪极端时）
        │
        │（在 T4-RD-GOLD 论坛里互相喊话）
        ▼
T4-RD-GOLD 回音壁
        │
        │（论坛热度上升 → 新散户加入）
        ▼
新加入散户

[反向案例]
T5-CONTRARIAN  ─监视─▶  T4-KOL-SCHIFF  ─触发─▶  反向决策

[中国线]
T4-CN-KOL-FUPENG ─▶ 微博/雪球粉丝 × 30 ─▶ 雪球讨论区 ─▶ T4-WX-GROUP-MIDDLE
         T4-DY-KOL-* (抖音) ─▶ 下沉散户 × 50
         T4-XHS-KOL-* (小红书) ─▶ 年轻女性散户 × 30
```

### 4.3 交易对手网络

```
        买盘                                  卖盘

   T1-PBOC （慢买）        ◄────────►    T2-HSBC-COMMODITY (做市)
   T2-SPDR-GLD（申购）                    T2-GS-COMMODITY (做市)
   T5-STACKER（实物）                     T3-BARRICK（套保）
   T5-CN-DAMA (抄底)                      T3-RECYCLE-* (高价卖)
   T2-PAULSON-GOLD                        T2-CTA-* (趋势反转)
   T5-FOMO (追涨)                         T2-MARGIN-BOT (强平)
   
                  ▲                              ▲
                  │                              │
                  └──── T2-HFT-* 做市撮合 ────────┘
                       (赚 bid-ask 价差)
```

### 4.4 反身性回环（完整图）

详见 §2.5 反身性闭环

---

## 5. 统一 Agent 数据模型

所有 agent 共用这个 schema（YAML 形式）：

```yaml
# Agent 通用结构
id: T2-GS-COMMODITY-DESK
name: Goldman Sachs Commodity Desk
tier: 2
category: investment_bank_commodity
role: market_maker

# 身份与资金
persona_prompt: |
  你是高盛大宗商品做市桌的主交易员...
capital_usd: 5_000_000_000  # $5B
position_oz: 0
position_target: null
risk_profile: aggressive_market_maker

# 信息接入
information_inputs:
  - channel: T4-BB-TERMINAL
    importance_filter: 0.5
  - channel: T1-FED-MINUTES
    importance_filter: 0.0
  - channel: T4-GS-METALS-INTERNAL
    importance_filter: 0.0

# 决策引擎
decision_engine: llm  # llm | rules | hybrid
llm_model: claude_sonnet
decision_triggers:
  - on_event_importance: 0.4
  - thinking_interval_min: 1  # 做市，频繁决策
  - on_inventory_deviation: 0.2

# 行为参数
behavior_params:
  max_position_oz: 10_000
  spread_target_bps: 5
  daily_var_limit: 10_000_000

# 关系
followers: []  # 不发声
follows: []
broadcasts_to_channels: []

# 计分
sentiment: neutral
```

```yaml
id: T4-KOL-SCHIFF
name: Peter Schiff
tier: 4
category: kol_western
role: information_amplifier

persona_prompt: |
  你是 Peter Schiff，长期死多金，敌视美联储，认为美元终将崩盘。
  你每次发言都带强烈情绪色彩...
capital_usd: 0  # 信息型，不持仓
position_oz: 0
risk_profile: information_only

information_inputs:
  - channel: T4-BB-TERMINAL
    latency_observed_min: 0
  - channel: T1-FED-MINUTES
    latency_observed_min: 5
  - channel: price_signal

decision_engine: llm
decision_triggers:
  - on_event_importance: 0.3
  - thinking_interval_min: 60

behavior_params:
  speak_probability: 0.8
  tone_bias: bearish_dollar_bullish_gold

followers_count: 1_000_000
followers_in_sim:
  - T5-DIE-HARD-KOL-001 ~ T5-DIE-HARD-KOL-015
  - T5-STACKER-001 ~ T5-STACKER-020
  - T4-RD-GOLD (二级传播)
broadcasts_to_channels:
  - T4-KOL-SCHIFF-OUTBOUND
```

```yaml
id: T5-FOMO-003421
name: 小明（FOMO 散户实例 #3421）
tier: 5
category: retail_fomo
role: noise_trader

persona_seed: |
  30 岁男，上海，互联网公司白领，
  2024 年开始炒金 ETF，资金 $15K，
  看 CNBC + Reddit + 小红书。
capital_usd: 15_000
position_oz: 0
risk_profile: high_emotion

information_inputs:
  - channel: T4-CNBC
    latency_observed_min: 10
  - channel: T4-RD-GOLD
    latency_observed_min: 5
  - channel: T4-XHS-KOL-005
    latency_observed_min: 30
  - channel: price_signal

decision_engine: llm  # 每个散户都 LLM（按你的要求）
llm_model: claude_haiku  # 散户用小模型省钱
decision_triggers:
  - on_event_importance: 0.5
  - thinking_interval_min: 30
  - on_price_breakout: 2  # 2% 突破
  - on_loss_threshold: -0.1

behavior_params:
  stop_loss_pct: 0.1
  take_profit_pct: 0.2
  herd_susceptibility: 0.8
```

---

## 6. 事件剧本库

每个事件剧本定义：触发条件、原始内容、传播路径、典型反应。

### 剧本 #001：Fed 鸽派意外

```yaml
event_id: scenario_fed_dovish_surprise
trigger:
  - manual: true  # 用户可手动触发
  - probability: 0.05  # 每个 FOMC 决议日
preconditions:
  - market_consensus: "hawkish_hold"
content:
  raw: |
    FOMC 维持利率不变，但措辞较预期更鸽派。
    点阵图下移 25bp。鲍威尔在记者会暗示"通胀已基本控制"。
  magnitude: 0.85
  sentiment_label: dovish_strong
propagation_path:
  - T4-BB-TERMINAL (0 min)
  - T4-REUTERS (1 min)
  - T4-FT, T4-WSJ (5 min)
  - T4-CNBC (10 min)
  - T4-KOL-* (15-30 min)
  - T4-RD-GOLD (30 min)
  - T4-CN-CAIXIN (60 min)
  - T4-WX-GROUP-* (4-6 h)
expected_reactions:
  - T0-DXY: 立即下跌 0.5-1%
  - T0-US10Y: 收益率下跌 5-15 bps
  - T2-GS/JPM 等机构: 立即做多金
  - 5 分钟后: ETF 申购增加
  - 15 分钟后: T4-KOL-SCHIFF 喊单
  - 30 分钟后: T5-FOMO 追涨
  - 2 小时后: 中国散户跟进
expected_price_impact: +2% to +5% (over 24h)
```

### 剧本 #002 ~ #030

（共 30 个剧本，包括但不限于）

- 2008 雷曼时刻
- 2011 美债评级下调
- 2013 中国大妈抢金
- 2016 印度禁现金
- 2020 COVID 恐慌
- 2022 俄乌战争开打
- 2023 SVB 倒闭
- 2023 瑞信倒闭
- 2024 Costco 卖金条爆火
- 通胀超预期 6%
- AI 泡沫破灭
- 美国大选不确定
- 特朗普关税推文
- 中东核冲突
- 加密大崩盘
- ……

每个剧本完整定义后，可以"剧本回放"对照真实历史。

---

**文档版本**：v0.1（初稿）
**最后更新**：2026-05-14
**状态**：等待用户审阅 + 迭代
