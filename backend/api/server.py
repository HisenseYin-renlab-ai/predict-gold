"""FastAPI WebSocket server that drives the simulation in the background
and streams state snapshots to connected UI clients.

Run:
  .venv/bin/uvicorn backend.api.server:app --host 0.0.0.0 --port 8000 --reload
or:
  .venv/bin/python3 scripts/serve.py
"""
from __future__ import annotations

import asyncio
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from ..config import settings
from ..sim import SimulationEngine
from .serialize import serialize_init, serialize_tick

log = logging.getLogger(__name__)
logging.getLogger("httpx").setLevel(logging.WARNING)


class AppState:
    engine: SimulationEngine | None = None
    clients: set[WebSocket] = set()
    running: bool = False
    tick_interval_s: int = int(os.getenv("SIM_TICK_WALL_SECONDS", "10"))
    news_poll_interval_s: int = int(os.getenv("NEWS_POLL_INTERVAL_S", "30"))
    tick_task: asyncio.Task | None = None
    news_task: asyncio.Task | None = None


state = AppState()


async def news_poll_loop():
    """Independent real-time news polling — does NOT wait for tick cadence.

    Polls every NEWS_POLL_INTERVAL_S (default 30s). Each source has its own
    refresh_seconds so heavy sources don't get re-hit; light ones poll often.
    """
    log.info("📡 news poll loop started (interval=%ss)", state.news_poll_interval_s)
    while state.running and state.engine:
        try:
            new_items = await state.engine.news_fetcher.poll_once()
            if new_items:
                delivered = state.engine._route_news_to_inboxes(new_items)
                log.info("📡 news: +%d items (delivered %d to inboxes)", len(new_items), delivered)
        except Exception as e:
            log.warning("news poll failed: %s", e)
        await asyncio.sleep(state.news_poll_interval_s)


async def tick_loop():
    """Drive engine ticks; broadcast WS snapshots."""
    while state.running and state.engine:
        try:
            rec = await state.engine.run_tick()
            snap = serialize_tick(state.engine, rec)
            dead = set()
            for ws in list(state.clients):
                try:
                    await ws.send_json(snap)
                except Exception:
                    dead.add(ws)
            for ws in dead:
                state.clients.discard(ws)
        except Exception as e:
            log.exception("tick_loop failed: %s", e)
        await asyncio.sleep(state.tick_interval_s)


@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info("🥇 AUREUM backend booting...")
    engine = SimulationEngine()
    await engine.setup()
    state.engine = engine
    state.running = True
    state.tick_task = asyncio.create_task(tick_loop())
    state.news_task = asyncio.create_task(news_poll_loop())
    log.info(
        "engine ready: tick_interval=%ss news_interval=%ss agents=%d initial_price=%.2f",
        state.tick_interval_s, state.news_poll_interval_s, len(engine.agents), engine.sim_price,
    )
    yield
    state.running = False
    for task in (state.tick_task, state.news_task):
        if task:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
    if state.engine:
        await state.engine.aclose()
    log.info("backend shut down")


app = FastAPI(title="AUREUM · Gold Market Digital Twin", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── Diagnostic REST ──────────────────────────────────────────────
@app.get("/sim/status")
async def status():
    eng = state.engine
    return {
        "running": state.running,
        "tick": eng.tick_num if eng else 0,
        "agents": len(eng.agents) if eng else 0,
        "unique_agent_ids": len({a.id for a in eng.agents}) if eng else 0,
        "states": len(eng.states) if eng else 0,
        "clients_connected": len(state.clients),
        "tick_interval_s": state.tick_interval_s,
        "news_poll_interval_s": state.news_poll_interval_s,
        "sim_price": eng.book.last_price if eng else None,
        "real_price": (eng.real_price_history[-1] if (eng and eng.real_price_history) else None),
    }


@app.get("/sim/heroes")
async def heroes():
    eng = state.engine
    if not eng:
        return JSONResponse({"error": "engine not ready"}, status_code=503)
    cur = eng.book.last_price
    return [
        {
            "id": a.id,
            "name": a.name,
            "tier": a.tier,
            "role": a.subtype,
            "cash": eng.states[a.id].cash_usd,
            "position_oz": eng.states[a.id].position_oz,
            "total": eng.states[a.id].total_value(cur),
            "sentiment": eng.states[a.id].sentiment,
        }
        for a in eng.agents
    ]


# ─── WebSocket state stream ───────────────────────────────────────
@app.websocket("/ws/state")
async def ws_state(ws: WebSocket):
    await ws.accept()
    state.clients.add(ws)
    log.info("WS client connected (%d total)", len(state.clients))
    try:
        if state.engine:
            await ws.send_json(serialize_init(state.engine))
        # block on receive — keeps connection alive; clients may send ping
        while True:
            msg = await ws.receive_text()
            # Currently ignore client messages (read-only stream)
            log.debug("WS recv: %s", msg[:100])
    except WebSocketDisconnect:
        log.info("WS client disconnected")
    except Exception as e:
        log.warning("WS error: %s", e)
    finally:
        state.clients.discard(ws)


# ─── Static UI mount ──────────────────────────────────────────────
UI_DIR = Path(__file__).resolve().parent.parent.parent / "ui"

if UI_DIR.exists():
    @app.get("/")
    async def root_redirect():
        return RedirectResponse(url="/ui/Dashboard.html")

    app.mount("/ui", StaticFiles(directory=str(UI_DIR), html=True), name="ui")
