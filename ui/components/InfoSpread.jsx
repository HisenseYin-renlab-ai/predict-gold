// ─── Info Spread Network ──────────────────────────────────────────────────
//   Canvas force-directed-ish graph showing event → channels → cluster.
//   Particles flow along edges when live backend events arrive.
// ──────────────────────────────────────────────────────────────────────────

function InfoSpread({ sim, t, lang }) {
  const canvasRef = React.useRef(null);
  const wrapRef = React.useRef(null);
  const [dims, setDims] = React.useState({ w: 900, h: 240 });
  const [hover, setHover] = React.useState(null);

  React.useEffect(() => {
    if (!wrapRef.current) return;
    const ro = new ResizeObserver((entries) => {
      const { width, height } = entries[0].contentRect;
      setDims({ w: Math.max(400, width), h: Math.max(180, height) });
    });
    ro.observe(wrapRef.current);
    return () => ro.disconnect();
  }, []);

  React.useEffect(() => {
    const cv = canvasRef.current;
    if (!cv) return;
    const dpr = window.devicePixelRatio || 1;
    cv.width = dims.w * dpr;
    cv.height = dims.h * dpr;
    cv.style.width = dims.w + "px";
    cv.style.height = dims.h + "px";
    const ctx = cv.getContext("2d");
    ctx.scale(dpr, dpr);

    let raf;
    let frame = 0;

    function nodePos(ch) {
      return { x: ch.x * dims.w, y: ch.y * dims.h };
    }

    function nodeRadius(ch) {
      if (ch.type === "source") return 14;
      if (ch.type === "cluster") return 12;
      return 10;
    }

    function draw() {
      frame++;
      ctx.clearRect(0, 0, dims.w, dims.h);

      // Edges
      for (const e of sim.channelEdges) {
        const a = sim.channels.find((c) => c.id === e[0]);
        const b = sim.channels.find((c) => c.id === e[1]);
        if (!a || !b) continue;
        const pa = nodePos(a), pb = nodePos(b);
        ctx.beginPath();
        ctx.moveTo(pa.x, pa.y);
        // curve
        const mx = (pa.x + pb.x) / 2;
        const my = (pa.y + pb.y) / 2 - 8;
        ctx.quadraticCurveTo(mx, my, pb.x, pb.y);
        ctx.strokeStyle = "rgba(220,200,170,0.10)";
        ctx.lineWidth = 1;
        ctx.stroke();
      }

      // Particles for active pulses
      const liveTick = sim.tick;
      for (const pulse of sim.infoFlowQueue) {
        const a = sim.channels.find((c) => c.id === pulse.from);
        const b = sim.channels.find((c) => c.id === pulse.to);
        if (!a || !b) continue;
        const pa = nodePos(a), pb = nodePos(b);
        const elapsed = liveTick - pulse.start;
        if (elapsed < 0) continue;
        // Render N particles along this edge, offset by phase
        const particles = 4;
        for (let i = 0; i < particles; i++) {
          const phase = ((elapsed + i * 6) % pulse.dur) / pulse.dur;
          if (phase < 0 || phase > 1) continue;
          const mx = (pa.x + pb.x) / 2;
          const my = (pa.y + pb.y) / 2 - 8;
          // Quadratic Bezier point
          const tP = phase;
          const x = (1 - tP) * (1 - tP) * pa.x + 2 * (1 - tP) * tP * mx + tP * tP * pb.x;
          const y = (1 - tP) * (1 - tP) * pa.y + 2 * (1 - tP) * tP * my + tP * tP * pb.y;
          const intensity = Math.min(1, pulse.intensity / 2);
          const r = 2.5 + intensity * 1.5;
          // Glow
          const g = ctx.createRadialGradient(x, y, 0, x, y, r * 3);
          g.addColorStop(0, `rgba(240,201,138,${0.65 * intensity})`);
          g.addColorStop(1, "rgba(240,201,138,0)");
          ctx.fillStyle = g;
          ctx.beginPath();
          ctx.arc(x, y, r * 3, 0, Math.PI * 2);
          ctx.fill();
          ctx.beginPath();
          ctx.fillStyle = `rgba(255,228,180,${0.95 * intensity})`;
          ctx.arc(x, y, r, 0, Math.PI * 2);
          ctx.fill();
        }
      }

      // Nodes
      for (const ch of sim.channels) {
        const p = nodePos(ch);
        const r = nodeRadius(ch);
        // count pulses touching this node
        const hot = sim.infoFlowQueue.filter((pp) => (pp.to === ch.id || pp.from === ch.id) && (sim.tick - pp.start) < pp.dur).length;
        const heat = Math.min(1, hot / 3);

        // outer ring (subtle)
        ctx.beginPath();
        ctx.arc(p.x, p.y, r + 6, 0, Math.PI * 2);
        ctx.strokeStyle = `rgba(220,200,170,${0.08 + heat * 0.4})`;
        ctx.lineWidth = 1;
        ctx.stroke();

        if (heat > 0) {
          const g = ctx.createRadialGradient(p.x, p.y, 0, p.x, p.y, r * 2.4);
          g.addColorStop(0, `rgba(240,201,138,${0.32 * heat})`);
          g.addColorStop(1, "rgba(240,201,138,0)");
          ctx.fillStyle = g;
          ctx.beginPath();
          ctx.arc(p.x, p.y, r * 2.4, 0, Math.PI * 2);
          ctx.fill();
        }

        // Node body
        ctx.beginPath();
        ctx.fillStyle = ch.type === "source"
          ? "rgba(212,165,114,0.95)"
          : ch.type === "tier1" || ch.type === "wire"
          ? "rgba(202,192,180,0.16)"
          : ch.type === "kol"
          ? "rgba(212,165,114,0.18)"
          : ch.type === "retail"
          ? "rgba(232,116,116,0.16)"
          : ch.type === "private"
          ? "rgba(150,150,180,0.16)"
          : "rgba(202,192,180,0.12)";
        ctx.arc(p.x, p.y, r, 0, Math.PI * 2);
        ctx.fill();

        ctx.strokeStyle = `rgba(220,200,170,${0.3 + heat * 0.5})`;
        ctx.lineWidth = 1.4;
        ctx.stroke();

        // Source pulses periodically
        if (ch.type === "source") {
          const phase = (frame % 90) / 90;
          ctx.beginPath();
          ctx.strokeStyle = `rgba(240,201,138,${(1 - phase) * 0.5})`;
          ctx.lineWidth = 1;
          ctx.arc(p.x, p.y, r + phase * 18, 0, Math.PI * 2);
          ctx.stroke();
        }

        // Label
        ctx.fillStyle = "rgba(220,220,230,0.78)";
        ctx.font = "10.5px 'Inter', system-ui, sans-serif";
        ctx.textAlign = "center";
        const label = lang === "zh" ? ch.labelZh : ch.label;
        // background plate
        const tw = ctx.measureText(label).width;
        const ly = p.y + r + 14;
        ctx.fillStyle = "rgba(12,11,16,0.78)";
        ctx.fillRect(p.x - tw / 2 - 4, ly - 9, tw + 8, 14);
        ctx.fillStyle = "rgba(220,220,230,0.85)";
        ctx.fillText(label, p.x, ly + 1);
      }

      ctx.textAlign = "left";
      raf = requestAnimationFrame(draw);
    }
    draw();
    return () => cancelAnimationFrame(raf);
  }, [dims, sim, lang]);

  function onMove(e) {
    const rect = canvasRef.current.getBoundingClientRect();
    const mx = e.clientX - rect.left;
    const my = e.clientY - rect.top;
    let best = null;
    let bestDist = 16;
    for (const ch of sim.channels) {
      const d = Math.hypot(mx - ch.x * dims.w, my - ch.y * dims.h);
      if (d < bestDist) {
        bestDist = d;
        best = ch;
      }
    }
    setHover(best);
  }

  return (
    <div className="panel">
      <div className="panel-header">
        <div>
          <div className="panel-title">{t.infoSpread}</div>
          <div className="panel-sub">{t.infoSpreadSub}</div>
        </div>
        <div className="spread-legend">
          <span><i className="sl-d sl-source" /> {lang === "zh" ? "事件源" : "Source"}</span>
          <span><i className="sl-d sl-wire" /> {lang === "zh" ? "专业信道" : "Wire"}</span>
          <span><i className="sl-d sl-kol" /> KOL</span>
          <span><i className="sl-d sl-retail" /> {t.retail}</span>
        </div>
      </div>
      <div ref={wrapRef} className="spread-wrap" onMouseLeave={() => setHover(null)}>
        <canvas ref={canvasRef} onMouseMove={onMove} />
        {hover && (
          <div
            className="spread-tooltip"
            style={{
              left: Math.min(hover.x * dims.w + 16, dims.w - 220),
              top: Math.max(8, hover.y * dims.h - 56),
            }}
          >
            <div className="ct-id">{hover.id}</div>
            <div className="st-label">{lang === "zh" ? hover.labelZh : hover.label}</div>
            <div className="ct-row"><span>{t.channel}</span><span className="ct-val">{hover.type}</span></div>
          </div>
        )}
      </div>
    </div>
  );
}

window.InfoSpread = InfoSpread;
