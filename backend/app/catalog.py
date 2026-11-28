"""Device models (with the provider's approved procedures) and the demo client list.

Everything here is synthetic demo data. Restart steps are EXAMPLES: each provider
loads its own approved procedure and escalation path for each model.
"""
from __future__ import annotations

import random

EXAMPLE_NOTE = "Example procedure - the provider replaces this with its approved steps."

DEVICE_MODELS: dict[str, dict] = {
    "Tunstall Lifeline Digital": {
        "maker": "Tunstall",
        "kind": "home_unit",
        "remote_command": None,
        "test_route": "monitoring centre",
        "restart_steps": [
            "Ask the client to unplug the home unit's power for 30 seconds, then plug it back in.",
            "Wait for the ready light (about 2 minutes).",
            "Ask the client to press the pendant once for a test call.",
        ],
        "escalation": ["Callback", "Technical support", "Technician visit", "Replacement unit"],
    },
    "Tunstall Gem5": {
        "maker": "Tunstall",
        "kind": "mobile_pendant",
        "remote_command": None,
        "test_route": "monitoring centre",
        "restart_steps": [
            "Ask the client to hold the power button until the device switches off.",
            "Switch it back on and wait for the network light.",
            "Ask the client to press the SOS button for a test call.",
        ],
        "escalation": ["Callback", "Technical support", "Technician visit", "Replacement device"],
    },
    "LiveLife 4GX pendant": {
        "maker": "LiveLife",
        "kind": "mobile_pendant",
        "remote_command": None,
        "test_route": "nominated family contacts",
        "restart_steps": [
            "Hold the power button until the light goes off, then hold it again to switch on.",
            "Wait until the green light flashes once every few seconds.",
            "Press the SOS button to send a test call and text to the family contacts.",
        ],
        "escalation": ["Family callback", "Provider support line", "Repair or replacement"],
    },
    "Generic 4G pendant (SMS commands)": {
        "maker": "Generic",
        "kind": "mobile_pendant",
        "remote_command": "STATUS / REBOOT by SMS",
        "test_route": "monitoring centre",
        "restart_steps": [
            "Ask the client to hold the power button for 10 seconds to restart.",
            "Ask the client to press SOS for a test call.",
        ],
        "escalation": ["Callback", "Technical support", "Technician visit"],
    },
}
for _m in DEVICE_MODELS.values():
    _m["note"] = EXAMPLE_NOTE

# Recovery profiles describe how a simulated device behaves after the outage ends.
#   auto             reconnects by itself and sends a fresh test
#   old_data         reconnects but only uploads old buffered data until asked for a test
#   needs_nudge      stuck until the network makes the SIM re-register
#   needs_command    stuck until an SMS command restarts its modem
#   needs_restart    stuck until someone physically restarts it
#   broken           does not recover even after a restart
#   backup_ok        keeps sending alerts over its Ethernet backup during the outage


def _msisdn(n: int) -> str:
    return f"614000{n:05d}"


SPOTLIGHT = [
    # id, name, age, lat, lon, lives_alone, risk, monitoring, contact, model, backup, profile, note
    dict(id="C001", name="Joan", age=84, lat=-37.8150, lon=144.9640, lives_alone=1, risk="medium",
         monitoring="centre", contact_name="", contact_phone="",
         model="Tunstall Lifeline Digital", backup_route="none", backup_status="not_recorded",
         battery_hours=72, profile="auto", spotlight="A"),
    dict(id="C002", name="Arthur", age=79, lat=-37.8125, lon=144.9665, lives_alone=1, risk="high",
         monitoring="family", contact_name="Sam (daughter)", contact_phone="04xx xxx 218",
         model="LiveLife 4GX pendant", backup_route="none", backup_status="not_recorded",
         battery_hours=36, profile="needs_restart", spotlight="B"),
    dict(id="C003", name="Margaret", age=88, lat=-37.8175, lon=144.9618, lives_alone=1, risk="high",
         monitoring="centre", contact_name="Neighbour: Lee", contact_phone="04xx xxx 907",
         model="Tunstall Gem5", backup_route="none", backup_status="not_recorded",
         battery_hours=48, profile="broken", spotlight="C"),
    dict(id="C004", name="Ken", age=76, lat=-37.8110, lon=144.9690, lives_alone=0, risk="medium",
         monitoring="centre", contact_name="Wife: Pat", contact_phone="04xx xxx 330",
         model="Generic 4G pendant (SMS commands)", backup_route="none", backup_status="not_recorded",
         battery_hours=40, profile="away_unexplained", spotlight="D",
         # Ken is out (Carlton) when his pendant drops, outside the outage area.
         away_lat=-37.7992, away_lon=144.9668),
    dict(id="C005", name="Rose", age=81, lat=-37.8160, lon=144.9675, lives_alone=1, risk="medium",
         monitoring="centre", contact_name="", contact_phone="",
         model="Tunstall Lifeline Digital", backup_route="ethernet", backup_status="configured",
         battery_hours=72, profile="backup_ok", spotlight="E"),
    dict(id="C006", name="Bill", age=90, lat=-37.8140, lon=144.9612, lives_alone=1, risk="high",
         monitoring="family", contact_name="Jo (son)", contact_phone="04xx xxx 554",
         model="LiveLife 4GX pendant", backup_route="none", backup_status="not_recorded",
         battery_hours=36, profile="auto", carrier="Optus", spotlight="F"),
]

