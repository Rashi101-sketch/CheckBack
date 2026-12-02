"""FastAPI app: Telstra webhook, provider feed, staff actions, console state, and the demo's simulation controls.

Two ways to run: the demo story (a synthetic fleet and a simulator play the alarms and people), or
operations mode (CHECKBACK_FLEET=<csv>): a provider's own fleet on real signals, nothing simulated."""
from __future__ import annotations

import asyncio
import contextlib
import logging
import socket
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Literal

import httpx
from fastapi import Body, FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .catalog import DEVICE_MODELS
from . import geo
from .config import BASE_DIR, MELBOURNE, settings
from .engine import Engine, iso
from .diagnostics import HealthBatch, HealthReport
from .fleet import load_fleet
from .ops import LiveField
from .nettwin import FAULTS
from .reconnect import PATH as RECONNECT_PATH
from .realtime import hub
from .replay import replay
from .scenario import AREA, build_fleet, chapters, demo_start, outage_from_record
from .sim import SimClock, Simulator
from .store import Store
from .telstra import TelstraClient
from .security import SecurityBoundary

log = logging.getLogger("checkback")
FRONTEND_DIST = BASE_DIR.parent / "frontend" / "dist"
WEBHOOK_PATH = "/webhooks/loss-of-connectivity"
PLACEHOLDER_CALLBACK = "https://example.com/notifications"  # the sandbox's own sample destination


