"""A provider's own alarm fleet, loaded from a CSV export (operations mode).

One row per alarm. Most monitoring platforms can export this from their client list.

Required columns: client_id, name, suburb, state, postcode, lat, lon, device_id, msisdn, carrier, model
Optional columns: age, lives_alone (yes/no), risk (low/medium/high), monitoring (centre/family),
                  contact_name, contact_phone, kind (home_unit/mobile_pendant),
                  backup_route (none/ethernet/wifi/unknown), battery_hours,
                  iccid (for Control Center session lookups), imei (to spot a SIM moved to another device)

Template: examples/fleet-example.csv. Unknown device models are accepted with generic restart steps;
the provider replaces those with its approved procedure.
"""
from __future__ import annotations

import csv
import io
import re

from .catalog import DEVICE_MODELS, EXAMPLE_NOTE

REQUIRED = ("client_id", "name", "suburb", "state", "postcode", "lat", "lon",
            "device_id", "msisdn", "carrier", "model")
STATES = {"ACT", "NSW", "NT", "QLD", "SA", "TAS", "VIC", "WA"}
MAX_ROWS = 20000
ID = re.compile(r"^[A-Za-z0-9_-]{1,12}$")  # ids appear in page addresses (/family/<id>), so keep them short


class FleetError(ValueError):
    """The file can't be used; the message says which lines to fix."""


def _yes(value: str) -> bool:
    return value.strip().lower() in ("1", "y", "yes", "true")


def _msisdn(value: str) -> str:
    digits = "".join(ch for ch in value if ch.isdigit())
    if digits.startswith("0") and len(digits) == 10:  # Australian mobile written locally: 04xx xxx xxx
        digits = "61" + digits[1:]
    if not 8 <= len(digits) <= 15:
        raise ValueError(f"msisdn {value!r} isn't a phone number")
    return digits


def _model(name: str, kind: str) -> str:
    if name not in DEVICE_MODELS:
        DEVICE_MODELS[name] = {
            "maker": name.split(" ")[0], "kind": kind, "remote_command": None, "test_route": "monitoring centre",
            "restart_steps": ["Ask the client to switch the alarm off and on again.",
                              "Wait for the network light.",
                              "Ask the client to press the alarm button for a test call."],
            "escalation": ["Callback", "Technical support", "Technician visit"],
            "note": EXAMPLE_NOTE,
        }
    return name


def _row(row: dict[str, str]) -> tuple[dict, dict]:
    for col in REQUIRED:
        if not row.get(col):
            raise ValueError(f"{col} is empty")
    for col in ("client_id", "device_id"):
        if not ID.match(row[col]):
            raise ValueError(f"{col} {row[col]!r} must be 1-12 letters, digits, - or _")
    state = row["state"].upper()
    if state not in STATES:
        raise ValueError(f"state {row['state']!r} isn't an Australian state code")
    if not re.fullmatch(r"\d{4}", row["postcode"]):
        raise ValueError(f"postcode {row['postcode']!r} must be four digits")
    lat, lon = float(row["lat"]), float(row["lon"])
    if not (-44.5 <= lat <= -9 and 112 <= lon <= 154.5):
        raise ValueError(f"lat/lon {lat}, {lon} is outside Australia")
    risk = (row.get("risk") or "medium").lower()
    if risk not in ("low", "medium", "high"):
        raise ValueError(f"risk {risk!r} must be low, medium or high")
    monitoring = (row.get("monitoring") or "centre").lower()
    if monitoring not in ("centre", "family"):
        raise ValueError(f"monitoring {monitoring!r} must be centre or family")
    kind = (row.get("kind") or "").lower()
    model = row["model"]
    if model in DEVICE_MODELS:
        kind = DEVICE_MODELS[model]["kind"]
    elif kind not in ("home_unit", "mobile_pendant"):
        kind = "mobile_pendant"
    backup = (row.get("backup_route") or "none").lower()
    if backup not in ("none", "ethernet", "wifi", "unknown"):
        raise ValueError(f"backup_route {backup!r} must be none, ethernet, wifi or unknown")
    carrier = "Telstra" if row["carrier"].strip().lower() == "telstra" else row["carrier"].strip()
    msisdn = _msisdn(row["msisdn"])
    client = {
        "id": row["client_id"], "name": row["name"], "age": int(row["age"]) if row.get("age") else None,
        "suburb": row["suburb"].upper(), "state": state, "postcode": row["postcode"], "lat": lat, "lon": lon,
        "lives_alone": int(_yes(row.get("lives_alone", ""))), "risk": risk, "monitoring": monitoring,
        "contact_name": row.get("contact_name") or None, "contact_phone": row.get("contact_phone") or None,
        "spotlight": None, "story": None,
    }
    device = {
        "id": row["device_id"], "client_id": row["client_id"], "msisdn": msisdn, "sandbox_msisdn": msisdn,
        "model": _model(model, kind), "kind": kind, "carrier": carrier, "backup_route": backup,
        "backup_status": "configured" if backup in ("ethernet", "wifi") else "not_recorded",
        "battery_hours": float(row["battery_hours"]) if row.get("battery_hours") else 24.0,
        "connected": 1, "last_test_seq": 0,
        "iccid": "".join(ch for ch in row.get("iccid", "") if ch.isdigit()) or None,
        "imei": "".join(ch for ch in row.get("imei", "") if ch.isdigit()) or None,
    }
    return client, device


def load_fleet(text: str) -> tuple[list[dict], list[dict]]:
    """Clients and devices from CSV text. Raises FleetError listing every problem (up to 20)."""
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
    headers = [(h or "").strip().lower() for h in reader.fieldnames or []]
    missing = [c for c in REQUIRED if c not in headers]
    if missing:
        raise FleetError(f"Missing columns: {', '.join(missing)}")
    clients: dict[str, dict] = {}
    devices: list[dict] = []
    seen_devices: set[str] = set()
    seen_numbers: set[str] = set()
    errors: list[str] = []
    for line, raw in enumerate(reader, start=2):
        row = {(k or "").strip().lower(): (v or "").strip() for k, v in raw.items() if k is not None}
        if not any(row.values()):
            continue
        if len(devices) >= MAX_ROWS:
            errors.append(f"more than {MAX_ROWS} alarms: split the file")
            break
        try:
            client, device = _row(row)
            if device["id"] in seen_devices:
                raise ValueError(f"device_id {device['id']} appears twice")
            if device["msisdn"] in seen_numbers:
                raise ValueError(f"msisdn for {device['id']} appears twice")
        except (ValueError, KeyError) as exc:
            errors.append(f"line {line}: {exc}")
            if len(errors) >= 20:
                break
            continue
        clients.setdefault(client["id"], client)
        seen_devices.add(device["id"])
        seen_numbers.add(device["msisdn"])
        devices.append(device)
    if errors:
        raise FleetError("; ".join(errors))
    if not devices:
        raise FleetError("The file has no alarms")
    return list(clients.values()), devices
