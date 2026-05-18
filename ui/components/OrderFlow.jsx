// ─── Order Flow Tape + Sentiment Ticker ───────────────────────────────────

function OrderFlow({ sim, t, lang, onSelectAgent }) {
  const tape = sim.orderFlow.slice(0, 24);

  return (
    <div className="panel panel-flex panel-orderflow">
      <div className="panel-header">
        <div>
          <div className="panel-title">{t.orderFlow}</div>
          <div className="panel-sub">{t.orderFlowSub}</div>
        </div>
        <div className="of-stats">
          <div className="of-stat">
            <span className="of-stat-lbl">{t.bid}</span>
            <span className="of-stat-val of-bid">{(sim.price - 0.4).toFixed(2)}</span>
          </div>
          <div className="of-stat">
            <span className="of-stat-lbl">{t.ask}</span>
            <span className="of-stat-val of-ask">{(sim.price + 0.4).toFixed(2)}</span>
          </div>
          <div className="of-stat">
            <span className="of-stat-lbl">{t.spread}</span>
            <span className="of-stat-val">0.80</span>
          </div>
        </div>
      </div>

      <div className="of-table">
        <div className="of-thead">
          <span>{lang === "zh" ? "时间" : "Time"}</span>
          <span>{t.side}</span>
          <span>Agent</span>
          <span>{t.size}</span>
          <span>{lang === "zh" ? "价格" : "Price"}</span>
        </div>
        <div className="of-tbody">
          {tape.map((tr, i) => {
            const time = new Date(tr.ts).toLocaleTimeString(lang === "zh" ? "zh-CN" : "en-US", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
            return (
              <div
                key={`${tr.ts}-${i}`}
                className={`of-row of-row-${tr.side} of-row-clickable ${i === 0 ? "of-row-new" : ""}`}
                onClick={() => onSelectAgent && onSelectAgent({ kind: "hero", hero: tr.agent })}
              >
                <span className="of-time">{time}</span>
                <span className={`of-side of-side-${tr.side}`}>{tr.side === "buy" ? "▲" : "▼"} {t[tr.side]}</span>
                <span className="of-agent">
                  <span className={`of-agent-tag tier-${tr.agent.tier}`}>T{tr.agent.tier}</span>
                  {tr.agent.name}
                </span>
                <span className="of-size">{tr.size < 10 ? tr.size.toFixed(2) : tr.size.toFixed(0)} {t.oz}</span>
                <span className="of-price">${tr.price.toFixed(2)}</span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

window.OrderFlow = OrderFlow;
