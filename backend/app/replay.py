"""Offline Telstra answers: the real sandbox responses recorded in fixtures/sandbox.json.

The sandbox answers by input, not by geometry:
- Network Availability returns fixed sample records per postcode (Footscray 3011 current,
  Scarborough 6019 past, Prospect 5082 planned, everything else empty).
- Location Verification answers by phone number: +61400002001 FALSE, +61400002002 PARTIAL,
  any other number TRUE. Location Retrieval gives a polygon for +61400002001, else a circle.
- Loss of Connectivity accepts subscriptions and keeps no state.

Replaying those exact answers keeps the offline demo identical to the live one. Outage
dates are moved forward by whole days so the recorded records sit around "today".
"""
from __future__ import annotations

import copy
import json
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "sandbox.json"
NUMBER_RESULTS = {"61400002001": "false", "61400002002": "partial"}
BUCKETS = ("current", "past", "near_future", "far_future")


def _shift_na_timestamp(value: str | None, days: int) -> str | None:
    """Move '2026-11-30 15:49:19 Australia/Melbourne' by whole days, keeping time and zone."""
    if not value:
        return value
    core, _, zone = value.strip().rpartition(" ")
    dt = datetime.strptime(core, "%Y-%m-%d %H:%M:%S") + timedelta(days=days)
    return f"{dt:%Y-%m-%d %H:%M:%S} {zone}"


class SandboxReplay:
    def __init__(self, path: Path = FIXTURE) -> None:
        self.data = json.loads(path.read_text(encoding="utf-8"))
        self.captured = datetime.fromisoformat(self.data["captured_at"]).date()

    def _label(self, phone: str) -> str:
        return NUMBER_RESULTS.get(phone.lstrip("+"), "default")

    def network_status(self, postcode: str, today: date | None = None) -> dict:
        body = copy.deepcopy(self.data["network_availability"].get(postcode) or {
            "status": 200, **{b: [] for b in BUCKETS}})
        days = ((today or date.today()) - self.captured).days
        for bucket in BUCKETS:
            for item in body.get(bucket) or []:
                item["start_timestamp"] = _shift_na_timestamp(item.get("start_timestamp"), days)
                item["end_timestamp"] = _shift_na_timestamp(item.get("end_timestamp"), days)
        body["correlation-id"] = str(uuid.uuid4())
        body.pop("timestamp", None)
        return body

    def location_verify(self, phone: str, now_iso: str) -> dict:
        body = copy.deepcopy(self.data["location_verification"][self._label(phone)])
        body["lastLocationTime"] = now_iso
        body.pop("sandbox", None)
        return body

    def location_retrieve(self, phone: str, now_iso: str) -> dict:
        body = copy.deepcopy(self.data["location_retrieval"][self._label(phone)])
        body["lastLocationTime"] = now_iso
        body.pop("sandbox", None)
        return body

    def loc_subscribe(self, msisdns: list[str], callback: str) -> dict:
        # Same shape and deterministic ID pattern as the sandbox's own 201 response.
        return {
            "correlation-id": str(uuid.uuid4()), "status": 201, "message": "successful",
            "subscriptions": [
                {"subscriptionId": f"00000000-0000-4000-8000-0{m.lstrip('+')[-11:]:0>11}", "msisdn": m.lstrip("+"),
                 "status": 201, "notificationDestination": callback}
                for m in msisdns
            ],
        }


replay = SandboxReplay()