FIRST_NAMES = [
    "Alice", "Betty", "Colin", "Dorothy", "Edna", "Frank", "Gwen", "Harold", "Irene", "Jack",
    "Kathleen", "Leonard", "Mavis", "Norman", "Olive", "Peter", "Queenie", "Ronald", "Shirley",
    "Trevor", "Una", "Victor", "Winifred", "Yvonne", "Albert", "Beryl", "Cyril", "Doris",
]

BACKGROUND_PROFILES = (
    ["auto"] * 12 + ["old_data"] * 3 + ["needs_nudge"] * 3 + ["needs_command"] * 2 + ["needs_restart"] * 1
)

OUTSIDE_SPOTS = [
    (-37.8215, 144.9575, "SOUTHBANK", "3006"),
    (-37.8228, 144.9590, "SOUTHBANK", "3006"),
    (-37.8165, 144.9470, "DOCKLANDS", "3008"),
    (-37.8100, 144.9725, "MELBOURNE", "3000"),  # same postcode, outside the outage polygon
    (-37.8085, 144.9585, "MELBOURNE", "3000"),
    (-37.8158, 144.9845, "EAST MELBOURNE", "3002"),
]


def build_demo_data(seed: int = 7) -> tuple[list[dict], list[dict], dict[str, dict]]:
    """Return (clients, devices, truth) where truth is what the simulator knows."""
    rng = random.Random(seed)
    clients: list[dict] = []
    devices: list[dict] = []
    truth: dict[str, dict] = {}

    def add(c: dict, suburb: str = "MELBOURNE", postcode: str = "3000") -> None:
        model = DEVICE_MODELS[c["model"]]
        n = len(devices) + 101
        dev_id = f"D{n:03d}"
        clients.append({
            "id": c["id"], "name": c["name"], "age": c["age"],
            "suburb": suburb, "state": "VIC", "postcode": postcode,
            "lat": c["lat"], "lon": c["lon"],
            "lives_alone": c["lives_alone"], "risk": c["risk"], "monitoring": c["monitoring"],
            "contact_name": c["contact_name"], "contact_phone": c["contact_phone"],
        })
        devices.append({
            "id": dev_id, "client_id": c["id"], "msisdn": _msisdn(n), "sandbox_msisdn": _msisdn(n),
            "model": c["model"], "kind": model["kind"], "carrier": c.get("carrier", "Telstra"),
            "backup_route": c["backup_route"], "backup_status": c["backup_status"],
            "battery_hours": c["battery_hours"], "connected": 1, "last_test_seq": 1,
        })
        truth[dev_id] = {
            "profile": c["profile"],
            "lat": c.get("away_lat", c["lat"]), "lon": c.get("away_lon", c["lon"]),
            "home_lat": c["lat"], "home_lon": c["lon"],
            "spotlight": c.get("spotlight"),
        }

    for c in SPOTLIGHT:
        add(c)

    models_cycle = ["Tunstall Lifeline Digital", "Tunstall Gem5", "LiveLife 4GX pendant"]
    profiles = BACKGROUND_PROFILES[:]
    rng.shuffle(profiles)
    for i, profile in enumerate(profiles):
        model = "Generic 4G pendant (SMS commands)" if profile == "needs_command" else models_cycle[i % 3]
        monitoring = "family" if model == "LiveLife 4GX pendant" else "centre"
        add(dict(
            id=f"C{100 + i}", name=FIRST_NAMES[i % len(FIRST_NAMES)], age=rng.randint(70, 94),
            lat=round(rng.uniform(-37.8192, -37.8108), 5), lon=round(rng.uniform(144.9606, 144.9694), 5),
            lives_alone=int(rng.random() < 0.6), risk=rng.choice(["high", "medium", "medium", "low"]),
            monitoring=monitoring, contact_name="Family contact" if monitoring == "family" else "",
            contact_phone="04xx xxx xxx" if monitoring == "family" else "",
            model=model, backup_route="none", backup_status="not_recorded",
            battery_hours=48, profile=profile,
        ))

    for j, (lat, lon, suburb, postcode) in enumerate(OUTSIDE_SPOTS):
        model = models_cycle[j % 3]
        add(dict(
            id=f"C{200 + j}", name=FIRST_NAMES[(j + 9) % len(FIRST_NAMES)], age=rng.randint(70, 94),
            lat=lat, lon=lon, lives_alone=int(rng.random() < 0.5), risk=rng.choice(["medium", "low"]),
            monitoring="family" if model == "LiveLife 4GX pendant" else "centre",
            contact_name="", contact_phone="", model=model, backup_route="none",
            backup_status="not_recorded", battery_hours=48, profile="auto",
        ), suburb=suburb, postcode=postcode)

    return clients, devices, truth
