// ─── Header bar: brand, sim clock, speed, LIVE NEWS feed, lang, tweaks ──

function Header({ sim, t, lang, setLang, playing, setPlaying, speed, setSpeed }) {
  const recentNews = sim.recentNews || [];
  const [newsOpen, setNewsOpen] = React.useState(false);
  const dateStr = new Date(sim.now()).toLocaleString(lang === "zh" ? "zh-CN" : "en-US", {
    year: "numeric", month: "2-digit", day: "2-digit",
    hour: "2-digit", minute: "2-digit", second: "2-digit",
    hour12: false,
  });

  const speeds = [1, 10, 100, 1000];

  return (
    <header className="topbar">
      <div className="topbar-l">
        <div className="brand">
          <div className="brand-mark">
            <svg width="28" height="28" viewBox="0 0 28 28" fill="none">
              <defs>
                <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
                  <stop offset="0" stopColor="var(--accent-bright)" />
                  <stop offset="1" stopColor="var(--accent-dim)" />
                </linearGradient>
              </defs>
              <circle cx="14" cy="14" r="11" fill="none" stroke="url(#bg)" strokeWidth="1.5" />
              <circle cx="14" cy="14" r="5.5" fill="url(#bg)" />
              <circle cx="14" cy="14" r="2.5" fill="var(--bg)" />
            </svg>
          </div>
          <div className="brand-text">
            <div className="brand-name">{t.brand}</div>
            <div className="brand-sub">{t.brandSub}</div>
          </div>
        </div>

        <div className="tb-divider" />

        <div className="sim-clock">
          <div className="clock-block">
            <div className="clock-label">{t.simClock}</div>
            <div className="clock-val">{dateStr}</div>
          </div>
          <div className="clock-block">
            <div className="clock-label">{t.tick}</div>
            <div className="clock-val clock-tick">#{sim.tick.toLocaleString()}</div>
          </div>
        </div>
      </div>

      <div className="topbar-r">
        <div className="speed-group">
          <button className={`pp-btn ${playing ? "pp-pause" : "pp-play"}`} onClick={() => setPlaying(!playing)} title={playing ? t.pause : t.play}>
            {playing ? (
              <svg width="14" height="14" viewBox="0 0 14 14"><rect x="3" y="2" width="3" height="10" rx="0.5" fill="currentColor" /><rect x="8" y="2" width="3" height="10" rx="0.5" fill="currentColor" /></svg>
            ) : (
              <svg width="14" height="14" viewBox="0 0 14 14"><polygon points="3,2 12,7 3,12" fill="currentColor" /></svg>
            )}
          </button>
          <div className="speed-pills">
            {speeds.map((s) => (
              <button key={s} className={`speed-pill ${speed === s ? "speed-on" : ""}`} onClick={() => setSpeed(s)}>
                {s}×
              </button>
            ))}
          </div>
        </div>

        <div className="tb-divider" />

        <div className="lang-switch">
          <button className={lang === "zh" ? "lang-on" : ""} onClick={() => setLang("zh")}>中</button>
          <button className={lang === "en" ? "lang-on" : ""} onClick={() => setLang("en")}>EN</button>
        </div>
      </div>
    </header>
  );
}

window.Header = Header;
