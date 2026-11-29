"""FastAPI app: webhook endpoint, provider feed, simulation controls, staff actions, console state."""
from __future__ import annotations

import asyncio
import contextlib
import logging
from contextlib import asynccontextmanager
from datetime import timedelta
from typing import Any

import httpx
from fastapi import Body, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .catalog import build_demo_data
from .config import BASE_DIR, settings
from .engine import Engine
from .sim import OUTAGE, SCENARIO_START, SimClock, Simulator
from .store import Store
from .telstra import TelstraClient

log = logging.getLogger("checkback")
FRONTEND_DIST = BASE_DIR.parent / "frontend" / "dist"
WEBHOOK_PATH = "/webhooks/loss-of-connectivity"


class World:
    """Everything for one demo run. Rebuilt on reset."""

    def __init__(self, direct_webhook: bool = False) -> None:
        self.store = Store(settings.db_path)
        self.direct_webhook = direct_webhook  # tests skip the HTTP hop
        self.lock = asyncio.Lock()
        self.http = httpx.AsyncClient(timeout=10.0)
        self.clock: SimClock
        self.sim: Simulator
        self.telstra: TelstraClient
        self.engine: Engine

    async def build(self, speed: float = 120.0) -> None:
        self.store.reset()
        clients, devices, truth = build_demo_data()
        for c in clients:
            self.store.insert("clients", c)
        for d in devices:
            self.store.insert("devices", d)
        self.clock = SimClock(SCENARIO_START, speed=speed)
        self.sim = Simulator(self.clock, truth, devices)
        self.telstra = TelstraClient(settings, self.store, self.sim)
        self.engine = Engine(self.store, self.clock, self.sim, self.telstra, settings)
        self.sim.engine = self.engine
        self.sim.deliver_loss = self.post_loss_event
        self.sim.deliver_signal = self.engine.on_device_signal

        callback = settings.public_webhook_url or f"http://127.0.0.1:{settings.port}{WEBHOOK_PATH}"
        msisdns = [d["sandbox_msisdn"] for d in devices if d["carrier"] == "Telstra"]
        subscriptions = await self.telstra.loc_subscribe(msisdns, callback)
        created = len(subscriptions.get("subscriptions") or [])
        failed = len(subscriptions.get("errors") or [])
        subscription_log = self.store.one("SELECT mode FROM api_log ORDER BY id DESC LIMIT 1") or {}
        self.engine.log("setup", f"Subscription result: {created} alarm SIMs accepted, {failed} errors "
                                 f"[{subscription_log.get('mode', 'unknown')}]. "
                                 f"(callback {WEBHOOK_PATH}). {len(devices) - len(msisdns)} alarm uses another "
                                 f"network and is outside Telstra's view.")
        await self.engine.tick()

    async def post_loss_event(self, payload: dict) -> Any:
        """Send the simulated loss event through the real webhook endpoint, like Telstra would."""
        if self.direct_webhook:
            return await self.engine.on_loss_event(payload)
        try:
            r = await self.http.post(f"http://127.0.0.1:{settings.port}{WEBHOOK_PATH}", json=payload)
            r.raise_for_status()
            return r.json()
        except httpx.HTTPError:
            return await self.engine.on_loss_event(payload)

    async def close(self) -> None:
        await self.http.aclose()
        await self.telstra.aclose()


world = World()


async def runner() -> None:
    while True:
        try:
            async with world.lock:
                if world.clock.running:
                    await world.sim.run_due()
                    await world.engine.tick()
        except Exception:  # noqa: BLE001 - keep the demo loop alive, but say what went wrong
            log.exception("simulation tick failed")
        await asyncio.sleep(0.25)


@asynccontextmanager
async def lifespan(_: FastAPI):
    await world.build()
    task = asyncio.create_task(runner())
    yield
    task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await task
    await world.close()


app = FastAPI(title="CheckBack", version="0.2", lifespan=lifespan)


