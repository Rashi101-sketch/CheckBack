"""Small, evidence-based fault investigation. No model calls, extra Telstra polls or hidden device truth.

One current health row and one frozen last-loss row per device. Omitted delta fields retain their
own observation times. Last-known health is evidence about the past, never proof of a current cause.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .store import Store, dumps


def moment(value: str | None) -> datetime | None:
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00")) if value else None
        return result.astimezone(timezone.utc) if result and result.tzinfo else None
    except (TypeError, ValueError):
        return None


def stamp(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds")


class HealthMetrics(BaseModel):
    model_config = ConfigDict(extra="forbid")
    battery: int | None = Field(default=None, ge=0, le=100, strict=True)
    mains: bool | None = Field(default=None, strict=True)
    radio: bool | None = Field(default=None, strict=True)
    registered: bool | None = Field(default=None, strict=True)
    wifi: bool | None = Field(default=None, strict=True)
    self_test: Literal["pass", "fail", "unknown"] | None = None
    rsrp_dbm: int | None = Field(default=None, ge=-160, le=-40, strict=True)
    modem_failures: int | None = Field(default=None, ge=0, le=1000, strict=True)
    boot_reason: Literal["power_on", "brownout", "watchdog", "software", "unknown"] | None = None
    shutdown: Literal["none", "power_off", "radio_off"] | None = None
    fault_code: str | None = Field(default=None, max_length=64, pattern=r"^[A-Za-z0-9_.-]+$")


class HealthReport(BaseModel):
    model_config = ConfigDict(extra="forbid")
    msisdn: str = Field(pattern=r"^\+?[0-9]{8,15}$")
    session: str = Field(min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    seq: int = Field(ge=1, le=9007199254740991, strict=True)
    ts: str = Field(max_length=48)
    interval_s: int = Field(default=900, ge=60, le=3600, strict=True)
    metrics: HealthMetrics
    observed_at: dict[str, str] = Field(default_factory=dict, max_length=11)


class HealthBatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reports: list[HealthReport] = Field(min_length=1, max_length=100)


LABELS = {"battery": "Battery", "mains": "External power", "radio": "Mobile radio",
          "registered": "Mobile registration", "wifi": "Wi-Fi connection", "self_test": "Hardware self-test",
          "rsrp_dbm": "Mobile signal (RSRP)", "modem_failures": "Failed registrations",
          "boot_reason": "Last boot reason", "shutdown": "Reported shutdown request", "fault_code": "Provider fault code"}


# What to do about each cause, and what not to waste people on.
ADVICE = {
    "switched_off": ("Ask the client or family to switch it back on.", "It is not a fault: no technician, no replacement."),
    "mobile_off": ("Ask the client or family to turn its mobile back on.", "It is not a fault: no technician, no replacement."),
    "battery": ("Ask the client or family to charge it. It switches itself on when charged.", "No technician and no restart: it only needs power."),
    "outage": ("Wait for Telstra to restore service, then ask for a fresh test.", "Don't call the client: nothing at their end is wrong."),
    "damage": ("Call to check on the person, then send a technician or a replacement.", "A restart or a charge is unlikely to help."),
}
RANK_WORDS = {3: "Most likely", 2: "Possible", 1: "Unlikely", 0: "Ruled out"}


def rank_causes(fresh: dict, net: dict | None, causes: list[dict], silent: bool) -> dict:
    """Order the usual reasons an alarm goes quiet by how well the evidence supports each one.

    These are rules over what actually reached the server, so staff start with the likeliest cause
    instead of the same restart script for everything. It is a ranking, not a measured probability.
    """
    if not silent:
        return {"silent": False, "ranked": [], "top": None, "do": "", "dont": ""}
    codes = {c["code"] for c in causes}
    shutdown, battery, outage = fresh.get("shutdown"), fresh.get("battery"), (net or {}).get("status")
    rows: list[dict] = []

    def row(code: str, title: str, score: int, why: str) -> None:
        rows.append({"code": code, "title": title, "score": score, "why": why})

    row("switched_off", "Someone switched it off", 3 if shutdown == "power_off" else 1,
        "The alarm told us it was being switched off." if shutdown == "power_off" else "It sent no switch-off message.")
    row("mobile_off", "Its mobile was turned off", 3 if shutdown == "radio_off" else 1,
        "The alarm told us its mobile was being turned off." if shutdown == "radio_off" else "It sent no such message.")
    row("battery", "The battery ran flat", 3 if "power" in codes else 1,
        "Its last report before going silent was a low-battery warning." if "power" in codes
        else "Its last report showed a healthy battery." if battery is not None else "It sent no low-battery warning.")
    row("outage", "A Telstra outage in the area", 3 if outage == "outage" else 0 if outage == "no_reported_outage" else 1,
        "Telstra reports an outage where this alarm is." if outage == "outage"
        else "Telstra reports no outage here." if outage == "no_reported_outage"
        else "No outage has been matched to this alarm.")
    explained = any(r["score"] == 3 for r in rows)
    row("damage", "The alarm is damaged or faulty", 3 if "hardware" in codes else 1 if explained else 2,
        "Its self-test reported a fault." if "hardware" in codes
        else "Nothing points to a fault, and something else explains the silence." if explained
        else "It went silent with no warning, and nothing else explains it.")
    rows.sort(key=lambda r: -r["score"])  # stable: equals keep the order above
    for index, r in enumerate(rows):
        r["rank"] = "Most likely" if index == 0 else "Also true" if r["score"] == 3 else RANK_WORDS[r["score"]]
    do, dont = ADVICE[rows[0]["code"]]
    return {"silent": True, "ranked": rows, "top": rows[0], "do": do, "dont": dont}


class Diagnostics:
    def __init__(self, store: Store, clock) -> None:
        self.store, self.clock = store, clock

    def ingest(self, device_id: str, report: HealthReport, source: str = "Provider device telemetry") -> dict:
        now, sampled = self.clock.now(), moment(report.ts)
        if sampled is None or sampled > now + timedelta(seconds=120):
            return {"accepted": False, "reason": "A valid timezone-aware sample time, no more than 120 seconds ahead, is required"}
        if now - sampled > timedelta(days=1):
            return {"accepted": False, "reason": "Buffered report is over a day old; send a fresh full snapshot"}
        values = report.metrics.model_dump(exclude_none=True)
        if not values:
            return {"accepted": False, "reason": "Include at least one observed metric"}
        observed = {key: moment(report.observed_at.get(key, report.ts)) for key in values}
        if (any(key not in values for key in report.observed_at) or
                any(at is None or at > sampled for at in observed.values())):
            return {"accepted": False, "reason": "Metric observation times must be valid and no later than the report sample"}
        old = self.store.one("SELECT * FROM device_health WHERE device_id = ?", (device_id,))
        if old:
            if old["session"] == report.session and report.seq <= old["seq"]:
                # Exact retries acknowledge the already stored packet. A reused sequence with different
                # content is never allowed to change state either.
                return {"accepted": False, "reason": "Duplicate or out-of-order sequence", "ack_seq": old["seq"]}
            if sampled < moment(old["sampled_at"]) or (sampled == moment(old["sampled_at"]) and old["session"] != report.session):
                return {"accepted": False, "reason": "Report predates the current session or latest sample"}
        # A new boot session cannot inherit unobserved old hardware fields as current evidence.
        same_session = old and old["session"] == report.session
        fields = json.loads(old["fields"]) if same_session else {}
        previous = json.loads(old["previous_battery"] or "null") if same_session else None
        if "battery" in values and "battery" in fields:
            previous = fields["battery"]
        for key, value in values.items():
            if key not in fields or observed[key] >= moment(fields[key]["at"]):
                fields[key] = {"value": value, "at": stamp(observed[key])}
        budget = report.interval_s * 2.2
        fresh = {key: item["value"] for key, item in fields.items()
                 if 0 <= (sampled - moment(item["at"])).total_seconds() <= budget}
        healthy = (all(key in values for key in ("battery", "radio", "registered", "self_test")) and
                   sampled <= now and fresh.get("battery", -1) > 10 and fresh.get("radio") is True and
                   fresh.get("registered") is True and fresh.get("self_test") == "pass" and
                   fresh.get("shutdown", "none") == "none")
        healthy_at = old["last_healthy_at"] if old else None
        if healthy:
            oldest = min(observed[key] for key in ("battery", "radio", "registered", "self_test"))
            healthy_at = stamp(max(oldest, moment(healthy_at))) if healthy_at else stamp(oldest)
        row = {"session": report.session, "seq": report.seq, "sampled_at": stamp(sampled),
               "received_at": stamp(now), "interval_s": report.interval_s, "fields": dumps(fields),
               "previous_battery": dumps(previous), "source": source,
               "last_healthy_at": healthy_at}
        if old:
            self.store.update("device_health", "device_id", device_id, row)
        else:
            self.store.insert("device_health", {"device_id": device_id, **row})
        return {"accepted": True, "ack_seq": report.seq}

    def network(self, postcode: str, active: bool, source: str) -> None:
        row = {"status": "outage" if active else "no_reported_outage", "checked_at": stamp(self.clock.now()), "source": source}
        if self.store.one("SELECT postcode FROM health_network WHERE postcode = ?", (postcode,)):
            self.store.update("health_network", "postcode", postcode, row)
        else:
            self.store.insert("health_network", {"postcode": postcode, **row})

    def loss(self, device_id: str, at: datetime, reason: str, network: dict | None = None) -> None:
        old = self.store.one("SELECT lost_at FROM health_losses WHERE device_id = ?", (device_id,))
        if old and at <= moment(old["lost_at"]):
            return
        health = self.store.one("SELECT * FROM device_health WHERE device_id = ?", (device_id,))
        device = self.store.one("SELECT last_test_at FROM devices WHERE id=?", (device_id,))
        if health or device:
            health = dict(health or {})
            health["last_test_at"] = device["last_test_at"] if device else None
            # Carrier notification may arrive after the device has already recovered. Never
            # back-date newer observations into the evidence before that loss.
            fields = json.loads(health.get("fields", "{}"))
            health["fields"] = dumps({key: item for key, item in fields.items() if moment(item["at"]) <= at})
            for key in ("last_healthy_at", "last_test_at"):
                if moment(health.get(key)) and moment(health[key]) > at:
                    health[key] = None
        row = {"lost_at": stamp(at), "received_at": stamp(self.clock.now()), "reason": reason,
               "snapshot": dumps(health), "network": dumps(network)}
        if old:
            self.store.update("health_losses", "device_id", device_id, row)
        else:
            self.store.insert("health_losses", {"device_id": device_id, **row})

    def analyze(self, device: dict, client: dict, case: dict | None, network: dict | None = None) -> dict:
        now = self.clock.now().astimezone(timezone.utc)
        health = self.store.one("SELECT * FROM device_health WHERE device_id = ?", (device["id"],))
        incident = self.store.one("SELECT * FROM health_losses WHERE device_id = ?", (device["id"],))
        lost = moment(incident["lost_at"]) if incident else None
        frozen = json.loads(incident["snapshot"]) if incident else health
        # Buffered telemetry received later cannot rewrite the evidence actually available at the loss.
        reference = frozen or {}
        fields = json.loads(reference.get("fields", "{}"))
        boundary = lost or now
        ttl = (reference.get("interval_s") or 900) * 2.2
        fresh = {key: item["value"] for key, item in fields.items()
                 if 0 <= (boundary - moment(item["at"])).total_seconds() <= ttl}
        known = [{"key": key, "label": LABELS[key], **item,
                  "fresh_at_loss": key in fresh} for key, item in fields.items()]
        sampled = moment(health["sampled_at"]) if health else None
        overdue = bool(sampled and (now - sampled).total_seconds() > health["interval_s"] * 2.2)
        current_fields = json.loads(health["fields"]) if health else {}
        current = {key: item for key, item in current_fields.items()
                   if 0 <= (now - moment(item["at"])).total_seconds() <= health["interval_s"] * 2.2}
        current_findings = []
        current_hardware_fault = current.get("self_test", {}).get("value") == "fail"
        if current_hardware_fault:
            current_findings.append({"title": "Current hardware self-test reports failure", "at": current["self_test"]["at"],
                                     "next_check": "Technical support should review this current fault even if the last loss had a different cause."})
        if current.get("battery", {}).get("value", 101) <= 10:
            current_findings.append({"title": "Current battery report is low", "at": current["battery"]["at"],
                                     "next_check": "Confirm the charger and current power state before declaring recovery complete."})
        net = (json.loads(incident["network"]) if incident else None) or network
        if not net:
            net = self.store.one("SELECT * FROM health_network WHERE postcode = ?", (client["postcode"],))
        # Outage lookups are shared by area; this module never makes a network call.
        if net and net.get("checked_at") and abs((boundary - moment(net["checked_at"])).total_seconds()) > 600:
            net = None
        if net and moment(net.get("started_at")) and moment(net["started_at"]) > boundary:
            net = {**net, "status": "outage_started_after_loss"}
        causes = []

        def cause(code, title, certainty, why, check, engineer="not_indicated"):
            causes.append({"code": code, "title": title, "certainty": certainty,
                           "evidence": why, "next_check": check, "engineer": engineer})

        if fresh.get("shutdown") in ("power_off", "radio_off"):
            title = "Power-off request reported" if fresh["shutdown"] == "power_off" else "Mobile-radio shutdown requested"
            cause("shutdown", title, "reported", ["The device sent a shutdown request before the link was lost."],
                  "Confirm the local power/radio setting, restore it, and run a fresh delivery test.")
        if fresh.get("self_test") == "fail":
            evidence = ["A recent hardware self-test reported failure."]
            if fresh.get("fault_code"):
                evidence.append(f"Provider/device fault code: {fresh['fault_code']} (interpret using the model's approved documentation).")
            cause("hardware", "Device self-test fault", "reported", evidence,
                  "Ask technical support to review the fault code; arrange an engineer or replacement if confirmed.", "recommended")
        if fresh.get("battery", 101) <= 10 and not fresh.get("mains", False):
            evidence = [f"Last reported battery was {fresh['battery']}%; no fresh external-power confirmation."]
            previous = json.loads(reference.get("previous_battery") or "null")
            if previous and previous["value"] > fresh["battery"]:
                evidence.append(f"Battery declined from {previous['value']}% to {fresh['battery']}% before loss.")
            cause("power", "Battery or power loss", "likely", evidence,
                  "Have someone confirm power and connect the approved charger, then verify a fresh alarm test.")
        if net and net["status"] == "outage":
            cause("network", "Area network outage", "likely", [f"A matching outage was observed ({net.get('source', 'Network Availability')}).",
                  "An outage can coexist with a device fault."],
                  "Wait for service restoration or verify a working backup; then require a fresh delivery test.")
        if fresh.get("rsrp_dbm", 0) <= -115:
            cause("coverage", "Weak mobile coverage or antenna problem", "possible",
                  [f"Last mobile RSRP was {fresh['rsrp_dbm']} dBm; this is a diagnostic threshold, not a fault code."],
                  "Check signal at the installation and antenna before changing the SIM or booking a visit.", "undetermined")
        if fresh.get("modem_failures", 0) >= 3:
            cause("registration", "Repeated modem registration failure", "possible",
                  [f"Device reported {fresh['modem_failures']} failed registrations."],
                  "Technical support should check SIM provisioning, registration logs and the approved restart procedure.", "undetermined")
        if fresh.get("boot_reason") in ("watchdog", "brownout"):
            cause("reset", "Recent unexpected reset", "possible", [f"Last boot reason was {fresh['boot_reason']}."],
                  "Check power stability and firmware logs. A previous reset alone does not explain this loss.", "undetermined")
        peers = self.store.one("SELECT COUNT(*) AS n FROM health_losses l JOIN devices d ON d.id=l.device_id "
                               "JOIN clients c ON c.id=d.client_id WHERE c.postcode=? AND d.carrier=? "
                               "AND l.device_id<>? AND l.lost_at BETWEEN ? AND ?",
                               (client["postcode"], device["carrier"], device["id"],
                                stamp(boundary - timedelta(minutes=3)), stamp(boundary + timedelta(minutes=3))))["n"]
        if peers >= 2 and not any(c["code"] == "network" for c in causes):
            cause("cluster", "Shared network or infrastructure issue", "possible",
                  [f"{peers} nearby alarms on the same carrier also lost connectivity within three minutes."],
                  "Check the shared outage and provider feed before dispatching individual engineers.", "undetermined")
        if overdue and not lost:
            cause("telemetry_timeout", "Health reports overdue", "reported",
                  ["The advertised health-report interval has been exceeded, including a jitter/loss allowance."],
                  "Check device connectivity and the shared provider feed. A missed heartbeat does not establish a hardware fault.", "undetermined")
        if not causes:
            evidence = ["Silence or a previously healthy snapshot cannot identify the current physical cause."]
            if net and net["status"] == "no_reported_outage":
                evidence.append("The cached area check reported no outage; this does not establish a device fault.")
            elif net and net["status"] == "area_outage_not_matching_device":
                evidence.append("An area outage exists, but it has not been matched to this device's location.")
            cause("unknown", "Cause not established" if lost or not device["connected"] or overdue else "No fault established",
                  "unknown", evidence,
                  "Check area service, request current device health if reachable, then contact the responsible person.", "undetermined")
        tested = moment(case.get("verified_at")) if case else None
        verified = bool(tested and (lost is None or tested > lost) and not current_hardware_fault)
        primary = causes[0]
        return {"device_id": device["id"], "as_of": stamp(now), "last_loss_at": incident["lost_at"] if incident else None,
                "loss_received_at": incident["received_at"] if incident else None,
                "loss_reason": incident["reason"] if incident else None,
                "last_healthy_at": reference.get("last_healthy_at"),
                "last_report_at": health["sampled_at"] if health else None, "health_overdue": overdue,
                "last_test_signal_at": reference.get("last_test_at") if incident else device.get("last_test_at"),
                "source": reference.get("source", "No device telemetry"), "network": net,
                "last_known_services": known, "causes": causes, "delivery_verified": verified,
                "current_findings": current_findings,
                "ranking": rank_causes(fresh, net, causes, silent=bool(lost) and not verified),
                "delivery_verified_at": case["verified_at"] if verified else None,
                "summary": primary["title"], "next_action": (
                    "Fresh delivery verified. Continue monitoring; the last-loss explanation remains in the history."
                    if verified else primary["next_check"]),
                "engineer": "recommended" if current_hardware_fault else "not_indicated" if verified else "recommended" if any(c["engineer"] == "recommended" for c in causes) else primary["engineer"],
                "limitations": "Health reports describe observed states. Missing or stale telemetry cannot prove a cause; sudden failures may send no final report."}
