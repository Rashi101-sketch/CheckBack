import asyncio
from datetime import timedelta

from app import geo
from app.engine import from_na
from app.main import World
from app.sim import OUTAGE


async def simulate(world: World, until, step_minutes: float = 0.5) -> None:
    clock = world.clock
    while clock.now() < until:
        clock.jump_to(clock.now() + timedelta(minutes=step_minutes))
        await world.sim.run_due()
        await world.engine.tick()
        await asyncio.sleep(0)  # let background investigations run


async def run_scenario(minutes_after_end: int = 90) -> dict:
    world = World(direct_webhook=True)
    await world.build()
    await simulate(world, OUTAGE["end"] + timedelta(minutes=minutes_after_end))
    snap = world.engine.snapshot()
    snap["all_apis"] = {r["api"] for r in world.store.q("SELECT DISTINCT api FROM api_log")}
    await world.close()
    return snap


def test_wkt_and_point_in_area():
    rings = geo.parse_wkt(OUTAGE["affected_area"])
    assert len(rings) == 1 and len(rings[0]) == 5
    assert geo.point_in_area(-37.815, 144.965, rings)
    assert not geo.point_in_area(-37.800, 144.965, rings)
    lat, lon, radius = geo.covering_circle(rings)
    assert radius >= 1000  # the sandbox rejects circles under 1 km


def test_network_availability_timestamp_format():
    dt = from_na("2025-09-29 21:43:00 Australia/Melbourne")
    assert (dt.hour, dt.minute) == (21, 43)


def test_full_outage_scenario():
    snap = asyncio.run(run_scenario())
    cases = {c["device_id"]: c for c in snap["cases"]}

    joan, arthur, margaret, ken, rose = (cases[d] for d in ("D101", "D102", "D103", "D104", "D105"))
    # A: comes back and sends a fresh test by itself.
    assert joan["status"] == "verified" and joan["fixed_by"] == "came back by itself"
    # B: family-monitored pendant, fixed by a guided restart over SMS, confirmed by family.
    assert arthur["status"] == "verified"
    assert "guided restart" in arthur["fixed_by"] and "family" in arthur["fixed_by"]
    # C: restart fails, so the case stays open with an owner.
    assert margaret["status"] == "needs_follow_up"
    assert margaret["owner"].startswith("Field support")
    # D: pendant dropped away from home, no outage there: unexplained, welfare follow-up, then back.
    assert ken["explained"] == 0 and ken["search_area"] is not None
    assert ken["status"] == "verified"
    # E: alerts kept getting through over Ethernet.
    assert rose["fixed_by"] == "backup route (Ethernet)"
    # F: Optus SIM, invisible to Telstra, so no case.
    assert "D106" not in cases

    m = snap["metrics"]
    assert m["still_open"] == 1
    assert m["fixed_remotely"] >= 2
    assert m["people_needed"] < m["potentially_affected"]
    assert {"Network Availability", "Loss of Connectivity", "Location Verification",
            "Location Retrieval", "Reconnect nudge"} <= snap["all_apis"]


def test_old_data_does_not_verify():
    async def main():
        world = World(direct_webhook=True)
        await world.build()
        await simulate(world, OUTAGE["start"] + timedelta(minutes=10))
        case = world.engine.open_case("D101")
        assert case and case["status"] == "offline_explained"
        await world.engine.on_device_signal({"msisdn": "61400000101", "kind": "data", "seq": 99})
        case = world.engine.open_case("D101")
        assert case is not None and case["status"] != "verified"
        await world.close()

    asyncio.run(main())
