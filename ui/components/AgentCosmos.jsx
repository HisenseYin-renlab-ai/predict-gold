// ─── Agent Cosmos v2 ──────────────────────────────────────────────────
//   Layered tier-band visualization:
//   - Each tier has its own header showing live sentiment + active count
//   - Named heroes surface as labeled chips
//   - Every dot is backed by a real backend agent identity after init
//   - Hover for tooltip, click for drawer
// ──────────────────────────────────────────────────────────────────────

function AgentCosmos({ sim, t, lang, filter, setFilter, accent, onSelectAgent }) {
  const buckets = sim.sentimentBuckets;
  const total = sim.agents.length;
  const activeCount = sim.agents.filter((a) => a.activity > 0.1).length;
  const meanSent = sim.agents.reduce((acc, a) => acc + a.sentiment, 0) / sim.agents.length;

  const filterOpts = [
    { id: "all", label: t.all },
    { id: "institutions", label: t.institutions },
    { id: "kol", label: t.kol },
    { id: "retail", label: t.retail },
  ];

  function visibleByFilter(tierId) {
    if (filter === "all") return true;
    if (filter === "institutions") return tierId === 1 || tierId === 2;
    if (filter === "kol") return tierId === 4;
    if (filter === "retail") return tierId === 5;
    return true;
  }

  return (
    <div className="panel cosmos-panel-v2">
      <div className="panel-header">
        <div>
          <div className="panel-title">{t.cosmos}</div>
          <div className="panel-sub">
            <SentimentArrow value={meanSent} small />
            <span className="cosmos-mean-label">
              {lang === "zh" ? "市场总体情绪" : "Market mood"}: {meanSent.toFixed(2)}
            </span>
          </div>
        </div>
        <div className="cosmos-stat">
          <span className="cosmos-stat-num">{activeCount.toLocaleString()}</span>
          <span className="cosmos-stat-lbl">/ {total.toLocaleString()} {t.activity}</span>
        </div>
      </div>

      <div className="cosmos-filters">
        {filterOpts.map((opt) => (
          <button
            key={opt.id}
            className={`chip ${filter === opt.id ? "chip-on" : ""}`}
            onClick={() => setFilter(opt.id)}
          >{opt.label}</button>
        ))}
      </div>

      <div className="cosmos-tiers">
        {sim.tier.map((tt) => {
          const tierAgents = sim.agentsByTier[tt.id] || [];
          const tierHeroes = sim.heroes.filter((h) => h.tier === tt.id);
          const v = visibleByFilter(tt.id);
          return (
            <TierBand
              key={tt.id}
              tier={tt}
              agents={tierAgents}
              heroes={tierHeroes}
              heroCosmosMap={sim.heroCosmosMap}
              onSelectAgent={onSelectAgent}
              t={t} lang={lang}
              dimmed={!v}
            />
          );
        })}
      </div>

      <div className="sentiment-stack">
        <div className="ss-bar">
          <div className="ss-seg ss-fomo"    style={{ flex: buckets.fomo }} title={`${t.fomo} ${(buckets.fomo * 100).toFixed(0)}%`}><span>{(buckets.fomo * 100).toFixed(0)}%</span></div>
          <div className="ss-seg ss-faith"   style={{ flex: buckets.faith }} title={`${t.faith} ${(buckets.faith * 100).toFixed(0)}%`}><span>{(buckets.faith * 100).toFixed(0)}%</span></div>
          <div className="ss-seg ss-neutral" style={{ flex: buckets.neutral }} title={`${t.neutral} ${(buckets.neutral * 100).toFixed(0)}%`}><span>{(buckets.neutral * 100).toFixed(0)}%</span></div>
          <div className="ss-seg ss-skeptic" style={{ flex: buckets.skeptic }} title={`${t.skeptic} ${(buckets.skeptic * 100).toFixed(0)}%`}><span>{(buckets.skeptic * 100).toFixed(0)}%</span></div>
          <div className="ss-seg ss-fear"    style={{ flex: buckets.fear }} title={`${t.fear} ${(buckets.fear * 100).toFixed(0)}%`}><span>{(buckets.fear * 100).toFixed(0)}%</span></div>
        </div>
        <div className="ss-legend">
          <span><i className="ss-d ss-fomo" />{t.fomo}</span>
          <span><i className="ss-d ss-faith" />{t.faith}</span>
          <span><i className="ss-d ss-neutral" />{t.neutral}</span>
          <span><i className="ss-d ss-skeptic" />{t.skeptic}</span>
          <span><i className="ss-d ss-fear" />{t.fear}</span>
        </div>
      </div>
    </div>
  );
}

