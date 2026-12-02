"""The demo's network twin: what the mobile network would know about each simulated SIM.

SIMULATED, and labelled so wherever it is shown. It answers in the documented format of two real APIs:
- Telstra IoT Connectivity Service v2 (`GET /v2/services?msisdn=`): serviceStatus, isBlocked, lastConnected, imei...
- Cisco IoT Control Center REST (`GET /rws/api/v1/devices/{iccid}/sessionInfo`): dateSessionStarted, dateSessionEnded.

The twin only records what the simulated devices actually did (dropped, attached, sent data). CheckBack
never reads a device's hidden behaviour: it reads this, exactly as it would read the real APIs.
A reconnect and an SMS only take effect when the network could really deliver them.
"""
from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone

FAULTS = ("sim_suspended", "sim_blocked", "stale_session", "app_hung", "powered_off", "clear")


def _utc(value: datetime) -> datetime:
    return value.astimezone(timezone.utc)


def icm_time(value: datetime) -> str:
    return _utc(value).strftime("%Y-%m-%dT%H:%M:%SZ")


def cc_time(value: datetime | None) -> str | None:
    return _utc(value).strftime("%Y-%m-%d %H:%M:%S.000+0000") if value else None


class NetworkTwin:
    def __init__(self, clock, devices: list[dict], truth: dict[str, dict], seed: int = 23) -> None:
        self.clock, self.truth = clock, truth
        self.rng = random.Random(seed)  # its own generator: the scripted story's timings must not shift
        self.sims: dict[str, dict] = {}
        for index, dev in enumerate(devices):
            if dev["carrier"] != "Telstra":
                continue
            self.sims[dev["id"]] = {
                "msisdn": dev["msisdn"], "imsi": dev.get("imsi") or f"50501{index:010d}",
                "iccid": dev.get("iccid") or f"896101{index:013d}", "imei": dev.get("imei") or f"35693803{index:07d}",
                "status": "AC", "blocked": False, "mode": "ok",
                "session_start": clock.start - timedelta(hours=self.rng.uniform(2, 30)), "session_end": None,
                "last_connected": clock.start, "data_calls": self.rng.randint(40, 400),
                "ip": f"10.{64 + index // 250}.{index % 250}.{self.rng.randint(2, 250)}",
            }

    # ------------------------------------------------ what the simulated devices do
    def dropped(self, dev_id: str, stale: bool = False) -> None:
        """The SIM falls off the network. `stale`: the gateway never tears the old session down."""
        rec = self.sims.get(dev_id)
        if not rec:
            return
        now = self.clock.now()
        rec["last_connected"] = now
        if stale:
            rec["mode"] = "stale"
        else:
            rec["mode"], rec["session_end"] = "gone", now

    def attached(self, dev_id: str, app_hung: bool = False) -> None:
        """The modem attaches and opens a new session. `app_hung`: the alarm software stays silent."""
        rec = self.sims.get(dev_id)
        if not rec:
            return
        now = self.clock.now()
        rec.update(session_start=now, session_end=None, last_connected=now,
                   mode="app_hung" if app_hung else "ok", data_calls=rec["data_calls"] + 1)

    def activity(self, dev_id: str) -> None:
        rec = self.sims.get(dev_id)
        if rec and rec["session_end"] is None and rec["mode"] != "stale":
            rec["last_connected"] = self.clock.now()

    def _sync(self, dev_id: str) -> dict | None:
        """Keep the twin in step with devices changed by the interactive simulator (power, radio...)."""
        rec = self.sims.get(dev_id)
        if not rec or rec["mode"] in ("stale", "app_hung"):
            return rec
        online = bool(self.truth.get(dev_id, {}).get("online"))
        if online and rec["session_end"] is not None:
            self.attached(dev_id)
        elif not online and rec["session_end"] is None:
            self.dropped(dev_id)
        return rec

    # ------------------------------------------------ what the network can do to a SIM
    def registered(self, dev_id: str) -> bool:
        rec = self._sync(dev_id)
        return bool(rec and rec["session_end"] is None and rec["status"] == "AC" and not rec["blocked"])

    def reset(self, dev_id: str) -> bool:
        """Cancel Location: the network drops its registration. Only possible while one exists."""
        if not self.registered(dev_id):
            return False
        rec = self.sims[dev_id]
        rec["session_end"] = self.clock.now()
        return True

    def set_fault(self, dev_id: str, fault: str) -> None:
        """Demo control: put a SIM into a state a provider meets in daily operations."""
        rec = self.sims[dev_id]
        now = self.clock.now()
        rec.update(status="AC", blocked=False)
        if fault == "sim_suspended":
            rec.update(status="TS", session_end=now, last_connected=now, mode="gone")
        elif fault == "sim_blocked":
            rec.update(blocked=True, session_end=now, last_connected=now, mode="gone")
        elif fault == "stale_session":
            rec.update(session_end=None, last_connected=now, mode="stale")
        elif fault == "app_hung":
            rec.update(session_start=now, session_end=None, last_connected=now, mode="app_hung")
        elif fault == "powered_off":
            rec.update(session_end=now, last_connected=now, mode="gone")
        else:
            rec.update(session_start=now, session_end=None, last_connected=now, mode="ok")

    # ------------------------------------------------ answers in the real APIs' documented formats
    def service_record(self, dev_id: str) -> dict | None:
        rec = self._sync(dev_id)
        if not rec:
            return None
        return {
            "imsi": rec["imsi"], "accountNumber": "DEMO-0001", "msisdn": rec["msisdn"],
            "serialNumber": rec["iccid"], "iccid": rec["iccid"], "imei": rec["imei"],
            "serviceStatus": rec["status"], "lastConnected": icm_time(rec["last_connected"]),
            "isBlocked": rec["blocked"], "planType": "STANDARD", "dataCallCount": rec["data_calls"],
            "cellName": "FOOTSCRAY-DEMO", "cellLatitude": "-37.8008", "cellLongitude": "144.8990",
            "sourceSystem": "B2B", "apn": "telstra.m2m", "rat": "LTE",
        }

    def services_response(self, dev_id: str) -> dict | None:
        record = self.service_record(dev_id)
        return {"sims": [record], "count": 1} if record else None

    def session_info(self, dev_id: str) -> dict | None:
        rec = self._sync(dev_id)
        if not rec:
            return None
        return {"iccid": rec["iccid"], "ipAddress": rec["ip"] if rec["session_end"] is None else None,
                "ipv6Address": None, "dateSessionStarted": cc_time(rec["session_start"]),
                "dateSessionEnded": cc_time(rec["session_end"])}