class World:
    """Everything for one run: the demo story, or a provider's own fleet (operations mode)."""

    def __init__(self, direct_webhook: bool = False) -> None:
        self.store = Store(settings.db_path)
        self.direct_webhook = direct_webhook  # tests skip the HTTP hop
        self.lock = asyncio.Lock()
        self.http = httpx.AsyncClient(timeout=10.0)
        # Phones playing a pendant or a family contact. Kept across rebuilds (reset, chapter jumps).
        self.claims: dict[str, set[str]] = {"pendant": set(), "family": set()}
        self.operations = False
        self.fleet_name = ""
        self.clock: SimClock
        self.sim: Simulator
        self.telstra: TelstraClient
        self.engine: Engine

    async def build(self, speed: float = 120.0) -> None:
        self.operations, self.fleet_name = False, ""
        if settings.operations:
            await self._build_operations()
            return
        self.store.reset()
        # 1. The outage this demo is built on: Telstra's own record for Footscray (live or recorded).
        self.telstra = TelstraClient(settings, self.store)
        record, source = await self.telstra.outage_record(AREA["suburb"], AREA["state"], AREA["postcode"])
        if record is None:  # the sandbox changed its sample data: fall back to the recorded record
            record, source = replay.network_status(AREA["postcode"])["current"][0], "replay"
        self.outage = outage_from_record(record, source)
        self.chapters = chapters(self.outage)
        # 2. The provider's fleet (synthetic) and the simulated world around it.
        clients, devices, truth = build_fleet()
        for c in clients:
            self.store.insert("clients", c)
        for d in devices:
            self.store.insert("devices", d)
        self.clock = SimClock(demo_start(self.outage), speed=speed)
        self.sim = Simulator(self.clock, truth, devices, self.outage)
        self.telstra.sim = self.sim
        self.sim.manual, self.sim.family_manual = self.claims["pendant"], self.claims["family"]
        self.engine = Engine(self.store, self.clock, self.sim, self.telstra, settings)
        self.sim.engine = self.engine
        self.sim.deliver_loss = self.post_loss_event
        self.sim.deliver_signal = self.engine.on_device_signal
        self.sim.seed_health()
        await self._subscribe_loss_events(devices)
        await self.engine.tick()

    async def _build_operations(self) -> None:
        """A provider's own fleet on real signals (see app/ops.py): real time, nothing simulated."""
        path = Path(settings.fleet_csv)
        clients, devices = load_fleet(path.read_text(encoding="utf-8"))
        # A restart resumes this fleet; never replace another fleet or erase open cases.
        existing = {d["id"]: d for d in self.store.q("SELECT * FROM devices")}
        incoming = {d["id"]: d for d in devices}
        if existing and (set(existing) != set(incoming) or any(
            existing[k]["msisdn"] != incoming[k]["msisdn"] or
            existing[k]["client_id"] != incoming[k]["client_id"] for k in incoming
        )):
            raise RuntimeError("Database belongs to a different fleet. Use a separate CHECKBACK_DB; existing cases were preserved.")
        self.operations, self.fleet_name = True, path.name
        for c in clients:
            if self.store.one("SELECT id FROM clients WHERE id = ?", (c["id"],)):
                self.store.update("clients", "id", c["id"], {k: v for k, v in c.items() if k != "id"})
            else:
                self.store.insert("clients", c)
        for d in devices:
            if d["id"] not in existing:
                self.store.insert("devices", d)
        areas: dict[tuple[str, str], int] = {}
        for c in clients:
            areas[(c["suburb"], c["postcode"])] = areas.get((c["suburb"], c["postcode"]), 0) + 1
        suburb, postcode = max(areas, key=lambda k: areas[k])
        self.clock = SimClock(datetime.now(MELBOURNE), speed=1.0)
        self.clock.play()
        self.sim = LiveField(self.clock, {"suburb": suburb, "postcode": postcode})
        self.telstra = TelstraClient(settings, self.store, self.sim)
        self.engine = Engine(self.store, self.clock, self.sim, self.telstra, settings)
        self.sim.engine = self.engine
        self.outage, self.chapters = self.sim.outage, []
        self.engine.log("setup", f"Operations mode: {len(devices)} alarms for {len(clients)} clients loaded from "
                                 f"{path.name}, in {len(areas)} postcode areas. Real time; nothing is simulated. "
                                 f"Test signals come from the provider's feed (/api/device-signals).")
        await self._subscribe_loss_events(devices)
        await self.engine.tick()

    async def _subscribe_loss_events(self, devices: list[dict]) -> None:
        # Telstra only accepts an https callback. Without a public one (a laptop demo), use the sandbox's
        # own documented placeholder: the sandbox never posts events anyway, and we say so in the log.
        public = settings.public_webhook_url.startswith("https://")
        callback = settings.public_webhook_url if public else PLACEHOLDER_CALLBACK
        msisdns = [d["sandbox_msisdn"] for d in devices if d["carrier"] == "Telstra"]
        if not msisdns:
            self.engine.log("setup", "No alarms on the Telstra network: nothing to subscribe for loss events.")
            return
        subscriptions = await self.telstra.loc_subscribe(msisdns, callback)
        created = len(subscriptions.get("subscriptions") or [])
        failed = len(subscriptions.get("errors") or [])
        subscription_log = self.store.one("SELECT mode FROM api_log ORDER BY id DESC LIMIT 1") or {}
        self.engine.log("setup", f"Loss of Connectivity: {created} alarm SIMs subscribed, {failed} errors "
                                 f"[{subscription_log.get('mode', 'unknown')}]"
                                 f"{'' if public else ' (placeholder callback: no public HTTPS address yet)'}. "
                                 f"{len(devices) - len(msisdns)} alarms use another network and are outside "
                                 f"Telstra's view.")

    async def fast_forward(self, until, step_seconds: int = 30) -> None:
        """Run the simulation quickly up to a moment (rehearsals, judge-mode chapters)."""
        self.telstra.fast_forwarding = True
        try:
            while self.clock.now() < until:
                self.clock.jump_to(min(until, self.clock.now() + timedelta(seconds=step_seconds)))
                await self.sim.run_due()
                await self.engine.tick()
                await asyncio.sleep(0)
        finally:
            self.telstra.fast_forwarding = False

    def snapshot(self) -> dict:
        snap = self.engine.snapshot()
        snap["chapters"] = [{**c, "at": iso(c["at"])} for c in self.chapters]
        snap["config"] = {"public_demo": settings.public_demo, "live_capable": settings.live,
                          "operations": self.operations, "fleet_file": self.fleet_name}
        if not self.operations:
            snap["battery_demos"] = self.sim.battery_snapshot()
            snap["manual_outage"] = self.sim.manual_outage
        return snap

    def view(self, view: str, ident: str) -> dict:
        """Small payloads for the phone screens; the full snapshot for everything else."""
        if view in ("pendant", "family"):
            dev = self.engine.device(ident)
            if not dev:
                return {"error": "unknown device"}
            client = self.engine.client_for_device(ident)
            case = self.store.one("SELECT * FROM cases WHERE device_id = ? ORDER BY id DESC LIMIT 1", (ident,))
            base = {"view": view, "now": iso(self.clock.now()), "device": dev, "case": case,
                    "twin": self.sim.twin_state(ident)}
            if view == "pendant":
                return {**base, "client": {"name": client.get("name"), "monitoring": client.get("monitoring")}}
            messages = self.store.q("SELECT * FROM messages WHERE device_id = ? ORDER BY id", (ident,))
            return {**base, "client": client, "messages": messages,
                    "steps": DEVICE_MODELS[dev["model"]]["restart_steps"]}
        return self.snapshot()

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
                if not world.operations:
                    await world.sim.run_battery_due()
                if world.clock.running:
                    await world.sim.run_due()
                    await world.engine.tick()
                await hub.maybe_push(world.store.version, world.clock.running or bool(world.sim.active_devices), world.view)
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


