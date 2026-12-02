"""Why is this alarm silent, and what is the cheapest action that can actually fix it?

Pure rules over evidence: no I/O, no model calls, no hidden device truth. The engine gathers the
evidence (Telstra and Cisco APIs, the provider's own feed, the rest of the fleet) and acts on the verdict.

What the network can and cannot tell us
- It can tell whose problem this is: the network (an outage), the subscription (a suspended or blocked
  SIM), the connection (a session the network still holds but nothing flows through), or the device
  (it is back on the network but says nothing, or it never came back).
- It cannot tell us anything about the person. Silence is never evidence of a medical event; only a
  pressed button is. A silence nothing explains is therefore treated as a welfare risk, by priority,
  and a person checks.

Why the action differs by cause (sources in docs/triage.md)
- A network reconnect (HSS Cancel Location) only reaches a SIM the network still has registered.
  For a SIM that is gone there is nothing to cancel.
- An SMS command is only delivered to an attached device.
- A SIM the device itself has marked invalid, or a tracking area it has put on its forbidden list,
  is cleared by a power cycle (or a 12 to 48 hour timer): that is why "switch it off and on" works.
- No restart fixes a suspended or blocked SIM, so the customer is never asked for one.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from .config import MELBOURNE

# Telstra IoT Loss of Connectivity `lossOfConnectReason` (dev.telstra.com, v1.0.0).
LOSS_REASONS = {
    0: "UE_DETACHED_MME", 1: "UE_DETACHED_SGSN",
    2: "MAX_DETECTION_TIME_EXPIRED_MME", 3: "MAX_DETECTION_TIME_EXPIRED_SGSN",
    4: "UE_PURGED_MME", 5: "UE_PURGED_SGSN",
    6: "DEREGISTERED", 7: "MAX_DETECTION_TIME_EXPIRED", 8: "PURGED",
}
SAID_GOODBYE = {0, 1, 6}   # the device (or the network on its behalf) detached: typical of a power-off
VANISHED = {2, 3, 7}       # nothing heard for the detection time: coverage, a hang, or abrupt power loss

# Telstra IoT Connectivity Service `serviceStatus`.
SIM_STATUS = {"AC": "active", "TS": "temporarily suspended", "TD": "temporarily disabled", "DE": "deactivated"}

STEP_WAIT, RESTART_WAIT = 8, 30           # minutes the engine waits after a remote step, and after a guided restart
RESTORING_WINDOW = timedelta(minutes=30)  # how long a slow area-wide recovery is given before we act anyway
LOW_BATTERY = 15

CAUSE_LABELS = {
    "network": "Network", "subscription": "SIM or plan", "connection": "Stale connection",
    "device": "Device", "power": "Power", "unknown": "Not established",
}


def parse_time(value) -> datetime | None:
    """ISO 8601 (Telstra) or 'yyyy-MM-dd HH:mm:ss.SSS+0000' (Control Center); None when absent or unreadable."""
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if not value or not isinstance(value, str):
        return None
    text = value.strip().replace("Z", "+00:00")
    if " " in text and "T" not in text:
        text = text.replace(" ", "T", 1)
    if len(text) > 5 and text[-5] in "+-" and text[-3] != ":":
        text = text[:-2] + ":" + text[-2:]
    try:
        result = datetime.fromisoformat(text)
    except ValueError:
        return None
    return result if result.tzinfo else result.replace(tzinfo=timezone.utc)


@dataclass
class Evidence:
    now: datetime
    reference: datetime                 # when the alarm should have been back: restoration, or when the silence began
    on_telstra: bool = True
    outage: str = "none"                # Network Availability at the alarm: "current" | "restored" | "none"
    loss_reason: int | None = None      # Loss of Connectivity reason code
    sim: dict | None = None             # IoT Connectivity Service record (serviceStatus, isBlocked, lastConnected, imei)
    session: dict | None = None         # Control Center sessionInfo (dateSessionStarted, dateSessionEnded)
    feed_connected: bool = False        # the provider's platform has heard from the alarm since the reference time
    peers_total: int = 0                # other alarms in the same outage...
    peers_back: int = 0                 # ...and how many of them are back
    battery: int | None = None          # last health reading before the loss, where the provider sends any
    mains: bool | None = None
    shutdown: str | None = None
    known_imei: str | None = None
    can_reset: bool = False             # a network reconnect action exists for this SIM
    can_command: bool = False           # this model accepts an SMS command
    tried: tuple[str, ...] = ()
    restart_confirmed: bool = False     # a person says they restarted it


def _clock(value: datetime | None) -> str:
    return value.astimezone(MELBOURNE).strftime("%H:%M") if value else "an unknown time"  # the console's clock


def diagnose(e: Evidence) -> dict:
    lines: list[dict] = []
    ruled_out: list[str] = []
    skipped: list[dict] = []

    def saw(text: str, source: str) -> None:
        lines.append({"text": text, "source": source})

    def verdict(code: str, title: str, cause: str, confidence: str, action: str, why: str, *,
                contact: bool, source: str = "CheckBack rules") -> dict:
        return {"code": code, "title": title, "cause": cause, "cause_label": CAUSE_LABELS[cause],
                "confidence": confidence, "action": action, "why_action": why, "customer_contact": contact,
                "evidence": lines, "ruled_out": ruled_out, "skipped": skipped, "source": source}

    def skip(rung: str, why: str) -> None:
        """A step the fixed ladder would have spent time on, which the evidence shows cannot work."""
        if rung in e.tried:
            return
        # Minutes the old fixed order would have waited on it: it nudged every SIM the provider's feed
        # had not heard from, and sent an SMS command to every model that accepts one.
        minutes = {"nudge": 0 if e.feed_connected else STEP_WAIT, "device_command": STEP_WAIT if e.can_command else 0,
                   "guided_restart": RESTART_WAIT}.get(rung, 0)
        skipped.append({"rung": rung, "why": why, "minutes": minutes})

    if not e.on_telstra:
        saw("This SIM is on another network, so Telstra has no view of it.", "CheckBack rules")
        action = "device_command" if e.can_command and "device_command" not in e.tried else "guided_restart"
        return verdict("NOT_VISIBLE", "No network view of this SIM", "unknown", "unknown", action,
                       "Without network evidence the only options are a device command or a person.",
                       contact=action == "guided_restart")

    if e.outage == "current":
        saw("Telstra reports a current outage where this alarm is.", "Network Availability")
        return verdict("AREA_OUTAGE", "Area outage in progress", "network", "confirmed", "wait",
                       "Nothing done to the SIM or the device can help until service is restored.",
                       contact=False, source="Network Availability")
    ruled_out.append("Area outage: Telstra reports service restored here." if e.outage == "restored"
                     else "Area outage: Telstra reports none at this location.")

    sim = e.sim or {}
    status = sim.get("serviceStatus")
    if sim and (sim.get("isBlocked") or (status and status != "AC")):
        state = "blocked" if sim.get("isBlocked") else SIM_STATUS.get(status, status)
        saw(f"The SIM is {state} (serviceStatus {status or 'AC'}, isBlocked {str(bool(sim.get('isBlocked'))).lower()}).",
            "IoT Connectivity Service")
        skip("guided_restart", "Restarting the alarm cannot bring a suspended or blocked SIM back.")
        return verdict("SIM_BLOCKED", f"SIM {state}", "subscription", "confirmed", "sim_admin",
                       "Fix the SIM or its plan with Telstra. The customer is not asked to do anything.",
                       contact=False, source="IoT Connectivity Service")
    if sim:
        ruled_out.append("SIM or plan: the SIM is active and not blocked.")
    if e.known_imei and sim.get("imei") and sim["imei"] != e.known_imei:
        saw(f"The SIM is now in a different device (IMEI ends {sim['imei'][-4:]}, expected {e.known_imei[-4:]}).",
            "IoT Connectivity Service")
        return verdict("SIM_MOVED", "SIM is in a different device", "device", "confirmed", "person",
                       "Someone has moved the SIM. A person checks which device the client is wearing.",
                       contact=True, source="IoT Connectivity Service")

    last = parse_time(sim.get("lastConnected"))
    session = e.session or {}
    started, ended = parse_time(session.get("dateSessionStarted")), parse_time(session.get("dateSessionEnded"))
    in_session = bool(session) and started is not None and ended is None
    back_on_network = (last is not None and last > e.reference) or (started is not None and started > e.reference)

    if back_on_network or e.feed_connected:
        if back_on_network:
            when = max(t for t in (last, started) if t and t > e.reference)
            saw(f"The SIM is back on the network (connected at {_clock(when)}).",
                "Control Center" if started and started > e.reference else "IoT Connectivity Service")
        if e.feed_connected:
            saw("The provider's platform has heard from the alarm, but no fresh test has arrived.", "Provider test feed")
        else:
            saw("Nothing from the alarm has reached the monitoring platform since.", "Provider test feed")
        ruled_out.append("Connection: the SIM re-attached by itself, so a network reconnect would add nothing.")
        skip("nudge", "The SIM is already back on the network.")
        if e.can_command and "device_command" not in e.tried:
            return verdict("CONNECTED_NO_TEST", "On the network, but the alarm is not reporting", "device", "likely",
                           "device_command", "The SIM is attached, so an SMS command will be delivered: ask the "
                           "alarm to report or restart itself.", contact=False, source=lines[0]["source"])
        return verdict("CONNECTED_NO_TEST", "On the network, but the alarm is not reporting", "device", "likely",
                       "guided_restart", "It is connected, so a single test press is enough. A person asks for one.",
                       contact=True, source=lines[0]["source"])

    if in_session:
        saw(f"The network still holds a data session opened at {_clock(started)}, before the interruption, "
            f"and it never ended.", "Control Center")
        saw(f"Nothing has moved on the SIM since {_clock(last or e.reference)}.", "IoT Connectivity Service")
        if e.can_reset and "nudge" not in e.tried:
            return verdict("STALE_SESSION", "Stale session held by the network", "connection", "likely", "nudge",
                           "The SIM is still registered, so a network reconnect reaches it and makes it attach "
                           "afresh. Nobody is contacted.", contact=False, source="Control Center")
        if e.can_command and "device_command" not in e.tried:
            return verdict("STALE_SESSION", "Stale session held by the network", "connection", "likely",
                           "device_command", "The SIM is still registered, so an SMS command will be delivered: "
                           "ask the alarm to restart itself.", contact=False, source="Control Center")
        return verdict("STALE_SESSION", "Stale session held by the network", "connection", "likely",
                       "guided_restart", "No remote fix is left for this SIM, so a person restarts the alarm.",
                       contact=True, source="Control Center")

    if not sim and not session:
        saw("No SIM record or session evidence is available for this alarm.", "CheckBack rules")
        if e.loss_reason is not None:
            saw(f"Telstra's loss event gave reason {e.loss_reason} ({LOSS_REASONS.get(e.loss_reason, 'unknown')}).",
                "Loss of Connectivity")
        return verdict("NO_NETWORK_VIEW", "Cause not established", "unknown", "unknown", "guided_restart",
                       "With no view of the SIM, a person checks the alarm.", contact=True)

    # The SIM is fine and the area is fine, but this device has not come back.
    if last:
        saw(f"The SIM is active but was last on the network at {_clock(last)}, before the interruption.",
            "IoT Connectivity Service")
    if session and ended:
        saw(f"Its last data session ended at {_clock(ended)} and no new one has started.", "Control Center")
    if e.peers_total:
        saw(f"{e.peers_back} of the {e.peers_total} other alarms in this outage are already back.", "CheckBack rules")
    skip("nudge", "A network reconnect only reaches a SIM that is still registered. This one is not.")
    skip("device_command", "An SMS cannot be delivered to a device that is not attached.")

    if (e.outage == "restored" and e.peers_total >= 4 and e.peers_back * 2 < e.peers_total
            and e.now - e.reference < RESTORING_WINDOW):
        return verdict("AREA_STILL_RECOVERING", "The area is still coming back", "network", "likely", "wait",
                       "Most alarms here are still returning. Calling or resetting now would add load and "
                       "tell us nothing.", contact=False)

    if e.restart_confirmed or "guided_restart" in e.tried:
        saw("A restart was already asked for and the device still has not attached.", "Person")
        return verdict("DEVICE_FAULT", "Device fault", "device", "likely", "visit",
                       "A restart did not bring it back, so it needs a technician or a replacement.", contact=True)

    powered_down = (e.shutdown == "power_off" or (e.battery is not None and e.battery <= LOW_BATTERY and not e.mains)
                    or (e.outage == "none" and e.loss_reason in SAID_GOODBYE))
    if powered_down:
        if e.shutdown == "power_off":
            saw("The alarm reported a power-off before it disconnected.", "Provider test feed")
        elif e.battery is not None and e.battery <= LOW_BATTERY:
            saw(f"Its last battery reading before the loss was {e.battery}%, off the charger.", "Provider test feed")
        else:
            saw(f"It detached cleanly (reason {e.loss_reason}, {LOSS_REASONS.get(e.loss_reason)}), as a device "
                f"does when it is switched off or its battery runs out.", "Loss of Connectivity")
        return verdict("POWERED_DOWN", "Switched off or out of battery", "power", "likely", "guided_charge",
                       "It needs power, not a reset: a person is asked to put it on its charger and switch it on.",
                       contact=True, source=lines[-1]["source"])

    if e.loss_reason in VANISHED:
        saw(f"It dropped without detaching (reason {e.loss_reason}, {LOSS_REASONS.get(e.loss_reason)}).",
            "Loss of Connectivity")
    return verdict("DEVICE_NOT_RETURNING", "The device has not tried to come back", "device", "likely",
                   "guided_restart", "Only a power cycle clears a modem that has locked itself out, so a person "
                   "restarts it now instead of after two remote steps that cannot reach it.", contact=True,
                   source=lines[0]["source"])
