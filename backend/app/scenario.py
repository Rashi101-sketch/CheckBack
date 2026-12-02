"""The v3 demo scenario: one provider's mixed alarm fleet in and around Footscray VIC 3011.

The outage itself is NOT invented here: it is built from the Network Availability record the
sandbox returns for Footscray (live) or from the recorded copy of it (offline). Everything about
the clients and devices is synthetic and labelled as such in the UI.
"""
from __future__ import annotations

import random
from datetime import datetime, timedelta
from typing import Any

from . import geo
from .catalog import DEVICE_MODELS
from .engine import from_na

AREA = {"suburb": "Footscray", "state": "VIC", "postcode": "3011"}
LEAD_IN = timedelta(minutes=15)  # the demo clock starts this long before the outage


def outage_from_record(item: dict, source: str) -> dict[str, Any]:
    """Turn a Network Availability record into the scenario's outage."""
    start = from_na(item["start_timestamp"])
    end = from_na(item.get("end_timestamp")) or (start + timedelta(hours=2))
    return {
        "suburb": item.get("suburb") or AREA["suburb"], "state": item.get("state") or AREA["state"],
        "postcode": item.get("postcode") or AREA["postcode"],
        "start": start, "end": end,
        "root_cause": item.get("root_cause") or "Telstra Network",
        "is_planned": bool(item.get("is_planned")), "technology": item.get("technology") or "4G",
        "description": item.get("description") or "",
        "affected_area": item.get("affected_area"),  # the sandbox sends none today
        "source": source,  # 'live' or 'replay'
        "record": item,
    }


def chapters(outage: dict) -> list[dict]:
    """Story moments for judge mode, as clock times relative to the real record."""
    s, e = outage["start"], outage["end"]
    return [
        {"id": "before", "label": "Before", "at": s - timedelta(minutes=10),
         "caption": "A normal afternoon: every alarm in Footscray has checked in."},
        {"id": "outage", "label": "Outage", "at": s + timedelta(minutes=6),
         "caption": "Telstra reports a mobile outage in Footscray 3011. Alarm SIMs drop off the network."},
        {"id": "ken", "label": "Ken", "at": s + timedelta(minutes=46),
         "caption": "Ken's pendant goes silent, but the network says he isn't in the outage area. A person checks on him now."},
        {"id": "restore", "label": "Restore", "at": e + timedelta(minutes=1),
         "caption": "Service is back. The network is fine, but are the alarms?"},
        # 25 minutes in: Telstra has reported restoration, the 15-minute wait is over, the diagnosis has run,
        # the remote fixes have landed and Arthur's text is out.
        {"id": "recovery", "label": "Recovery", "at": e + timedelta(minutes=25),
         "caption": "Most alarms proved themselves or were fixed with nobody called. Arthur's never came back, so CheckBack skipped the remote steps and drafted a text to his daughter Sam."},
        {"id": "proof", "label": "Proof", "at": e + timedelta(minutes=90),
         "caption": "Same outage, three ways."},
    ]


def _msisdn(n: int) -> str:
    return f"614000{n:05d}"