def lan_ip() -> str | None:
    """This computer's address on the local network, so phones can open the demo."""
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect(("10.255.255.255", 1))  # no packet is sent; this only picks the outgoing interface
        ip = probe.getsockname()[0]
        return None if ip.startswith("127.") else ip
    except OSError:
        return None
    finally:
        probe.close()


app = FastAPI(title="CheckBack", version="1.0", lifespan=lifespan,
              docs_url="/api/docs" if settings.environment == "development" else None,
              redoc_url=None, openapi_url="/api/openapi.json" if settings.environment == "development" else None)
_hosts = [h.strip() for h in settings.allowed_hosts.split(",") if h.strip()]
if settings.environment == "development" and (_ip := lan_ip()):
    _hosts.append(_ip)  # phones on the same Wi-Fi open the laptop's address (only reachable if bound to 0.0.0.0)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=_hosts)
app.add_middleware(SecurityBoundary)


# ------------------------------------------------------------------ webhook
@app.post(WEBHOOK_PATH, status_code=202)
async def loss_of_connectivity_webhook(payload: Any = Body(...)) -> dict:
    """Telstra IoT Loss of Connectivity notifications.

    Telstra's documented callback is {subscriptionId, monitoringEventReports: [{monitoringType, msisdn,
    lossOfConnectReason, eventTime}]}, answered with 202. A bare event or a list of them is accepted too.
    """
    events: list[dict] = []
    if isinstance(payload, list):
        events = payload
    elif isinstance(payload, dict):
        nested = payload.get("monitoringEventReports") or payload.get("events") or payload.get("notifications")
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


@app.post("/api/device-health")
async def device_health(report: HealthReport | HealthBatch) -> dict:
    """Provider-authenticated, bounded health deltas. Never accessible to public demo ingestion."""
    async with world.lock:
        reports = report.reports if isinstance(report, HealthBatch) else [report]
        devices = [world.engine.device_by_msisdn(item.msisdn) for item in reports]
        if any(not dev for dev in devices):
            raise HTTPException(404, "Unknown device; no reports in this request were applied")
        results = [world.engine.diagnostics.ingest(dev["id"], item) for dev, item in zip(devices, reports)]
        return {"received": len(results), "results": results} if isinstance(report, HealthBatch) else results[0]


@app.get("/api/devices/{device_id}/diagnosis")
async def device_diagnosis(device_id: str) -> dict:
    async with world.lock:
        _known_device(device_id)
        return world.engine.diagnosis(device_id)


# ------------------------------------------------------------------ diagnosis and the reconnect API
class PhoneDevice(Input):
    phoneNumber: str = Field(pattern=r"^\+?[0-9]{8,15}$")


class ReconnectRequest(Input):
    device: PhoneDevice
    reason: str = Field(default="", max_length=120)


class TriageRequest(Input):
    msisdn: str = Field(pattern=r"^\+?[0-9]{8,15}$")


@app.post("/api/v1/triage")
async def triage_alarm(body: TriageRequest) -> dict:
    """Why is this alarm silent, and what would fix it? Read-only: evidence and a verdict, no action taken.

    For a monitoring platform: one call per silent alarm instead of one phone call per customer.
    """
    async with world.lock:
        dev = world.engine.device_by_msisdn(body.msisdn)
        if not dev:
            raise HTTPException(404, "This number is not an alarm in this fleet")
        return await world.engine.triage_report(dev)


