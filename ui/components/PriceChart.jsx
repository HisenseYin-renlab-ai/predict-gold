// ─── Price Chart (custom SVG) ─────────────────────────────────────────────
//   Shows simulated price + real-history overlay + event markers.
// ──────────────────────────────────────────────────────────────────────────

function PriceChart({ sim, t, lang, accent }) {
  const wrapRef = React.useRef(null);
  const [dims, setDims] = React.useState({ w: 900, h: 360 });

  React.useEffect(() => {
    if (!wrapRef.current) return;
    const ro = new ResizeObserver((entries) => {
      const { width, height } = entries[0].contentRect;
      setDims({ w: Math.max(400, width), h: Math.max(280, height) });
    });
    ro.observe(wrapRef.current);
    return () => ro.disconnect();
  }, []);

  const history = sim.priceHistory;
  const last = history[history.length - 1];
  const first = history[0];
  const prediction = sim.prediction;
  const change = last.price - history[Math.max(0, history.length - 240)].price;
  const changePct = (change / history[Math.max(0, history.length - 240)].price) * 100;

  // y range
  const ys = history.map((p) => p.price);
  let yMin = Math.min(...ys, ...sim.realHistory) - 10;
  let yMax = Math.max(...ys, ...sim.realHistory) + 10;
  const yPad = (yMax - yMin) * 0.05;
  yMin -= yPad; yMax += yPad;

  const margin = { l: 12, r: 64, t: 18, b: 28 };
  const innerW = dims.w - margin.l - margin.r;
  const innerH = dims.h - margin.t - margin.b;

  const xFor = (i, n) => margin.l + (i / Math.max(1, n - 1)) * innerW;
  const yFor = (v) => margin.t + innerH - ((v - yMin) / (yMax - yMin)) * innerH;

  // Path for sim history (last 480 ticks)
  const simSlice = history.slice(-480);
  const simPath = simSlice.map((p, i) => `${i === 0 ? "M" : "L"}${xFor(i, simSlice.length).toFixed(2)},${yFor(p.price).toFixed(2)}`).join(" ");
  const simArea = simPath + ` L${xFor(simSlice.length - 1, simSlice.length)},${margin.t + innerH} L${xFor(0, simSlice.length)},${margin.t + innerH} Z`;

  // Real history overlay (subsample to match width)
  const real = sim.realHistory;
  const realPath = real.map((v, i) => `${i === 0 ? "M" : "L"}${xFor(i, real.length).toFixed(2)},${yFor(v).toFixed(2)}`).join(" ");

  // Y axis ticks (5 ticks)
  const yTicks = [];
  for (let i = 0; i <= 4; i++) {
    const v = yMin + ((yMax - yMin) * i) / 4;
    yTicks.push({ v, y: yFor(v) });
  }

  // X axis ticks: 6 evenly-spaced sim-time labels
  const xTicks = [];
  for (let i = 0; i <= 5; i++) {
    const k = Math.floor((simSlice.length - 1) * (i / 5));
    const p = simSlice[k];
    const date = new Date(sim.startTime + p.tick * sim.tickMs);
    xTicks.push({
      x: xFor(k, simSlice.length),
      label: date.toLocaleTimeString(lang === "zh" ? "zh-CN" : "en-US", { hour: "2-digit", minute: "2-digit" }),
    });
  }

  // Event markers (last ~14 events, place on x-axis if their ts is within range)
  const eventMarkers = [];
  const firstTickInView = simSlice[0].tick;
  const lastTickInView = simSlice[simSlice.length - 1].tick;
  for (const ev of sim.events) {
    if (!ev.ts) continue;
    const evTick = Math.round((ev.ts - sim.startTime) / sim.tickMs);
    if (evTick >= firstTickInView && evTick <= lastTickInView) {
      const i = evTick - firstTickInView;
      eventMarkers.push({
        x: xFor(i, simSlice.length),
        icon: ev.icon,
        title: lang === "zh" ? (ev.titleZh || ev.title) : ev.title,
        impact: ev.impact,
      });
    }
  }

  return (
    <div className="panel panel-flex">
      <div className="panel-header">
        <div>
          <div className="panel-title">{t.priceChart}</div>
          <div className="panel-sub">
            {prediction ? (
              <>
                <span className="dot-pulse" />
                {t.liveForecast} · {lang === "zh" ? prediction.labelZh : prediction.label}
                {" "}
                {prediction.expectedMovePct >= 0 ? "+" : ""}{prediction.expectedMovePct.toFixed(2)}%
                {" "}
                · {(prediction.confidence * 100).toFixed(0)}%
              </>
            ) : (
              <>{t.liveDataPending}</>
            )}
          </div>
        </div>
        <div className="price-readout">
          <div className="price-big">
            <span className="price-currency">$</span>
            <span className="price-num">{last.price.toFixed(2)}</span>
            <span className="price-unit">/ {t.oz}</span>
          </div>
          <div className={`price-chg ${change >= 0 ? "up" : "down"}`}>
            <span className="chg-arrow">{change >= 0 ? "▲" : "▼"}</span>
            <span>{change >= 0 ? "+" : ""}{change.toFixed(2)}</span>
            <span className="chg-pct">({changePct >= 0 ? "+" : ""}{changePct.toFixed(2)}%)</span>
            <span className="chg-period">· 4h</span>
          </div>
        </div>
      </div>

      <div ref={wrapRef} className="chart-wrap">
        <svg width={dims.w} height={dims.h} className="chart-svg">
          <defs>
            <linearGradient id="simAreaGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="var(--accent)" stopOpacity="0.22" />
              <stop offset="100%" stopColor="var(--accent)" stopOpacity="0" />
            </linearGradient>
            <linearGradient id="simStrokeGrad" x1="0" y1="0" x2="1" y2="0">
              <stop offset="0%" stopColor="var(--accent-dim)" />
              <stop offset="100%" stopColor="var(--accent-bright)" />
            </linearGradient>
            <filter id="glow">
              <feGaussianBlur stdDeviation="2.5" result="b" />
              <feMerge>
                <feMergeNode in="b" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          </defs>

          {/* Y grid */}
          {yTicks.map((tk, i) => (
            <g key={i}>
              <line x1={margin.l} x2={dims.w - margin.r} y1={tk.y} y2={tk.y} stroke="rgba(255,255,255,0.04)" />
              <text x={dims.w - margin.r + 6} y={tk.y + 3} className="axis-label" textAnchor="start">
                {tk.v.toFixed(0)}
              </text>
            </g>
          ))}

          {/* X labels */}
          {xTicks.map((tk, i) => (
            <text key={i} x={tk.x} y={dims.h - 8} className="axis-label" textAnchor="middle">
              {tk.label}
            </text>
          ))}

          {/* Real history overlay */}
          <path d={realPath} fill="none" stroke="rgba(220,200,170,0.20)" strokeWidth="1.2" strokeDasharray="3 4" />

          {/* Sim area + line */}
          <path d={simArea} fill="url(#simAreaGrad)" />
          <path d={simPath} fill="none" stroke="url(#simStrokeGrad)" strokeWidth="1.6" filter="url(#glow)" />

          {/* Event markers */}
          {eventMarkers.map((m, i) => (
            <g key={i} className="event-marker">
              <line x1={m.x} x2={m.x} y1={margin.t} y2={dims.h - margin.b} stroke="rgba(220,200,170,0.18)" strokeDasharray="2 3" />
              <circle cx={m.x} cy={margin.t + 8} r="9" fill="var(--bg-3)" stroke="var(--accent)" strokeWidth="1" />
              <text x={m.x} y={margin.t + 12} textAnchor="middle" className="event-glyph">{m.icon}</text>
            </g>
          ))}

          {/* Last price marker */}
          <g>
            <line
              x1={margin.l}
              x2={dims.w - margin.r}
              y1={yFor(last.price)}
              y2={yFor(last.price)}
              stroke="var(--accent)"
              strokeWidth="0.8"
              strokeDasharray="2 4"
              opacity="0.4"
            />
            <rect
              x={dims.w - margin.r}
              y={yFor(last.price) - 10}
              width="58"
              height="20"
              rx="3"
              fill="var(--accent)"
            />
            <text
              x={dims.w - margin.r + 29}
              y={yFor(last.price) + 4}
              textAnchor="middle"
              className="price-pill-text"
            >
              {last.price.toFixed(2)}
            </text>
            <circle cx={xFor(simSlice.length - 1, simSlice.length)} cy={yFor(last.price)} r="3.5" fill="var(--accent-bright)" />
            <circle cx={xFor(simSlice.length - 1, simSlice.length)} cy={yFor(last.price)} r="7" fill="var(--accent)" opacity="0.18">
              <animate attributeName="r" values="4;10;4" dur="2s" repeatCount="indefinite" />
              <animate attributeName="opacity" values="0.5;0;0.5" dur="2s" repeatCount="indefinite" />
            </circle>
          </g>

          {/* Legend */}
          <g transform={`translate(${margin.l + 6}, ${margin.t + 6})`}>
            <rect x="0" y="0" width="138" height="32" rx="4" fill="rgba(20,19,25,0.7)" stroke="rgba(255,255,255,0.05)" />
            <line x1="8" x2="22" y1="11" y2="11" stroke="var(--accent)" strokeWidth="2" />
            <text x="28" y="14" className="legend-text">{t.simPrice}</text>
            <line x1="8" x2="22" y1="24" y2="24" stroke="rgba(220,200,170,0.5)" strokeDasharray="3 3" strokeWidth="1" />
            <text x="28" y="27" className="legend-text">{t.realPrice}</text>
          </g>
        </svg>
      </div>
    </div>
  );
}

window.PriceChart = PriceChart;
