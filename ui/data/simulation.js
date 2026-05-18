// ─────────────────────────────────────────────────────────────────────────
//  Simulation — RemoteSim mode
//  Connects to backend WebSocket at /ws/state for real engine state.
//  Falls back to local mock if backend not reachable.
//  Exposes the SAME interface as the original local Sim so React components
//  work unmodified.
// ─────────────────────────────────────────────────────────────────────────

(function () {
  // ── Seeded RNG ──────────────────────────────────────────────────────────
  function mulberry32(seed) {
    return function () {
      let t = (seed += 0x6d2b79f5);
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  // ── Tier definitions (fallback / structure) ─────────────────────────────
  const TIERS = [
    { id: 0, name: "Environment",   nameZh: "市场环境",   count: 50,  color: "#7c8794" },
    { id: 1, name: "Policy",        nameZh: "政策制定",   count: 50,  color: "#c4a878" },
    { id: 2, name: "Institutions",  nameZh: "大机构",     count: 500, color: "#d4a572" },
    { id: 3, name: "Industry",      nameZh: "产业链",     count: 50,  color: "#b08d52" },
    { id: 4, name: "Media & KOL",   nameZh: "媒体与大V",  count: 150, color: "#e0b88a" },
    { id: 5, name: "Retail",        nameZh: "散户群体",   count: 1100, color: "#8a7654" },
    { id: 6, name: "Event Source",  nameZh: "事件源",     count: 30,  color: "#9a6644" },
    { id: 7, name: "Hidden Flows",  nameZh: "暗流",       count: 20,  color: "#564a36" },
    { id: 8, name: "Mechanisms",    nameZh: "机制",       count: 50,  color: "#403828" },
  ];

  // ── Hero agents (full list — backend will populate state into these) ────
  const HERO_AGENTS = [
    { id: "T1-FED-POWELL",         tier: 1, name: "Jerome Powell",     role: "Fed Chair",      bias: 0.0,  capital: null },
    { id: "T2-BRIDGEWATER",        tier: 2, name: "Bridgewater",       role: "Macro Fund",     bias: 0.2,  capital: 150e9 },
    { id: "T2-PAULSON-GOLD",       tier: 2, name: "Paulson Gold",      role: "Gold Fund",      bias: 0.7,  capital: 8e9 },
    { id: "T2-GS-COMMODITY",       tier: 2, name: "Goldman Commodity", role: "Market Maker",   bias: 0.0,  capital: 5e9 },
    { id: "T2-HSBC-COMMODITY",     tier: 2, name: "HSBC Bullion",      role: "Bullion Bank",   bias: 0.0,  capital: 4e9 },
    { id: "T2-CITADEL-MACRO",      tier: 2, name: "Citadel Macro",     role: "Multi-Strat",    bias: -0.1, capital: 60e9 },
    { id: "T4-KOL-SCHIFF",         tier: 4, name: "Peter Schiff",      role: "Gold Permabull", bias: 0.95, capital: null },
    { id: "T4-KOL-LYN-ALDEN",      tier: 4, name: "Lyn Alden",         role: "Macro Analyst",  bias: 0.3,  capital: null },
    { id: "T4-KOL-MALONEY",        tier: 4, name: "Mike Maloney",      role: "Stacker Guru",   bias: 0.85, capital: null },
    { id: "T4-CN-KOL-FUPENG",      tier: 4, name: "付鹏",              role: "CN KOL",         bias: 0.4,  capital: null },
    { id: "T4-ZEROHEDGE",          tier: 4, name: "ZeroHedge",         role: "Crisis Blog",    bias: 0.6,  capital: null },
    { id: "T5-FOMO-3421",          tier: 5, name: "Brad Foster",       role: "FOMO Retail",    bias: 0.0,  capital: 15e3 },
    { id: "T5-CN-DAMA-0807",       tier: 5, name: "王秀英（王阿姨）",   role: "Chinese Auntie", bias: 0.3,  capital: 120e3 },
    { id: "T5-STACKER-0091",       tier: 5, name: "DoomStacker91",     role: "Stacker",        bias: 0.9,  capital: 120e3 },
    { id: "T5-CONTRARIAN-0042",    tier: 5, name: "Margaret Chen",     role: "Contrarian",     bias: -0.4, capital: 80e3 },
    { id: "T1-PBOC",               tier: 1, name: "PBOC",              role: "Central Bank",   bias: 0.5,  capital: null },
    { id: "T1-RBI",                tier: 1, name: "RBI India",         role: "Central Bank",   bias: 0.4,  capital: null },
    { id: "T3-BARRICK",            tier: 3, name: "Barrick Gold",      role: "Miner",          bias: -0.1, capital: 30e9 },
  ];

  // ── Channels (fallback; backend will overwrite on connect) ──────────────
  const CHANNELS = [
    { id: "EVENT",         label: "Event",              labelZh: "事件源",      type: "source",     x: 0.50, y: 0.10 },
    { id: "BLOOMBERG",     label: "Bloomberg",          labelZh: "彭博终端",    type: "wire",       x: 0.22, y: 0.32 },
    { id: "REUTERS",       label: "Reuters",            labelZh: "路透",        type: "wire",       x: 0.42, y: 0.34 },
    { id: "FT-WSJ",        label: "FT · WSJ",           labelZh: "FT·WSJ",      type: "tier1",      x: 0.62, y: 0.32 },
    { id: "INST",          label: "Inst. Desks",        labelZh: "机构交易桌",  type: "cluster",    x: 0.82, y: 0.34 },
    { id: "CNBC",          label: "CNBC",               labelZh: "CNBC",        type: "tv",         x: 0.15, y: 0.60 },
    { id: "KOL-WEST",      label: "KOLs",               labelZh: "西方大V",     type: "kol",        x: 0.38, y: 0.62 },
    { id: "RD-GOLD",       label: "r/Gold",             labelZh: "Reddit·论坛", type: "forum",      x: 0.60, y: 0.62 },
    { id: "CN-MEDIA",      label: "财新·一财",          labelZh: "财新·一财",   type: "cn-media",   x: 0.84, y: 0.62 },
    { id: "WB-XHS",        label: "Weibo · 小红书",     labelZh: "微博·小红书", type: "cn-social",  x: 0.20, y: 0.86 },
    { id: "WX-GROUP",      label: "WeChat",             labelZh: "微信群",      type: "private",    x: 0.50, y: 0.88 },
    { id: "FOMO",          label: "Retail · FOMO",      labelZh: "散户·追涨",   type: "retail",     x: 0.80, y: 0.88 },
  ];

  const CHANNEL_EDGES = [
    ["EVENT", "BLOOMBERG", 0], ["EVENT", "REUTERS", 1],
    ["BLOOMBERG", "INST", 0], ["REUTERS", "FT-WSJ", 4],
    ["REUTERS", "CNBC", 8], ["FT-WSJ", "CN-MEDIA", 45],
    ["CNBC", "KOL-WEST", 12], ["CNBC", "FOMO", 6],
    ["KOL-WEST", "RD-GOLD", 25], ["KOL-WEST", "FOMO", 18],
    ["RD-GOLD", "FOMO", 5], ["CN-MEDIA", "WB-XHS", 30],
    ["WB-XHS", "WX-GROUP", 120], ["WX-GROUP", "FOMO", 60],
    ["INST", "KOL-WEST", 0],
  ];

  // ── Build fallback cosmos population until backend roster arrives ────────
  function buildAgents() {
    const rng = mulberry32(42);
    const agents = [];
    let idx = 0;
    for (const tier of TIERS) {
      for (let i = 0; i < tier.count; i++) {
        agents.push({
          idx: idx++,
          id: `${tier.id}-${i}`,
          tier: tier.id,
          sentiment: (rng() - 0.5) * 0.4,
          activity: 0,
          capital: tier.id === 5
            ? 1e3 + rng() * 1e5
            : tier.id === 2
            ? 1e8 + rng() * 5e10
            : 1e6 + rng() * 1e9,
        });
      }
    }
    return agents;
  }

  // ── Pre-seeded realistic history (overwritten by WS on connect) ─────────
  const REAL_HISTORY = (() => {
    const arr = [];
    for (let i = 0; i < 480; i++) {
      const drift = 3180 + i * 0.10;
      const wave = Math.sin(i / 60) * 18 + Math.cos(i / 24) * 9 + Math.sin(i / 11) * 4;
      const rally = i > 360 ? (i - 360) * 0.18 : 0;
      arr.push(drift + wave + rally);
    }
    return arr;
  })();

  // ── Fallback monologue snippets (used when WS not yet connected) ────────
  const MONOLOGUE = {
    "T4-KOL-SCHIFF": ["FED CAVED. Buy gold NOW. 🚀🥇"],
    "T2-BRIDGEWATER": ["Real-rate regime shifting. Re-weight toward gold + TIPS."],
    "T2-PAULSON-GOLD": ["Adding to GLD position. Mining equities still cheap."],
    "T1-FED-POWELL": ["We remain data-dependent."],
    "T4-KOL-LYN-ALDEN": ["Fiscal dominance thesis intact."],
    "T4-KOL-MALONEY": ["Physical gold is the only escape."],
    "T4-CN-KOL-FUPENG": ["美元体系裂缝越来越大。"],
    "T5-FOMO-3421": ["卧槽金价又涨了！all in！"],
    "T5-CN-DAMA-0807": ["跌这么多，姐妹们一起抄底！"],
    "T5-STACKER-0091": ["Another quiet stack month. DCA holds."],
    "T5-CONTRARIAN-0042": ["Everyone bullish. Probably time to trim."],
    "T2-GS-COMMODITY": ["Spread widening. Adjusting bid/ask."],
    "T2-HSBC-COMMODITY": ["Physical demand robust from EM CBs."],
    "T2-CITADEL-MACRO": ["Cross-asset signal mixed."],
    "T4-ZEROHEDGE": ["BREAKING: Liquidity event brewing."],
    "T1-PBOC": ["持续优化国际储备结构。"],
    "T1-RBI": ["Reserve diversification continues."],
    "T3-BARRICK": ["Hedging Q3 production at favorable forward curve."],
  };

  // ── Sim class — RemoteSim with mock fallback ────────────────────────────
  class Sim {
    constructor() {
      this.tier = TIERS;
      this.heroes = HERO_AGENTS;
      this.channels = CHANNELS;
      this.channelEdges = CHANNEL_EDGES;
      this.realHistory = REAL_HISTORY.slice();
      this.monologue = MONOLOGUE;

      this.agents = buildAgents();
      this.agentsByTier = {};
      this.agentIndexById = {};
      for (const a of this.agents) {
        (this.agentsByTier[a.tier] = this.agentsByTier[a.tier] || []).push(a);
        this.agentIndexById[a.id] = a.idx;
      }
      this.heroCosmosMap = {};
      for (const hero of HERO_AGENTS) {
        const tierAgents = this.agentsByTier[hero.tier] || [];
        if (tierAgents.length) {
          const a = tierAgents[Math.floor(Math.random() * tierAgents.length)];
          this.heroCosmosMap[hero.id] = a.idx;
          a.heroId = hero.id;
          a.heroRef = hero;
        }
      }

      this.tick = 0;
      this.startTime = new Date().getTime();
      this.tickMs = 60_000;
      this.lang = "zh";

      this.price = 3245;
      this.realPrice = null;
      this.priceHistory = [];
      this.orderFlow = [];
      this.events = [];
      this.infoFlowQueue = [];
      this.prediction = null;
      this.sentimentBuckets = { fomo: 0.25, fear: 0.10, faith: 0.20, skeptic: 0.10, neutral: 0.35 };
      this.monologueLog = [];
      this.recentNews = [];   // ← real-time scraped news from backend

      // Pre-seed history with mock so chart is alive before WS connects
      for (let i = 0; i < 240; i++) {
        const base = 3220 + Math.sin(i / 18) * 18 + Math.cos(i / 7) * 6;
        this.priceHistory.push({ tick: -240 + i, price: base + (Math.random() - 0.5) * 4 });
      }
      this.price = this.priceHistory[this.priceHistory.length - 1].price;

      this.rng = mulberry32(1337);

      // Connection state
      this.connected = false;
      this.connectionStatus = "connecting";
      this.lastWsMessageAt = 0;

      this._connectWS();
    }

    // ── WebSocket lifecycle ───────────────────────────────────────────
    _wsUrl() {
      // If served by backend, location.host = localhost:8000 → ws://localhost:8000/ws/state
      // If file:// or different host, use explicit host
      const host = location.host || "localhost:8000";
      const proto = location.protocol === "https:" ? "wss:" : "ws:";
      return `${proto}//${host}/ws/state`;
    }

    _connectWS() {
      const url = this._wsUrl();
      console.log("[Sim] connecting to", url);
      this.connectionStatus = "connecting";
      try {
        this.ws = new WebSocket(url);
      } catch (e) {
        console.warn("[Sim] WS construct failed:", e);
        this.connectionStatus = "offline";
        return;
      }
      this.ws.onopen = () => {
        this.connected = true;
        this.connectionStatus = "live";
        console.log("[Sim] ✅ WS connected");
      };
      this.ws.onmessage = (ev) => {
        try {
          const msg = JSON.parse(ev.data);
          this.lastWsMessageAt = Date.now();
          this._applyMessage(msg);
        } catch (e) {
          console.warn("[Sim] WS parse error:", e);
        }
      };
      this.ws.onerror = () => {
        this.connectionStatus = "error";
      };
      this.ws.onclose = () => {
        this.connected = false;
        this.connectionStatus = "offline";
        console.log("[Sim] WS closed; retry in 3s");
        setTimeout(() => this._connectWS(), 3000);
      };
    }

    _applyMessage(msg) {
      if (!msg || !msg.type) return;
      if (msg.type === "init") this._applyInit(msg);
      else if (msg.type === "tick") this._applyTick(msg);
    }

    _applyInit(msg) {
      if (msg.tiers) this.tier = msg.tiers;
      if (msg.channels) this.channels = msg.channels;
      if (msg.channelEdges) this.channelEdges = msg.channelEdges;
      if (Array.isArray(msg.agentRoster)) this._replaceAgentsFromRoster(msg.agentRoster);
      if (msg.startTime) this.startTime = msg.startTime;
      if (msg.tickMs) this.tickMs = msg.tickMs;
      if (typeof msg.tick === "number") this.tick = msg.tick;
      if (typeof msg.price === "number") this.price = msg.price;
      if (typeof msg.realPrice === "number") this.realPrice = msg.realPrice;
      if (Array.isArray(msg.priceHistory)) this.priceHistory = msg.priceHistory;
      if (Array.isArray(msg.realPriceHistory)) this.realHistory = msg.realPriceHistory;
      if (msg.sentimentBuckets) this.sentimentBuckets = msg.sentimentBuckets;
      if (msg.prediction) this.prediction = msg.prediction;
      if (typeof msg.totalAgents === "number") this.totalAgents = msg.totalAgents;
      if (Array.isArray(msg.recentNews)) this.recentNews = msg.recentNews;
      if (msg.heroes) {
        const byId = new Map(Array.isArray(msg.agentRoster) ? [] : this.heroes.map((h) => [h.id, h]));
        for (const bh of msg.heroes) byId.set(bh.id, Object.assign(byId.get(bh.id) || {}, bh));
        this.heroes = Array.from(byId.values());
        this._applyHeroes(msg.heroes);
      }
      if (msg.social) this.social = msg.social;
    }

    _applyTick(msg) {
      if (typeof msg.tick === "number") this.tick = msg.tick;
      if (typeof msg.price === "number") this.price = msg.price;
      if (typeof msg.realPrice === "number") this.realPrice = msg.realPrice;
      if (Array.isArray(msg.priceHistory)) this.priceHistory = msg.priceHistory;
      if (Array.isArray(msg.realPriceHistory)) this.realHistory = msg.realPriceHistory;
      if (msg.sentimentBuckets) this.sentimentBuckets = msg.sentimentBuckets;
      if (msg.prediction) this.prediction = msg.prediction;
      if (Array.isArray(msg.recentNews)) this.recentNews = msg.recentNews;
      if (msg.heroes) this._applyHeroes(msg.heroes);

      // Decisions → monologueLog
      if (Array.isArray(msg.decisions)) {
        for (const d of msg.decisions) {
          const hero = this.heroes.find((h) => h.id === d.agent_id) || {
            id: d.agent_id, name: d.agent_name, role: d.agent_role, tier: d.tier, bias: 0,
          };
          const text = d.action === "speak"
            ? (d.speak_text || d.reasoning || "")
            : (d.reasoning || (d.action.toUpperCase() + (d.size_oz ? ` ${d.size_oz.toFixed(2)} oz` : "")));
          this.monologueLog.unshift({
            ts: msg.now,
            agent: hero,
            text: text,
            action: d.action,
          });
        }
        this.monologueLog = this.monologueLog.slice(0, 24);
      }

      // Trades → orderFlow (buyer side perspective for display)
      if (Array.isArray(msg.trades)) {
        for (const t of msg.trades) {
          const hero = this.heroes.find((h) => h.id === t.buyer_id)
            || this.heroes.find((h) => h.id === t.seller_id)
            || { id: t.buyer_id, name: t.buyer_name || t.buyer_id, role: "", tier: 2, bias: 0 };
          this.orderFlow.unshift({
            ts: msg.now,
            agent: hero,
            side: "buy",   // Display from buyer perspective
            size: t.size,
            price: t.price,
          });
        }
        this.orderFlow = this.orderFlow.slice(0, 80);
      }

      // Reflexivity → event
      if (msg.reflexivityTriggered) {
        this.events.unshift({
          ts: msg.now,
          title: "Reflexivity event",
          titleZh: "价格自我加强",
          icon: "🔁",
          impact: 0.01,
        });
        this.events = this.events.slice(0, 14);
      }

      // Ripple through cosmos based on real decisions
      this._rippleToCosmos(msg);
    }

    _applyHeroes(heroesData) {
      for (const h of heroesData) {
        let hero = this.heroes.find((x) => x.id === h.id);
        if (!hero) {
          this.heroes.push(h);
          hero = h;
        }
        Object.assign(hero, h);    // sync all fields
        this._bindHighlightToAgent(hero);
        const cosmosIdx = this.heroCosmosMap[h.id];
        if (cosmosIdx != null) {
          const a = this.agents[cosmosIdx];
          Object.assign(a, {
            name: h.name || a.name,
            role: h.role || a.role,
            sentiment: h.sentiment,
            activity: Math.max(a.activity, h.activity),
            cash_usd: h.cash_usd,
            position_oz: h.position_oz,
            avg_cost: h.avg_cost,
            total_value: h.total_value,
            return_pct: h.return_pct,
          });
        }
      }
    }

    _replaceAgentsFromRoster(roster) {
      this.agents = roster.map((r, idx) => ({
        idx,
        id: r.id,
        tier: r.tier,
        name: r.name,
        role: r.role,
        city: r.city,
        occupation: r.occupation,
        persona: r.persona,
        subscribedChannels: r.subscribedChannels || [],
        sentiment: r.sentiment || 0,
        activity: r.activity || 0,
        capital: r.capital,
        bias: r.bias || 0,
      }));
      this.agentsByTier = {};
      this.agentIndexById = {};
      for (const a of this.agents) {
        (this.agentsByTier[a.tier] = this.agentsByTier[a.tier] || []).push(a);
        this.agentIndexById[a.id] = a.idx;
      }
      this.heroCosmosMap = {};
    }

    _bindHighlightToAgent(hero) {
      const exactIdx = this.agentIndexById[hero.id];
      if (exactIdx != null) {
        this.heroCosmosMap[hero.id] = exactIdx;
        this.agents[exactIdx].heroId = hero.id;
        this.agents[exactIdx].heroRef = hero;
        return;
      }
      const tierAgents = this.agentsByTier[hero.tier] || [];
      if (tierAgents.length) {
        const fallbackAgent = tierAgents[Math.floor(Math.random() * tierAgents.length)];
        this.heroCosmosMap[hero.id] = fallbackAgent.idx;
        fallbackAgent.heroId = hero.id;
        fallbackAgent.heroRef = hero;
      }
    }

    _rippleToCosmos(msg) {
      if (!Array.isArray(msg.decisions) || msg.decisions.length === 0) return;
      // For each tier that had a decision, ripple activity to neighbors
      for (const d of msg.decisions) {
        const tier = d.tier || 0;
        const tierAgents = this.agentsByTier[tier] || [];
        const ripple = 4 + Math.floor(this.rng() * 7);
        const sentBump = (d.action === "buy" ? 0.08 : d.action === "sell" ? -0.08 : 0);
        for (let r = 0; r < ripple; r++) {
          const ra = tierAgents[Math.floor(this.rng() * tierAgents.length)];
          if (!ra) continue;
          ra.activity = Math.max(ra.activity, 0.7 + this.rng() * 0.3);
          ra.sentiment += sentBump * 0.3;
          ra.sentiment = Math.max(-0.85, Math.min(0.85, ra.sentiment));
        }
      }
    }

    // ── Public API (called by React app) ──────────────────────────────
    step() {
      // Server drives ticks. Locally we just decay activity each animation frame
      // so the cosmos doesn't stay frozen if WS goes quiet.
      for (const a of this.agents) {
        a.activity *= 0.96;
      }
    }

    seedMonologue() {
      // No-op in remote mode (server provides real LLM monologue)
    }

    now() {
      return Date.now();
    }

    statusLabel() {
      if (this.connectionStatus === "live") return "● live (backend)";
      if (this.connectionStatus === "connecting") return "○ connecting...";
      return "✕ offline (mock)";
    }
  }

  window.GoldSim = { Sim, TIERS, HERO_AGENTS, CHANNELS, CHANNEL_EDGES };
})();
