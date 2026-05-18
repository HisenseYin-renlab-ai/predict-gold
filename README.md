# predict_gold · AUREUM

**Real-time digital twin of the gold market — 2,000 uniquely identified agents reacting to live news and live gold price, with a React dashboard.**

Not a backtest, not a scripted simulation. Real news + real gold price + real wallets + real LLM decisions + real peer influence → emergent simulated price → divergence signal vs real XAU/USD.

---

## What's working (current local demo)

| Layer | Status | Evidence |
|---|---|---|
| LLM provider abstraction (Volcano ARK + Anthropic placeholder) | ✅ | `backend/llm/provider.py`, 50-way concurrency |
| Real news ingestion (Fed/CNBC/FT/Reddit/中文) | ✅ | 101 gold-relevant headlines pulled per refresh |
| Real gold price feed (yfinance GC=F) | ✅ | Sim price syncs to real on boot |
| Persona generation + roster completion | ✅ | Cached LLM personas load first; deterministic fallback personas fill missing slots to exactly 2,000 agents |
| 8 hand-crafted hero agents | ✅ | Schiff, Bridgewater, Paulson, GS, HSBC, Brad, 王阿姨, Margaret Chen |
| **M1** Persona-driven LLM decisions | ✅ | Triggered agents reason in their own voice; tick-level decisions are capped to control cost |
| **M2** Information channel network | ✅ | 12 channels with delay/distortion; real news routes |
| **M3** Peer follow graph + fan-out | ✅ | **Brad bought because "Peter Schiff said..." — observed live** |
| **M4** Cluster sensing (digests every 3 ticks) | ✅ | Full-roster cluster graph is generated at boot |
| **M5** Reflexivity (price → synthetic event) | ✅ | Triggers on >1.2% move; routes through CNBC/Bloomberg/RD-GOLD |
| **M6** Speech as action (creates new info) | ✅ | Speak fans out to all followers' inboxes |
| Order book (limit + market, no self-match) | ✅ | Real cash/position validation; settle on trade |
| Real wallets (agents lose real money) | ✅ | Brad spent $7,498 to buy 2.31 oz; tracked |
| WebSocket state stream | ✅ | `/ws/state` pushes init + per-tick snapshots |
| React UI bridged to live backend | ✅ | `simulation.js` `Sim` class is a `RemoteSim` |

---

## Quick start

### 1. Install (one-time)

