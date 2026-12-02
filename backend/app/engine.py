"""The recovery engine: Signal -> Insight -> Decision -> Action.

Signals   Telstra Loss of Connectivity events, Network Availability outages,
          Location Verification / Retrieval answers, and the provider's own test signals.
Insight   Is this silence explained by an outage? Is the alarm really working again?
Decision  Which rung of the recovery ladder comes next, and who goes first (priority).
Diagnosis Whose problem is it: the network, the SIM, a stale connection, the device, or power?
          (app/triage.py, from Telstra and Cisco evidence, the provider's feed and the rest of the fleet.)
Action    The cheapest step that can actually work for that cause: a network reconnect, a device
          command, a guided restart or charge by SMS or call, a SIM fix, or a visit. Steps that cannot
          work are skipped, and each action has an owner, recorded in the case history.

Rules
- "Verified" needs a FRESH test sent after restoration (or case opening for an
  unexplained loss or backup route) that reached its recipient
  (the monitoring centre, or the family, who must confirm). Reconnecting is not enough.
- If Telstra data is missing, high-risk clients are treated as exposed: lean towards contact.
- CheckBack adds to the provider's own monitoring. It never hides or switches off an alarm,
  and a person makes every call or visit decision.
"""
from __future__ import annotations

import asyncio
import json
import statistics
from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from . import geo, triage
from .catalog import DEVICE_MODELS
from .config import MELBOURNE, Settings
from .diagnostics import Diagnostics, stamp
from .reconnect import ReconnectAPI
from .sim import BACKUP, SimClock, Simulator
from .store import Store, dumps
from .telstra import TelstraClient

GRACE = timedelta(minutes=15)          # wait this long for alarms to come back by themselves
NUDGE_WAIT = timedelta(minutes=8)      # after a network nudge
COMMAND_WAIT = timedelta(minutes=8)    # after an SMS command to the device
GUIDED_WAIT = timedelta(minutes=30)    # after asking a person to restart it
NA_POLL = timedelta(minutes=10)        # Network Availability polling, normally
NA_POLL_ACTIVE = timedelta(minutes=5)  # ...and while an outage is current
AREA_CHECK_COOLDOWN = timedelta(minutes=2)
RECHECK = timedelta(minutes=5)         # look again when the diagnosis says "wait"
# Verdicts clear enough to act on the moment an unexplained silence arrives, without the 15-minute wait.
DECISIVE = ("SIM_BLOCKED", "SIM_MOVED", "STALE_SESSION", "CONNECTED_NO_TEST", "POWERED_DOWN")
CHARGE_STEPS = ["Put the alarm on its charger.", "Switch it on and wait for the network light.",
                "Press the alarm button once for a test."]
TEST_STEPS = ["Press the alarm button once for a test."]

OPEN = ("offline_explained", "offline_unexplained", "awaiting_test", "reconnected_test_pending", "needs_follow_up")

STATUS_LABELS = {
    "offline_explained": "Offline: outage",
    "offline_unexplained": "Silent: no outage here",
    "awaiting_test": "Checking: waiting for a test",
    "reconnected_test_pending": "Checking: back online, no test yet",
    "verified": "Protected",
    "needs_follow_up": "Needs a person",
    "closed": "Protected (closed)",
}

# The five groups every screen uses.
GROUP_OF = {
    "offline_explained": "offline", "offline_unexplained": "urgent", "awaiting_test": "checking",
    "reconnected_test_pending": "checking", "verified": "protected", "closed": "protected",
    "needs_follow_up": "person",
}

RUNG_LABELS = {
    "sim_admin": "SIM fix with Telstra",
    "wait": "Wait for it to come back",
    "nudge": "Network nudge",
    "device_command": "Command to the device",
    "guided_restart": "Guided restart",
    "visit": "Visit or replacement",
    "welfare_check": "Welfare check",
}
LADDER = ["wait", "nudge", "device_command", "guided_restart", "visit"]

FIXED_BY = {
    None: "came back by itself",
    "wait": "came back by itself",
    "welfare_check": "came back by itself",
    "nudge": "network nudge",
    "device_command": "device command",
    "guided_restart": "guided restart",
    "sim_admin": "SIM fixed with Telstra",
    "visit": "support visit",
}


def iso(dt: datetime | None) -> str | None:
    return dt.isoformat(timespec="seconds") if dt else None


