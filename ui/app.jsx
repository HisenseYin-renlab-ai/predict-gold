// ─── Main App ──────────────────────────────────────────────────────────
//   Wires everything together: sim engine, animation loop, layout, tweaks.
// ───────────────────────────────────────────────────────────────────────

const TWEAK_DEFAULTS = /*EDITMODE-BEGIN*/{
  "theme": "dark",
  "accent": "#d4a572",
  "density": "cozy",
  "typography": "sans",
  "animation": "restrained",
  "showCosmos": true,
  "showTheatre": true,
  "showSpread": true,
  "showOrderFlow": true
}/*EDITMODE-END*/;

function App() {
  // tweaks
  const t_ = useTweaks(TWEAK_DEFAULTS);
  const tw = t_[0];
  const setTw = t_[1];

  // language
  const [lang, setLang] = React.useState("zh");
  const t = window.I18N[lang];

  // simulation engine
  const simRef = React.useRef(null);
  if (!simRef.current) {
    simRef.current = new window.GoldSim.Sim();
  }
  const sim = simRef.current;
  sim.lang = lang;

  // play state + speed
  const [playing, setPlaying] = React.useState(true);
  const [speed, setSpeed] = React.useState(10);
  const [, force] = React.useReducer((x) => x + 1, 0);

  // animation loop — step the simulation
  React.useEffect(() => {
    let lastStep = performance.now();
    let lastRender = performance.now();
    let raf;
    function tick() {
      const now = performance.now();
      if (playing) {
        // step interval = 1000 / speed (where speed is ticks per wall-clock-second / 10)
        const stepInterval = Math.max(16, 1000 / Math.min(speed * 2, 60));
        while (now - lastStep > stepInterval) {
          sim.step();
          lastStep += stepInterval;
        }
      }
      // re-render up to 30 fps
      if (now - lastRender > 90) {
        force();
        lastRender = now;
      }
      raf = requestAnimationFrame(tick);
    }
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [playing, speed]);

  // apply tweaks to root attributes
  React.useEffect(() => {
    const r = document.documentElement;
    r.setAttribute("data-theme", tw.theme);
    r.setAttribute("data-density", tw.density);
    r.setAttribute("data-typo", tw.typography);
    r.setAttribute("data-anim", tw.animation);
    r.style.setProperty("--accent", tw.accent);
    // Derive bright/dim from accent
    const bright = lightenHex(tw.accent, 0.18);
    const dim = darkenHex(tw.accent, 0.22);
    const deep = darkenHex(tw.accent, 0.42);
    r.style.setProperty("--accent-bright", bright);
    r.style.setProperty("--accent-dim", dim);
    r.style.setProperty("--accent-deep", deep);
    r.style.setProperty("--accent-soft", hexA(tw.accent, 0.12));
  }, [tw.theme, tw.density, tw.typography, tw.animation, tw.accent]);

  // agent filter
  const [filter, setFilter] = React.useState("all");

  // selected agent (for drawer)
  const [selected, setSelected] = React.useState(null);
  function onSelectAgent(sel) { setSelected(sel); }
  function onCloseDrawer() { setSelected(null); }

  // Esc to close
  React.useEffect(() => {
    function onKey(e) { if (e.key === "Escape") setSelected(null); }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  // ─── Layout ──────────────────────────────────────────────────────────
  const showCos = tw.showCosmos;
  const showTh = tw.showTheatre;
  const showSp = tw.showSpread;
  const showOf = tw.showOrderFlow;

  // Dynamic grid template based on toggles
  const gridCols = [
    showCos ? "320px" : null,
    "minmax(0, 1fr)",
    showTh ? "380px" : null,
  ].filter(Boolean).join(" ");

  return (
    <div className="app">
      <Header
        sim={sim} t={t} lang={lang} setLang={setLang}
        playing={playing} setPlaying={setPlaying}
        speed={speed} setSpeed={setSpeed}
      />

      <div className="dashboard" style={{ gridTemplateColumns: gridCols, gridTemplateAreas: `"${[
        showCos ? "cosmos" : "", "chart-stack", showTh ? "theatre" : ""].filter(Boolean).join(" ")}"`,
        gridTemplateRows: "minmax(0, 1fr)" }}>
        {showCos && (
          <div className="area-cosmos" style={{ gridArea: "cosmos" }}>
            <AgentCosmos sim={sim} t={t} lang={lang} filter={filter} setFilter={setFilter} accent={tw.accent} onSelectAgent={onSelectAgent} />
          </div>
        )}

        <div style={{ gridArea: "chart-stack", display: "grid", gridTemplateRows: showSp || showOf ? "minmax(0, 1.55fr) minmax(0, 1fr)" : "1fr", gap: "var(--gap)", minHeight: 0 }}>
          <PriceChart sim={sim} t={t} lang={lang} accent={tw.accent} />
          {(showSp || showOf) && (
            <div style={{ display: "grid", gridTemplateColumns: showSp && showOf ? "1.4fr 1fr" : "1fr", gap: "var(--gap)", minHeight: 0 }}>
              {showSp && <InfoSpread sim={sim} t={t} lang={lang} />}
              {showOf && <OrderFlow sim={sim} t={t} lang={lang} onSelectAgent={onSelectAgent} />}
            </div>
          )}
        </div>

        {showTh && (
          <div className="area-theatre" style={{ gridArea: "theatre" }}>
            <InfoTheatre sim={sim} t={t} lang={lang} onSelectAgent={onSelectAgent} />
          </div>
        )}
      </div>

      <AgentDrawer sim={sim} t={t} lang={lang} selected={selected} onClose={onCloseDrawer} />

      <TweaksPanel title={t.tweaks}>
        <TweakSection label={t.theme}>
          <TweakRadio
            label={t.theme}
            value={tw.theme}
            onChange={(v) => setTw("theme", v)}
            options={[
              { value: "dark",  label: lang === "zh" ? "深色" : "Dark" },
              { value: "light", label: lang === "zh" ? "浅色" : "Light" },
            ]}
          />
          <TweakColor
            label={t.accent}
            value={tw.accent}
            onChange={(v) => setTw("accent", v)}
            options={["#d4a572", "#e6b86b", "#b9a079", "#9aab84", "#8da5c2", "#c89a85"]}
          />
        </TweakSection>

        <TweakSection label={lang === "zh" ? "排版" : "Layout"}>
          <TweakRadio
            label={t.density}
            value={tw.density}
            onChange={(v) => setTw("density", v)}
            options={[
              { value: "compact",  label: t.compact },
              { value: "cozy",     label: t.cozy },
              { value: "spacious", label: t.spacious },
            ]}
          />
          <TweakRadio
            label={t.typography}
            value={tw.typography}
            onChange={(v) => setTw("typography", v)}
            options={[
              { value: "sans",  label: lang === "zh" ? "无衬线" : "Sans" },
              { value: "serif", label: lang === "zh" ? "衬线" : "Serif" },
              { value: "mono",  label: "Mono" },
            ]}
          />
          <TweakRadio
            label={t.anim}
            value={tw.animation}
            onChange={(v) => setTw("animation", v)}
            options={[
              { value: "off",        label: t.off },
              { value: "restrained", label: t.restrained },
              { value: "flashy",     label: t.flashy },
            ]}
          />
        </TweakSection>

        <TweakSection label={t.panels}>
          <TweakToggle label={t.cosmos}      value={tw.showCosmos}    onChange={(v) => setTw("showCosmos", v)} />
          <TweakToggle label={t.infoTheatre} value={tw.showTheatre}   onChange={(v) => setTw("showTheatre", v)} />
          <TweakToggle label={t.infoSpread}  value={tw.showSpread}    onChange={(v) => setTw("showSpread", v)} />
          <TweakToggle label={t.orderFlow}   value={tw.showOrderFlow} onChange={(v) => setTw("showOrderFlow", v)} />
        </TweakSection>
      </TweaksPanel>
    </div>
  );
}

// ── Color helpers ─────────────────────────────────────────────────────
function hexToRgb(hex) {
  const h = hex.replace("#", "");
  return [
    parseInt(h.slice(0, 2), 16),
    parseInt(h.slice(2, 4), 16),
    parseInt(h.slice(4, 6), 16),
  ];
}
function rgbToHex(r, g, b) {
  return "#" + [r, g, b].map((x) => Math.max(0, Math.min(255, Math.round(x))).toString(16).padStart(2, "0")).join("");
}
function lightenHex(hex, amt) {
  const [r, g, b] = hexToRgb(hex);
  return rgbToHex(r + (255 - r) * amt, g + (255 - g) * amt, b + (255 - b) * amt);
}
function darkenHex(hex, amt) {
  const [r, g, b] = hexToRgb(hex);
  return rgbToHex(r * (1 - amt), g * (1 - amt), b * (1 - amt));
}
function hexA(hex, a) {
  const [r, g, b] = hexToRgb(hex);
  return `rgba(${r}, ${g}, ${b}, ${a})`;
}

ReactDOM.createRoot(document.getElementById("root")).render(<App />);
