"""The demo world: a clock, one Telstra outage, alarms, and scripted people.

Everything in this file is SIMULATED and labelled as such in the UI:
- the outage timeline (the sandbox returns canned data, so times are re-based here),
- the alarms and how each one behaves after the outage,
- the alarm provider's monitoring feed (test signals),
- family and operator replies when autopilot is on.

The Telstra calls themselves go through telstra.py, which uses the real sandbox in
live mode and these mock answers otherwise.
"""
from __future__ import annotations

import heapq
import itertools
import random
import time
import uuid
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any, Awaitable, Callable

from . import geo
from .config import MELBOURNE

if TYPE_CHECKING:  # pragma: no cover
    from .engine import Engine

SCENARIO_START = datetime(2026, 11, 27, 4, 45, tzinfo=MELBOURNE)

# Same area as the TDev sandbox's sample outage for Melbourne 3000.
OUTAGE = {
    "suburb": "MELBOURNE",
    "state": "VIC",
    "postcode": "3000",
    "start": datetime(2026, 11, 27, 5, 0, tzinfo=MELBOURNE),
    "end": datetime(2026, 11, 27, 7, 0, tzinfo=MELBOURNE),
    "root_cause": "Telstra Network (Hardware/Software/Config)",
    "is_planned": False,
    "technology": "4G",
    "affected_area": "MULTIPOLYGON(((144.96 -37.82,144.97 -37.82,144.97 -37.81,144.96 -37.81,144.96 -37.82)))",
}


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