@app.post(RECONNECT_PATH)
async def reconnect_request(body: ReconnectRequest) -> JSONResponse:
    """The API we propose Telstra adds, running as a reference implementation (app/reconnect.py).

    202 with a queue position, or a refusal that says why the reconnect cannot work or would do harm.
    """
    async with world.lock:
        status, answer = await world.engine.reconnect.request(body.device.phoneNumber, body.reason)
    return JSONResponse(answer, status_code=status)


@app.get(RECONNECT_PATH + "/{request_id}")
async def reconnect_status(request_id: str) -> JSONResponse:
    async with world.lock:
        status, answer = world.engine.reconnect.get(request_id)
    return JSONResponse(answer, status_code=status)


class Fault(Input):
    fault: Literal["sim_suspended", "sim_blocked", "stale_session", "app_hung", "powered_off", "clear"]


@app.post("/api/sim/network/{device_id}")
async def network_fault(device_id: str, body: Fault) -> dict:
    """Fault lab: put one healthy alarm into a state providers meet every day, and watch the diagnosis."""
    if world.operations:
        raise HTTPException(409, "Operations mode runs on real signals: the demo controls are switched off.")
    assert body.fault in FAULTS
    async with world.lock:
        _known_device(device_id)
        sim, dev = world.sim, world.engine.device(device_id)
        if device_id in sim.manual or device_id in sim.family_manual or device_id in sim.active_devices:
            raise HTTPException(409, "This alarm is being played by a phone or the device simulator.")
        if body.fault == "clear":
            if not sim.truth[device_id].get("fault"):
                raise HTTPException(409, "This alarm has no fault to clear.")
            await sim.clear_fault(device_id)
        else:
            if dev["carrier"] != "Telstra":
                raise HTTPException(409, "Choose an alarm on the Telstra network: the network cannot see the others.")
            if world.engine.open_case(device_id) or not sim.truth[device_id]["online"]:
                raise HTTPException(409, "Choose an alarm that is working and has no open case.")
            if world.engine.current_outages() or (sim.manual_outage and sim.manual_outage["active"]):
                raise HTTPException(409, "Wait for the outage to end: the lab is for a silence no outage explains.")
            await sim.inject_fault(device_id, body.fault)
        world.clock.play()
    return {"ok": True}


# ------------------------------------------------------------------ console
@app.get("/api/state")
async def state() -> dict:
    async with world.lock:
        return world.snapshot()


@app.websocket("/ws")
async def live_updates(ws: WebSocket) -> None:
    view = ws.query_params.get("view", "console")
    ident = ws.query_params.get("id", "")
    if view not in ("console", "pendant", "family") or len(ident) > 12:
        await ws.close(code=1008)
        return
    if settings.operator_token and not settings.public_demo and view == "console":
        if ws.query_params.get("key", "") != settings.operator_token:
            await ws.close(code=1008)
            return
    await hub.connect(ws, view, ident)
    async with world.lock:
        await hub.send_one(ws, world.view)
    try:
        while True:
            await ws.receive_text()  # the client only listens; this keeps the socket open
    except WebSocketDisconnect:
        hub.disconnect(ws)


def _demo_only() -> None:
    if world.operations:
        raise HTTPException(409, "Operations mode runs on real signals: the demo controls are switched off.")


def _fleet_replay_ready() -> None:
    if world.sim.manual_outage and world.sim.manual_outage["active"]:
        raise HTTPException(409, "Restore the manual outage before playing the fleet story.")
    if world.sim.active_devices:
        raise HTTPException(409, "Finish or reset the device simulations before playing the fleet story.")
    world.sim.manual_outage = None


class Chapter(Input):
    id: Literal["before", "outage", "ken", "restore", "recovery", "proof"]


@app.post("/api/sim/chapter")
async def go_to_chapter(body: Chapter) -> dict:
    """Judge mode: put the demo at a story moment. Going back rebuilds the world and replays to it."""
    _demo_only()
    async with world.lock:
        _fleet_replay_ready()
        target = next(c["at"] for c in world.chapters if c["id"] == body.id)
        if target < world.clock.now():
            speed_now, autopilot = world.clock.speed, world.sim.autopilot
            await world.telstra.aclose()
            await world.build(speed=speed_now)
            world.sim.autopilot = autopilot
            target = next(c["at"] for c in world.chapters if c["id"] == body.id)
        await world.fast_forward(target)
        return {"chapter": body.id, "now": iso(world.clock.now())}


