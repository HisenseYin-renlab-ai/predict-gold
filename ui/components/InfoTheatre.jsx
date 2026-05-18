// ─── Information Theatre (tabs: Info Flow + Inner Monologue) ──────────────

function InfoTheatre({ sim, t, lang, onSelectAgent }) {
  const [tab, setTab] = React.useState("mono");

  return (
    <div className="panel panel-flex">
      <div className="panel-header">
        <div>
          <div className="panel-title">{t.infoTheatre}</div>
          <div className="panel-sub">
            <span className="dot-live" /> live · {sim.heroes.length} {t.followers || "agents"}
          </div>
        </div>
        <div className="tab-switch">
          <button className={`tab ${tab === "mono" ? "tab-on" : ""}`} onClick={() => setTab("mono")}>
            {t.innerMono}
          </button>
          <button className={`tab ${tab === "flow" ? "tab-on" : ""}`} onClick={() => setTab("flow")}>
            {t.infoFlow}
          </button>
        </div>
      </div>

      <div className="theatre-body">
        {tab === "mono" ? <InnerMonologueList sim={sim} t={t} lang={lang} onSelectAgent={onSelectAgent} /> : <InfoFlowList sim={sim} t={t} lang={lang} />}
      </div>
    </div>
  );
}

function InnerMonologueList({ sim, t, lang, onSelectAgent }) {
  const items = sim.monologueLog;
  return (
    <div className="mono-list">
      {items.map((m, i) => {
        const time = new Date(m.ts).toLocaleTimeString(lang === "zh" ? "zh-CN" : "en-US", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
        return (
          <div
            key={`${m.ts}-${i}`}
            className={`mono-card mono-card-${m.action} ${i === 0 ? "mono-card-new" : ""} mono-card-clickable`}
            onClick={() => onSelectAgent && onSelectAgent({ kind: "hero", hero: m.agent })}
          >
            <div className="mono-head">
              <div className="mono-head-l">
                <span className={`mono-avatar tier-${m.agent.tier}`}>
                  {String(m.agent.name)[0]}
                </span>
                <div className="mono-meta">
                  <div className="mono-name">{m.agent.name}</div>
                  <div className="mono-role">{m.agent.role}</div>
                </div>
              </div>
              <div className="mono-head-r">
                <span className={`mono-action mono-action-${m.action}`}>{t[m.action] || m.action.toUpperCase()}</span>
                <span className="mono-time">{time}</span>
              </div>
            </div>
            <div className="mono-text">{m.text}</div>
            {m.action === "buy" || m.action === "sell" ? (
              <div className="mono-trade">
                <span className="trade-pill">
                  {t[m.action]} · {((Math.random() * 0.8 + 0.2) * (m.agent.tier <= 2 ? 500 : m.agent.tier === 5 ? 2 : 50)).toFixed(1)} {t.oz}
                </span>
              </div>
            ) : null}
          </div>
        );
      })}
    </div>
  );
}

function InfoFlowList({ sim, t, lang }) {
  // Real-time news and reflexivity events from the backend.
  const items = sim.events.slice(0, 12);
  return (
    <div className="flow-list">
      {items.length === 0 && (
        <div className="flow-empty">{t.noActive}</div>
      )}
      {items.map((ev, i) => {
        const time = new Date(ev.ts).toLocaleTimeString(lang === "zh" ? "zh-CN" : "en-US", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
        const title = lang === "zh" ? (ev.titleZh || ev.title) : ev.title;
        const desc = lang === "zh" ? (ev.desc || "") : (ev.descEn || ev.desc || "");
        return (
          <div key={`${ev.ts}-${i}`} className={`flow-card flow-card-amb ${i === 0 ? "flow-card-new" : ""}`}>
            <div className="flow-head">
              <span className="flow-icon">{ev.icon || "·"}</span>
              <div className="flow-meta">
                <div className="flow-title">{title}</div>
                {desc && <div className="flow-desc">{desc}</div>}
              </div>
              <div className="flow-time">{time}</div>
            </div>
          </div>
        );
      })}
    </div>
  );
}

window.InfoTheatre = InfoTheatre;
