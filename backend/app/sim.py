"""The demo world: a clock, how each alarm behaves, and scripted people.

Everything in this file is SIMULATED and labelled as such in the UI:
- how each alarm behaves during and after the outage,
- the alarm provider's monitoring feed (test signals),
- family and operator replies when autopilot is on,
- the outage's move from "current" to "past" (the sandbox's Footscray record is always current).

The outage itself comes from Telstra's Network Availability record (live or recorded), and
offline Telstra answers are the recorded sandbox responses (replay.py).
"""
from __future__ import annotations

import asyncio
import heapq
import itertools
import logging
import random
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any, Awaitable, Callable

from .config import MELBOURNE
from . import geo
from .diagnostics import HealthReport
from .nettwin import NetworkTwin
from .replay import replay

log = logging.getLogger(__name__)

# Real seconds between the steps of an interactive device simulation: quick enough to follow on stage.
SETTLE, STEP, CHARGE = 1.2, 0.6, 1.0
BACKUP = "home internet backup"


def has_backup(device: dict) -> bool:
    """A wired or Wi-Fi link at home that carries alarms when the SIM cannot."""
    return device.get("backup_route") in ("wifi", "ethernet")

if TYPE_CHECKING:  # pragma: no cover
    from .engine import Engine


def na_ts(dt: datetime) -> str:
    """Network Availability timestamp format, e.g. '2025-09-29 21:43:00 Australia/Melbourne'."""
    return dt.astimezone(MELBOURNE).strftime("%Y-%m-%d %H:%M:%S") + " Australia/Melbourne"


class SimClock:
    """Simulated time that runs faster than real time and can pause or jump."""

    def __init__(self, start: datetime, speed: float = 120.0) -> None:
        self.start = start
        self.speed = speed
        self.running = False
        self._anchor_sim = start
        self._anchor_real = time.monotonic()

    def now(self) -> datetime:
        if not self.running:
            return self._anchor_sim
        return self._anchor_sim + timedelta(seconds=(time.monotonic() - self._anchor_real) * self.speed)

    def _rebase(self) -> None:
        self._anchor_sim = self.now()
        self._anchor_real = time.monotonic()

    def play(self) -> None:
        if not self.running:
            self._anchor_real = time.monotonic()
            self.running = True

    def pause(self) -> None:
        self._rebase()
        self.running = False

    def set_speed(self, speed: float) -> None:
        self._rebase()
        self.speed = max(1.0, min(speed, 1200.0))

    def jump_to(self, when: datetime) -> None:
        if when > self.now():
            self._anchor_sim = when
            self._anchor_real = time.monotonic()


Deliver = Callable[[dict], Awaitable[Any]]


@dataclass
class BatteryRun:
    first_event_id: int
    stage: str = "powering_off"
    due: float | None = None
    case_id: int | None = None
    network_call_id: int | None = None
    last_event_id: int | None = None
    replay_old_test: bool = False
    manual_test: bool = False
    conditions: dict[str, bool] | None = None
    test_seq: int | None = None
    connected_route: str | None = None
    reported_mobile: bool = False
    pending_changes: dict[str, bool] = field(default_factory=dict)
    check_network: bool = False
    power_requested: bool = True  # switch intent survives a battery-induced shutdown

    def move(self, stage: str, delay: float | None = None) -> None:
        self.stage = stage
        self.due = None if delay is None else time.monotonic() + delay