# id, name, age, monitoring, contact, model, backup, profile, story; position in Footscray unless "away".
SPOTLIGHT: list[dict[str, Any]] = [
    dict(id="C001", name="Joan", age=84, lat=-37.7990, lon=144.8960, lives_alone=1, risk="medium",
         monitoring="centre", contact_name="", contact_phone="", model="Tunstall Lifeline Digital",
         backup_route="none", backup_status="not_recorded", battery_hours=72, profile="auto", spotlight="A",
         story="Home unit. Comes back by itself and sends a fresh test."),
    dict(id="C002", name="Arthur", age=79, lat=-37.8030, lon=144.8935, lives_alone=1, risk="high",
         monitoring="family", contact_name="Sam (daughter)", contact_phone="04xx xxx 218",
         model="LiveLife 4GX pendant", backup_route="none", backup_status="not_recorded", battery_hours=36,
         profile="needs_restart", spotlight="B", sandbox_msisdn="61412345678",
         story="Lives alone. His pendant is stuck after the outage; his daughter Sam restarts it."),
    dict(id="C003", name="Margaret", age=88, lat=-37.8065, lon=144.9010, lives_alone=1, risk="high",
         monitoring="centre", contact_name="Neighbour: Lee", contact_phone="04xx xxx 907", model="Tunstall Gem5",
         backup_route="none", backup_status="not_recorded", battery_hours=48, profile="broken", spotlight="C",
         story="Her pendant won't come back even after a restart. Field support takes it."),
    dict(id="C004", name="Ken", age=76, lat=-37.7955, lon=144.9045, lives_alone=0, risk="medium",
         monitoring="centre", contact_name="Wife: Pat", contact_phone="04xx xxx 330",
         model="Generic 4G pendant (SMS commands)", backup_route="none", backup_status="not_recorded",
         battery_hours=40, profile="away_unexplained", spotlight="D", sandbox_msisdn="61400002001",
         away_lat=-37.8136, away_lon=144.9631,
         story="Out in the city when his pendant goes silent. Not explained by the outage, so someone checks now."),
    dict(id="C005", name="Rose", age=81, lat=-37.8010, lon=144.9080, lives_alone=1, risk="medium",
         monitoring="centre", contact_name="", contact_phone="", model="Tunstall Lifeline Digital",
         backup_route="ethernet", backup_status="configured", battery_hours=72, profile="backup_ok", spotlight="E",
         story="Home unit with an Ethernet backup: her alerts keep getting through."),
    dict(id="C006", name="Bill", age=90, lat=-37.7975, lon=144.8890, lives_alone=1, risk="high",
         monitoring="family", contact_name="Jo (son)", contact_phone="04xx xxx 554", model="LiveLife 4GX pendant",
         backup_route="none", backup_status="not_recorded", battery_hours=36, profile="auto", carrier="Other network",
         spotlight="F", story="Another network's SIM: Telstra can't see it, so it waits for the daily test."),
    dict(id="C007", name="Dev", age=72, lat=-37.8120, lon=144.8840, lives_alone=0, risk="low",
         monitoring="centre", contact_name="Son: Ravi", contact_phone="04xx xxx 662", model="Tunstall Gem5",
         backup_route="none", backup_status="not_recorded", battery_hours=48, profile="auto", spotlight="G",
         sandbox_msisdn="61400002002",
         story="At the edge of the outage area (partial match), so CheckBack treats him as possibly affected."),
]

FIRST_NAMES = [
    "Alice", "Betty", "Colin", "Dorothy", "Edna", "Frank", "Gwen", "Harold", "Irene", "Jack",
    "Kathleen", "Leonard", "Mavis", "Norman", "Olive", "Peter", "Queenie", "Ronald", "Shirley",
    "Trevor", "Una", "Victor", "Winifred", "Yvonne", "Albert", "Beryl", "Cyril", "Doris", "Elsie",
    "Fred", "Grace", "Hector", "Ivy", "June", "Keith", "Lorna", "Maurice", "Nancy", "Oscar", "Pearl",
    "Ray", "Stella", "Tom", "Vera", "Walter", "Zelda",
]

# How the 42 other Telstra alarms in Footscray behave after the outage.
BACKGROUND_PROFILES = (["auto"] * 24 + ["old_data"] * 5 + ["needs_nudge"] * 6 + ["needs_command"] * 3
                       + ["needs_restart"] * 4)

OUTSIDE_SPOTS = [
    (-37.7990, 144.8735, "WEST FOOTSCRAY", "3012"),
    (-37.8085, 144.8722, "WEST FOOTSCRAY", "3012"),
    (-37.8190, 144.8905, "YARRAVILLE", "3013"),
    (-37.7750, 144.8875, "MARIBYRNONG", "3032"),
    (-37.7935, 144.9295, "KENSINGTON", "3031"),
    (-37.7865, 144.8560, "BRAYBROOK", "3019"),
]
OTHER_NETWORK_EXTRA = 4


def _random_point_in(rings: list[geo.Ring], rng: random.Random) -> tuple[float, float]:
    lons = [p[0] for r in rings for p in r]
    lats = [p[1] for r in rings for p in r]
    while True:
        lat, lon = rng.uniform(min(lats), max(lats)), rng.uniform(min(lons), max(lons))
        # keep a margin from the outline so pins sit clearly inside
        if geo.point_in_area(lat, lon, rings) and all(
                geo.haversine_m(lat, lon, p[1], p[0]) > 180 for r in rings for p in r):
            return round(lat, 5), round(lon, 5)


