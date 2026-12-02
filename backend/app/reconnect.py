"""Reference implementation of the API we propose Telstra adds: a guarded, paced network reconnect.

The network operation exists today. It is an HSS Cancel Location with re-attach required: Cisco IoT
Control Center has it in Spotlight and in its legacy SOAP API (SendCancelLocation), and Verizon, emnify,
1NCE, floLIVE and Telenor publish it as an API. What none of them publish is the part that makes it safe
for a life-safety fleet after an outage, which is what this module is:

- It refuses a request that cannot work or could do harm, and says why (the refusal is a diagnosis):
  a SIM the network no longer has registered, a suspended SIM, an area still in outage, and a SIM
  that exchanged data minutes ago (never interrupt an alarm that works).
- It paces what it sends. GSMA TS.34 requires a platform talking to many devices to avoid synchronised
  behaviour; Verizon's version allows 40 an hour. The pace is the network's to set, not the caller's.
- It is asynchronous: 202 with a queue position, then SENT, then REATTACHED or NO_EFFECT, judged from
  the SIM's next data session rather than assumed.

Carrying it out: the demo's network twin, or Control Center's SendCancelLocation when a tenant has it
enabled (CC_* settings). In operations mode with neither, the API answers 501 and CheckBack skips the step.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta

from .triage import parse_time

PATH = "/api/proposed/reconnect/v0/requests"
RECENT_ACTIVITY = timedelta(minutes=10)   # a SIM active this recently is working: leave it alone
COOLDOWN = timedelta(minutes=30)          # one reconnect per SIM in this window
SETTLE = timedelta(minutes=8)             # how long a sent reconnect has to show a new session

REFUSALS = {
    "UNKNOWN_DEVICE": (404, "This number is not an alarm SIM in this account."),
    "NOT_AVAILABLE": (501, "No network reconnect is available for this SIM: Telstra does not expose one yet."),
    "OUTAGE_IN_PROGRESS": (409, "Telstra reports a current outage here. A reconnect cannot help until service is restored."),
    "SIM_NOT_ACTIVE": (409, "The SIM is suspended, deactivated or blocked. Fix the subscription; a reconnect cannot."),
    "NOT_REGISTERED": (409, "The network holds no registration for this SIM, so there is nothing to reset. "
                            "The device has to attach by itself."),
    "NOT_SILENT": (409, "No loss of connectivity is open for this SIM, so it is not known to be silent. "
                        "A working alarm is never reset."),
    "RECENTLY_ACTIVE": (409, "This SIM exchanged data in the last 10 minutes. A reconnect would interrupt a working alarm."),
    "ALREADY_REQUESTED": (409, "A reconnect for this SIM was requested in the last 30 minutes."),
}


def iso(value: datetime | None) -> str | None:
    return value.isoformat(timespec="seconds") if value else None


class ReconnectAPI:
    def __init__(self, engine) -> None:
        self.engine = engine
        self.requests: dict[str, dict] = {}
        self.queue: list[str] = []
        self.budget = float(max(1, engine.s.nudge_rate_per_min))
        self.budget_at: datetime | None = None

    @property
    def rate(self) -> int:
        return max(1, self.engine.s.nudge_rate_per_min)

    @property
    def available(self) -> bool:
        return hasattr(self.engine.sim, "net") or self.engine.s.cc_reconnect_live

    def _public(self, req: dict) -> dict:
        position = self.queue.index(req["requestId"]) + 1 if req["requestId"] in self.queue else None
        return {"requestId": req["requestId"], "device": {"phoneNumber": req["phoneNumber"]},
                "status": req["status"], "queuePosition": position, "pace": {"perMinute": self.rate},
                "requestedAt": iso(req["requestedAt"]), "sentAt": iso(req["sentAt"]),
                "reattachedAt": iso(req["reattachedAt"]), "reason": req["reason"]}

    def _refuse(self, code: str, body: dict, extra: dict | None = None) -> tuple[int, dict]:
        status, message = REFUSALS[code]
        answer = {"status": status, "code": code, "message": message, **(extra or {})}
        self.engine.telstra.log_proposed("Reconnect nudge", PATH, f"refused: {code}", status=status,
                                         request=body, response=answer)
        return status, answer

    async def request(self, phone_number: str, reason: str = "", view: dict | None = None) -> tuple[int, dict]:
        """POST /requests. `view` is the SIM evidence the caller already holds (so it is not fetched twice)."""
        eng = self.engine
        body = {"device": {"phoneNumber": phone_number}, "reason": reason}
        dev = eng.device_by_msisdn(phone_number)
        if not dev or dev["carrier"] != "Telstra":
            return self._refuse("UNKNOWN_DEVICE", body)
        if not self.available:
            return self._refuse("NOT_AVAILABLE", body)
        now = eng.clock.now()
        previous = next((r for r in self.requests.values() if r["device_id"] == dev["id"]
                         and now - r["requestedAt"] < COOLDOWN), None)
        if previous:
            return self._refuse("ALREADY_REQUESTED", body, {"requestId": previous["requestId"]})
        if not eng.open_case(dev["id"]):
            return self._refuse("NOT_SILENT", body)
        client = eng.client_for_device(dev["id"])
        if any(eng.device_inside(dev, client, outage)[0] for outage in eng.current_outages()):
            return self._refuse("OUTAGE_IN_PROGRESS", body)
        view = view or await eng.network_view(dev)
        sim, session = view.get("sim") or {}, view.get("session") or {}
        if sim.get("isBlocked") or sim.get("serviceStatus", "AC") != "AC":
            return self._refuse("SIM_NOT_ACTIVE", body)
        started = parse_time(session.get("dateSessionStarted"))
        if not started or session.get("dateSessionEnded"):
            return self._refuse("NOT_REGISTERED", body)
        latest = max(t for t in (started, parse_time(sim.get("lastConnected"))) if t)
        if now - latest < RECENT_ACTIVITY:
            return self._refuse("RECENTLY_ACTIVE", body)
        req = {"requestId": str(uuid.uuid4()), "device_id": dev["id"], "phoneNumber": "+" + dev["msisdn"].lstrip("+"),
               "iccid": dev.get("iccid"), "status": "QUEUED", "reason": reason, "requestedAt": now,
               "sentAt": None, "reattachedAt": None}
        self.requests[req["requestId"]] = req
        self.queue.append(req["requestId"])
        answer = self._public(req)
        eng.telstra.log_proposed("Reconnect nudge", PATH, f"accepted: queued at position {answer['queuePosition']}, "
                                 f"sent at {self.rate} a minute", request=body, response=answer)
        return 202, answer

    def get(self, request_id: str) -> tuple[int, dict]:
        req = self.requests.get(request_id)
        if not req:
            return 404, {"status": 404, "code": "NOT_FOUND", "message": "No such reconnect request."}
        self._settle(req)
        return 200, self._public(req)

    def for_device(self, dev_id: str) -> dict | None:
        found = [r for r in self.requests.values() if r["device_id"] == dev_id]
        if not found:
            return None
        self._settle(found[-1])
        return self._public(found[-1])

    def cancel(self, dev_id: str) -> None:
        """The alarm proved itself while its request was still queued: don't send it."""
        for req in self.requests.values():
            if req["device_id"] == dev_id and req["status"] == "QUEUED":
                req["status"] = "CANCELLED"
                self.queue.remove(req["requestId"])

    def _settle(self, req: dict) -> None:
        """Judge a sent reconnect by evidence: did the SIM open a new session afterwards?"""
        twin = getattr(self.engine.sim, "net", None)
        if req["status"] != "SENT" or not twin:
            return
        rec = twin.sims.get(req["device_id"]) or {}
        if rec.get("session_end") is None and rec.get("session_start") and rec["session_start"] > req["sentAt"]:
            req["status"], req["reattachedAt"] = "REATTACHED", rec["session_start"]
        elif self.engine.clock.now() - req["sentAt"] >= SETTLE:
            req["status"] = "NO_EFFECT"

    async def pump(self, now: datetime) -> list[dict]:
        """Send what the pace allows. Returns the requests sent on this pass."""
        if self.budget_at is not None:
            minutes = (now - self.budget_at).total_seconds() / 60
            self.budget = min(float(self.rate), self.budget + minutes * self.rate)
        self.budget_at = now
        for req in self.requests.values():
            self._settle(req)
        sent = []
        while self.queue and self.budget >= 1:
            req = self.requests[self.queue.pop(0)]
            self.budget -= 1
            twin = getattr(self.engine.sim, "net", None)
            if twin:
                done = self.engine.sim.network_nudge(req["device_id"])
            else:
                done = bool(req["iccid"]) and await self.engine.telstra.cancel_location(req["iccid"])
            req["sentAt"] = now
            req["status"] = "SENT" if done else "NO_EFFECT"
            sent.append(req)
        return sent