class CopilotQuestion(Input):
    question: str = Field(min_length=1, max_length=600)
    history: list[dict[str, str]] = Field(default_factory=list, max_length=12)


@app.get("/api/copilot")
async def copilot_info() -> dict:
    from . import copilot
    return {"ai": copilot.ai_available(), "model": copilot.model_name(), "suggestions": copilot.SUGGESTIONS}


@app.post("/api/copilot")
async def copilot_ask(body: CopilotQuestion) -> dict:
    """Ask the Recovery Copilot. It reads data and writes drafts; people approve every action.

    The demo lock is not held for the whole answer (a Claude call can take seconds), so the simulation
    keeps running; each tool reads a consistent snapshot on its own.
    """
    from . import copilot
    history = [{"role": h.get("role", "user"), "content": h.get("content", "")[:2000]}
               for h in body.history if h.get("role") in ("user", "assistant")]
    return await copilot.ask(world, body.question, history)


@app.get("/api/telstra/calls/{call_id}")
async def telstra_call(call_id: int) -> dict:
    """One logged Telstra call with its request and response bodies (no credentials are ever logged)."""
    async with world.lock:
        row = world.store.one("SELECT * FROM api_log WHERE id = ?", (call_id,))
    if not row:
        raise HTTPException(404, "No such call")
    return row


@app.post("/api/telstra/live-check")
async def live_check() -> dict:
    """Call all four Telstra APIs now and return the real answers (for the API inspector)."""
    if not settings.live:
        raise HTTPException(409, "Live sandbox credentials are not configured on this server")
    async with world.lock:
        first = (world.store.one("SELECT COALESCE(MAX(id), 0) AS n FROM api_log") or {"n": 0})["n"]
        t = world.telstra
        await t.network_status(AREA["suburb"], AREA["state"], AREA["postcode"])
        await t.network_status("Melbourne", "VIC", "3000")
        await t.location_verify("61412345678", -37.8008, 144.8990, 2000)
        await t.location_verify("61400002001", -37.8008, 144.8990, 2000)
        await t.location_retrieve("61400002001")
        await t.loc_subscribe(["61412345678"], settings.public_webhook_url or "https://example.com/notifications")
        rows = world.store.q("SELECT * FROM api_log WHERE id > ? ORDER BY id", (first,))
    return {"all_live": all(r["mode"] == "live" for r in rows), "calls": rows}


class CaseAction(Input):
    action: Literal["call_reached", "call_unreachable", "restart_done", "test_failed", "family_confirmed", "assign", "note", "close"]
    owner: str | None = Field(default=None, max_length=120)
    note: str | None = Field(default=None, max_length=1500)
    actor: str = Field(default="Operator", max_length=120)


@app.get("/api/cases/{case_id}")
async def case_detail(case_id: int) -> dict:
    async with world.lock:
        detail = world.engine.case_detail(case_id)
    if not detail:
        raise HTTPException(404, "No such case")
    return detail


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


class ManualOutage(Input):
    on: bool
    lat: float = Field(default=-37.8015, ge=-37.88, le=-37.70, allow_inf_nan=False)
    lon: float = Field(default=144.8975, ge=144.80, le=145.05, allow_inf_nan=False)
    radius_m: float = Field(default=1000, ge=250, le=2500, allow_inf_nan=False)


@app.post("/api/sim/outage")
async def manual_outage(body: ManualOutage) -> dict:
    _demo_only()
    async with world.lock:
        sim = world.sim
        if body.on:
            if sim.manual_outage and sim.manual_outage["active"]:
                current = sim.manual_outage
                if (current["lat"], current["lon"], current["radius_m"]) == (body.lat, body.lon, body.radius_m):
                    return {"ok": True}
                raise HTTPException(409, "Restore the current hexagon before placing another outage.")
            if world.engine.current_outages():
                raise HTTPException(409, "The fleet story already has an active outage. Select Before or reset the story first.")
            ring = geo.hexagon(body.lat, body.lon, body.radius_m)
            for dev_id in sim.manual | sim.family_manual:
                dev = world.engine.device(dev_id)
                client = world.engine.client_for_device(dev_id)
                if dev["carrier"] == "Telstra" and geo.point_in_area(client["lat"], client["lon"], [ring]):
                    raise HTTPException(409, "Release the linked phone inside this area before starting the outage.")
        sim.set_manual_outage(body.on, body.lat, body.lon, body.radius_m)
        return {"ok": True}