class Simulator:
    def __init__(self, clock: SimClock, truth: dict[str, dict], devices: list[dict], outage: dict,
                 seed: int = 11) -> None:
        self.clock = clock
        self.truth = truth
        self.outage = outage
        self.devices = {d["id"]: d for d in devices}
        self.by_msisdn = {d["msisdn"]: d["id"] for d in devices}
        self.rng = random.Random(seed)
        self.autopilot = True
        self.manual: set[str] = set()  # pendants a real phone plays (no autopilot for the device)
        self.family_manual: set[str] = set()  # family contacts a real phone plays (no scripted replies)
        self.engine: Engine | None = None
        self.deliver_loss: Deliver | None = None
        self.deliver_signal: Deliver | None = None
        self._queue: list[tuple[datetime, int, str, Callable[[], Awaitable[Any] | None]]] = []
        self._seq = itertools.count()
        self._twin_tasks: set[asyncio.Task] = set()
        self.battery_runs: dict[str, BatteryRun] = {}
        self.manual_outage: dict | None = None
        self._device_tick_at: float | None = None
        for t in truth.values():
            t.setdefault("online", True)
            t.setdefault("test_seq", 1)
            t.setdefault("battery", 0.9)
        # What the network would know about each SIM. CheckBack reads this, never `truth`.
        self.net = NetworkTwin(clock, devices, truth)
        self._schedule_scenario()

    # ------------------------------------------------------------------ queue
    def seed_health(self) -> None:
        for dev_id in self.devices:
            self.publish_health(dev_id, {"power": True, "radio": True, "wifi": False,
                                        "charging": False, "damaged": False, "low_battery": False}, "cellular")

    def publish_health(self, dev_id: str, conditions: dict, route: str | None, shutdown: str = "none") -> None:
        """Only a reachable simulated device can upload health. Abrupt damage/power loss stays silent."""
        if not route or not conditions["power"] or conditions["damaged"]:
            return
        truth = self.truth[dev_id]
        truth["health_seq"] = truth.get("health_seq", 0) + 1
        self.engine.diagnostics.ingest(dev_id, HealthReport(
            msisdn=self.devices[dev_id]["msisdn"], session=f"demo-{dev_id}", seq=truth["health_seq"],
            ts=self.clock.now().isoformat(), metrics={"battery": round(truth["battery"] * 100),
                "mains": conditions["charging"], "radio": conditions["radio"], "registered": route == "cellular",
                "wifi": route == "wifi", "self_test": "pass", "rsrp_dbm": -80,
                "modem_failures": 0, "boot_reason": "power_on", "shutdown": shutdown}), source="Device simulator")

    def at(self, when: datetime, label: str, fn: Callable[[], Awaitable[Any] | None]) -> None:
        heapq.heappush(self._queue, (when, next(self._seq), label, fn))

    def after(self, minutes: float, label: str, fn: Callable[[], Awaitable[Any] | None]) -> None:
        self.at(self.clock.now() + timedelta(minutes=minutes), label, fn)

    async def run_due(self) -> None:
        now = self.clock.now()
        while self._queue and self._queue[0][0] <= now:
            _, _, _, fn = heapq.heappop(self._queue)
            result = fn()
            if result is not None and hasattr(result, "__await__"):
                await result

    def next_event_time(self) -> datetime | None:
        return self._queue[0][0] if self._queue else None

    # --------------------------------------------------------------- scenario
    def _schedule_scenario(self) -> None:
        start, end = self.outage["start"], self.outage["end"]
        for dev_id, t in self.truth.items():
            profile = t["profile"]
            if profile == "away_unexplained":
                # Ken's pendant drops while he is out in the city, where there is no outage.
                self.at(start + timedelta(minutes=40), "Ken's pendant drops", lambda d=dev_id: self._go_offline(d, 2))
                self.at(start + timedelta(minutes=88), "Ken's pendant reconnects",
                        lambda d=dev_id: self._reconnect(d, then_test_after=0.5))
                continue
            if not t["in_outage"]:
                continue
            drop = start + timedelta(minutes=self.rng.uniform(0.5, 4.0))
            reason = self.rng.choice([2, 2, 3, 7, 0, 4])
            if profile == "backup_ok":
                # The SIM drops, but alerts keep getting through over Ethernet.
                self.at(drop, "SIM drops (Ethernet backup keeps working)",
                        lambda d=dev_id: self._go_offline(d, 2, keep_alerts=True))
                tick = start + timedelta(minutes=20)
                while tick < end + timedelta(minutes=30):
                    self.at(tick, "Test over Ethernet", lambda d=dev_id: self._send(d, "test", route="ethernet"))
                    tick += timedelta(minutes=30)
                if t.get("spotlight"):
                    self.at(end + timedelta(minutes=self.rng.uniform(1, 4)), "Cellular back",
                            lambda d=dev_id: self._reconnect(d, then_test_after=1))
                else:  # the same random draws as an alarm that comes back by itself: the story's timings stay put
                    self.at(end + timedelta(minutes=self.rng.uniform(1, 7)), "Cellular back",
                            lambda d=dev_id: self._reconnect(d, then_test_after=self.rng.uniform(0.5, 2)))
                continue
            self.at(drop, "Device drops", lambda d=dev_id, r=reason: self._go_offline(d, r))
            if profile == "needs_command":
                # The modem re-attaches by itself, but the alarm software stays silent.
                self.at(end + timedelta(minutes=self.net.rng.uniform(1, 4)), "Modem back, alarm silent",
                        lambda d=dev_id: self.net.attached(d, app_hung=True))
            if profile == "auto":
                self.at(end + timedelta(minutes=self.rng.uniform(1, 7)), "Reconnects by itself",
                        lambda d=dev_id: self._reconnect(d, then_test_after=self.rng.uniform(0.5, 2)))
            elif profile == "old_data":
                self.at(end + timedelta(minutes=self.rng.uniform(1, 5)), "Reconnects, uploads old data",
                        lambda d=dev_id: self._reconnect(d, old_data=True))
            # needs_nudge: the network keeps a stale session. needs_restart and broken never come back
            # by themselves. None of that is visible to CheckBack except through the network twin.

    # ------------------------------------------------------------ device truth
    def _dev_by_msisdn(self, msisdn: str) -> str | None:
        return self.by_msisdn.get(msisdn)

    async def _go_offline(self, dev_id: str, reason: int, keep_alerts: bool = False) -> None:
        t = self.truth[dev_id]
        t["online"] = False
        t["keep_alerts"] = keep_alerts
        stale = t["profile"] == "needs_nudge"
        if stale:
            reason = 2  # MAX_DETECTION_TIME_EXPIRED: it vanished, and nothing tore its session down
        self.net.dropped(dev_id, stale=stale)
        if self.deliver_loss and self.devices[dev_id]["carrier"] == "Telstra":
            await self.deliver_loss({
                "msisdn": self.devices[dev_id]["msisdn"],
                "eventTime": self.clock.now().isoformat(timespec="seconds"),
                "lossOfConnectReason": reason,
            })

    async def _reconnect(self, dev_id: str, then_test_after: float | None = None, old_data: bool = False) -> None:
        t = self.truth[dev_id]
        if t["online"]:
            return
        t["online"] = True
        self.net.attached(dev_id)
        if old_data:
            await self._send(dev_id, "data")
        if then_test_after is not None and dev_id not in self.manual:
            self.after(then_test_after, "Fresh test", lambda d=dev_id: self._send(d, "test"))

    async def _send(self, dev_id: str, kind: str, route: str = "cellular", *,
                    battery_demo: bool = False) -> dict | None:
        t = self.truth[dev_id]
        if route == "cellular" and not t["online"]:
            return None
        if route == "cellular":
            self.net.activity(dev_id)
        if kind == "test":
            if battery_demo:
                t["test_seq"] = max(t["test_seq"], self.engine.device(dev_id)["last_test_seq"] or 0)
            t["test_seq"] += 1
        dev = self.devices[dev_id]
        monitoring = self.engine.client_for_device(dev_id)["monitoring"] if self.engine else "centre"
        payload = {"msisdn": dev["msisdn"], "kind": kind, "seq": t["test_seq"],
                   "ts": self.clock.now().isoformat(timespec="seconds"), "route": route,
                   "recipient": monitoring}
        if battery_demo:
            run = self.battery_runs[dev_id]
            if run.conditions:
                payload.update(defer_verification=True, demo_low_battery=run.conditions["low_battery"],
                               auto_recovery_test=not run.conditions["low_battery"])
            return await self.engine.on_device_signal(payload, battery_demo=True)
        if self.deliver_signal:
            return await self.deliver_signal(payload)
        return None

    # ------------------------------------------- actuators (what CheckBack can do)
    def network_nudge(self, dev_id: str) -> bool:
        """A network reconnect (Cancel Location). It only reaches a SIM the network still has registered."""
        t = self.truth[dev_id]
        hung = self.net.sims.get(dev_id, {}).get("mode") == "app_hung"
        if not self.net.reset(dev_id):
            return False
        if not t["online"] and (t["profile"] == "needs_nudge" or t.get("fault") == "stale_session"):
            t["fixed_by"] = "network nudge"
            self.after(self.rng.uniform(1, 2), "Re-registers after nudge",
                       lambda d=dev_id: self._reconnect(d, then_test_after=1))
        elif hung:  # the modem attaches again, but the alarm software is still stuck
            self.after(1, "Modem re-attaches, alarm still silent", lambda d=dev_id: self.net.attached(d, app_hung=True))
        return True

    def device_command(self, dev_id: str) -> bool:
        """SMS command to the device. Only an attached device receives it; otherwise it waits at the SMSC."""
        t = self.truth[dev_id]
        if not self.net.registered(dev_id):
            return False
        if not t["online"] and (t["profile"] == "needs_command" or t.get("fault") in ("app_hung", "stale_session")):
            t["fixed_by"] = "device command"
            self.after(1.5, "Modem restarts after SMS command",
                       lambda d=dev_id: self._reconnect(d, then_test_after=1))
        elif t["online"]:
            self.after(1, "Test sent on request", lambda d=dev_id: self._send(d, "test"))
        return True

    # ------------------------------------------------ fault lab (demo control)
    async def inject_fault(self, dev_id: str, fault: str) -> None:
        """Put one healthy alarm into a state providers meet every day, then let CheckBack work it out.

        The alarm "went quiet 20 minutes ago", so the evidence is old enough to act on straight away.
        """
        t = self.truth[dev_id]
        t.update(online=False, fault=fault)
        quiet_since = self.clock.now() - timedelta(minutes=20)
        self.net.set_fault(dev_id, fault)
        rec = self.net.sims[dev_id]
        rec["last_connected"] = quiet_since
        if rec["session_end"] is not None:
            rec["session_end"] = quiet_since
        if fault == "app_hung":
            rec["session_start"] = quiet_since + timedelta(minutes=4)
            rec["last_connected"] = rec["session_start"]
        elif fault == "stale_session":
            rec["session_start"] = quiet_since - timedelta(hours=6)
        reason = {"powered_off": 0, "sim_suspended": 4, "sim_blocked": 4}.get(fault, 2)
        await self.engine.on_loss_event({"msisdn": self.devices[dev_id]["msisdn"],
                                         "eventTime": quiet_since.isoformat(timespec="seconds"),
                                         "lossOfConnectReason": reason})

    async def clear_fault(self, dev_id: str) -> None:
        """The fault is fixed (the SIM is reactivated, the alarm is charged): it attaches and tests."""
        self.truth[dev_id].pop("fault", None)
        self.net.set_fault(dev_id, "clear")
        self.truth[dev_id]["online"] = False
        await self._reconnect(dev_id, then_test_after=1)

    def request_test(self, dev_id: str) -> None:
        if self.truth[dev_id]["online"]:
            self.after(1, "Test sent on request", lambda d=dev_id: self._send(d, "test"))

    def physical_restart(self, dev_id: str) -> None:
        t = self.truth[dev_id]
        if t["profile"] == "broken" or dev_id in self.active_devices or t.get("fault") in ("sim_suspended", "sim_blocked"):
            return  # nothing comes back
        t["online"] = False
        self.after(2, "Device restarts and reconnects", lambda d=dev_id: self._reconnect(d, then_test_after=1))

    # ------------------------------------------------- phone twins (real people)
    def twin_state(self, dev_id: str) -> dict:
        t = self.truth[dev_id]
        return {"online": t["online"], "battery": t["battery"], "test_seq": t["test_seq"],
                "manual": dev_id in self.manual, "restarting": t.get("restarting", False)}

    async def twin_restart(self, dev_id: str, seconds: float = 5.0) -> None:
        """Someone holds the power button on the real phone acting as the pendant.

        Uses real seconds, not demo time: a person is watching the phone, and it must work
        even while the demo clock is paused for the live moment.
        """
        t = self.truth[dev_id]
        t["online"] = False
        t["restarting"] = True
        works = t["profile"] != "broken"

        async def back() -> None:
            await asyncio.sleep(seconds)
            t["restarting"] = False
            if works:
                t["online"] = True
                if self.engine:
                    self.engine.store.update("devices", "id", dev_id, {"connected": 1})
        self._twin_tasks.add(task := asyncio.create_task(back()))
        task.add_done_callback(self._twin_tasks.discard)

    async def twin_test(self, dev_id: str) -> dict | None:
        """The SOS / test button on the phone acting as the pendant."""
        return await self._send(dev_id, "test")

    # ----------------------------------------------- interactive battery demo
    @property
    def active_devices(self) -> set[str]:
        return {dev_id for dev_id, run in self.battery_runs.items() if run.last_event_id is None}

    def _advance_device_clock(self) -> None:
        now = time.monotonic()
        if self._device_tick_at is not None:
            self.clock.jump_to(self.clock.now() + timedelta(seconds=now - self._device_tick_at))
        self._device_tick_at = now

    def in_manual_outage(self, dev_id: str) -> bool:
        return bool(self.manual_outage and self.manual_outage["active"] and
                    dev_id in self.manual_outage["device_ids"])

    def set_manual_outage(self, active: bool, lat: float, lon: float, radius_m: float) -> None:
        """A synthetic area fault, separate from real or recorded Telstra outage evidence."""
        if active:
            ring = geo.hexagon(lat, lon, radius_m)
            affected = [d["id"] for d in self.devices.values() if d["carrier"] == "Telstra" and
                        geo.point_in_area(self.engine.client_for_device(d["id"])["lat"],
                                          self.engine.client_for_device(d["id"])["lon"], [ring])]
            backed = [d for d in affected if has_backup(self.devices[d])]
            elsewhere = [d["id"] for d in self.devices.values() if d["carrier"] != "Telstra" and
                         geo.point_in_area(self.engine.client_for_device(d["id"])["lat"],
                                           self.engine.client_for_device(d["id"])["lon"], [ring])]
            self.manual_outage = {"active": True, "lat": lat, "lon": lon, "radius_m": radius_m,
                                  "ring": [[y, x] for x, y in ring], "device_ids": affected,
                                  "backup_ids": backed, "other_network_ids": elsewhere,
                                  "started_at": self.clock.now().isoformat()}
            text = (f"Area outage started. {len(affected)} Telstra alarms here lost mobile service. "
                    f"{len(backed)} of them have a {BACKUP} and stay connected through it; "
                    f"{len(affected) - len(backed)} have nothing else and are offline. "
                    f"{len(elsewhere)} more alarms here use another network and are not affected.")
        else:
            if not self.manual_outage or not self.manual_outage["active"]:
                return
            self.manual_outage["active"] = False
            affected = self.manual_outage["device_ids"]
            text = "Area outage over. Mobile service is back, but that proves nothing yet: each alarm has to check in and pass a fresh test."
        self.clock.pause()
        self.engine.log("outage" if active else "recovery", text, source="Outage simulator", actor="Operator (you)")
        for index, dev_id in enumerate(affected):
            message = ("The area outage cut this alarm's mobile service. Nothing is wrong with the alarm itself." if active else
                       "Mobile service is back in this area. The alarm can rejoin the network.")
            self.set_device_conditions(dev_id, {}, network_change=message)
            self.battery_runs[dev_id].due += min(index * 0.05, 1.0)

    def set_device_conditions(self, dev_id: str, changes: dict[str, bool], *, network_change: str | None = None) -> None:
        previous = self.battery_runs.get(dev_id)
        device = self.engine.device(dev_id)
        conditions = dict(previous.conditions) if previous and previous.conditions else {
            "power": self.truth[dev_id]["battery"] > 0,
            "radio": True, "wifi": has_backup(device), "low_battery": self.truth[dev_id]["battery"] <= 0.1,
            "damaged": False, "charging": False,
        }
        power_requested = previous.power_requested if previous else True
        intent_changed = "power" in changes and changes["power"] != power_requested
        if "power" in changes:
            power_requested = changes["power"]
        changed = {key: value for key, value in changes.items() if conditions[key] != value}
        if intent_changed:
            changed["power"] = power_requested
        if not changed and not network_change:
            return
        was_active = bool(self.active_devices)
        self.clock.pause()
        if not was_active:
            self._device_tick_at = None
        self._advance_device_clock()
        prior_route = (previous.connected_route if previous and previous.conditions else "cellular" if device["connected"] else None)
        if changed.get("low_battery") and prior_route and conditions["power"] and not conditions["damaged"] and not changes.get("damaged"):
            # Gradual drain can report a last low-battery warning before the link is lost.
            battery_before_warning = self.truth[dev_id]["battery"]
            self.truth[dev_id]["battery"] = 0.05
            self.publish_health(dev_id, conditions, prior_route)
            self.truth[dev_id]["battery"] = battery_before_warning
        # Graceful software shutdown can send an intent before disconnecting. A sudden fault cannot.
        if not network_change and not changes.get("damaged"):
            shutdown = "power_off" if changed.get("power") is False else "radio_off" if changed.get("radio") is False else None
            if shutdown:
                self.publish_health(dev_id, conditions, prior_route, shutdown)
        conditions.update(changed)
        if "low_battery" in changed:
            self.truth[dev_id]["battery"] = 0 if conditions["low_battery"] else 0.9
        restarting = previous and previous.stage == "restarting" and "power" not in changes
        conditions["power"] = bool(power_requested and self.truth[dev_id]["battery"] > 0 and not restarting)
        active = previous and not previous.last_event_id
        current_route = (previous.connected_route if previous and previous.conditions
                         else "cellular" if device["connected"] else None)
        route_still_active = conditions["power"] and not conditions["damaged"] and (
            (current_route == "cellular" and conditions["radio"] and not self.in_manual_outage(dev_id)) or
            (current_route == "wifi" and conditions["wifi"]))
        harmless = (not network_change and set(changed) <= {"wifi", "charging"} and
                    ("wifi" not in changed or (current_route == "cellular" and route_still_active)) and
                    ("charging" not in changed or not conditions["low_battery"]))
        descriptions = {  # what happened to the alarm, in the words of someone standing next to it
            "power": ("Someone switched the alarm off", "Someone switched the alarm back on"),
            "radio": ("Its mobile was turned off", "Its mobile was turned back on"),
            "wifi": (f"Its {BACKUP} was disconnected", f"Its {BACKUP} was connected"),
            "low_battery": ("The battery was charged, so the alarm switched itself back on" if power_requested
                            else "The battery was charged, but the alarm is still switched off",
                            "The battery drained to 0%, so the alarm shut itself down"),
            "damaged": ("The alarm was replaced with a working one", "The alarm was damaged and stopped working"),
            "charging": ("It was taken off its charger", "It was put on its charger"),
        }
        text = network_change or ". ".join(descriptions[key][int(value)] for key, value in changed.items()) + "."
        if changed.get("power") and not conditions["power"]:
            text = text.replace("Someone switched the alarm back on", "Someone pressed its power button, but the battery is flat")
        case = self.engine.case(previous.case_id) if previous and previous.case_id and (active or harmless) else None
        if harmless:
            connection = "its mobile connection" if current_route == "cellular" else f"its {BACKUP}" if current_route else None
            text += (f" It is still connected over {connection}." if connection and route_still_active
                     else " It is still offline.")
        elif case:
            self.engine.set_case(case, family_test_pending=0, family_test_route=None,
                                 status="awaiting_test", verified_at=None,
                                 seq_at_open=self.engine.device(dev_id)["last_test_seq"],
                                 next_action="Something changed at the alarm. Working out what it needs now.")
        event_id = self.engine.log("action", text, dev_id, case["id"] if case else None,
                                   actor="Demo device", source="Device simulator")
        run = previous if active else BatteryRun(event_id)
        run.conditions = conditions
        run.power_requested = power_requested
        run.manual_test = True
        run.connected_route = current_route if route_still_active else None
        if not active:
            run.reported_mobile = bool(device["connected"])
            run.case_id = case["id"] if case else None
        self.battery_runs[dev_id] = run
        if current_route and not run.connected_route:
            self.engine.diagnostics.loss(dev_id, self.clock.now(), "Simulated connection loss",
                                         self.engine.diagnostic_network(dev_id))
        if harmless:
            self.publish_health(dev_id, conditions, run.connected_route)
            if not active:
                run.move("verified" if case and case["verified_at"] else "monitoring")
                run.last_event_id = event_id
            return
        run.replay_old_test = False
        run.test_seq = None
        run.pending_changes.update(changed)
        cellular = (bool(device["connected"]) and conditions["power"] and conditions["radio"] and
                    not conditions["damaged"] and not self.in_manual_outage(dev_id))
        self.truth[dev_id]["online"] = cellular
        self.engine.store.update("devices", "id", dev_id, {"connected": int(cellular)})
        self.publish_health(dev_id, conditions, run.connected_route)
        run.move("device_changed", SETTLE)

    def device_demo_route(self, dev_id: str) -> str | None:
        run = self.battery_runs[dev_id]
        conditions = run.conditions
        if not conditions or not conditions["power"] or conditions["damaged"] or self.truth[dev_id]["battery"] <= 0:
            return None
        if conditions["radio"] and not self.in_manual_outage(dev_id):
            return "cellular"
        return "wifi" if conditions["wifi"] else None

    async def _run_device_conditions(self, dev_id: str, run: BatteryRun) -> None:
        eng, conditions = self.engine, run.conditions
        self._advance_device_clock()
        if run.stage == "device_changed":
            mobile_connected = bool(eng.device(dev_id)["connected"])
            mobile_lost = run.reported_mobile and not mobile_connected
            run.case_id = await eng.demo_telemetry(dev_id, conditions, run.pending_changes,
                                                  mobile_lost=mobile_lost, connected_route=run.connected_route,
                                                  target_route=self.device_demo_route(dev_id),
                                                  network_blocked=self.in_manual_outage(dev_id),
                                                  battery_percent=round(self.truth[dev_id]["battery"] * 100))
            run.pending_changes.clear()
            run.reported_mobile = mobile_connected
            run.check_network = run.check_network or mobile_lost
            run.move("checking" if run.check_network else "routing", STEP)
        elif run.stage == "checking":
            run.network_call_id = await eng.check_battery_loss(run.case_id, defer_decision=True)
            run.check_network = False
            run.move("routing", STEP)
        elif run.stage == "routing":
            target_route = self.device_demo_route(dev_id)
            await eng.plan_demo_recovery(run.case_id, conditions, connected_route=run.connected_route,
                                         target_route=target_route, network_blocked=self.in_manual_outage(dev_id),
                                         auto_power_on=run.power_requested)
            if conditions["charging"] and conditions["low_battery"]:
                run.move("charging", CHARGE)
            elif not conditions["power"] and run.power_requested and self.truth[dev_id]["battery"] > 0:
                run.move("restarting", STEP)
            elif target_route and target_route != run.connected_route:
                run.move("reconnecting", STEP)
            elif conditions["low_battery"] or not target_route:
                run.move("attention")
            else:
                run.move("ready", STEP)
        elif run.stage == "charging":
            conditions["low_battery"] = False
            self.truth[dev_id]["battery"] = 0.9
            eng.log("signal", "The battery is charged. " + (
                "The alarm is switching itself back on." if run.power_requested else "Its power switch is still off."),
                    dev_id, run.case_id, actor="Demo device", source="Device simulator")
            run.move("restarting" if run.power_requested else "routing", STEP)
        elif run.stage == "restarting":
            conditions["power"] = bool(run.power_requested and self.truth[dev_id]["battery"] > 0)
            eng.log("signal", "The alarm is back on." if conditions["power"] else
                    "The alarm stayed off: its power switch is off.",
                    dev_id, run.case_id, actor="Demo device", source="Device simulator")
            run.move("routing", STEP)
        elif run.stage == "reconnecting":
            route = self.device_demo_route(dev_id)
            if not route:
                run.move("routing", STEP)
                return
            self.truth[dev_id]["online"] = route == "cellular"
            eng.store.update("devices", "id", dev_id, {"connected": int(route == "cellular")})
            await self._send(dev_id, "check_in", route=route, battery_demo=True)
            run.connected_route = route
            self.publish_health(dev_id, conditions, route)
            run.reported_mobile = route == "cellular"
            run.move("attention" if conditions["low_battery"] else "ready",
                     None if conditions["low_battery"] else STEP)
        elif run.stage in ("ready", "awaiting_fresh_test"):
            if not run.connected_route or conditions["low_battery"]:
                run.move("routing", STEP)
                return
            run.replay_old_test = False
            connection = BACKUP if run.connected_route == "wifi" else "mobile network"
            eng.log("decision", f"Being connected is not proof. Asking the alarm for a fresh test over its {connection}.",
                    dev_id, run.case_id)
            run.move("sending", STEP)
        elif run.stage == "sending":
            route = run.connected_route
            if not route:
                run.move("routing", STEP)
                return
            run.move("testing", STEP)
        elif run.stage == "testing":
            if run.replay_old_test:
                await eng.replay_battery_test(run.case_id, run.connected_route or "cellular")
                run.move("awaiting_fresh_test", None if conditions["low_battery"] else STEP)
                return
            route = run.connected_route
            if not route:
                run.move("routing", STEP)
                return
            self.clock.jump_to(max(self.clock.now(), datetime.fromisoformat(
                eng.case(run.case_id)["opened_at"]) + timedelta(seconds=1)))
            await self._send(dev_id, "test", route=route, battery_demo=True)
            run.test_seq = eng.device(dev_id)["last_test_seq"]
            if conditions["low_battery"]:
                run.move("attention")
            elif eng.case(run.case_id)["family_test_pending"]:
                run.move("family", STEP if self.autopilot else None)
            else:
                run.move("verifying", STEP)
        elif run.stage == "verifying":
            route = run.connected_route
            if route and not conditions["low_battery"]:
                await eng.complete_demo_test(run.case_id, run.test_seq, route)
                self._finish_battery(dev_id, run)
            else:
                run.move("routing", STEP)
        elif run.stage == "confirming":
            await eng.inbound_message(run.case_id, "GOT IT - the test came through",
                                      party="Simulated family contact")
            run.move("family_verifying", STEP)
        elif run.stage == "family":
            if not self.autopilot:
                run.move("family")
                return
            eng.log("action", "The family contact is confirming the test reached them.",
                    dev_id, run.case_id, actor="Simulated family contact", source="Person")
            run.move("confirming", STEP)
        elif run.stage == "family_verifying":
            await eng.case_action(run.case_id, "family_confirmed", actor="Simulated family contact")
            self._finish_battery(dev_id, run)

    def drain_battery(self, dev_id: str) -> None:
        self.clock.pause()
        self.engine.diagnostics.loss(dev_id, self.clock.now(), "Simulated abrupt power loss",
                                     self.engine.diagnostic_network(dev_id))
        self.truth[dev_id].update(online=False, battery=0)
        self.engine.store.update("devices", "id", dev_id, {"connected": 0})
        event_id = self.engine.log("action", "Battery depleted. The alarm powered off.", dev_id,
                                   actor="Demo device", source="Device simulator")
        run = self.battery_runs[dev_id] = BatteryRun(event_id)
        run.move("powering_off", 1.1)

    def charge_battery(self, dev_id: str, *, replay_old_test: bool = False, manual_test: bool = False) -> None:
        run = self.battery_runs[dev_id]
        run.replay_old_test = replay_old_test
        run.manual_test = manual_test
        self.engine.log("action", "The alarm was placed on its charger.", dev_id, run.case_id,
                        actor="Demo device", source="Device simulator")
        run.move("charging", 2.3)

    def send_fresh_battery_test(self, dev_id: str) -> None:
        run = self.battery_runs[dev_id]
        run.replay_old_test = False
        if run.conditions:
            self._advance_device_clock()
            self.engine.log("action", "SOS pressed. Preparing a fresh alarm test.", dev_id, run.case_id,
                            actor="Demo device", source="Device simulator")
            run.move("sending", STEP)
        else:
            run.move("testing", 0.4)

    def replay_old_battery_test(self, dev_id: str) -> None:
        run = self.battery_runs[dev_id]
        run.replay_old_test = True
        if run.conditions:
            self._advance_device_clock()
            self.engine.log("action", "Replay old test pressed. Re-sending the previously recorded test.",
                            dev_id, run.case_id, actor="Demo device", source="Device simulator")
        run.move("testing", STEP if run.conditions else 0.4)

    async def confirm_battery_receipt(self, dev_id: str) -> None:
        run = self.battery_runs[dev_id]
        if run.conditions:
            self._advance_device_clock()
            self.engine.log("action", "The simulated family contact pressed Confirm receipt.", dev_id, run.case_id,
                            actor="Simulated family contact", source="Person")
            run.move("confirming", STEP)
            return
        await self.engine.inbound_message(run.case_id, "GOT IT - the test came through",
                                          party="Simulated family contact")
        await self.engine.case_action(run.case_id, "family_confirmed", actor="Simulated family contact")
        self._finish_battery(dev_id, run)

    async def run_battery_due(self) -> None:
        for dev_id, run in tuple(self.battery_runs.items()):
            if run.last_event_id is None:
                try:
                    await self._run_device_due(dev_id, run)
                except Exception:
                    run.due = time.monotonic() + 2.0
                    log.exception("Device simulation step failed for %s", dev_id)

    async def _run_device_due(self, dev_id: str, run: BatteryRun) -> None:
        eng = self.engine
        if run.stage in ("ready", "awaiting_fresh_test", "family") and eng.case(run.case_id)["verified_at"]:
            self._finish_battery(dev_id, run)
            return
        if run.conditions and run.stage == "family" and self.autopilot and run.due is None:
            run.move("family", STEP)
        if run.due is None or time.monotonic() < run.due:
            return
        if run.conditions:
            await self._run_device_conditions(dev_id, run)
            return
        if run.stage == "powering_off":
            dev = self.devices[dev_id]
            result = await eng.on_loss_event({
                "msisdn": dev["msisdn"], "eventTime": self.clock.now().isoformat(),
                "lossOfConnectReason": 0 if dev["carrier"] == "Telstra" else None,
            }, battery_demo=True)
            run.case_id = result["case"]
            run.move("checking", 1.1)
        elif run.stage == "checking":
            run.network_call_id = await eng.check_battery_loss(run.case_id)
            run.move("off")
        elif run.stage == "charging":
            self.truth[dev_id]["battery"] = 1
            eng.log("action", "Charge restored. The alarm booted and is reconnecting automatically.",
                    dev_id, run.case_id, actor="Demo device", source="Device simulator")
            run.move("reconnecting", 1.4)
        elif run.stage == "reconnecting":
            self.truth[dev_id]["online"] = True
            await self._send(dev_id, "check_in", battery_demo=True)
            if run.manual_test:
                run.move("ready")
            else:
                run.move("testing", 1.7)
        elif run.stage == "testing":
            if run.replay_old_test:
                if await eng.replay_battery_test(run.case_id):
                    run.move("awaiting_fresh_test")
                else:
                    self._finish_battery(dev_id, run)
                return
            # The story clock is paused. Give the test a later timestamp than the loss signal.
            self.clock.jump_to(max(self.clock.now(), datetime.fromisoformat(
                eng.case(run.case_id)["opened_at"])) + timedelta(seconds=1))
            await self._send(dev_id, "test", battery_demo=True)
            if eng.case(run.case_id)["family_test_pending"]:
                run.move("family", None if run.manual_test else STEP)
            else:
                self._finish_battery(dev_id, run)
        elif run.stage == "family":
            await self.confirm_battery_receipt(dev_id)

    def _finish_battery(self, dev_id: str, run: BatteryRun) -> None:
        verified = self.engine.case(run.case_id)["status"] in ("verified", "closed")
        run.move("verified" if verified else "unverified")
        run.last_event_id = self.engine.store.one("SELECT MAX(id) AS id FROM events")["id"]

    def battery_snapshot(self) -> dict:
        return {dev_id: {"stage": run.stage, "first_event_id": run.first_event_id,
                         "last_event_id": run.last_event_id, "network_call_id": run.network_call_id,
                         "case_id": run.case_id, "conditions": run.conditions,
                         "power_requested": run.power_requested,
                         "battery_percent": round(self.truth[dev_id]["battery"] * 100),
                         "route": run.connected_route if run.conditions else None,
                         "auto_test_pending": bool(run.conditions and run.stage in ("ready", "awaiting_fresh_test") and run.due is not None),
                         "auto_receipt_pending": bool(run.conditions and run.stage == "family" and self.autopilot),
                         "connecting_route": (self.device_demo_route(dev_id) if run.conditions and
                                              self.device_demo_route(dev_id) != run.connected_route else None)}
                for dev_id, run in self.battery_runs.items()}

    # --------------------------------------------- autopilot (scripted people)
    def on_guidance(self, case: dict, channel: str) -> None:
        dev = case["device_id"]
        if not self.autopilot or not self.engine or dev in self.manual or dev in self.family_manual:
            return
        eng, cid, dev_id = self.engine, case["id"], case["device_id"]
        if channel == "family_sms":
            async def family_did_restart() -> None:
                await eng.inbound_message(cid, "DONE - we restarted it", party="Family")
                self.physical_restart(dev_id)
            self.after(6, "Family restarts the alarm", family_did_restart)
        elif channel == "staff_call":
            self.after(3, "Operator reaches client", lambda: eng.case_action(cid, "call_reached", actor="Operator (autopilot)"))

            async def restart() -> None:
                await eng.case_action(cid, "restart_done", actor="Operator (autopilot)")
            self.after(5, "Client restarts device", restart)

            async def check_result() -> None:
                case_now = eng.case(cid)
                if case_now and case_now["status"] not in ("verified", "closed"):
                    await eng.case_action(cid, "test_failed", actor="Operator (autopilot)")
                    await eng.case_action(cid, "assign", owner="Field support - R. Patel",
                                          note="Technician visit or replacement", actor="Team lead (autopilot)")
            self.after(12, "Operator checks the test", check_result)

    def on_family_test(self, case: dict) -> None:
        if not self.autopilot or not self.engine or case["device_id"] in self.family_manual:
            return
        eng, cid = self.engine, case["id"]

        async def confirm() -> None:
            await eng.inbound_message(cid, "GOT IT - the test came through", party="Family")
            await eng.case_action(cid, "family_confirmed", actor="Family (simulated)")
        self.after(2, "Family confirms test", confirm)

    def on_unexplained(self, case: dict) -> None:
        if not self.autopilot or not self.engine:
            return
        eng, cid = self.engine, case["id"]
        self.after(3, "Operator calls carer", lambda: eng.case_action(
            cid, "note", note="Called his wife Pat: Ken is out in the city; she is calling him to check the pendant.",
            actor="Operator (autopilot)"))

    # ------------------------------------------- Telstra answers when offline
    def _outage_item(self, phase: str) -> dict:
        o = self.outage
        return {
            "state": o["state"], "suburb": o["suburb"], "postcode": o["postcode"],
            "start_timestamp": na_ts(o["start"]),
            "end_timestamp": na_ts(o["end"]),
            "root_cause": o["root_cause"],
            "duration": int((o["end"] - o["start"]).total_seconds()),
            "description": ("Mobile services are now available." if phase == "past" else o["description"]
                            or "Customers may experience difficulties making and receiving calls or using data."),
            "is_planned": o["is_planned"],
            "technology": o["technology"],
            "affected_area": o["affected_area"],
        }

    def network_status(self, suburb: str, state: str, postcode: str) -> dict:
        """Recorded sandbox answers, with the scenario outage placed on the demo clock."""
        if postcode != self.outage["postcode"]:
            return replay.network_status(postcode, today=self.outage["start"].date())
        resp: dict[str, Any] = {
            "correlation-id": str(uuid.uuid4()), "status": 200,
            "past": [], "current": [], "near_future": [], "far_future": [],
        }
        now, start, end = self.clock.now(), self.outage["start"], self.outage["end"]
        if now < start:
            if self.outage["is_planned"]:
                resp["near_future" if start - now <= timedelta(hours=24) else "far_future"].append(
                    self._outage_item("near_future"))
        elif now < end:
            resp["current"].append(self._outage_item("current"))
        else:
            resp["past"].append(self._outage_item("past"))
        return resp

    def rebase_network_status(self, live: dict, suburb: str, state: str, postcode: str) -> dict:
        """Live answer for the scenario postcode, placed on the demo clock (the record is kept)."""
        if postcode != self.outage["postcode"]:
            return live
        ours = self.network_status(suburb, state, postcode)
        ours["correlation-id"] = live.get("correlation-id", ours["correlation-id"])
        return ours

    def loc_subscribe(self, msisdns: list[str], callback: str) -> dict:
        return replay.loc_subscribe(msisdns, callback)

    def location_verify(self, phone: str, lat: float, lon: float, radius: float) -> dict:
        return replay.location_verify(phone, self.clock.now().isoformat(timespec="seconds"))

    def location_retrieve(self, phone: str) -> dict:
        return replay.location_retrieve(phone, self.clock.now().isoformat(timespec="seconds"))