```bash
cd /Users/zhh/Desktop/predict_gold
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Set your LLM key (already configured in `.env`)

```bash
# .env (gitignored, do not commit)
LLM_MODE=volcano_ark
ARK_API_KEY=ark-...
ARK_MODEL_PRO=doubao-1-5-pro-32k-250115
```

### 3. Launch backend + UI in one command

```bash
.venv/bin/python3 scripts/serve.py
```

Then open **http://localhost:8000/** in your browser. You'll be redirected to the AUREUM dashboard. The header should show the connection status; price chart starts populating from real-time Volcano LLM decisions.

### 4. Inspect via REST (optional)

```bash
curl http://localhost:8000/sim/status
curl http://localhost:8000/sim/heroes
```

### 5. Tune the tick cadence (optional)

```bash
SIM_TICK_WALL_SECONDS=60 .venv/bin/python3 scripts/serve.py   # 1 tick = 1 minute (production)
SIM_TICK_WALL_SECONDS=5  .venv/bin/python3 scripts/serve.py   # 5 seconds for fast demos
```

Default: 10 seconds — fast enough to see cascades, slow enough to not burn through LLM quota.

---

## Architecture

```
                       🌍 REAL WORLD
                         │
        ┌────────────────┼────────────────┐
        ▼                ▼                ▼
   Real News (RSS,   Real XAU/USD     Real Events
   Reddit, Fed,      (yfinance        (Fed releases,
   FT, CNBC, 中文)   GC=F)             economic data)
        │                │
        ▼                ▼
   ┌────────────────────────────────┐
   │  M2 — 12 Channels                │
   │  EVENT, BLOOMBERG, REUTERS,     │
   │  FT-WSJ, CNBC, KOL-WEST,        │
   │  RD-GOLD, CN-MEDIA, WB-XHS,     │
   │  WX-GROUP, FOMO, INST           │
   │  Each with delay/distortion     │
   └─────────────┬────────────────────┘
                 │
                 ▼  routed per agent's subscribed_channels
   ┌────────────────────────────────┐
   │     8 Agent Inboxes            │
   │  Receives: news (M2), peer     │
   │  actions (M3), cluster vibes   │
   │  (M4), reflexivity (M5),       │
   │  own trades                    │
   └─────────────┬───────────────────┘
                 │
                 ▼  trigger logic
   ┌────────────────────────────────┐
   │  Decision orchestrator          │
   │  - LLM with persona + inbox    │
   │  - JSON: buy/sell/hold/speak   │
   └─────────────┬───────────────────┘
                 │
        ┌────────┴─────────┐
        ▼                  ▼
   Order Book         Speech / Trade
   (real cash         M3 peer fan-out
    & position)       → followers' inboxes
        │
        ▼  trades + last_price
   ┌────────────────────────────────┐
   │  Sim Price                      │
   └────────┬───────────────────────┘
            │
            ▼  M5 monitor
   If |Δ%| > 1.2% over 5 ticks:
   emit synthetic "Gold rallies/plunges" event
   → re-enters channel network
   → causes more decisions
   (closes Soros's reflexivity loop)
            │
            ▼
   ┌────────────────────────────────┐
   │ WebSocket /ws/state             │
   │ - init snapshot on connect      │
   │ - tick snapshot every N seconds │
   └────────┬───────────────────────┘
            │
            ▼
   ┌────────────────────────────────┐
   │ AUREUM React UI (Dashboard.html)│
   │ - Price chart sim vs real       │
   │ - 2000-dot Agent Cosmos         │
   │ - Inner Monologue panel         │
   │ - Order Flow tape               │
   │ - Info Propagation network      │
   └────────────────────────────────┘
```

---

## File map

```
predict_gold/
├── README.md                  # this file
├── ECOSYSTEM.md               # 2000-agent design bible
├── ARCHITECTURE.md            # original tech architecture
├── .env                       # secrets (Volcano ARK key — gitignored)
├── .gitignore
├── requirements.txt
│
├── backend/
│   ├── config.py              # pydantic settings from .env
│   ├── llm/
│   │   ├── provider.py        # LLMProvider abstraction (VolcanoArk + Anthropic placeholder)
│   │   └── personas.py        # persona generation (LLM, with anti-clustering)
│   ├── news/
│   │   ├── sources.py         # 8 RSS / Reddit / API news sources
│   │   └── fetcher.py         # async polling, dedup, keyword filter
│   ├── agents/
│   │   ├── agent.py           # Agent dataclass + 8 hero agents (HERO_AGENTS)
│   │   ├── state.py           # AgentState — real money, real P&L
│   │   ├── inbox.py           # Inbox + InboxEvent + EventType
│   │   ├── social.py          # M3 SocialGraph + M4 Cluster digest
│   │   ├── prompt.py          # build_system_prompt + build_user_prompt
│   │   └── decision.py        # should_decide + decide (LLM call + JSON parse)
│   ├── market/
│   │   ├── price_feed.py      # yfinance wrapper (async)
│   │   ├── order_book.py      # limit + market matching, self-match guard
│   │   └── reflexivity.py     # M5 monitor — price → headline
│   ├── sim/
│   │   └── engine.py          # main tick loop — orchestrates M1-M6
│   └── api/
│       ├── server.py          # FastAPI + WebSocket + lifespan engine task
│       └── serialize.py       # state → UI JSON (matches simulation.js shape)
│
├── ui/                        # React dashboard (AUREUM)
│   ├── Dashboard.html
│   ├── app.jsx
│   ├── tweaks-panel.jsx
│   ├── components/            # 7 components (Header, PriceChart, AgentCosmos, ...)
│   └── data/
│       ├── simulation.js      # RemoteSim — connects WS, exposes Sim interface
│       └── i18n.js            # zh/en strings
│
└── scripts/
    ├── serve.py               # launch backend + UI
    ├── run_sim.py             # terminal-only run (no UI)
    ├── test_persona_gen.py    # smoke-test LLM
    ├── gen_personas.py        # batch persona generator
    └── test_news_fetcher.py   # smoke-test news ingestion
```

---

## What's next (scaling path)

| Phase | Effort | What |
|---|---|---|
| **v1.1 — 50 agents** | 1 day | Generate 42 additional retail agents via `gen_personas.py`, add to seed roster |
| **v1.2 — 200 agents + UI cosmos hookup** | Done | Cosmos binds dots to backend agent identities after init |
| **v1.3 — 2000 agents** | 3-5 days | Full persona generation pipeline + KeyPoolProvider when more keys arrive |
| **v2 — Persistent state** | 2 days | PostgreSQL store for agent state, time-travel replay |
| **v2.1 — Real-time charting** | 2 days | ECharts streaming live ticks, divergence gauge prominent |
| **v3 — Production deploy** | 1 week | docker-compose, observability, real-time 1-tick=1-minute mode |

---

## Notable design decisions (locked in)

- **No pre-scripted event triggers** — real news, live price, peer influence, and reflexivity drive everything
- **Every agent has unique persona** — never templated archetypes
- **Real money mechanics** — `cash_usd`, `position_oz`, real P&L tracking, real losses
- **WebSocket snapshot per tick** — simpler than diff protocol, ~30KB/tick is fine
- **UI data contract preserved** — `simulation.js` Sim class API unchanged; RemoteSim just consumes WS
- **Reflexivity is core, not optional** — without it, the system goes static after tick 1
- **Peer fan-out via existing inbox** — no new mechanism, just typed events

---

## Memory

Long-term project context saved to `~/.claude/projects/-Users-zhh-Desktop-predict-gold/memory/`:
- [predict-gold-vision](file:~/.claude/projects/-Users-zhh-Desktop-predict-gold/memory/predict-gold-vision.md) — the locked vision
- [volcano-ark-llm-key](file:~/.claude/projects/-Users-zhh-Desktop-predict-gold/memory/volcano-ark-llm-key.md) — LLM provider reference

---

**Status as of 2026-05-14**: end-to-end loop running, peer cascade observed live (Brad → Schiff → buy). Ready for the user to open `http://localhost:8000/` in browser and watch it run.