def build_fleet(seed: int = 7) -> tuple[list[dict], list[dict], dict[str, dict]]:
    """Return (clients, devices, truth). truth is what only the simulator knows."""
    rng = random.Random(seed)
    rings = geo.approx_postcode_area(AREA["postcode"])
    clients: list[dict] = []
    devices: list[dict] = []
    truth: dict[str, dict] = {}

    def add(c: dict, suburb: str = "FOOTSCRAY", postcode: str = "3011") -> None:
        model = DEVICE_MODELS[c["model"]]
        n = len(devices) + 101
        dev_id = f"D{n:03d}"
        carrier = c.get("carrier", "Telstra")
        clients.append({
            "id": c["id"], "name": c["name"], "age": c["age"], "suburb": suburb, "state": "VIC",
            "postcode": postcode, "lat": c["lat"], "lon": c["lon"], "lives_alone": c["lives_alone"],
            "risk": c["risk"], "monitoring": c["monitoring"], "contact_name": c["contact_name"],
            "contact_phone": c["contact_phone"], "spotlight": c.get("spotlight"), "story": c.get("story"),
        })
        devices.append({
            "id": dev_id, "client_id": c["id"], "msisdn": _msisdn(n),
            "sandbox_msisdn": c.get("sandbox_msisdn", _msisdn(n)),
            "model": c["model"], "kind": model["kind"], "carrier": carrier,
            "backup_route": c["backup_route"], "backup_status": c["backup_status"],
            "battery_hours": c["battery_hours"], "connected": 1, "last_test_seq": 1,
        })
        away = "away_lat" in c
        truth[dev_id] = {
            "profile": c["profile"],
            "lat": c.get("away_lat", c["lat"]), "lon": c.get("away_lon", c["lon"]),
            "home_lat": c["lat"], "home_lon": c["lon"], "spotlight": c.get("spotlight"),
            # In the outage = a Telstra SIM, at home in the outage postcode.
            "in_outage": carrier == "Telstra" and postcode == AREA["postcode"] and not away,
        }

    for c in SPOTLIGHT:
        add(c)

    models_cycle = ["Tunstall Lifeline Digital", "Tunstall Gem5", "LiveLife 4GX pendant"]
    profiles = BACKGROUND_PROFILES[:]
    rng.shuffle(profiles)
    names = FIRST_NAMES[:]
    backed_up = 0
    for i, profile in enumerate(profiles):
        if profile in ("needs_command", "old_data"):
            model = "Generic 4G pendant (SMS commands)"
        else:
            model = models_cycle[i % 3]
        monitoring = "family" if model == "LiveLife 4GX pendant" else "centre"
        # Three home units also have a wired link at home. An outage takes their SIM, not their alarms.
        backup = model == "Tunstall Lifeline Digital" and profile == "auto" and backed_up < 3
        backed_up += backup
        if backup:
            profile = "backup_ok"
        lat, lon = _random_point_in(rings, rng)
        add(dict(
            id=f"C{100 + i}", name=names[i % len(names)], age=rng.randint(70, 94), lat=lat, lon=lon,
            lives_alone=int(rng.random() < 0.6), risk=rng.choice(["high", "medium", "medium", "low"]),
            monitoring=monitoring, contact_name="Family contact" if monitoring == "family" else "",
            contact_phone="04xx xxx xxx" if monitoring == "family" else "",
            model=model, backup_route="ethernet" if backup else "none",
            backup_status="configured" if backup else "not_recorded", battery_hours=48, profile=profile,
        ))

    for j in range(OTHER_NETWORK_EXTRA):
        lat, lon = _random_point_in(rings, rng)
        model = models_cycle[j % 3]
        add(dict(
            id=f"C{150 + j}", name=names[(j + 20) % len(names)], age=rng.randint(70, 94), lat=lat, lon=lon,
            lives_alone=int(rng.random() < 0.5), risk=rng.choice(["medium", "low"]),
            monitoring="family" if model == "LiveLife 4GX pendant" else "centre", contact_name="",
            contact_phone="", model=model, backup_route="none", backup_status="not_recorded", battery_hours=48,
            profile="auto", carrier="Other network",
        ))

    for j, (lat, lon, suburb, postcode) in enumerate(OUTSIDE_SPOTS):
        model = models_cycle[j % 3]
        add(dict(
            id=f"C{200 + j}", name=names[(j + 30) % len(names)], age=rng.randint(70, 94), lat=lat, lon=lon,
            lives_alone=int(rng.random() < 0.5), risk=rng.choice(["medium", "low"]),
            monitoring="family" if model == "LiveLife 4GX pendant" else "centre", contact_name="",
            contact_phone="", model=model, backup_route="none", backup_status="not_recorded", battery_hours=48,
            profile="auto",
        ), suburb=suburb, postcode=postcode)

    return clients, devices, truth


def demo_start(outage: dict) -> datetime:
    return outage["start"] - LEAD_IN
