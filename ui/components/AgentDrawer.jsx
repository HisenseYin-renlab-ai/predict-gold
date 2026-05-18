// ─── Agent Detail Drawer ──────────────────────────────────────────────
//   Slides in from the right when an agent is selected. Shows full
//   persona snapshot: identity, capital, sentiment, recent decisions,
//   info sources, follower / mimic graph.
// ──────────────────────────────────────────────────────────────────────

function AgentDrawer({ sim, t, lang, selected, onClose }) {
  if (!selected) return null;

  // Resolve to a full record. `selected` is either:
  //   { kind: 'cosmos', agent: <pop record> }
  //   { kind: 'hero',   hero:  <hero record> }
  const { hero, cosmosAgent, displayId, tier } = React.useMemo(() => {
    if (selected.kind === "hero") {
      const cIdx = sim.heroCosmosMap[selected.hero.id];
      return {
        hero: selected.hero,
        cosmosAgent: cIdx != null ? sim.agents[cIdx] : null,
        displayId: selected.hero.id,
        tier: selected.hero.tier,
      };
    }
    const a = selected.agent;
    return {
      hero: a.heroRef || null,
      cosmosAgent: a,
      displayId: a.id,
      tier: a.tier,
    };
  }, [selected, sim]);

  const displayName = hero?.name || cosmosAgent?.name || displayId;
  const displayRole = hero?.role || cosmosAgent?.role || TIER_ROLE[tier] || (lang === "zh" ? sim.tier[tier]?.nameZh : sim.tier[tier]?.name);

  // Recent decisions: pull from monologue log filtered by this hero,
  // or synthesize for non-hero agents based on tier behaviour.
  const decisions = React.useMemo(() => {
    if (hero) {
      const heroLog = sim.monologueLog.filter((m) => m.agent.id === hero.id);
      return heroLog.slice(0, 6);
    }
    // For inactive agents, show a quiet placeholder rather than inventing trades.
    const baseTs = sim.now();
    return [{
      ts: baseTs,
      text: lang === "zh" ? "等待实时新闻、价格或社交信号触发下一次决策。" : "Waiting for live news, price, or peer signals to trigger the next decision.",
      action: "hold",
      agent: { name: displayName, role: displayRole || "", tier },
    }];
  }, [hero, cosmosAgent, sim.monologueLog, sim.tick, lang, displayName, displayRole]);

  // Trades by this agent
  const myTrades = React.useMemo(() => {
    if (!hero) return [];
    return sim.orderFlow.filter((tr) => tr.agent.id === hero.id).slice(0, 8);
  }, [hero, sim.orderFlow]);

  // Persona text
  const personaText = hero
    ? (HERO_PERSONA[hero.id] || (lang === "zh"
        ? `${hero.role}：${hero.name}。${hero.bias > 0.4 ? "长期看多黄金，对美元持悲观立场。" : hero.bias < -0.2 ? "对黄金偏空，更看好风险资产。" : "中性观点，根据数据决策。"}`
        : `${hero.name}: ${hero.role}. ${hero.bias > 0.4 ? "Permabull on gold." : hero.bias < -0.2 ? "Skeptical of gold." : "Data-driven neutral stance."}`))
    : (lang === "zh"
        ? `${displayName}，${cosmosAgent?.city || "未知城市"}，${cosmosAgent?.occupation || displayRole}。${cosmosAgent?.persona || "该 agent 会根据实时新闻、价格和社交反馈独立决策。"}`
        : `${displayName}, ${cosmosAgent?.city || "unknown city"}, ${cosmosAgent?.occupation || displayRole}. ${cosmosAgent?.persona || "This agent reacts independently to live news, price, and peer signals."}`);

  // Information sources (synthesized by tier)
  const infoSources = cosmosAgent?.subscribedChannels?.length
    ? cosmosAgent.subscribedChannels.map((ch) => ({ zh: ch, en: ch, latency: 0 }))
    : (INFO_INPUTS[tier] || INFO_INPUTS.default);

  const sentiment = cosmosAgent?.sentiment ?? hero?.bias ?? 0;
  const activity = cosmosAgent?.activity ?? 0;

  // Capital + position: hero data is authoritative. For media/KOL heroes
  // where capital is explicitly null, show "—" instead of cosmos random.
  const capital = hero ? hero.capital : (cosmosAgent?.capital ?? null);

  // ── Position (synthesized from capital + recent activity) ─────────
  const position = React.useMemo(() => {
    if (typeof cosmosAgent?.position_oz === "number") return cosmosAgent.position_oz;
    if (hero && hero.capital == null) return null;
    if (capital == null) return null;
    let posOz = 0;
    if (tier === 1) posOz = 50_000 + sentiment * 80_000;
    else if (tier === 2) posOz = (capital / 1e6) * (0.5 + sentiment * 2);
    else if (tier === 3) posOz = -((capital / 1e6) * (0.2 + Math.abs(sentiment)));
    else if (tier === 5) posOz = (capital / 1000) * (0.05 + sentiment * 0.2);
    else posOz = (capital / 1e6) * sentiment;
    return posOz;
  }, [capital, tier, sentiment, hero]);

  return (
    <>
      <div className="drawer-overlay" onClick={onClose} />
      <aside className="agent-drawer">
        <div className="drawer-header">
          <div className="drawer-head-l">
            <div className={`drawer-avatar tier-${tier}`}>
              {String(displayName)[0] || `T${tier}`}
            </div>
            <div>
              <div className="drawer-id">{displayId}</div>
              <div className="drawer-name">{displayName}</div>
              <div className="drawer-role">
                <span className={`tier-badge tier-${tier}`}>T{tier}</span>
                {displayRole}
              </div>
            </div>
          </div>
          <button className="drawer-close" onClick={onClose} aria-label="close">×</button>
        </div>

        <div className="drawer-stats">
          <div className="dstat">
            <div className="dstat-lbl">{t.sentiment}</div>
            <div className="dstat-val">
              <SentimentDial value={sentiment} />
            </div>
          </div>
          <div className="dstat">
            <div className="dstat-lbl">{t.capital}</div>
            <div className="dstat-val mono">{capital != null ? `$${formatShort(capital)}` : "—"}</div>
          </div>
          <div className="dstat">
            <div className="dstat-lbl">{t.position}</div>
            <div className="dstat-val mono">
              {position != null ? (
                <>
                  <span className={position >= 0 ? "up" : "down"}>{position >= 0 ? "+" : ""}{formatShort(position)}</span>
                  <span className="dstat-unit"> {t.oz}</span>
                </>
              ) : "—"}
            </div>
          </div>
          <div className="dstat">
            <div className="dstat-lbl">{t.activity}</div>
            <div className="dstat-val">
              <div className="activity-bar"><div className="activity-fill" style={{ width: `${activity * 100}%` }} /></div>
              <span className="mono dstat-pct">{(activity * 100).toFixed(0)}%</span>
            </div>
          </div>
        </div>

        <div className="drawer-section">
          <div className="dsec-title">{lang === "zh" ? "人设档案" : "Persona"}</div>
          <div className="dsec-body persona-body">{personaText}</div>
        </div>

        <div className="drawer-section">
          <div className="dsec-title">{lang === "zh" ? "信息源" : "Information Inputs"}</div>
          <div className="info-input-chips">
            {infoSources.map((ch, i) => (
              <span key={i} className="info-chip">
                <i className="info-chip-dot" />
                {lang === "zh" ? ch.zh : ch.en}
                <span className="info-chip-lat">{ch.latency}m</span>
              </span>
            ))}
          </div>
        </div>

        <div className="drawer-section drawer-section-grow">
          <div className="dsec-title">{lang === "zh" ? "近期决策" : "Recent Decisions"}</div>
          <div className="dsec-body">
            {decisions.length === 0 && (
              <div className="empty-row">{lang === "zh" ? "暂无活动" : "No activity"}</div>
            )}
            {decisions.map((d, i) => {
              const time = new Date(d.ts).toLocaleTimeString(lang === "zh" ? "zh-CN" : "en-US", { hour: "2-digit", minute: "2-digit" });
              return (
                <div key={i} className={`decision-row decision-${d.action}`}>
                  <div className="decision-meta">
                    <span className={`decision-action mono-action-${d.action}`}>{t[d.action] || d.action.toUpperCase()}</span>
                    <span className="decision-time mono">{time}</span>
                  </div>
                  <div className="decision-text">{d.text}</div>
                </div>
              );
            })}
          </div>
        </div>

        {myTrades.length > 0 && (
          <div className="drawer-section">
            <div className="dsec-title">{lang === "zh" ? "近期成交" : "Recent Trades"}</div>
            <div className="dsec-body trades-grid">
              {myTrades.map((tr, i) => {
                const time = new Date(tr.ts).toLocaleTimeString(lang === "zh" ? "zh-CN" : "en-US", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
                return (
                  <div key={i} className="trade-row">
                    <span className="mono trade-time">{time}</span>
                    <span className={`trade-side trade-side-${tr.side}`}>{tr.side === "buy" ? "▲" : "▼"} {t[tr.side]}</span>
                    <span className="mono trade-size">{tr.size < 10 ? tr.size.toFixed(2) : tr.size.toFixed(0)} {t.oz}</span>
                    <span className="mono trade-price">${tr.price.toFixed(2)}</span>
                  </div>
                );
              })}
            </div>
          </div>
        )}
      </aside>
    </>
  );
}

function SentimentDial({ value }) {
  // value in [-1, 1]
  const v = Math.max(-1, Math.min(1, value));
  const angle = v * 80;  // -80° to +80°
  const color = v > 0.3 ? "var(--bull)" : v < -0.3 ? "var(--bear)" : "var(--accent)";
  return (
    <div className="sent-dial-wrap">
      <svg width="68" height="40" viewBox="0 0 68 40">
        <path d="M6,34 A28,28 0 0,1 62,34" fill="none" stroke="rgba(255,255,255,0.08)" strokeWidth="3" strokeLinecap="round" />
        <path
          d={`M34,34 L${34 + 26 * Math.sin(angle * Math.PI / 180)},${34 - 26 * Math.cos(angle * Math.PI / 180)}`}
          stroke={color} strokeWidth="2" strokeLinecap="round"
        />
        <circle cx="34" cy="34" r="3" fill={color} />
      </svg>
      <div className="sent-dial-val mono" style={{ color }}>{v.toFixed(2)}</div>
    </div>
  );
}

// ── Synthesized stub data for non-hero agents ──────────────────────
const TIER_ROLE = {
  0: "Market Environment",
  1: "Policy Maker",
  2: "Institutional Trader",
  3: "Industry Player",
  4: "Information Producer",
  5: "Retail Investor",
  6: "Event Source",
  7: "Hidden Flow",
  8: "Mechanism",
};
const TIER_ROLE_ZH = {
  0: "市场环境变量",
  1: "政策制定者",
  2: "机构交易员",
  3: "产业链参与者",
  4: "信息生产者",
  5: "散户投资者",
  6: "事件源",
  7: "暗流",
  8: "机制",
};

const INFO_INPUTS = {
  1: [{ zh: "内部决策渠道", en: "Internal channels", latency: 0 }, { zh: "彭博终端", en: "Bloomberg Terminal", latency: 0 }],
  2: [
    { zh: "彭博终端", en: "Bloomberg Terminal", latency: 0 },
    { zh: "路透", en: "Reuters", latency: 1 },
    { zh: "内部研究", en: "Internal Research", latency: 0 },
    { zh: "价格信号", en: "Price Signal", latency: 0 },
  ],
  3: [{ zh: "矿业研究", en: "Mining Research", latency: 60 }, { zh: "彭博金属", en: "Bloomberg Metals", latency: 5 }],
  4: [
    { zh: "彭博终端", en: "Bloomberg", latency: 0 },
    { zh: "Twitter/X", en: "Twitter/X", latency: 5 },
    { zh: "价格信号", en: "Price Signal", latency: 0 },
  ],
  5: [
    { zh: "CNBC", en: "CNBC", latency: 15 },
    { zh: "Reddit r/Gold", en: "Reddit r/Gold", latency: 30 },
    { zh: "KOL 推文", en: "KOL tweets", latency: 30 },
    { zh: "价格信号", en: "Price Signal", latency: 5 },
  ],
  default: [{ zh: "彭博终端", en: "Bloomberg", latency: 5 }, { zh: "价格信号", en: "Price Signal", latency: 0 }],
};

const SYNTH_DECISIONS = {
  1: [
    { zh: "维持政策利率不变，关注通胀粘性数据。", en: "Hold rates. Inflation persistence remains key.", action: "hold" },
    { zh: "市场预期与官方点阵图存在分歧。", en: "Market expectations diverge from dot plot.", action: "speak" },
    { zh: "国际储备结构持续优化中。", en: "Continuing reserve diversification.", action: "buy" },
  ],
  2: [
    { zh: "实际利率走低，加仓黄金 ETF 头寸。", en: "Real rates dropping. Adding to GLD position.", action: "buy" },
    { zh: "做市价差扩大，调整报价。", en: "Spread widening. Adjusting quotes.", action: "speak" },
    { zh: "客户实物金需求强劲。", en: "Strong physical demand from EM clients.", action: "buy" },
    { zh: "VAR 限额接近，减仓对冲。", en: "VAR limit approached. Hedging.", action: "sell" },
  ],
  3: [
    { zh: "Q3 产量按曲线套保锁定。", en: "Hedging Q3 production at forward curve.", action: "sell" },
    { zh: "矿区运营稳定，按计划交付。", en: "Operations stable. On-schedule delivery.", action: "hold" },
  ],
  4: [
    { zh: "看 Fed 措辞偏鸽，刚发推。", en: "Fed sounds dovish. Just tweeted.", action: "speak" },
    { zh: "金价突破关键阻力，标题党机会来了。", en: "Gold breaks resistance. Headline opp.", action: "speak" },
    { zh: "对 KOL 集体狂热保持警惕。", en: "Cautious on the KOL euphoria.", action: "speak" },
  ],
  5: [
    { zh: "群里都在喊买，跟一波！", en: "Everyone in the chat is bullish. FOMO in!", action: "buy" },
    { zh: "亏了 8%，先不动看看。", en: "Down 8%. Holding to see what happens.", action: "hold" },
    { zh: "看小红书理财博主说要破 3000，加仓。", en: "XHS KOL says we break 3000. Adding.", action: "buy" },
    { zh: "实在拿不住了，割肉离场。", en: "Can't take it anymore. Selling out.", action: "sell" },
  ],
  default: [
    { zh: "评估市场状况，按计划执行。", en: "Assessing market. Executing plan.", action: "hold" },
  ],
};

const HERO_PERSONA = {
  "T4-KOL-SCHIFF": "Peter Schiff —— 长期死多金、敌视美联储、坚信美元终将崩盘。Euro Pacific Capital CEO，著有 *Crash Proof*。每次美联储会议、CPI 发布几乎必发推，情绪强烈，影响 100 万 Twitter 粉丝 + 数十万 YouTube 订阅者。",
  "T2-BRIDGEWATER": "Bridgewater Associates —— 全球最大对冲基金。Dalio 创立的『全天候』策略把黄金作为 7-15% 永久配置，在通胀/通缩两端都对冲。决策风格：宏观周期 + 大数据驱动，慢热但仓位大。",
  "T2-PAULSON-GOLD": "Paulson Gold Fund —— 由约翰·保尔森(做空次贷成名)管理的专项黄金基金。长期死多金 + 矿业股的杠杆 β 敞口。仓位重，回撤大也不轻易割肉。",
  "T1-FED-POWELL": "Jerome Powell —— 美联储主席。措辞每一个字都被市场解读。决策风格：『data-dependent』，强调政策灵活性。每次记者会都可能引爆波动。",
  "T4-KOL-LYN-ALDEN": "Lyn Alden —— 宏观分析师，独立研究员。深度长文风格，关注财政赤字、能源、债务周期。对黄金温和看多，理性派。",
  "T4-KOL-MALONEY": "Mike Maloney —— GoldSilver.com 创始人，YouTube 6M 订阅。实物贵金属教主，反对法币体系，长期定投实物。",
  "T5-FOMO-3421": "小明 #3421 —— 30 岁上海互联网白领，资金 $15K。2024 年开始炒金 ETF，主要看 CNBC + Reddit + 小红书。典型『涨了追、亏了慌』。",
  "T5-CN-DAMA-0807": "王阿姨 #0807 —— 52 岁，杭州，资金 ¥300K。微信群+央视财经驱动，相信『跌深了买，涨高了卖』。喜欢实物金条/金饰。",
  "T1-PBOC": "中国人民银行 —— 持续小幅增持黄金作为外汇储备多元化的一部分。决策节奏：以月度为单位，慢、稳、不抢节奏。",
  "T1-RBI": "Reserve Bank of India —— 印度央行，节奏类似 PBOC，持续小幅累积。",
  "T3-BARRICK": "Barrick Gold —— 全球第二大金矿企业。生产端套保（远期卖出锁定），与多头机构形成天然对冲对手方。",
  "T2-GS-COMMODITY": "Goldman Sachs Commodity Desk —— 高盛大宗商品做市桌。维持双边流动性、赚 bid-ask 价差。仓位接近中性，对短期消息高度敏感。",
  "T2-HSBC-COMMODITY": "HSBC Bullion —— 全球最大的实物金经纪商之一。负责央行/主权基金的实物金清算与租赁。",
  "T2-CITADEL-MACRO": "Citadel Macro Strategies —— 多策略对冲基金的宏观团队。跨资产、信号驱动、严格风控。",
  "T4-ZEROHEDGE": "ZeroHedge —— 危机叙事博客。专注金融压力、对手方风险、银行流动性问题。情绪偏向悲观。",
  "T5-STACKER-0091": "DoomStacker91 —— 末日囤金党，DCA 实物金币，无视短期波动。深信美元终将贬值。",
  "T5-CONTRARIAN-0042": "Contrarian #0042 —— 逆向交易者，看到 KOL 集体狂热就警觉，看到 KOL 集体恐慌就买入。",
  "T4-CN-KOL-FUPENG": "付鹏 —— 东北证券首席经济学家、中文宏观 KOL。长线宏观叙事，对去美元化、央行储备结构有专长。",
};

window.AgentDrawer = AgentDrawer;