class Simulator:
    def __init__(self, clock: SimClock, truth: dict[str, dict], devices: list[dict], seed: int = 11) -> None:
        self.clock = clock
        self.truth = truth
        self.devices = {d["id"]: d for d in devices}
        self.by_msisdn = {d["msisdn"]: d["id"] for d in devices}
        self.rng = random.Random(seed)
        self.autopilot = True
        self.engine: Engine | None = None
        self.deliver_loss: Deliver | None = None
        self.deliver_signal: Deliver | None = None
        self._queue: list[tuple[datetime, int, str, Callable[[], Awaitable[Any] | None]]] = []
        self._seq = itertools.count()
        self.rings = geo.parse_wkt(OUTAGE["affected_area"])
        for dev_id, t in truth.items():
            t.setdefault("online", True)
            t.setdefault("test_seq", 1)
            t["in_outage"] = (
                self.devices[dev_id]["carrier"] == "Telstra"
                and geo.point_in_area(t["lat"], t["lon"], self.rings)
            )
        self._schedule_scenario()

    # ------------------------------------------------------------------ queue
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
        start, end = OUTAGE["start"], OUTAGE["end"]
        for dev_id, t in self.truth.items():
            profile = t["profile"]
            if profile == "away_unexplained":
                # Ken's pendant drops while he is out, in a place with no listed outage.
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
                self.at(drop, "SIM drops (Ethernet backup keeps working)", lambda d=dev_id: self._go_offline(d, 2, keep_alerts=True))
                tick = start + timedelta(minutes=20)
                while tick < end + timedelta(minutes=30):
                    self.at(tick, "Test over Ethernet", lambda d=dev_id: self._send(d, "test", route="ethernet"))
                    tick += timedelta(minutes=30)
                self.at(end + timedelta(minutes=self.rng.uniform(1, 4)), "Cellular back",
                        lambda d=dev_id: self._reconnect(d, then_test_after=1))
                continue
            self.at(drop, "Device drops", lambda d=dev_id, r=reason: self._go_offline(d, r))
            if profile == "auto":
                self.at(end + timedelta(minutes=self.rng.uniform(1, 7)), "Reconnects by itself",
                        lambda d=dev_id: self._reconnect(d, then_test_after=self.rng.uniform(0.5, 2)))
            elif profile == "old_data":
                self.at(end + timedelta(minutes=self.rng.uniform(1, 5)), "Reconnects, uploads old data",
                        lambda d=dev_id: self._reconnect(d, old_data=True))
            # needs_nudge / needs_command / needs_restart / broken stay offline until acted on.

    # ------------------------------------------------------------ device truth
    def _dev_by_msisdn(self, msisdn: str) -> str | None:
        return self.by_msisdn.get(msisdn)

    async def _go_offline(self, dev_id: str, reason: int, keep_alerts: bool = False) -> None:
        t = self.truth[dev_id]
        t["online"] = False
        t["keep_alerts"] = keep_alerts
        if self.deliver_loss:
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
        if old_data:
            await self._send(dev_id, "data")
        if then_test_after is not None:
            self.after(then_test_after, "Fresh test", lambda d=dev_id: self._send(d, "test"))

    async def _send(self, dev_id: str, kind: str, route: str = "cellular") -> None:
        t = self.truth[dev_id]
        if route == "cellular" and not t["online"]:
            return
        if kind == "test":
            t["test_seq"] += 1
        dev = self.devices[dev_id]
        monitoring = self.engine.client_for_device(dev_id)["monitoring"] if self.engine else "centre"
        if self.deliver_signal:
            await self.deliver_signal({
                "msisdn": dev["msisdn"],
                "kind": kind,                     # 'test' = fresh test; 'data' = old buffered upload
                "seq": t["test_seq"],
                "ts": self.clock.now().isoformat(timespec="seconds"),
                "route": route,                   # 'cellular' or 'ethernet'
                "recipient": "family" if monitoring == "family" else "centre",
            })

    # ------------------------------------------- actuators (what CheckBack can do)
    def network_nudge(self, dev_id: str) -> None:
        """Proposed Telstra API: force the SIM to re-register (Cisco Control Center 'Cancel Location')."""
        t = self.truth[dev_id]
        if not t["online"] and t["profile"] == "needs_nudge":
            t["fixed_by"] = "network nudge"
            self.after(self.rng.uniform(1, 2), "Re-registers after nudge",
                       lambda d=dev_id: self._reconnect(d, then_test_after=1))

    def device_command(self, dev_id: str) -> None:
        """SMS command to the device (STATUS / REBOOT), supported by some 4G pendants."""
        t = self.truth[dev_id]
        if not t["online"] and t["profile"] == "needs_command":
            t["fixed_by"] = "device command"
            self.after(1.5, "Modem restarts after SMS command",
                       lambda d=dev_id: self._reconnect(d, then_test_after=1))
        elif t["online"]:
            self.after(1, "Test sent on request", lambda d=dev_id: self._send(d, "test"))

    def request_test(self, dev_id: str) -> None:
        if self.truth[dev_id]["online"]:
            self.after(1, "Test sent on request", lambda d=dev_id: self._send(d, "test"))

    def physical_restart(self, dev_id: str) -> None:
        t = self.truth[dev_id]
        if t["profile"] == "broken":
            return  # nothing comes back
        t["online"] = False
        self.after(2, "Device restarts and reconnects", lambda d=dev_id: self._reconnect(d, then_test_after=1))

    # --------------------------------------------- autopilot (scripted people)
    def on_guidance(self, case: dict, channel: str) -> None:
        if not self.autopilot or not self.engine:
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
        if not self.autopilot or not self.engine:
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
            cid, "note", note="Called wife Pat: Ken is out in Carlton; she is texting him to check the pendant.",
            actor="Operator (autopilot)"))

    # ------------------------------------------------- mock Telstra responses
    def _now_ms(self) -> int:
        return int(self.clock.now().timestamp() * 1000)

    def _outage_item(self, phase: str) -> dict:
        start, end = OUTAGE["start"], OUTAGE["end"]
        item = {
            "state": OUTAGE["state"], "suburb": OUTAGE["suburb"], "postcode": OUTAGE["postcode"],
            "start_timestamp": na_ts(start),
            "end_timestamp": na_ts(end) if phase in ("past", "near_future", "far_future") else None,
            "root_cause": OUTAGE["root_cause"],
            "duration": int((end - start).total_seconds()),
            "description": (
                "Mobile services are now available." if phase == "past"
                else "Customers may experience difficulties making and receiving calls or using data via their mobile service."
            ),
            "is_planned": OUTAGE["is_planned"],
            "technology": OUTAGE["technology"],
            "affected_area": OUTAGE["affected_area"],
        }
        return item

    def network_status(self, suburb: str, state: str, postcode: str) -> dict:
        resp: dict[str, Any] = {
            "correlation-id": str(uuid.uuid4()), "status": 200, "timeStamp": self._now_ms(),
            "past": [], "current": [], "near_future": [], "far_future": [],
        }
        if postcode != OUTAGE["postcode"] or suburb.upper() != OUTAGE["suburb"]:
            return resp
        now, start, end = self.clock.now(), OUTAGE["start"], OUTAGE["end"]
        if now < start - timedelta(hours=24):
            resp["far_future"].append(self._outage_item("far_future"))
        elif now < start:
            resp["near_future"].append(self._outage_item("near_future"))
        elif now < end:
            resp["current"].append(self._outage_item("current"))
        else:
            resp["past"].append(self._outage_item("past"))
        return resp

    def rebase_network_status(self, live: dict, suburb: str, state: str, postcode: str) -> dict:
        """Keep the live sandbox's outage area, but place it on the demo clock."""
        ours = self.network_status(suburb, state, postcode)
        live_area = next(
            (i.get("affected_area") for b in ("current", "past", "near_future", "far_future")
             for i in (live.get(b) or []) if i.get("affected_area") and i.get("postcode") == postcode),
            None,
        )
        for bucket in ("current", "past", "near_future", "far_future"):
            for item in ours[bucket]:
                if live_area:
                    item["affected_area"] = live_area
        ours["correlation-id"] = live.get("correlation-id", ours["correlation-id"])
        return ours

    def loc_subscribe(self, msisdns: list[str], callback: str) -> dict:
        return {
            "correlation-id": str(uuid.uuid4()), "status": 201, "timeStamp": self._now_ms(),
            "message": "successful",
            "subscriptions": [
                {"subscriptionId": str(uuid.uuid4()), "msisdn": m, "status": 201, "notificationDestination": callback}
                for m in msisdns
            ],
            "errors": [],
        }

    def _truth_for_phone(self, phone: str) -> dict | None:
        dev_id = self._dev_by_msisdn(phone.lstrip("+"))
        return self.truth.get(dev_id) if dev_id else None

    def location_verify(self, phone: str, lat: float, lon: float, radius: float) -> dict:
        t = self._truth_for_phone(phone)
        when = self.clock.now().isoformat(timespec="seconds")
        if not t:
            return {"verificationResult": "FALSE", "lastLocationTime": when}
        # The network's estimate is an area about 300 m across.
        d = geo.haversine_m(lat, lon, t["lat"], t["lon"])
        if d + 150 <= radius:
            return {"verificationResult": "TRUE", "lastLocationTime": when}
        if d - 150 > radius:
            return {"verificationResult": "FALSE", "lastLocationTime": when}
        return {"verificationResult": "PARTIAL", "matchRate": 60, "lastLocationTime": when}

    def location_retrieve(self, phone: str) -> dict:
        t = self._truth_for_phone(phone)
        when = self.clock.now().isoformat(timespec="seconds")
        lat, lon = (t["lat"], t["lon"]) if t else (-37.8136, 144.9631)
        return {
            "lastLocationTime": when,
            "area": {
                "areaType": "CIRCLE",
                "center": {"latitude": round(lat + 0.0008, 5), "longitude": round(lon - 0.0006, 5)},
                "radius": 400,
            },
        }
