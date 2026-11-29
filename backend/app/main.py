"""FastAPI app: webhook endpoint, provider feed, simulation controls, staff actions, console state."""
from __future__ import annotations

import asyncio
import contextlib
import logging
from contextlib import asynccontextmanager
from datetime import timedelta
from typing import Any, Literal

import httpx
from fastapi import Body, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .catalog import build_demo_data
from .config import BASE_DIR, settings
from .engine import Engine
from .sim import OUTAGE, SCENARIO_START, SimClock, Simulator
from .store import Store
from .telstra import TelstraClient
from .security import SecurityBoundary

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
        """Internal synthetic event, distinct from a carrier-originated HTTP callback."""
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
    settings.validate_deployment()
    await world.build()
    task = asyncio.create_task(runner())
    yield
    task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await task
    await world.close()


app = FastAPI(title="CheckBack", version="1.0", lifespan=lifespan,
              docs_url="/api/docs" if settings.environment == "development" else None,
              redoc_url=None, openapi_url="/api/openapi.json" if settings.environment == "development" else None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=[h.strip() for h in settings.allowed_hosts.split(",") if h.strip()])
app.add_middleware(SecurityBoundary)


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
        events = payload
    elif isinstance(payload, dict):
        nested = payload.get("events") or payload.get("notifications")
        events = nested if isinstance(nested, list) else [payload]
    if not events or len(events) > 100 or any(not isinstance(e, dict) or not isinstance(e.get("msisdn"), str)
                                             or len(e["msisdn"]) > 20 for e in events):
        raise HTTPException(422, "Provide between 1 and 100 notification objects with string msisdn values")
    async with world.lock:
        results = [await world.engine.on_loss_event(e) for e in events]
    return {"received": len(events), "results": results}


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Signal(Input):
    msisdn: str = Field(pattern=r"^\+?[0-9]{8,15}$")
    kind: Literal["test", "data"] = "test"
    seq: int = Field(default=0, ge=0, le=9007199254740991)
    ts: str | None = Field(default=None, max_length=80)
    route: Literal["cellular", "ethernet"] = "cellular"
    recipient: Literal["centre", "family"] = "centre"


@app.post("/api/device-signals")
async def device_signal(signal: Signal) -> dict:
    """The alarm provider's monitoring feed (test signals). Simulated in the demo."""
    async with world.lock:
        return await world.engine.on_device_signal(signal.model_dump())


# ------------------------------------------------------------------ console
@app.get("/api/state")
async def state() -> dict:
    async with world.lock:
        return world.engine.snapshot()


class CaseAction(Input):
    action: Literal["call_reached", "call_unreachable", "restart_done", "test_failed", "family_confirmed", "assign", "note", "close"]
    owner: str | None = Field(default=None, max_length=120)
    note: str | None = Field(default=None, max_length=1500)
    actor: str = Field(default="Operator", max_length=120)


@app.post("/api/cases/{case_id}/action")
async def case_action(case_id: int, body: CaseAction) -> dict:
    async with world.lock:
        result = await world.engine.case_action(case_id, body.action, body.owner, body.note, body.actor)
    if not result.get("ok"):
        raise HTTPException(400, result.get("error", "action failed"))
    return result


# ---------------------------------------------------------------- simulation
class Speed(Input):
    speed: float = Field(ge=1, le=480, allow_inf_nan=False)


class Jump(Input):
    target: Literal["outage_start", "outage_end", "minutes"] = "outage_end"
    minutes: float = Field(default=0, ge=0, le=240, allow_inf_nan=False)


class Toggle(Input):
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
    return {"ok": hasattr(world, "engine"), "mode": "mock" if settings.public_demo else settings.mode, "version": "1.0"}


@app.get("/api/config")
async def public_config() -> dict:
    return {"public_demo": settings.public_demo, "auth_required": bool(settings.operator_token) and not settings.public_demo,
            "synthetic_data": True, "version": "1.0"}


@app.post("/api/sim/rehearse")
async def rehearse_demo() -> dict:
    """Bounded, deterministic end-to-end proof point for judges."""
    if settings.live:
        raise HTTPException(409, "Deterministic rehearsal requires TELSTRA_MODE=mock")
    async with world.lock:
        await world.telstra.aclose()
        await world.build(speed=240)
        until = OUTAGE["end"] + timedelta(minutes=90)
        while world.clock.now() < until:
            world.clock.jump_to(world.clock.now() + timedelta(seconds=30))
            await world.sim.run_due()
            await world.engine.tick()
            await asyncio.sleep(0)
        world.clock.pause()
        return world.engine.snapshot()


# ------------------------------------------------------------------ frontend
if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/")
    @app.get("/console")
    async def index() -> FileResponse:
        return FileResponse(FRONTEND_DIST / "index.html")