// ── Tier Band ─────────────────────────────────────────────────────────
function TierBand({ tier, agents, heroes, heroCosmosMap, onSelectAgent, t, lang, dimmed }) {
  // Compute tier-level metrics
  const tierSent = React.useMemo(() => {
    if (!agents.length) return 0;
    return agents.reduce((acc, a) => acc + a.sentiment, 0) / agents.length;
  }, [agents, agents[0]?.sentiment]);

  const tierActive = React.useMemo(() => {
    return agents.filter((a) => a.activity > 0.1).length;
  }, [agents]);

  const heroIdxSet = React.useMemo(() => {
    const s = new Set();
    for (const h of heroes) {
      const idx = heroCosmosMap[h.id];
      if (idx != null) s.add(idx);
    }
    return s;
  }, [heroes, heroCosmosMap]);

  // Background agents = all in tier minus highlighted chips (their dots are masked since
  // their chip already represents them)
  const anonAgents = React.useMemo(() => {
    return agents.filter((a) => !heroIdxSet.has(a.idx));
  }, [agents, heroIdxSet]);

  const tierLabel = lang === "zh" ? tier.nameZh : tier.name;

  return (
    <div className={`tier-band tier-band-${tier.id} ${dimmed ? "tier-dimmed" : ""}`}>
      <div className="tier-header">
        <div className="tier-header-l">
          <span className="tier-id-pill">T{tier.id}</span>
          <span className="tier-band-name">{tierLabel}</span>
        </div>
        <div className="tier-header-r">
          <span className="tier-active">
            <span className="tier-active-num">{tierActive}</span>
            <span className="tier-active-slash">/</span>
            <span className="tier-active-tot">{tier.count}</span>
          </span>
          <SentimentArrow value={tierSent} />
        </div>
      </div>

      {heroes.length > 0 && (
        <div className="tier-heroes">
          {heroes.slice(0, 6).map((h) => {
            const idx = heroCosmosMap[h.id];
            const a = idx != null ? agents.find((ag) => ag.idx === idx) : null;
            return (
              <HeroChip
                key={h.id}
                hero={h}
                agent={a}
                onSelectAgent={onSelectAgent}
              />
            );
          })}
          {heroes.length > 6 && (
            <span className="more-heroes">+{heroes.length - 6}</span>
          )}
        </div>
      )}

      <DotMosaic
        agents={anonAgents}
        tier={tier}
        onSelectAgent={onSelectAgent}
      />
    </div>
  );
}

// ── Sentiment Arrow ───────────────────────────────────────────────────
function SentimentArrow({ value, small = false }) {
  const v = Math.max(-1, Math.min(1, value));
  // Map to angle for arrow: down (-1) → right (0) → up (+1)
  // We tilt instead: -90° (full bear) to +90° (full bull)
  const angle = v * 90;
  const tone =
    v > 0.25 ? "bull" :
    v < -0.25 ? "bear" : "neutral";
  const r = small ? 8 : 11;
  return (
    <span className={`sent-arrow sent-arrow-${tone} ${small ? "sent-arrow-sm" : ""}`}>
      <svg width={r * 2} height={r * 2} viewBox={`0 0 ${r * 2} ${r * 2}`}>
        <circle cx={r} cy={r} r={r - 1} fill="none" stroke="currentColor" strokeOpacity="0.25" strokeWidth="1" />
        <line
          x1={r} y1={r}
          x2={r + (r - 3) * Math.sin(angle * Math.PI / 180)}
          y2={r - (r - 3) * Math.cos(angle * Math.PI / 180)}
          stroke="currentColor" strokeWidth="1.6" strokeLinecap="round"
        />
        <circle cx={r} cy={r} r="1.4" fill="currentColor" />
      </svg>
      {!small && <span className="sent-arrow-val">{v >= 0 ? "+" : ""}{v.toFixed(2)}</span>}
    </span>
  );
}