def from_iso(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


def from_na(value: str | None) -> datetime | None:
    """Parse '2025-09-29 21:43:00 Australia/Melbourne'."""
    if not value:
        return None
    parts = value.strip().rsplit(" ", 1)
    core, timezone = value.strip(), MELBOURNE
    if len(parts) == 2 and parts[1].startswith("Australia/"):
        core, name = parts
        timezone = ZoneInfo(name)
    return datetime.strptime(core, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone)


def parse_event_time(value: Any, fallback: datetime) -> datetime:
    try:
        if isinstance(value, (int, float)):
            return datetime.fromtimestamp(value / 1000, tz=MELBOURNE)
        if isinstance(value, str) and value:
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
            return dt if dt.tzinfo else dt.replace(tzinfo=MELBOURNE)
    except (ValueError, OverflowError, OSError):
        pass
    return fallback


def reason_text(code: int | None) -> str:
    """Telstra's documented lossOfConnectReason values, in plain words."""
    if code in (0, 1, 6):
        return "detached (it said goodbye: switched off or out of battery)"
    if code in (2, 3, 7):
        return "vanished (nothing heard for the detection time)"
    if code in (4, 5, 8):
        return "purged (gone for a long time)"
    return "reason not given"


def normalise_msisdn(value: str | None) -> str:
    digits = "".join(ch for ch in str(value or "") if ch.isdigit())
    if digits.startswith("0"):
        digits = "61" + digits[1:]
    return digits


def label_and_group(case: dict) -> tuple[str, str]:
    """Plain-language status and colour group. Unexplained silence stays red until it's resolved."""
    if case["status"] == "needs_follow_up" and not case["explained"]:
        return "Silent: welfare check", "urgent"
    if case["status"] == "verified" and (case.get("fixed_by") or "").startswith("backup route"):
        return "Protected (backup route)", "protected"
    return STATUS_LABELS.get(case["status"], case["status"]), GROUP_OF.get(case["status"], "checking")


def source_of(kind: str, text: str, actor: str = "CheckBack") -> str:
    """Which signal or actor a history line came from (API provenance shown on every case)."""
    if text.startswith("Location Verification"):
        return "Location Verification"
    if text.startswith("Location Retrieval"):
        return "Location Retrieval"
    if kind in ("outage", "recovery") or text.startswith("No Telstra outage"):
        return "Network Availability"
    if kind in ("webhook", "setup") or (kind == "signal" and text.startswith("Telstra:")):
        return "Loss of Connectivity"
    if kind == "signal":
        return "Provider test feed"
    if text.startswith(("Network nudge", "Reconnect ")):
        return "Proposed API: reconnect nudge"
    if text.startswith("SMS command"):
        return "SMS to device"
    if text.startswith("Guided restart sent by SMS"):
        return "SMS to family"
    if actor != "CheckBack" or kind in ("note", "message"):
        return "Person"
    return "CheckBack rules"


def mask(msisdn: str) -> str:
    return msisdn[:5] + "…" + msisdn[-3:] if len(msisdn) > 8 else msisdn


class Engine:
    def __init__(self, store: Store, clock: SimClock, sim: Simulator, telstra: TelstraClient,
                 settings: Settings) -> None:
        self.store = store
        self.clock = clock
        self.sim = sim
        self.telstra = telstra
        self.s = settings
        self.last_poll: datetime | None = None
        self.area_checked: dict[str, datetime] = {}
        self.extra_areas: dict[str, dict] = {}
        self.lv: dict[tuple[str, str], dict] = {}
        self.reconnect = ReconnectAPI(self)
        self._lock = asyncio.Lock()
        self.diagnostics = Diagnostics(store, clock)
        self._diagnosis_cache: dict[str, tuple[tuple, dict]] = {}
        self._likely: dict[int, str] = {}  # the likeliest cause already announced for each case

    def diagnostic_network(self, dev_id: str) -> dict | None:
        if getattr(self.sim, "in_manual_outage", lambda _: False)(dev_id):
            return {"status": "outage", "source": "Outage simulator", "checked_at": stamp(self.clock.now()),
                    "started_at": self.sim.manual_outage.get("started_at")}
        dev, client = self.device(dev_id), self.client_for_device(dev_id)
        for outage in self.current_outages():
            if self.device_inside(dev, client, outage)[0]:
                check = self.store.one("SELECT * FROM health_network WHERE postcode=?", (outage["postcode"],))
                return {"status": "outage", "source": check["source"] if check else "Network Availability",
                        "checked_at": check["checked_at"] if check else stamp(self.clock.now()), "started_at": outage["start_ts"]}
        check = self.store.one("SELECT * FROM health_network WHERE postcode=?", (client["postcode"],))
        if check and check["status"] == "outage":
            # The postcode may have an outage while Location Verification places this pendant
            # outside it. Do not turn a shared postcode lookup into a device-level diagnosis.
            return {**check, "status": "area_outage_not_matching_device"}
        return check

    def diagnosis(self, dev_id: str) -> dict:
        key = (self.store.version, int(self.clock.now().timestamp() / 5))
        cached = self._diagnosis_cache.get(dev_id)
        if cached and cached[0] == key:
            return cached[1]
        case = self.store.one("SELECT * FROM cases WHERE device_id=? ORDER BY id DESC LIMIT 1", (dev_id,))
        result = self.diagnostics.analyze(self.device(dev_id), self.client_for_device(dev_id), case,
                                          self.diagnostic_network(dev_id))
        self._diagnosis_cache[dev_id] = (key, result)
        return result

    # ------------------------------------------------------------- lookups
    def log(self, kind: str, text: str, device_id: str | None = None, case_id: int | None = None,
            actor: str = "CheckBack", source: str | None = None) -> int:
        return self.store.insert("events", {
            "ts": iso(self.clock.now()), "kind": kind, "device_id": device_id,
            "case_id": case_id, "text": text, "actor": actor,
            "source": source or source_of(kind, text, actor),
        })

    def device(self, dev_id: str) -> dict:
        return self.store.one("SELECT * FROM devices WHERE id = ?", (dev_id,)) or {}

    def device_by_msisdn(self, msisdn: str) -> dict | None:
        m = normalise_msisdn(msisdn)
        return self.store.one("SELECT * FROM devices WHERE msisdn = ? OR sandbox_msisdn = ?", (m, m))

    def client_for_device(self, dev_id: str) -> dict:
        return self.store.one(
            "SELECT c.* FROM clients c JOIN devices d ON d.client_id = c.id WHERE d.id = ?", (dev_id,)) or {}

    def case(self, case_id: int) -> dict | None:
        return self.store.one("SELECT * FROM cases WHERE id = ?", (case_id,))

    def open_case(self, dev_id: str) -> dict | None:
        marks = ",".join("?" for _ in OPEN)
        return self.store.one(
            f"SELECT * FROM cases WHERE device_id = ? AND status IN ({marks}) ORDER BY id DESC LIMIT 1",
            (dev_id, *OPEN))

    def current_outages(self) -> list[dict]:
        return self.store.q("SELECT * FROM outages WHERE state_now = 'current'")

    def set_case(self, case: dict, actor: str = "CheckBack", **changes: Any) -> dict:
        new_status = changes.get("status")
        if new_status and new_status != case["status"]:
            client = self.client_for_device(case["device_id"])
            self.log("status", f"{client.get('name', '?')}: {STATUS_LABELS[case['status']]} → "
                               f"{STATUS_LABELS[new_status]}", case["device_id"], case["id"], actor)
        self.store.update("cases", "id", case["id"], changes)
        return self.case(case["id"]) or case

    def _new_case(self, dev: dict, outage_id: str | None, status: str, explained: bool,
                  reason: int | None, opened: datetime, next_action: str) -> dict:
        case_id = self.store.insert("cases", {
            "device_id": dev["id"], "outage_id": outage_id, "status": status,
            "opened_at": iso(opened), "explained": int(explained), "reason_code": reason,
            "next_action": next_action, "seq_at_open": dev.get("last_test_seq") or 0,
        })
        case = self.case(case_id) or {}
        self._update_priority(case, self.clock.now())
        return self.case(case_id) or case

    # ------------------------------------------------------------- outages
    @staticmethod
    def rings(outage: dict) -> list[geo.Ring]:
        return geo.parse_wkt(outage.get("affected_area"))

    def device_inside(self, dev: dict, client: dict, outage: dict) -> tuple[bool, str]:
        if dev.get("carrier") != "Telstra":
            return False, "not on the Telstra network"
        if dev.get("kind") == "mobile_pendant":
            lv = self.lv.get((outage["id"], dev["id"]))
            if lv:
                result = lv.get("verificationResult")
                return result in ("TRUE", "PARTIAL"), f"Location Verification {result}"
        rings = self.rings(outage)
        if rings:
            inside = geo.point_in_area(client["lat"], client["lon"], rings)
            return inside, "home inside outage area" if inside else "home outside outage area"
        same = client["postcode"] == outage["postcode"]
        return same, "same postcode (no area polygon)"

    async def check_area(self, suburb: str, state: str, postcode: str, force: bool = False) -> None:
        now = self.clock.now()
        last = self.area_checked.get(postcode)
        if not force and last and now - last < AREA_CHECK_COOLDOWN:
            return
        self.area_checked[postcode] = now
        resp = await self.telstra.network_status(suburb, state, postcode, demo_timeline=True)
        provenance = self.store.one("SELECT mode FROM api_log WHERE api='Network Availability' ORDER BY id DESC LIMIT 1") or {}
        self.diagnostics.network(postcode, bool(resp.get("current")), provenance.get("mode", "unknown"))
        for bucket, state_now in (("current", "current"), ("past", "ended"),
                                  ("near_future", "upcoming"), ("far_future", "upcoming")):
            for item in resp.get(bucket) or []:
                await self._upsert_outage(item, state_now)

    async def poll_network(self) -> None:
        rows = self.store.q(
            "SELECT DISTINCT c.suburb, c.state, c.postcode FROM clients c "
            "JOIN devices d ON d.client_id = c.id WHERE d.carrier = 'Telstra'")
        targets = {(r["suburb"], r["state"], r["postcode"]) for r in rows}
        targets |= {(a["suburb"], a["state"], a["postcode"]) for a in self.extra_areas.values()}
        for suburb, state, postcode in sorted(targets):
            await self.check_area(suburb, state, postcode, force=True)
        self.last_poll = self.clock.now()

    async def _upsert_outage(self, item: dict, state_now: str) -> None:
        start = from_na(item.get("start_timestamp"))
        if not start:
            return
        end = from_na(item.get("end_timestamp"))
        oid = f"{item.get('postcode')}-{start:%Y%m%d%H%M}"
        row = {
            "suburb": item.get("suburb"), "state": item.get("state"), "postcode": item.get("postcode"),
            "start_ts": iso(start), "end_ts": iso(end), "root_cause": item.get("root_cause"),
            "description": item.get("description"), "is_planned": int(bool(item.get("is_planned"))),
            "technology": item.get("technology"), "affected_area": item.get("affected_area"),
            "state_now": state_now,
        }
        existing = self.store.one("SELECT * FROM outages WHERE id = ?", (oid,))
        previous = existing["state_now"] if existing else None
        if existing:
            self.store.update("outages", "id", oid, row)
        else:
            self.store.insert("outages", {"id": oid, **row})
        outage = self.store.one("SELECT * FROM outages WHERE id = ?", (oid,)) or {}
        if state_now == "current" and previous != "current":
            await self.on_outage_started(outage)
        if state_now == "ended" and not outage.get("recovery_started_at"):
            recently = end is not None and self.clock.now() - end < timedelta(hours=12)
            if previous == "current" or recently:
                await self.on_outage_ended(outage)

    async def on_outage_started(self, outage: dict) -> None:
        kind = "planned" if outage["is_planned"] else "unplanned"
        start = from_iso(outage["start_ts"])
        self.log("outage", f"Telstra reports a {kind} {outage['technology']} outage in {outage['suburb']} "
                           f"{outage['postcode']} since {start:%H:%M} ({outage['root_cause']}).")
        # Location Verification needs a circle: cover Telstra's polygon if it sent one, otherwise the
        # (approximate) postcode outline, otherwise 2 km around the suburb centre.
        rings = self.rings(outage) or geo.approx_postcode_area(outage["postcode"])
        if rings:
            lat, lon, radius = geo.covering_circle(rings)
        else:
            sub = next((s for s in geo.SUBURBS if s["postcode"] == outage["postcode"]), geo.SUBURBS[0])
            lat, lon, radius = sub["lat"], sub["lon"], 2000.0
        self.store.update("outages", "id", outage["id"],
                          {"lv_circle": dumps({"lat": lat, "lon": lon, "radius": radius})})
        # Mobile pendants move: ask the network whether each one is inside the outage area.
        pendants = self.store.q(
            "SELECT d.* FROM devices d JOIN clients c ON c.id = d.client_id "
            "WHERE d.carrier = 'Telstra' AND d.kind = 'mobile_pendant' AND c.postcode = ?",
            (outage["postcode"],))
        sem = asyncio.Semaphore(10)  # 37 pendants: about 4 s against the live sandbox

        async def verify(dev: dict) -> None:
            async with sem:
                self.lv[(outage["id"], dev["id"])] = await self.telstra.location_verify(
                    dev["sandbox_msisdn"], lat, lon, radius)

        await asyncio.gather(*(verify(d) for d in pendants))
        inside = sum(1 for d in pendants
                     if self.lv.get((outage["id"], d["id"]), {}).get("verificationResult") in ("TRUE", "PARTIAL"))
        self.log("insight", f"Location Verification: {inside} of {len(pendants)} mobile pendants are inside "
                            f"the outage area (we learn in or out, never where).")
        for case in self.store.q("SELECT * FROM cases WHERE status = 'offline_unexplained'"):
            dev, client = self.device(case["device_id"]), self.client_for_device(case["device_id"])
            if self.device_inside(dev, client, outage)[0]:
                self.set_case(case, status="offline_explained", outage_id=outage["id"], explained=1,
                              next_action="Wait: the Telstra outage explains this")

    async def on_outage_ended(self, outage: dict) -> None:
        now = self.clock.now()
        end = from_iso(outage["end_ts"]) or now
        start = from_iso(outage["start_ts"]) or end
        self.store.update("outages", "id", outage["id"], {"recovery_started_at": iso(now)})
        devices = self.store.q(
            "SELECT d.* FROM devices d JOIN clients c ON c.id = d.client_id "
            "WHERE d.carrier = 'Telstra' AND c.postcode = ?", (outage["postcode"],))
        count = 0
        for dev in devices:
            client = self.client_for_device(dev["id"])
            linked = self.store.one("SELECT * FROM cases WHERE device_id = ? AND outage_id = ? "
                                    "ORDER BY id DESC LIMIT 1", (dev["id"], outage["id"]))
            if not linked and not self.device_inside(dev, client, outage)[0]:
                continue
            count += 1
            if linked and linked["status"] not in OPEN:
                # Already verified while we were waiting for Telstra's update: time it from the outage end.
                if not linked["recovery_from"]:
                    self.store.update("cases", "id", linked["id"], {"recovery_from": iso(end)})
                continue
            case = linked or self._new_case(dev, outage["id"], "awaiting_test", True, None, start,
                                            "Potentially affected: waiting for a fresh test")
            dev = self.device(dev["id"])
            backup_test = from_iso(dev.get("backup_test_at"))
            if (dev.get("backup_status") == "verified" and backup_test and start < backup_test <= now
                    and (dev.get("backup_test_seq") or 0) > (case["seq_at_open"] or 0)):
                self._verify(case, "backup route (Ethernet)")
                continue
            status = "reconnected_test_pending" if dev.get("connected") else "awaiting_test"
            self.set_case(case, status=status, rung="wait", rung_started_at=iso(now), recovery_from=iso(end),
                          next_action="Waiting up to 15 min for a fresh test")
        self.log("recovery", f"Telstra reports service restored in {outage['suburb']} {outage['postcode']} at "
                             f"{end:%H:%M}. {count} alarms were potentially affected: post-outage check started.")

    # ------------------------------------------------------- incoming signals
    async def on_loss_event(self, payload: dict, *, battery_demo: bool = False) -> dict:
        async with self._lock:
            return await self._on_loss_event(payload, battery_demo=battery_demo)

    async def _on_loss_event(self, payload: dict, *, battery_demo: bool = False) -> dict:
        now = self.clock.now()
        msisdn = normalise_msisdn(payload.get("msisdn"))
        raw_reason = payload.get("lossOfConnectReason")
        reason = int(raw_reason) if isinstance(raw_reason, (int, str)) and str(raw_reason).isdigit() else None
        when = parse_event_time(payload.get("eventTime"), now)
        dev = self.device_by_msisdn(msisdn)
        if not dev:
            self.log("webhook", f"Loss event for an unknown SIM {mask(msisdn)} ignored.")
            return {"accepted": False, "reason": "unknown msisdn"}
        self.store.update("devices", "id", dev["id"], {"connected": 0})
        client = self.client_for_device(dev["id"])
        if battery_demo:
            case = self._new_case(dev, None, "awaiting_test", False, reason, when,
                                  "Checking why the alarm went offline")
            carrier = dev["carrier"] == "Telstra"
            self.log("signal", (f"CheckBack received a simulated network detach for {client['name']}'s alarm."
                                if carrier else f"The provider detected a missed check-in for {client['name']}'s alarm."),
                     dev["id"], case["id"], source="Loss of Connectivity" if carrier else "Provider test feed")
            return {"accepted": True, "case": case["id"]}
        self.log("signal", f"Telstra: {client['name']}'s {dev['model']} lost connectivity - "
                           f"{reason_text(reason)} (code {reason}).", dev["id"])
        outage = await self._covering_outage(dev, client)
        self.diagnostics.loss(dev["id"], when, reason_text(reason), self.diagnostic_network(dev["id"]))
        case = self.open_case(dev["id"])
        if case:
            self.set_case(case, reason_code=reason)
            return {"accepted": True, "case": case["id"]}
        if outage:
            case = self._new_case(dev, outage["id"], "offline_explained", True, reason, when,
                                  "Wait: the Telstra outage explains this")
        else:
            case = self._new_case(dev, None, "offline_unexplained", False, reason, when,
                                  "Checking where the device is and whether there is an outage there")
            asyncio.create_task(self.investigate_unexplained(case["id"]))
        return {"accepted": True, "case": case["id"]}

    async def _covering_outage(self, dev: dict, client: dict) -> dict | None:
        if not self.current_outages():
            # Signal -> check Telstra for the client's area straight away.
            await self.check_area(client["suburb"], client["state"], client["postcode"])
        for outage in self.current_outages():
            if dev["kind"] == "mobile_pendant" and (outage["id"], dev["id"]) not in self.lv:
                circle = json.loads(outage["lv_circle"]) if outage.get("lv_circle") else None
                if circle:
                    self.lv[(outage["id"], dev["id"])] = await self.telstra.location_verify(
                        dev["sandbox_msisdn"], circle["lat"], circle["lon"], circle["radius"])
            if self.device_inside(dev, client, outage)[0]:
                return outage
        return None

    async def investigate_unexplained(self, case_id: int) -> None:
        async with self._lock:
            case = self.case(case_id)
            if not case or case["status"] != "offline_unexplained":
                return
            dev, client = self.device(case["device_id"]), self.client_for_device(case["device_id"])
            now = self.clock.now()
            # No outage explains it, so ask the network about this SIM before anyone is called.
            verdict, view = await self._diagnose(case, dev)
            if verdict["code"] in DECISIVE:
                case = self.set_case(self.case(case_id), status="awaiting_test", recovery_from=iso(now))
                await self._act(case, dev, verdict, view)
                return
            case = self.case(case_id)
            if dev["kind"] != "mobile_pendant":
                self.set_case(case, status="awaiting_test", rung="wait", rung_started_at=iso(now),
                              recovery_from=iso(now),
                              next_action="No outage at the home: waiting 15 min, then the fix that fits")
                return
            # Where is it? Location Retrieval -> suburb -> is there a Telstra outage there?
            resp = await self.telstra.location_retrieve(dev["sandbox_msisdn"])
            area = resp.get("area") or {}
            found = geo.area_from_location(area)
            lat, lon, radius = found or (client["lat"], client["lon"], 1000)
            sub = geo.nearest_suburb(lat, lon)
            self.extra_areas[sub["postcode"]] = sub
            self.log("insight", f"Location Retrieval: {client['name']}'s pendant is near "
                                f"{sub['suburb'].title()} (an area about {int(radius)} m across, not a point).",
                     dev["id"], case_id)
            await self.check_area(sub["suburb"], sub["state"], sub["postcode"], force=True)
            for outage in self.current_outages():
                rings = self.rings(outage)
                inside = (geo.point_in_area(lat, lon, rings) if rings
                          else outage["postcode"] == sub["postcode"])
                if inside:
                    self.set_case(case, status="offline_explained", outage_id=outage["id"], explained=1,
                                  next_action="Wait: there is a Telstra outage where the device is")
                    return
            search = {"lat": lat, "lon": lon, "radius": radius, "suburb": sub["suburb"],
                      "polygon": [[p["latitude"], p["longitude"]] for p in area.get("boundary") or []] or None}
            self.log("decision", f"No Telstra outage near {sub['suburb'].title()}: {client['name']}'s silence is "
                                 f"unexplained, so a person checks on them now.", dev["id"], case_id)
            case = self.set_case(
                case, status="needs_follow_up", rung="welfare_check", rung_started_at=iso(now),
                owner="On-duty operator", people_needed=1, search_area=dumps(search),
                next_action=f"Call {client['name']} or {client['contact_name'] or 'carer'} now. Last network "
                            f"location: near {sub['suburb'].title()}. If no answer, welfare check.")
            self._update_priority(case, now)
            self.sim.on_unexplained(case)

    async def check_battery_loss(self, case_id: int, *, defer_decision: bool = False) -> int | None:
        async with self._lock:
            case = self.case(case_id)
            dev = self.device(case["device_id"])
            client = self.client_for_device(dev["id"])
            call_id = None
            if getattr(self.sim, "in_manual_outage", lambda _: False)(dev["id"]):
                self.log("insight", "This alarm is inside the area outage, so losing mobile is explained. "
                                    f"A {BACKUP}, where an alarm has one, is not affected.",
                         dev["id"], case_id, source="Outage simulator")
            elif dev["carrier"] == "Telstra":
                result = await self.telstra.network_status(client["suburb"], client["state"], client["postcode"],
                                                           demo_timeline=True, trace=True)
                call = self.store.one("SELECT id FROM api_log ORDER BY id DESC LIMIT 1")
                call_id = call["id"]
                current = len(result.get("current") or [])
                provenance = self.store.one("SELECT mode FROM api_log WHERE id=?", (call_id,)) or {}
                self.diagnostics.network(client["postcode"], bool(current), provenance.get("mode", "unknown"))
                message = (f"Telstra reports an outage in {client['suburb'].title()}: that explains the silence."
                           if current else f"Telstra reports no outage in {client['suburb'].title()}, so the cause is at the alarm.")
                self.log("insight", message, dev["id"], case_id, source="Network Availability")
            if not defer_decision:
                self.set_case(case, next_action="It needs its charger. Then a fresh test has to arrive.")
                self.log("decision", "This alarm stays on the list until a fresh test reaches its recipient.",
                         dev["id"], case_id)
            return call_id

    async def demo_telemetry(self, dev_id: str, conditions: dict[str, bool], changes: dict[str, bool], *,
                             mobile_lost: bool, connected_route: str | None, target_route: str | None,
                             battery_percent: int, network_blocked: bool = False) -> int:
        """Receive synthetic hardware telemetry through the demo's recovery workflow."""
        async with self._lock:
            dev = self.device(dev_id)
            case = self.open_case(dev_id)
            if not case:
                case = self._new_case(dev, None, "awaiting_test", False, None, self.clock.now(),
                                      "Working out what the alarm needs")
            # What the server learned, and from where. It never sees the buttons, only what reaches it.
            source = "Provider test feed"
            if mobile_lost:
                if dev["carrier"] == "Telstra":
                    text = "Telstra reports this SIM has dropped off the mobile network. Checking the area for an outage."
                    source = "Loss of Connectivity"
                else:
                    text = "The alarm missed its check-in. Its SIM is on another network, so Telstra cannot say why."
            elif conditions["damaged"]:
                text = "Nothing is arriving from the alarm any more."
            elif battery_percent == 0:
                text = ("The alarm is flat, but it is now on its charger."
                        if conditions["charging"] else "The battery is empty and the alarm has shut down. Only its charger can bring it back.")
                source = "Device simulator"
            elif not conditions["power"]:
                text = "The alarm is switched off, so nothing can reach us from it."
            elif "low_battery" in changes:
                text = "The alarm has charge again."
            elif target_route and target_route != connected_route:
                text = f"The alarm is joining the {BACKUP if target_route == 'wifi' else 'mobile network'}."
                source = "Device simulator"
            elif network_blocked and not target_route:
                text = f"The area outage has cut its mobile service, and it has no {BACKUP} to fall back on."
                source = "Outage simulator"
            elif not target_route:
                text = f"Its mobile is off and it has no {BACKUP}, so an alarm press would go nowhere."
            else:
                text = f"The alarm is still connected over its {BACKUP if connected_route == 'wifi' else 'mobile connection'}."
            self.log("signal", text, dev_id, case["id"], source=source)
            return case["id"]

    async def plan_demo_recovery(self, case_id: int, conditions: dict[str, bool], *,
                                 connected_route: str | None, target_route: str | None,
                                 network_blocked: bool = False, auto_power_on: bool = False) -> None:
        async with self._lock:
            case = self.case(case_id)
            # First say what most likely happened, so the next step is not a guess.
            ranking = self.diagnosis(case["device_id"]).get("ranking") or {}
            top = ranking.get("top")
            if top and self._likely.get(case_id) != top["code"]:
                self._likely[case_id] = top["code"]
                self.log("insight", f"Most likely cause: {top['title'][0].lower()}{top['title'][1:]}. {top['why']}",
                         case["device_id"], case_id)
            # What the alarm needs, in the order a person would do it: fix it, charge it, switch it on, connect it.
            steps = []
            if conditions["damaged"]:
                steps.append("It is damaged: repair or replace it.")
            if conditions["low_battery"]:
                steps.append("Nothing to do but wait while it charges." if conditions["charging"] else "It needs charging: put it on its charger.")
                if auto_power_on:
                    steps.append("It switches itself on once charged.")
            if not conditions["power"] and not auto_power_on:
                steps.append("Then switch the power back on." if conditions["low_battery"] else "Switch the power back on.")
            elif not conditions["power"] and not conditions["low_battery"]:
                steps.append("It is switching itself back on.")
            if network_blocked and not conditions["wifi"]:
                steps.append(f"Waiting for the area outage to end: it has no {BACKUP}.")
            elif not conditions["radio"] and not conditions["wifi"]:
                steps.append(f"Turn its mobile radio back on, or connect a {BACKUP}.")
            if steps:
                action = " ".join(steps) + " A fresh test follows by itself."
            elif target_route != connected_route:
                action = f"Joining the {BACKUP if target_route == 'wifi' else 'mobile network'}. A fresh test follows by itself."
            else:
                action = f"Connected over its {BACKUP if connected_route == 'wifi' else 'mobile connection'}. A fresh test is next."
            if conditions["damaged"]:
                self._escalate(case, action, "Field support - R. Patel", action)
                return
            status = ("reconnected_test_pending" if connected_route else
                      "offline_explained" if network_blocked else "awaiting_test")
            self.set_case(case, status=status, owner="On-duty operator", people_needed=1,
                          explained=int(network_blocked), rung=None, next_action=action)
            self.log("decision", action, case["device_id"], case_id)

    async def complete_demo_test(self, case_id: int, seq: int, route: str) -> None:
        async with self._lock:
            case = self.case(case_id)
            dev = self.device(case["device_id"])
            if case["status"] in OPEN and dev["last_test_seq"] == seq and seq > case["seq_at_open"]:
                fixed_by = "backup route (home Wi-Fi or Ethernet)" if route == "wifi" else "back on mobile, fresh test passed"
                self._verify(case, fixed_by)

    async def on_device_signal(self, payload: dict, *, battery_demo: bool = False) -> dict:
        async with self._lock:
            return self._on_device_signal(payload, battery_demo=battery_demo)

    async def replay_battery_test(self, case_id: int, route: str = "cellular") -> bool:
        """Show the demo's normal proof rule rejecting a previously seen test."""
        async with self._lock:
            case = self.case(case_id)
            if case["verified_at"]:
                return False
            dev = self.device(case["device_id"])
            client = self.client_for_device(dev["id"])
            seq = case["seq_at_open"]
            test_time = dev["last_test_at"] if dev["last_test_seq"] == seq else None
            result = self._on_device_signal({
                "msisdn": dev["msisdn"], "kind": "test", "route": route,
                "recipient": client["monitoring"], "seq": seq,
                "ts": test_time or case["opened_at"],
            }, battery_demo=True)
            if result.get("verified") is not False:
                return False
            self.log("signal", f"Old test #{seq} rejected. Its sequence was already recorded when the case opened.",
                     dev["id"], case_id)
            self.set_case(case, owner="On-duty operator", people_needed=1,
                          next_action="Request a fresh test and confirm it reaches the recipient.")
            return True

    def _on_device_signal(self, payload: dict, *, battery_demo: bool = False) -> dict:
        now = self.clock.now()
        dev = self.device_by_msisdn(payload.get("msisdn", ""))
        if not dev:
            return {"accepted": False}
        kind = payload.get("kind", "test")
        route = payload.get("route", "cellular")
        seq = int(payload.get("seq") or 0)
        # A missing or malformed device timestamp cannot prove a test is fresh.
        invalid_time = datetime.min.replace(tzinfo=MELBOURNE)
        ts = parse_event_time(payload.get("ts"), invalid_time)
        if kind == "test" and (ts == invalid_time or ts > now):
            return {"accepted": False, "reason": "test timestamp missing, invalid or in the future"}
        if ts == invalid_time:
            ts = now
        changes: dict[str, Any] = {"last_seen": iso(max(ts, from_iso(dev.get("last_seen")) or ts))}
        if route == "cellular":
            changes["connected"] = 1
        self.store.update("devices", "id", dev["id"], changes)
        client = self.client_for_device(dev["id"])
        case = self.open_case(dev["id"])
        if not case and kind != "test":
            return {"accepted": True}
        if battery_demo and kind == "check_in":
            next_action = ("Connected. A fresh test follows by itself."
                           if payload.get("auto_recovery_test") else "Back online: waiting for a fresh test")
            if payload.get("demo_low_battery"):
                next_action = "Connected, but the battery is nearly empty. Put it on its charger."
            self.set_case(case, status="reconnected_test_pending", reconnected_at=iso(ts),
                          next_action=next_action)
            connection = f"its {BACKUP}" if route == "wifi" else "the mobile network"
            outcome = ("It is reachable again, which is not yet proof it works." if payload.get("auto_recovery_test")
                       else "A fresh test is still needed.")
            if payload.get("demo_low_battery"):
                outcome = "Its battery is nearly empty: it needs its charger."
            self.log("signal", f"The alarm checked in over {connection}. {outcome}",
                     dev["id"], case["id"])
            return {"accepted": True}
        if kind == "data":
            self.log("signal", f"{client['name']}'s alarm reconnected but only sent old stored data - "
                               f"not a fresh test.", dev["id"], case["id"])
            changes = {"reconnected_at": iso(ts)}
            if case["rung"]:
                changes["status"] = "reconnected_test_pending"
                changes["next_action"] = "Connected again: still needs a fresh test"
            self.set_case(case, **changes)
            return {"accepted": True}
        boundary = from_iso(case["opened_at"]) if case else invalid_time
        if case and case["outage_id"] and route == "cellular":
            outage = self.store.one("SELECT * FROM outages WHERE id = ?", (case["outage_id"],))
            restored = from_iso(outage.get("end_ts")) if outage else None
            if not restored:
                return {"accepted": True, "verified": False, "reason": "restoration time unknown"}
            boundary = max(boundary, restored)
        baseline = (case["seq_at_open"] or 0) if case else 0
        supported_route = route in ("cellular", "ethernet") or (battery_demo and route == "wifi")
        fresh = (kind == "test" and supported_route and ts > boundary
                 and seq > max(baseline, dev.get("last_test_seq") or 0)
                 and payload.get("recipient", "centre") == client["monitoring"])
        if not fresh:
            return {"accepted": True, "verified": False, "reason": "test does not satisfy freshness or recipient rule"}
        changes = {"last_test_at": iso(ts), "last_test_seq": seq}
        if route == "ethernet":
            changes.update(backup_test_at=iso(ts), backup_test_seq=seq)
            if client["monitoring"] == "centre":
                changes["backup_status"] = "verified"
        self.store.update("devices", "id", dev["id"], changes)
        if not case:
            return {"accepted": True}
        if battery_demo:
            delivery = ("went to the family contact. It counts once they confirm it arrived."
                        if client["monitoring"] == "family" else "reached the monitoring centre.")
            if payload.get("demo_low_battery"):
                delivery = "arrived, but the battery is nearly empty, so it is not safe yet."
            self.log("signal", f"Fresh alarm test #{seq} {delivery}", dev["id"], case["id"],
                     source="Provider test feed")
            if payload.get("demo_low_battery"):
                self.set_case(case, next_action="The test arrived. Recharge the battery, then test recovery again.")
                return {"accepted": True, "verified": False}
        if route == "ethernet" and client["monitoring"] == "centre":
            self.log("signal", f"Fresh test from {client['name']} arrived over the Ethernet backup: alerts are "
                               f"getting through during the outage.", dev["id"], case["id"])
            # Alerts reach the centre over the backup route, so the client is protected even while
            # the SIM is still down (during the outage or after it).
            if case["status"] in ("offline_explained", "awaiting_test", "reconnected_test_pending"):
                self._verify(case, "backup route (Ethernet)")
            return {"accepted": True}
        if client["monitoring"] == "family":
            self.store.insert("messages", {
                "ts": iso(now), "direction": "out", "channel": "Alarm test",
                "party": client["contact_name"] or "Family", "device_id": dev["id"], "case_id": case["id"],
                "body": f"TEST alert from {client['name']}'s alarm (sent by the device to family contacts).",
            })
            case = self.set_case(case, status="reconnected_test_pending", reconnected_at=iso(ts),
                                 family_test_pending=1, family_test_route=route,
                                 next_action=f"Waiting for {client['contact_name'] or 'family'} to confirm "
                                             f"the test arrived")
            if not battery_demo:
                self.sim.on_family_test(case)
            return {"accepted": True}
        if battery_demo and payload.get("defer_verification"):
            return {"accepted": True, "delivered": True}
        self._verify(case, FIXED_BY.get(case["rung"], "came back by itself"))
        return {"accepted": True}

    def _verify(self, case: dict, fixed_by: str, actor: str = "CheckBack") -> None:
        now = self.clock.now()
        client = self.client_for_device(case["device_id"])
        recovery_from = case["recovery_from"]
        if not recovery_from and case["outage_id"]:
            outage = self.store.one("SELECT end_ts FROM outages WHERE id = ?", (case["outage_id"],))
            end = from_iso(outage["end_ts"]) if outage else None
            recovery_from = iso(min(end, now)) if end else None
        self.reconnect.cancel(case["device_id"])
        self.set_case(case, actor=actor, status="verified", verified_at=iso(now), fixed_by=fixed_by,
                      rung=None, owner=None, next_action="", family_test_pending=0,
                      recovery_from=recovery_from)
        self.log("verified", f"{client['name']}'s alarm is verified: a fresh test reached its recipient "
                             f"({fixed_by}).", case["device_id"], case["id"], actor)

    # ------------------------------------------------------- recovery ladder
    async def tick(self) -> None:
        async with self._lock:
            now = self.clock.now()
            interval = NA_POLL_ACTIVE if self.current_outages() else NA_POLL
            if self.last_poll is None or now - self.last_poll >= interval:
                await self.poll_network()
            await self._process_nudges(now)
            await self._advance_cases(now)

    async def _advance_cases(self, now: datetime) -> None:
        marks = ",".join("?" for _ in OPEN)
        for case in self.store.q(f"SELECT * FROM cases WHERE status IN ({marks})", OPEN):
            self._update_priority(case, now)
            rung = case["rung"]
            if rung not in ("wait", "nudge", "device_command", "guided_restart") or case["family_test_pending"]:
                continue
            started = from_iso(case["rung_started_at"])
            if started is None:
                continue  # queued for a paced nudge
            elapsed = now - started
            dev = self.device(case["device_id"])
            # After each wait, look at the evidence again: the cause decides the next step, not a fixed order.
            if ((rung == "wait" and elapsed >= GRACE) or (rung == "nudge" and elapsed >= NUDGE_WAIT)
                    or (rung == "device_command" and elapsed >= COMMAND_WAIT)):
                await self._triage(case, dev)
            elif rung == "guided_restart" and elapsed >= GUIDED_WAIT:
                await self._diagnose(case, dev, restart_confirmed=True)
                self._escalate(self.case(case["id"]), "No fresh test 30 minutes after the guided restart",
                               "Field support (unassigned)", "Book a technician visit or replacement")

    # ---------------------------------------------------------- diagnosis
    async def network_view(self, dev: dict) -> dict:
        """What the network knows about one SIM: its service record, then (if the SIM is fine) its session."""
        if dev.get("carrier") != "Telstra":
            return {"sim": None, "session": None}
        sim = await self.telstra.service_record(dev)
        session = None
        if not sim or (sim.get("serviceStatus", "AC") == "AC" and not sim.get("isBlocked")):
            session = await self.telstra.session_info(dev)
        return {"sim": sim, "session": session}

    def _evidence(self, case: dict, dev: dict, client: dict, view: dict, restart_confirmed: bool) -> triage.Evidence:
        now = self.clock.now()
        opened = from_iso(case["opened_at"]) or now
        reference, state = opened, "none"
        outage = self.store.one("SELECT * FROM outages WHERE id = ?", (case["outage_id"],)) if case["outage_id"] else None
        if outage and outage["state_now"] == "current":
            state = "current"
        elif outage:
            state, reference = "restored", max(opened, from_iso(outage["end_ts"]) or opened)
        if state != "current" and (getattr(self.sim, "in_manual_outage", lambda _: False)(dev["id"]) or any(
                self.device_inside(dev, client, o)[0] for o in self.current_outages())):
            state = "current"
        peers = self.store.q("SELECT c.status, c.reconnected_at, d.connected FROM cases c JOIN devices d "
                             "ON d.id = c.device_id WHERE c.outage_id = ? AND c.id <> ?",
                             (case["outage_id"], case["id"])) if case["outage_id"] else []
        health = self.store.one("SELECT snapshot FROM health_losses WHERE device_id = ?", (dev["id"],))
        row = json.loads(health["snapshot"]) if health and health["snapshot"] else None
        row = row or self.store.one("SELECT fields FROM device_health WHERE device_id = ?", (dev["id"],)) or {}
        fields = {k: v.get("value") for k, v in json.loads(row.get("fields") or "{}").items()}
        return triage.Evidence(
            now=now, reference=reference, on_telstra=dev.get("carrier") == "Telstra", outage=state,
            loss_reason=case["reason_code"], sim=view.get("sim"), session=view.get("session"),
            feed_connected=bool(dev.get("connected")) or bool(case["reconnected_at"]),
            peers_total=len(peers),
            peers_back=sum(1 for r in peers if r["status"] in ("verified", "closed") or r["reconnected_at"] or r["connected"]),
            battery=fields.get("battery"), mains=fields.get("mains"), shutdown=fields.get("shutdown"),
            known_imei=dev.get("imei"), can_reset=self.reconnect.available,
            can_command=bool(DEVICE_MODELS.get(dev["model"], {}).get("remote_command")),
            tried=tuple(json.loads(case["tried"] or "[]")), restart_confirmed=restart_confirmed)

    async def _diagnose(self, case: dict, dev: dict, restart_confirmed: bool = False) -> tuple[dict, dict]:
        """Gather the evidence, reach a verdict, and keep it on the case (with a line in its history)."""
        client = self.client_for_device(dev["id"])
        view = await self.network_view(dev)
        verdict = triage.diagnose(self._evidence(self.case(case["id"]) or case, dev, client, view, restart_confirmed))
        before = json.loads(case["diagnosis"]) if case.get("diagnosis") else {}
        self.store.update("cases", "id", case["id"], {"diagnosis": dumps({**verdict, "at": iso(self.clock.now())})})
        if before.get("code") != verdict["code"]:
            self.log("insight", f"Diagnosis for {client.get('name', '?')}: {verdict['title']}. "
                                f"{verdict['evidence'][0]['text']}", dev["id"], case["id"], source=verdict["source"])
        return verdict, view

    async def triage_report(self, dev: dict) -> dict:
        """Read-only: what the network shows for this alarm and, if it is silent, the verdict. Changes nothing."""
        client = self.client_for_device(dev["id"])
        case = self.open_case(dev["id"])
        view = await self.network_view(dev)
        report = {"device_id": dev["id"], "msisdn": mask(dev["msisdn"]), "as_of": iso(self.clock.now()),
                  "silent": bool(case), "case_id": case["id"] if case else None, "network": view, "verdict": None}
        if case:
            report["verdict"] = triage.diagnose(self._evidence(case, dev, client, view, False))
        return report

    async def _triage(self, case: dict, dev: dict) -> None:
        verdict, view = await self._diagnose(case, dev)
        await self._act(self.case(case["id"]) or case, dev, verdict, view)

    def _tried(self, case: dict, rung: str) -> None:
        tried = json.loads((self.case(case["id"]) or case)["tried"] or "[]")
        if rung not in tried:
            self.store.update("cases", "id", case["id"], {"tried": dumps([*tried, rung])})

    async def _act(self, case: dict, dev: dict, verdict: dict, view: dict) -> None:
        now = self.clock.now()
        client = self.client_for_device(dev["id"])
        action = verdict["action"]
        if action == "wait":
            self.set_case(case, rung="wait", rung_started_at=iso(now - GRACE + RECHECK),
                          next_action=f"{verdict['title']}: looking again in 5 min")
        elif action == "nudge":
            self._tried(case, "nudge")
            status, answer = await self.reconnect.request(dev["msisdn"], verdict["code"], view)
            if status == 202:
                self.set_case(case, rung="nudge", rung_started_at=None,
                              next_action="Network nudge queued (paced to protect Telstra's network)")
            else:  # the refusal is evidence too: diagnose again without that step
                self.log("insight", f"Reconnect refused for {client['name']}'s SIM ({answer['code']}): "
                                    f"{answer['message']}", dev["id"], case["id"])
                await self._triage(self.case(case["id"]) or case, dev)
        elif action == "device_command":
            self._enter_command(case, dev)
        elif action == "sim_admin":
            self.set_case(case, status="needs_follow_up", rung="sim_admin", rung_started_at=iso(now), explained=1,
                          owner="SIM administrator", people_needed=1,
                          next_action="Reactivate the SIM or its plan with Telstra. Don't call the client: "
                                      "a restart cannot fix this.")
            self.log("decision", f"{client['name']}: {verdict['title']}. This is fixed on the Telstra "
                                 f"side, so the client is not contacted.", dev["id"], case["id"])
        elif action == "visit":
            self._escalate(case, verdict["title"], "Field support (unassigned)",
                           "Book a technician visit or replacement")
        else:
            self._enter_guided(case, dev, verdict)

    async def _process_nudges(self, now: datetime) -> None:
        for req in await self.reconnect.pump(now):
            case = self.open_case(req["device_id"])
            if not case or case["rung"] != "nudge":
                continue
            self.set_case(case, rung_started_at=iso(now),
                          next_action="Nudge sent: waiting up to 8 min for the SIM to re-register")
            client = self.client_for_device(req["device_id"])
            self.log("action", f"Network nudge sent for {client['name']}'s alarm "
                               f"({len(self.reconnect.queue)} still queued at {self.reconnect.rate}/min).",
                     req["device_id"], case["id"])

    def _enter_command(self, case: dict, dev: dict) -> None:
        self._tried(case, "device_command")
        if getattr(self.sim, "operations", False):
            self.log("decision", "Device SMS integration unavailable: no command sent. Moving to provider guidance.",
                     dev["id"], case["id"])
            self._enter_guided(case, dev)
            return
        now = self.clock.now()
        client = self.client_for_device(dev["id"])
        model = DEVICE_MODELS[dev["model"]]
        self.store.insert("messages", {
            "ts": iso(now), "direction": "out", "channel": "SMS to device", "party": "Device",
            "device_id": dev["id"], "case_id": case["id"], "body": f"Command: {model['remote_command']}",
        })
        self.sim.device_command(dev["id"])
        self.set_case(case, rung="device_command", rung_started_at=iso(now),
                      next_action="SMS command sent to the device: waiting up to 8 min")
        self.log("action", f"SMS command sent to {client['name']}'s device ({model['remote_command']}).",
                 dev["id"], case["id"])

    def _enter_guided(self, case: dict, dev: dict, verdict: dict | None = None) -> None:
        self._tried(case, "guided_restart")
        now = self.clock.now()
        client = self.client_for_device(dev["id"])
        model = DEVICE_MODELS[dev["model"]]
        connected = bool(dev.get("connected"))
        code = (verdict or {}).get("code")
        # What the person is asked to do follows the cause: charge it, press for a test, or restart it.
        ask, steps_for = "Please help restart it:", model["restart_steps"]
        if code == "POWERED_DOWN":
            ask, steps_for = "It looks switched off or out of battery. Please:", CHARGE_STEPS
        elif code == "CONNECTED_NO_TEST":
            ask, steps_for = "It is connected, so one test press is all it needs:", TEST_STEPS
        opened = from_iso(case["opened_at"]) or now
        since = ("hasn't confirmed it's working after today's Telstra outage." if case["outage_id"]
                 else f"hasn't checked in since {opened:%H:%M}.")
        if client["monitoring"] == "family":
            contact = client["contact_name"] or "family contact"
            first = contact.split(" ")[0]
            steps = " ".join(f"{i}) {s}" for i, s in enumerate(steps_for, 1))
            body = f"Hi {first}, {client['name']}'s alarm {since} {ask} {steps} Reply DONE when finished."
            if dev["id"] in self.sim.manual or dev["id"] in self.sim.family_manual:
                # A real person is in the loop (phones in the live demo): the operator approves the text first.
                self.store.insert("messages", {
                    "ts": iso(now), "direction": "draft", "channel": "SMS", "party": contact,
                    "device_id": dev["id"], "case_id": case["id"], "body": body,
                })
                self.set_case(case, rung="guided_restart", rung_started_at=iso(now), owner="Operator: approve text",
                              people_needed=1, next_action=f"Text to {first} drafted with the approved restart "
                                                           f"steps: approve it to send")
                self.log("action", f"Family text drafted for {contact}: waiting for operator approval.",
                         dev["id"], case["id"], source="SMS to family")
                return
            self.store.insert("messages", {
                "ts": iso(now), "direction": "out", "channel": "SMS", "party": contact,
                "device_id": dev["id"], "case_id": case["id"], "body": body,
            })
            self.set_case(case, rung="guided_restart", rung_started_at=iso(now), owner=f"Family: {contact}",
                          people_needed=1, next_action="Family asked to restart it (SMS sent): waiting for a "
                                                       "reply and a fresh test")
            self.log("action", f"Guided restart sent by SMS to {contact} for {client['name']}.",
                     dev["id"], case["id"])
            self.sim.on_guidance(case, "family_sms")
        else:
            who = client["name"] + (f" or {client['contact_name']}" if client["contact_name"] else "")
            what = ("ask them to put it on its charger and switch it on" if code == "POWERED_DOWN"
                    else "ask for a test press (it is connected)" if connected or code == "CONNECTED_NO_TEST"
                    else "guide a restart")
            self.set_case(case, rung="guided_restart", rung_started_at=iso(now), owner="Operator queue",
                          people_needed=1, next_action=f"Call {who} and {what}: approved steps shown")
            task = ("ask for it to be charged and switched on" if code == "POWERED_DOWN"
                    else "ask for one test press" if code == "CONNECTED_NO_TEST" else "guided restart")
            self.log("action", f"Call task created: {task} for {client['name']}.", dev["id"], case["id"])
            self.sim.on_guidance(case, "staff_call")

    def _escalate(self, case: dict, why: str, owner: str, next_action: str, actor: str = "CheckBack") -> None:
        client = self.client_for_device(case["device_id"])
        self.set_case(case, actor=actor, status="needs_follow_up", rung="visit",
                      rung_started_at=iso(self.clock.now()), owner=owner, people_needed=1,
                      next_action=next_action)
        self.log("decision", f"{client['name']}: {why} → needs follow-up ({owner}).",
                 case["device_id"], case["id"], actor)

    def _update_priority(self, case: dict, now: datetime) -> None:
        if not case:
            return
        dev, client = self.device(case["device_id"]), self.client_for_device(case["device_id"])
        if not dev or not client:
            return
        parts: list[tuple[str, float]] = [
            (f"{client['risk']} risk", {"high": 40, "medium": 20, "low": 5}.get(client["risk"], 10)),
        ]
        if client["lives_alone"]:
            parts.append(("lives alone", 15))
        if dev.get("backup_status") != "verified":
            parts.append(("no working backup route", 15))
        opened = from_iso(case["opened_at"]) or now
        minutes = max(0.0, (now - opened).total_seconds() / 60)
        parts.append((f"{int(minutes)} min without a confirmed alarm", round(min(30.0, minutes / 6), 1)))
        if not case["explained"]:
            parts.append(("silence not explained by an outage", 20))
        if now.hour >= 22 or now.hour < 7:
            parts.append(("night-time", 10))
        score = round(sum(p for _, p in parts), 1)
        self.store.update("cases", "id", case["id"], {"priority": score, "priority_why": dumps(parts)})

    # ------------------------------------------------------ people's actions
    async def case_action(self, case_id: int, action: str, owner: str | None = None, note: str | None = None,
                          actor: str = "Operator") -> dict:
        async with self._lock:
            case = self.case(case_id)
            if not case:
                return {"ok": False, "error": "no such case"}
            client = self.client_for_device(case["device_id"])
            name = client.get("name", "?")
            if action == "call_reached":
                self.log("action", f"Reached {name}: guiding the approved restart steps.", case["device_id"],
                         case_id, actor)
                self.set_case(case, actor=actor, next_action="Client reached: restart, then press for a test")
            elif action == "call_unreachable":
                self._escalate(case, "couldn't reach the client or carer", owner or "Operator queue",
                               "Try the carer again; if no answer in 30 min, arrange a welfare visit", actor)
            elif action == "restart_done":
                self.log("action", f"{name}'s device was restarted.", case["device_id"], case_id, actor)
                self.sim.physical_restart(case["device_id"])
                self.set_case(case, actor=actor, next_action="Restarted: waiting for a fresh test")
            elif action == "test_failed":
                await self._diagnose(case, self.device(case["device_id"]), restart_confirmed=True)
                case = self.case(case_id) or case
                self._escalate(case, "the test did not arrive after the restart",
                               owner or "Field support (unassigned)", "Book a technician visit or replacement",
                               actor)
            elif action == "family_confirmed":
                if case["status"] not in OPEN or not case["family_test_pending"]:
                    return {"ok": False, "error": "no fresh test awaiting family confirmation"}
                fixed_by = FIXED_BY.get(case["rung"], "came back by itself")
                if case.get("family_test_route") == "ethernet":
                    fixed_by = "backup route (Ethernet)"
                    self.store.update("devices", "id", case["device_id"], {"backup_status": "verified"})
                elif case.get("family_test_route") == "wifi":
                    fixed_by = "backup route (home Wi-Fi or Ethernet)"
                self._verify(case, fixed_by + ", confirmed by family", actor)
            elif action == "assign":
                self.set_case(case, actor=actor, owner=owner or case["owner"],
                              next_action=note or case["next_action"])
                self.log("action", f"Assigned to {owner}: {note or case['next_action']}", case["device_id"],
                         case_id, actor)
            elif action == "note":
                self.log("note", note or "", case["device_id"], case_id, actor)
            elif action == "close":
                if not case["verified_at"]:
                    return {"ok": False, "error": "a fresh confirmed test is required before closing the case"}
                self.set_case(case, actor=actor, status="closed", closed_at=iso(self.clock.now()),
                              next_action="", rung=None)
            else:
                return {"ok": False, "error": f"unknown action {action}"}
            return {"ok": True}

    async def approve_family_text(self, case_id: int, actor: str = "Operator") -> dict:
        if getattr(self.sim, "operations", False):
            return {"ok": False, "error": "SMS delivery integration is not configured. Draft preserved; contact the family through your provider platform."}
        async with self._lock:
            case = self.case(case_id)
            draft = self.store.one("SELECT * FROM messages WHERE case_id = ? AND direction = 'draft' "
                                   "ORDER BY id DESC LIMIT 1", (case_id,))
            if not case or not draft:
                return {"ok": False, "error": "no drafted text waiting for approval"}
            now = self.clock.now()
            self.store.update("messages", "id", draft["id"], {"direction": "out", "ts": iso(now)})
            client = self.client_for_device(case["device_id"])
            self.set_case(case, actor=actor, owner=f"Family: {draft['party']}", rung_started_at=iso(now),
                          next_action="Family asked to restart it (SMS sent): waiting for a reply and a fresh test")
            self.log("action", f"Guided restart sent by SMS to {draft['party']} for {client['name']} "
                               f"(approved by {actor}).", case["device_id"], case_id, actor, source="SMS to family")
            self.sim.on_guidance(self.case(case_id) or case, "family_sms")
            return {"ok": True}

    async def family_reply(self, device_id: str, reply: str) -> dict:
        """A real phone acting as the family contact replies DONE (restarted) or GOT IT (test arrived)."""
        case = self.open_case(device_id)
        if not case:
            return {"ok": False, "error": "nothing open for this alarm"}
        client = self.client_for_device(device_id)
        party = (client.get("contact_name") or "Family").split(" ")[0]
        if reply == "DONE":
            await self.inbound_message(case["id"], "DONE - I've restarted it", party=party)
            if device_id not in self.sim.manual:  # no phone is playing the pendant: simulate the restart
                self.sim.physical_restart(device_id)
            return {"ok": True}
        await self.inbound_message(case["id"], "GOT IT - the test came through", party=party)
        return await self.case_action(case["id"], "family_confirmed", actor=f"Family: {party}")

    async def inbound_message(self, case_id: int, body: str, party: str = "Family") -> None:
        case = self.case(case_id)
        if not case:
            return
        self.store.insert("messages", {
            "ts": iso(self.clock.now()), "direction": "in", "channel": "SMS reply", "party": party,
            "device_id": case["device_id"], "case_id": case_id, "body": body,
        })
        self.log("message", f"Reply from {party}: \"{body}\"", case["device_id"], case_id, party)

    # ------------------------------------------------------------ reporting
    def metrics(self) -> dict | None:
        outage = self.store.one("SELECT * FROM outages WHERE state_now IN ('current','ended') "
                                "ORDER BY start_ts DESC LIMIT 1")
        if not outage:
            return None
        cases = self.store.q("SELECT * FROM cases WHERE outage_id = ?", (outage["id"],))
        total = len(cases)
        fixed: dict[str, int] = {}
        for c in cases:
            if c["status"] in ("verified", "closed") and c["fixed_by"]:
                key = c["fixed_by"].split(",")[0]
                fixed[key] = fixed.get(key, 0) + 1
        auto = fixed.get("came back by itself", 0) + fixed.get("backup route (Ethernet)", 0)
        remote = fixed.get("network nudge", 0) + fixed.get("device command", 0)
        guided = fixed.get("guided restart", 0)
        follow = sum(1 for c in cases if c["status"] == "needs_follow_up")
        open_now = sum(1 for c in cases if c["status"] in OPEN)
        people = sum(1 for c in cases if c["people_needed"])
        minutes = []
        for c in cases:
            v, r = from_iso(c["verified_at"]), from_iso(c["recovery_from"])
            if v and r:
                minutes.append(max(0.0, (v - r).total_seconds() / 60))
        api_calls = self.store.one("SELECT COUNT(*) AS n FROM api_log WHERE mode NOT LIKE 'proposed%' "
                                   "AND mode NOT LIKE 'simulated%'")
        causes: dict[str, dict] = {}
        skipped_steps = skipped_minutes = 0
        for c in cases:
            d = json.loads(c["diagnosis"]) if c["diagnosis"] else None
            if not d:
                continue
            row = causes.setdefault(d["code"], {"code": d["code"], "title": d["title"], "cause": d["cause_label"],
                                                "count": 0, "protected": 0, "contacted": 0})
            row["count"] += 1
            row["protected"] += c["status"] in ("verified", "closed")
            row["contacted"] += bool(c["people_needed"])
            saved = [s["minutes"] for s in d.get("skipped") or [] if s.get("minutes")]
            skipped_steps += len(saved)
            skipped_minutes += sum(saved)
        diagnosed = sum(r["count"] for r in causes.values())
        in_area = self.store.q("SELECT d.carrier FROM devices d JOIN clients c ON c.id = d.client_id "
                               "WHERE c.postcode = ?", (outage["postcode"],))
        not_visible = sum(1 for d in in_area if d["carrier"] != "Telstra")
        area_clients = len(in_area)
        protected = sum(1 for c in cases if c["status"] in ("verified", "closed"))
        call_minutes = 10  # assumed average call to check one alarm (labelled as an assumption)
        return {
            "outage_id": outage["id"], "outage_state": outage["state_now"],
            "potentially_affected": total, "protected": protected, "verified_auto": auto,
            "fixed_remotely": remote, "fixed_guided": guided, "needs_follow_up": follow, "still_open": open_now,
            "people_needed": people, "median_minutes_to_verified": round(statistics.median(minutes), 1)
            if minutes else None,
            "not_visible": not_visible, "clients_in_area": area_clients,
            "telstra_api_calls": api_calls["n"] if api_calls else 0,
            "call_minutes_assumed": call_minutes,
            # What the diagnosis found among the alarms that did not come back by themselves.
            "causes": sorted(causes.values(), key=lambda r: -r["count"]),
            "diagnosed": diagnosed, "fixed_without_contact": remote,
            "steps_skipped": skipped_steps,
            "minutes_not_wasted": skipped_minutes,
            "three_ways": [
                {"label": "Today", "signals": "The daily test", "result": "Unknown for up to a day",
                 "detail": "Nobody knows which alarms are broken until each one misses its next daily test.",
                 "calls": None},
                {"label": "Outage data only", "signals": "Network Availability",
                 "result": f"Call all {area_clients}",
                 "detail": f"Call every client in {outage['suburb'].title()} {outage['postcode']} to ask if their "
                           f"alarm works: about {round(area_clients * call_minutes / 60, 1)} staff-hours.",
                 "calls": area_clients},
                {"label": "CheckBack", "signals": "Telstra's APIs + a diagnosis for every stuck alarm + fresh tests",
                 "result": (f"{protected} of {total} protected" if total else "Waiting"),
                 "detail": f"{auto} proved themselves, {remote} fixed with nobody called, {guided} fixed by a guided "
                           f"restart. {follow} still open, each with a named owner. {not_visible} on other "
                           f"networks wait for their daily test.",
                 "calls": people},
            ],
        }

    def pipeline(self) -> dict:
        """How many times each stage of Signal -> Insight -> Decision -> Action -> Verify has fired."""
        rows = {r["kind"]: r["n"] for r in self.store.q("SELECT kind, COUNT(*) AS n FROM events GROUP BY kind")}
        api = {r["api"]: r["n"] for r in self.store.q("SELECT api, COUNT(*) AS n FROM api_log GROUP BY api")}
        return {
            "signal": rows.get("signal", 0) + rows.get("outage", 0) + rows.get("recovery", 0),
            "insight": rows.get("insight", 0),
            "decision": rows.get("decision", 0) + rows.get("status", 0),
            "action": rows.get("action", 0),
            "verify": rows.get("verified", 0),
            "api_calls": api,
        }

    def not_visible(self) -> list[dict]:
        """Alarms on other networks in the outage area: Telstra can't see them, so they wait for the
        next daily test (assumed 02:00). This is the honest gap CheckBack shows a provider."""
        outage = self.store.one("SELECT * FROM outages WHERE state_now IN ('current','ended') "
                                "ORDER BY start_ts DESC LIMIT 1")
        if not outage:
            return []
        now = self.clock.now()
        nxt = (now + timedelta(days=1)).replace(hour=2, minute=0, second=0, microsecond=0)
        if now.hour < 2:
            nxt = now.replace(hour=2, minute=0, second=0, microsecond=0)
        rows = self.store.q(
            "SELECT d.id AS device_id, d.carrier, d.model, c.id AS client_id, c.name, c.age, c.lat, c.lon, "
            "c.lives_alone, c.risk FROM devices d JOIN clients c ON c.id = d.client_id "
            "WHERE d.carrier != 'Telstra' AND c.postcode = ?", (outage["postcode"],))
        for r in rows:
            r["next_daily_test"] = iso(nxt)
            r["hours_unknown"] = round((nxt - from_iso(outage["start_ts"])).total_seconds() / 3600, 1)
        return rows

    def case_detail(self, case_id: int) -> dict | None:
        case = self.case(case_id)
        if not case:
            return None
        dev, client = self.device(case["device_id"]), self.client_for_device(case["device_id"])
        case["status_label"], case["group"] = label_and_group(case)
        case["priority_why"] = json.loads(case["priority_why"]) if case["priority_why"] else []
        case["search_area"] = json.loads(case["search_area"]) if case["search_area"] else None
        case["reason_text"] = reason_text(case["reason_code"]) if case["reason_code"] is not None else None
        case["diagnosis"] = json.loads(case["diagnosis"]) if case["diagnosis"] else None
        case["tried"] = json.loads(case["tried"] or "[]")
        skipped = {s["rung"]: s["why"] for s in (case["diagnosis"] or {}).get("skipped", [])}
        model = DEVICE_MODELS.get(dev.get("model", ""), {})
        checks = [{"outage_id": k[0], **v} for k, v in self.lv.items() if k[1] == dev["id"]]
        history = self.store.q("SELECT * FROM events WHERE device_id = ? OR case_id = ? ORDER BY id",
                               (dev["id"], case_id))
        # The ladder as this device experienced it, from its own history.
        used = set()
        for e in history:
            text = e["text"]
            if "post-outage check" in text or "Waiting up to 15 min" in text or e["kind"] == "status":
                used.add("wait")
            if text.startswith("Network nudge"):
                used.add("nudge")
            if text.startswith("SMS command"):
                used.add("device_command")
            if text.startswith(("Guided restart", "Call task")):
                used.add("guided_restart")
            if "needs follow-up" in text:
                used.add("visit")
        is_open = case["status"] in OPEN
        ladder = []
        for rung in LADDER:
            usable = not (rung == "device_command" and not model.get("remote_command")) and \
                not (rung == "nudge" and dev.get("carrier") != "Telstra")
            if not usable:
                state = "n/a"
            elif is_open and case["rung"] == rung:
                state = "now"
            elif rung in used:
                state = "done"
            elif rung in skipped:
                state = "skipped"  # the diagnosis showed this step could not work, so no time was spent on it
            else:
                state = "next" if is_open else "not needed"
            ladder.append({"id": rung, "label": RUNG_LABELS[rung], "state": state, "why": skipped.get(rung)})
        return {
            "case": case, "device": dev, "client": client, "ladder": ladder,
            "model": {"name": dev.get("model"), "maker": model.get("maker"), "kind": model.get("kind"),
                      "remote_command": model.get("remote_command"), "restart_steps": model.get("restart_steps"),
                      "escalation": model.get("escalation"), "note": model.get("note")},
            "location_checks": checks,
            "reconnect": self.reconnect.for_device(dev["id"]),
            "history": history,
            "messages": self.store.q("SELECT * FROM messages WHERE device_id = ? ORDER BY id", (dev["id"],)),
        }

    def snapshot(self) -> dict:
        cases = self.store.q("SELECT * FROM cases ORDER BY CASE WHEN status IN ('verified','closed') THEN 1 "
                             "ELSE 0 END, priority DESC, id")
        for c in cases:
            c["status_label"], c["group"] = label_and_group(c)
            c["rung_label"] = RUNG_LABELS.get(c["rung"] or "", "")
            c["priority_why"] = json.loads(c["priority_why"]) if c["priority_why"] else []
            c["search_area"] = json.loads(c["search_area"]) if c["search_area"] else None
            c["reason_text"] = reason_text(c["reason_code"]) if c["reason_code"] is not None else None
            c["diagnosis"] = json.loads(c["diagnosis"]) if c["diagnosis"] else None
            c["tried"] = json.loads(c["tried"] or "[]")
        outages = self.store.q("SELECT * FROM outages ORDER BY start_ts DESC")
        for o in outages:
            exact = self.rings(o)
            o["rings"] = [[[lat, lon] for lon, lat in ring] for ring in (exact or geo.approx_postcode_area(o["postcode"]))]
            o["area_is_approximate"] = not exact
            o["lv_circle"] = json.loads(o["lv_circle"]) if o["lv_circle"] else None
        lv = [{"outage_id": k[0], "device_id": k[1], **v} for k, v in self.lv.items()]
        o = self.sim.outage
        return {
            "now": iso(self.clock.now()), "running": self.clock.running, "speed": self.clock.speed,
            "mode": self.telstra.mode, "autopilot": self.sim.autopilot, "manual": sorted(self.sim.manual),
            "version": self.store.version,
            "scenario": {"outage_start": iso(o["start"]), "outage_end": iso(o["end"]),
                         "suburb": o["suburb"], "postcode": o["postcode"], "technology": o["technology"],
                         "is_planned": o["is_planned"], "root_cause": o["root_cause"], "source": o["source"],
                         "next_sim_event": iso(self.sim.next_event_time())},
            "ladder": [{"id": r, "label": RUNG_LABELS[r]} for r in LADDER],
            "outages": outages,
            "clients": self.store.q("SELECT * FROM clients ORDER BY id"),
            "devices": self.store.q("SELECT * FROM devices ORDER BY id"),
            "cases": cases,
            "location_checks": lv,
            "events": self.store.q("SELECT * FROM events ORDER BY id DESC LIMIT 150"),
            # Bodies stay out of the live snapshot (it goes out twice a second); the inspector
            # fetches one call's request and response when it's expanded.
            "api_log": self.store.q("SELECT id, sim_ts, api, method, path, status, ms, correlation_id, mode, "
                                    "summary FROM api_log ORDER BY id DESC LIMIT 100"),
            "messages": self.store.q("SELECT * FROM messages ORDER BY id DESC LIMIT 80"),
            "metrics": self.metrics(),
            "pipeline": self.pipeline(),
            "not_visible": self.not_visible(),
            "models": DEVICE_MODELS,
            "nudge_queue": len(self.reconnect.queue), "nudge_rate": self.s.nudge_rate_per_min,
            "reconnect_available": self.reconnect.available,
        }