@app.get("/pitch", include_in_schema=False)
async def pitch() -> FileResponse:
    path = BASE_DIR.parent / "docs" / "submission" / "pitch.html"
    if not path.exists():
        raise HTTPException(404, "Build the submission materials before opening the presentation")
    return FileResponse(path)


# ------------------------------------------------------------------ webhook
@app.post(WEBHOOK_PATH)
async def loss_of_connectivity_webhook(payload: Any = Body(...)) -> dict:
    """Telstra IoT Loss of Connectivity notifications: {msisdn, eventTime, lossOfConnectReason}."""
    events: list[dict] = []
    if isinstance(payload, list):
        events = [e for e in payload if isinstance(e, dict)]
    elif isinstance(payload, dict):
        nested = payload.get("events") or payload.get("notifications")
        events = nested if isinstance(nested, list) else [payload]
    results = [await world.engine.on_loss_event(e) for e in events]
    return {"received": len(events), "results": results}


class Signal(BaseModel):
    msisdn: str
    kind: str = "test"          # 'test' (fresh test) or 'data' (old stored data)
    seq: int = 0
    ts: str | None = None
    route: str = "cellular"     # 'cellular' or 'ethernet'
    recipient: str = "centre"   # 'centre' or 'family'


@app.post("/api/device-signals")
async def device_signal(signal: Signal) -> dict:
    """The alarm provider's monitoring feed (test signals). Simulated in the demo."""
    return await world.engine.on_device_signal(signal.model_dump())


# ------------------------------------------------------------------ console
@app.get("/api/state")
async def state() -> dict:
    return world.engine.snapshot()


class CaseAction(BaseModel):
    action: str
    owner: str | None = None
    note: str | None = None
    actor: str = "Operator"


@app.post("/api/cases/{case_id}/action")
async def case_action(case_id: int, body: CaseAction) -> dict:
    result = await world.engine.case_action(case_id, body.action, body.owner, body.note, body.actor)
    if not result.get("ok"):
        raise HTTPException(400, result.get("error", "action failed"))
    return result


# ---------------------------------------------------------------- simulation
class Speed(BaseModel):
    speed: float


class Jump(BaseModel):
    target: str = "outage_end"   # 'outage_start', 'outage_end' or 'minutes'
    minutes: float = 0


class Toggle(BaseModel):
    on: bool


@app.post("/api/sim/play")
async def play() -> dict:
    world.clock.play()
    return {"running": True}


@app.post("/api/sim/pause")
async def pause() -> dict:
    world.clock.pause()
    return {"running": False}


@app.post("/api/sim/speed")
async def speed(body: Speed) -> dict:
    world.clock.set_speed(body.speed)
    return {"speed": world.clock.speed}


@app.post("/api/sim/jump")
async def jump(body: Jump) -> dict:
    async with world.lock:
        if body.target == "outage_start":
            world.clock.jump_to(OUTAGE["start"] - timedelta(minutes=1))
        elif body.target == "outage_end":
            world.clock.jump_to(OUTAGE["end"] - timedelta(minutes=1))
        else:
            world.clock.jump_to(world.clock.now() + timedelta(minutes=body.minutes))
    return {"now": world.clock.now().isoformat(timespec="seconds")}


@app.post("/api/sim/autopilot")
async def autopilot(body: Toggle) -> dict:
    world.sim.autopilot = body.on
    return {"autopilot": body.on}


@app.post("/api/sim/reset")
async def reset() -> dict:
    async with world.lock:
        speed_now = world.clock.speed
        await world.telstra.aclose()
        await world.build(speed=speed_now)
    return {"reset": True}


@app.get("/api/health")
async def health() -> dict:
    return {"ok": True, "mode": world.telstra.mode}


# ------------------------------------------------------------------ frontend
if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/")
    async def index() -> FileResponse:
        return FileResponse(FRONTEND_DIST / "index.html")