@app.post("/api/sim/play")
async def play() -> dict:
    _demo_only()
    async with world.lock:
        _fleet_replay_ready()
        world.clock.play()
    return {"running": True}


@app.post("/api/sim/pause")
async def pause() -> dict:
    _demo_only()
    world.clock.pause()
    return {"running": False}


@app.post("/api/sim/speed")
async def speed(body: Speed) -> dict:
    _demo_only()
    world.clock.set_speed(body.speed)
    return {"speed": world.clock.speed}


@app.post("/api/sim/jump")
async def jump(body: Jump) -> dict:
    _demo_only()
    async with world.lock:
        _fleet_replay_ready()
        if body.target == "outage_start":
            world.clock.jump_to(world.outage["start"] - timedelta(minutes=1))
        elif body.target == "outage_end":
            world.clock.jump_to(world.outage["end"] - timedelta(minutes=1))
        else:
            world.clock.jump_to(world.clock.now() + timedelta(minutes=body.minutes))
    return {"now": world.clock.now().isoformat(timespec="seconds")}


@app.post("/api/sim/autopilot")
async def autopilot(body: Toggle) -> dict:
    _demo_only()
    world.sim.autopilot = body.on
    return {"autopilot": body.on}


@app.post("/api/sim/reset")
async def reset() -> dict:
    _demo_only()
    async with world.lock:
        speed_now = world.clock.speed
        await world.telstra.aclose()
        await world.build(speed=speed_now)
    return {"reset": True}


@app.get("/api/health")
async def health() -> dict:
    return {"ok": hasattr(world, "engine"), "mode": "mock" if settings.public_demo else settings.mode,
            "operations": world.operations, "version": "1.0"}


@app.get("/api/config")
async def public_config(request: Request) -> dict:
    host = request.url.hostname or ""
    base = str(request.base_url).rstrip("/")
    if host in ("localhost", "127.0.0.1", "::1") and (ip := lan_ip()):
        base = f"{request.url.scheme}://{ip}:{request.url.port or 80}"
    return {"public_demo": settings.public_demo, "auth_required": bool(settings.operator_token) and not settings.public_demo,
            "synthetic_data": not world.operations, "version": "3.0", "phone_base": settings.public_url or base,
            "phones_on_lan": host in ("localhost", "127.0.0.1", "::1")}


# ------------------------------------------------------------------ phones (live demo)
class Claim(Input):
    role: Literal["pendant", "family"]
    on: bool = True


class FamilyReply(Input):
    reply: Literal["DONE", "GOT IT"]


def _known_device(device_id: str) -> None:
    if not world.engine.device(device_id):
        raise HTTPException(404, "Unknown device")


class BatteryAction(Input):
    action: Literal["drain", "charge", "charge_manual", "charge_with_replay", "fresh_test", "replay_test", "confirm_receipt"]


class DeviceConditions(Input):
    power: bool | None = None
    radio: bool | None = None
    wifi: bool | None = None
    low_battery: bool | None = None
    damaged: bool | None = None
    charging: bool | None = None


@app.post("/api/sim/device/{device_id}/conditions")
async def device_conditions(device_id: str, body: DeviceConditions) -> dict:
    _demo_only()
    changes = body.model_dump(exclude_none=True)
    if not changes:
        raise HTTPException(422, "Choose a device condition to change.")
    async with world.lock:
        _known_device(device_id)
        sim = world.sim
        if device_id in sim.manual or device_id in sim.family_manual:
            raise HTTPException(409, "This alarm is being played by a linked phone.")
        if device_id not in sim.active_devices:
            dev = world.engine.device(device_id)
            client = world.engine.client_for_device(device_id)
            previous = sim.battery_runs.get(device_id)
            backup_available = previous and previous.conditions and sim.device_demo_route(device_id)
            if (not dev["connected"] and not backup_available) or world.engine.open_case(device_id):
                raise HTTPException(409, "Choose an alarm that has checked in and has no open case.")
            if dev["carrier"] == "Telstra" and any(outage["postcode"] == client["postcode"]
                                                   for outage in world.engine.current_outages()):
                raise HTTPException(409, "Choose an alarm outside the current service outage.")
        sim.set_device_conditions(device_id, changes)
        return {"ok": True}