// ── Hero Chip ─────────────────────────────────────────────────────────
function HeroChip({ hero, agent, onSelectAgent }) {
  const activity = agent?.activity ?? 0;
  const sentiment = agent?.sentiment ?? hero.bias ?? 0;
  const tone =
    sentiment > 0.25 ? "bull" :
    sentiment < -0.25 ? "bear" : "neutral";

  // Smart short name: prefer last meaningful word, fallback to truncated.
  const displayName = React.useMemo(() => {
    const n = hero.name;
    if (n.length <= 12) return n;
    const parts = n.split(/[\s·]/).filter(Boolean);
    if (parts.length > 1) {
      const last = parts[parts.length - 1];
      if (last.length <= 12) return last;
      return parts[0].length <= 12 ? parts[0] : parts[0].slice(0, 11) + "…";
    }
    return n.slice(0, 11) + "…";
  }, [hero.name]);

  return (
    <button
      className={`hero-chip hero-chip-${tone} ${activity > 0.3 ? "hero-chip-active" : ""}`}
      onClick={() => onSelectAgent && onSelectAgent({ kind: "hero", hero })}
      title={hero.name + " · " + hero.role}
    >
      <span className={`hero-chip-dot hero-chip-dot-${tone}`}>
        {activity > 0.3 && <span className="hero-chip-pulse" />}
      </span>
      <span className="hero-chip-name">{displayName}</span>
    </button>
  );
}