@app.post("/api/sim/device/{device_id}/battery")
async def battery_action(device_id: str, body: BatteryAction) -> dict:
    _demo_only()
    async with world.lock:
        _known_device(device_id)
        sim = world.sim
        run = sim.battery_runs.get(device_id)
        if body.action in ("charge", "charge_manual", "charge_with_replay"):
            if device_id not in sim.active_devices or not run or run.stage != "off":
                raise HTTPException(409, "Wait for CheckBack to finish checking the loss before charging.")
            sim.charge_battery(device_id, replay_old_test=body.action == "charge_with_replay",
                               manual_test=body.action == "charge_manual")
        elif body.action == "fresh_test":
            if run and run.conditions and device_id in sim.active_devices and run.stage in (
                    "sending", "testing", "verifying", "family", "confirming", "family_verifying"):
                return {"ok": True, "pending": True}
            if device_id not in sim.active_devices or not run or run.stage not in ("ready", "awaiting_fresh_test"):
                case = world.engine.case(run.case_id) if run and run.conditions and run.case_id else None
                raise HTTPException(409, case["next_action"] if case else "Wait for the alarm to reconnect before sending a test.")
            sim.send_fresh_battery_test(device_id)
        elif body.action == "replay_test":
            if device_id not in sim.active_devices or not run or run.stage != "ready":
                raise HTTPException(409, "Wait for the alarm to reconnect before replaying an old test.")
            sim.replay_old_battery_test(device_id)
        elif body.action == "confirm_receipt":
            if run and run.conditions and device_id in sim.active_devices and run.stage in ("confirming", "family_verifying"):
                return {"ok": True, "pending": True}
            if device_id not in sim.active_devices or not run or run.stage != "family":
                raise HTTPException(409, "Send a fresh test before confirming receipt.")
            await sim.confirm_battery_receipt(device_id)
        else:
            if device_id in sim.active_devices:
                raise HTTPException(409, "This device already has an active simulation.")
            dev = world.engine.device(device_id)
            if (not dev["connected"] or not sim.truth[device_id]["online"]
                    or world.engine.open_case(device_id)):
                raise HTTPException(409, "Choose an alarm that has checked in and has no open case.")
            if device_id in sim.manual or device_id in sim.family_manual:
                raise HTTPException(409, "This alarm is being played by a linked phone.")
            client = world.engine.client_for_device(device_id)
            if dev["carrier"] == "Telstra" and any(outage["postcode"] == client["postcode"]
                                                   for outage in world.engine.current_outages()):
                raise HTTPException(409, "Choose an alarm outside the current service outage.")
            sim.drain_battery(device_id)
        return {"ok": True}


@app.post("/api/twin/{device_id}/claim")
async def twin_claim(device_id: str, body: Claim) -> dict:
    """A phone takes over (or releases) a pendant or a family contact, so autopilot leaves it alone."""
    if world.operations:  # real people: nothing is being played, so there's nothing to take over
        return {"ok": True, "pendant": [], "family": []}
    async with world.lock:
        _known_device(device_id)
        if body.on and (device_id in world.sim.active_devices or world.sim.in_manual_outage(device_id)):
            raise HTTPException(409, "This alarm is in the console's device simulation.")
        group = world.claims[body.role]
        (group.add if body.on else group.discard)(device_id)
        name = world.engine.client_for_device(device_id).get("name")
        world.engine.log("note", f"A phone {'is now playing' if body.on else 'stopped playing'} "
                                 f"{name}'s {'pendant' if body.role == 'pendant' else 'family contact'}.",
                         device_id, actor="Demo", source="Person")
    return {"ok": True, "pendant": sorted(world.claims["pendant"]), "family": sorted(world.claims["family"])}


@app.get("/api/twin/{device_id}")
async def twin_status(device_id: str) -> dict:
    """Small status for a pendant twin (a device can poll this; the full snapshot is too big)."""
    async with world.lock:
        _known_device(device_id)
        twin = world.sim.twin_state(device_id)
        case = world.store.one("SELECT status FROM cases WHERE device_id = ? ORDER BY id DESC LIMIT 1", (device_id,))
    return {"online": twin["online"], "restarting": twin["restarting"], "manual": twin["manual"],
            "case": case["status"] if case else None}