// ── Dot Mosaic (Canvas) ───────────────────────────────────────────────
//   Renders anonymous agents in a tight packed grid. Sentiment → color,
//   activity → expanding ring. No glow blobs, crisper.
function DotMosaic({ agents, tier, onSelectAgent }) {
  const canvasRef = React.useRef(null);
  const wrapRef = React.useRef(null);
  const [dims, setDims] = React.useState({ w: 280, h: 24 });
  const [hoverIdx, setHoverIdx] = React.useState(-1);
  const positionsRef = React.useRef(null);

  // Layout: pack dots in a grid. Width given by panel; height calculated
  // from count + dot size.
  const layout = React.useMemo(() => {
    if (!agents.length) return { positions: [], height: 0, dotSize: 3 };
    const padX = 4;
    const innerW = Math.max(40, dims.w - padX * 2);

    // Compute dot size based on count and target area utilization
    // Aim for ~3-5 px dots depending on density
    const cols = tier.id === 5 ? Math.floor(innerW / 8) :
                 tier.id === 2 ? Math.floor(innerW / 11) :
                 Math.floor(innerW / 14);
    const dotSize = tier.id === 5 ? 4 : tier.id === 2 ? 4.5 : 5.5;
    const dotPad = tier.id === 5 ? 1.5 : 2;
    const cellW = innerW / cols;
    const rows = Math.ceil(agents.length / cols);
    const cellH = dotSize + dotPad + 1;
    const height = rows * cellH + 6;

    const positions = agents.map((a, i) => {
      const r = Math.floor(i / cols);
      const c = i % cols;
      return {
        x: padX + (c + 0.5) * cellW,
        y: 4 + (r + 0.5) * cellH,
        size: dotSize,
        agent: a,
      };
    });
    return { positions, height, dotSize };
  }, [agents.length, dims.w, tier.id]);

  positionsRef.current = layout.positions;

  // Resize observer for width
  React.useEffect(() => {
    if (!wrapRef.current) return;
    const ro = new ResizeObserver((entries) => {
      const w = entries[0].contentRect.width;
      setDims((d) => (Math.abs(d.w - w) > 1 ? { ...d, w } : d));
    });
    ro.observe(wrapRef.current);
    return () => ro.disconnect();
  }, []);

  // Sentiment → color. Stronger contrast than v1: green for bullish,
  // amber for neutral, rose for bearish.
  function sentColor(s, brightness = 1) {
    const a = Math.max(-1, Math.min(1, s));
    let h, l, c;
    if (a >= 0) {
      h = 75 + a * 70;   // amber → emerald
      l = 0.58 + a * 0.10 * brightness;
      c = 0.04 + a * 0.13;
    } else {
      h = 75 + a * 55;   // amber → rose
      l = 0.58 + Math.abs(a) * 0.06 * brightness;
      c = 0.05 + Math.abs(a) * 0.14;
    }
    return `oklch(${l} ${c} ${h})`;
  }

  // Draw
  React.useEffect(() => {
    const cv = canvasRef.current;
    if (!cv) return;
    const h = layout.height;
    const dpr = window.devicePixelRatio || 1;
    cv.width = dims.w * dpr;
    cv.height = h * dpr;
    cv.style.width = dims.w + "px";
    cv.style.height = h + "px";
    const ctx = cv.getContext("2d");
    ctx.scale(dpr, dpr);

    let raf;
    function draw() {
      ctx.clearRect(0, 0, dims.w, h);
      for (const p of layout.positions) {
        const a = p.agent;
        // Activity → outer ring (only when meaningfully active, so the
        // grid doesn't look like rings everywhere)
        if (a.activity > 0.25) {
          const ringR = p.size * (1.0 + a.activity * 1.4);
          ctx.beginPath();
          ctx.strokeStyle = sentColor(a.sentiment, 1.3);
          ctx.globalAlpha = Math.min(0.85, a.activity);
          ctx.lineWidth = Math.max(0.8, a.activity * 1.4);
          ctx.arc(p.x, p.y, ringR, 0, Math.PI * 2);
          ctx.stroke();
        }
        // Core dot (bigger, solid — dominates the visual)
        ctx.beginPath();
        ctx.fillStyle = sentColor(a.sentiment, 1 + a.activity * 0.4);
        ctx.globalAlpha = 0.78 + a.activity * 0.22;
        ctx.arc(p.x, p.y, p.size * 0.55, 0, Math.PI * 2);
        ctx.fill();
        ctx.globalAlpha = 1;
      }

      // Hover highlight ring
      if (hoverIdx >= 0 && layout.positions[hoverIdx]) {
        const p = layout.positions[hoverIdx];
        ctx.beginPath();
        ctx.strokeStyle = "rgba(240,201,138,0.9)";
        ctx.lineWidth = 1.4;
        ctx.arc(p.x, p.y, p.size * 1.5, 0, Math.PI * 2);
        ctx.stroke();
      }

      raf = requestAnimationFrame(draw);
    }
    draw();
    return () => cancelAnimationFrame(raf);
  }, [dims.w, layout, hoverIdx]);

  function findNear(e) {
    if (!positionsRef.current) return -1;
    const rect = canvasRef.current.getBoundingClientRect();
    const mx = e.clientX - rect.left;
    const my = e.clientY - rect.top;
    let best = -1, bestDist = 8;
    for (let i = 0; i < positionsRef.current.length; i++) {
      const p = positionsRef.current[i];
      const d = Math.hypot(mx - p.x, my - p.y);
      if (d < bestDist) { bestDist = d; best = i; }
    }
    return best;
  }
  function onMove(e) { setHoverIdx(findNear(e)); }
  function onClick(e) {
    const i = findNear(e);
    if (i >= 0 && onSelectAgent) onSelectAgent({ kind: "cosmos", agent: layout.positions[i].agent });
  }

  return (
    <div ref={wrapRef} className="dot-mosaic" onMouseLeave={() => setHoverIdx(-1)}>
      <canvas
        ref={canvasRef}
        onMouseMove={onMove}
        onClick={onClick}
        style={{ cursor: hoverIdx >= 0 ? "pointer" : "default" }}
      />
    </div>
  );
}

function formatShort(n) {
  if (n == null) return "—";
  const abs = Math.abs(n);
  if (abs >= 1e9) return (n / 1e9).toFixed(1) + "B";
  if (abs >= 1e6) return (n / 1e6).toFixed(1) + "M";
  if (abs >= 1e3) return (n / 1e3).toFixed(1) + "K";
  return n.toFixed(0);
}

window.AgentCosmos = AgentCosmos;
window.formatShort = formatShort;