@app.post("/api/twin/{device_id}/restart")
async def twin_restart(device_id: str) -> dict:
    _demo_only()
    async with world.lock:
        _known_device(device_id)
        if device_id in world.sim.active_devices or world.sim.in_manual_outage(device_id):
            raise HTTPException(409, "This alarm is in the console's device simulation.")
        await world.sim.twin_restart(device_id)
        world.engine.log("action", f"{world.engine.client_for_device(device_id).get('name')}'s pendant was "
                                   f"switched off and on again.", device_id, actor="Person at the pendant",
                         source="Person")
    return {"ok": True}


@app.post("/api/twin/{device_id}/test")
async def twin_test(device_id: str) -> dict:
    _demo_only()
    async with world.lock:
        _known_device(device_id)
        if device_id in world.sim.active_devices or world.sim.in_manual_outage(device_id):
            raise HTTPException(409, "The console's device simulation sends its own test.")
        if not world.sim.truth[device_id]["online"]:
            return {"sent": False, "reason": "No network: the pendant can't send anything yet"}
        result = await world.sim.twin_test(device_id) or {}
    return {"sent": True, **result}


@app.post("/api/twin/{device_id}/family-reply")
async def twin_family_reply(device_id: str, body: FamilyReply) -> dict:
    async with world.lock:
        _known_device(device_id)
        result = await world.engine.family_reply(device_id, body.reply)
    if not result.get("ok"):
        raise HTTPException(409, result.get("error", "Nothing to reply to"))
    return result


@app.post("/api/twin/{device_id}/autocomplete")
async def twin_autocomplete(device_id: str) -> dict:
    """Judge mode without phones: approve the drafted text and let the simulation play the people."""
    _demo_only()
    async with world.lock:
        _fleet_replay_ready()
        _known_device(device_id)
        world.claims["pendant"].discard(device_id)
        world.claims["family"].discard(device_id)
        case = world.engine.open_case(device_id)
        if case and world.store.one("SELECT id FROM messages WHERE case_id = ? AND direction = 'draft'", (case["id"],)):
            await world.engine.approve_family_text(case["id"], actor="Operator (judge mode)")
        elif case and world.engine.client_for_device(device_id).get("monitoring") == "family":
            await world.engine.family_reply(device_id, "DONE")
        world.clock.play()
    return {"ok": True}


@app.post("/api/cases/{case_id}/approve-text")
async def approve_text(case_id: int) -> dict:
    async with world.lock:
        result = await world.engine.approve_family_text(case_id, actor="Operator (you)")
    if not result.get("ok"):
        raise HTTPException(409, result.get("error", "Nothing to approve"))
    return result


@app.post("/api/sim/rehearse")
async def rehearse_demo() -> dict:
    """Bounded, deterministic end-to-end proof point for judges."""
    _demo_only()
    if settings.live:
        raise HTTPException(409, "Deterministic rehearsal requires TELSTRA_MODE=mock")
    async with world.lock:
        await world.telstra.aclose()
        await world.build(speed=240)
        await world.fast_forward(world.outage["end"] + timedelta(minutes=90))
        world.clock.pause()
        return world.snapshot()


# ------------------------------------------------------------------ frontend
if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/favicon.svg", include_in_schema=False)
    async def favicon() -> FileResponse:
        return FileResponse(FRONTEND_DIST / "favicon.svg", media_type="image/svg+xml")

    @app.get("/", include_in_schema=False)
    @app.get("/console", include_in_schema=False)
    @app.get("/judge", include_in_schema=False)
    @app.get("/proof", include_in_schema=False)
    @app.get("/report", include_in_schema=False)
    @app.get("/story", include_in_schema=False)
    @app.get("/pitch", include_in_schema=False)
    @app.get("/architecture", include_in_schema=False)
    @app.get("/lab", include_in_schema=False)
    @app.get("/pendant/{device_id}", include_in_schema=False)
    @app.get("/family/{device_id}", include_in_schema=False)
    async def index(device_id: str | None = None) -> FileResponse:
        return FileResponse(FRONTEND_DIST / "index.html")
