import asyncio
from datetime import timedelta

import pytest

from app import geo
from app.engine import from_na, iso
from app.main import World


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
    await simulate(world, world.outage["end"] + timedelta(minutes=minutes_after_end))
    snap = world.engine.snapshot()
    snap["all_apis"] = {r["api"] for r in world.store.q("SELECT DISTINCT api FROM api_log")}
    snap["details"] = {c["device_id"]: world.engine.case_detail(c["id"]) for c in snap["cases"]}
    await world.close()
    return snap


def test_case_history_says_which_signal_drove_each_step():
    snap = asyncio.run(run_scenario())
    ken = snap["details"]["D104"]
    sources = {e["source"] for e in ken["history"]}
    # Ken's case is driven by three different Telstra APIs plus a person.
    assert {"Loss of Connectivity", "Location Retrieval", "Network Availability", "Person"} <= sources
    arthur = {r["id"]: r["state"] for r in snap["details"]["D102"]["ladder"]}
    assert arthur["guided_restart"] == "done" and arthur["device_command"] == "n/a"
    assert arthur["visit"] == "not needed"
    margaret = {r["id"]: r["state"] for r in snap["details"]["D103"]["ladder"]}
    assert margaret["visit"] == "now"
    # Alarms on other networks are listed honestly, with when they'll next be known.
    assert {d["name"] for d in snap["not_visible"]} >= {"Bill"} and len(snap["not_visible"]) == 5


def test_wkt_and_point_in_area():
    rings = geo.approx_postcode_area("3011")
    assert len(rings) == 1 and len(rings[0]) >= 5
    assert geo.point_in_area(-37.8008, 144.8990, rings)          # Footscray
    assert not geo.point_in_area(-37.8136, 144.9631, rings)      # Melbourne CBD
    lat, lon, radius = geo.covering_circle(rings)
    assert radius >= 1000  # the sandbox rejects circles under 1 km


def test_location_polygon_becomes_a_search_area():
    area = {"areaType": "POLYGON", "boundary": [
        {"latitude": -37.8106, "longitude": 144.9601}, {"latitude": -37.8106, "longitude": 144.9661},
        {"latitude": -37.8166, "longitude": 144.9661}, {"latitude": -37.8166, "longitude": 144.9601}]}
    lat, lon, radius = geo.area_from_location(area)
    assert abs(lat + 37.8136) < 1e-6 and abs(lon - 144.9631) < 1e-6 and 300 < radius < 600
    assert geo.nearest_suburb(lat, lon)["postcode"] == "3000"


def test_network_availability_timestamp_format():
    dt = from_na("2025-09-29 21:43:00 Australia/Melbourne")
    assert (dt.hour, dt.minute) == (21, 43)


@pytest.mark.parametrize("timestamp, offset", [
    ("2026-12-04 01:18:20 Australia/Adelaide", 10.5),
    ("2026-07-04 01:18:20 Australia/Adelaide", 9.5),
    ("2026-07-04 01:18:20 Australia/Melbourne", 10),
])
def test_network_timestamps_preserve_regional_timezone(timestamp, offset):
    assert from_na(timestamp).utcoffset().total_seconds() == offset * 3600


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
    # F: another network's SIM, invisible to Telstra, so no case (counted as "not visible").
    assert "D106" not in cases
    # G: Location Verification PARTIAL at the edge: treated as possibly affected.
    assert cases["D107"]["outage_id"] and cases["D107"]["status"] == "verified"

    m = snap["metrics"]
    assert m["not_visible"] == 5 and m["clients_in_area"] == 53
    assert m["three_ways"][1]["calls"] == 53 and m["three_ways"][2]["calls"] == m["people_needed"]
    assert m["still_open"] == 1
    assert m["fixed_remotely"] >= 2
    assert m["people_needed"] < m["potentially_affected"]
    assert {"Network Availability", "Loss of Connectivity", "Location Verification",
            "Location Retrieval", "Reconnect nudge"} <= snap["all_apis"]


def test_old_data_does_not_verify():
    async def main():
        world = World(direct_webhook=True)
        await world.build()
        await simulate(world, world.outage["start"] + timedelta(minutes=10))
        case = world.engine.open_case("D101")
        assert case and case["status"] == "offline_explained"
        await world.engine.on_device_signal({"msisdn": "61400000101", "kind": "data", "seq": 99})
        case = world.engine.open_case("D101")
        assert case is not None and case["status"] != "verified"
        await world.close()

    asyncio.run(main())


@pytest.mark.parametrize("timestamp", [
    "before_case", "during_outage", "at_restore", "future", "missing", "malformed",
])
def test_cellular_test_requires_timestamp_after_restore(timestamp):
    async def main():
        world = World(direct_webhook=True)
        await world.build()
        world.sim.autopilot = False
        try:
            await simulate(world, world.outage["start"] + timedelta(minutes=10))
            case = world.engine.open_case("D103")
            world.clock.jump_to(world.outage["end"] + timedelta(minutes=1))
            await world.engine.tick()
            times = {
                "before_case": iso(world.outage["start"] - timedelta(minutes=1)),
                "during_outage": iso(world.outage["start"] + timedelta(minutes=5)),
                "at_restore": iso(world.outage["end"]),
                "future": iso(world.clock.now() + timedelta(minutes=1)),
                "missing": None,
                "malformed": "not-a-timestamp",
            }
            await world.engine.on_device_signal({
                "msisdn": "61400000103", "kind": "test", "seq": 999, "ts": times[timestamp],
            })
            assert world.engine.case(case["id"])["status"] != "verified"
            assert world.engine.device("D103")["last_test_seq"] == case["seq_at_open"]
            # An invalid high sequence must not prevent the next valid test.
            await world.engine.on_device_signal({
                "msisdn": "61400000103", "kind": "test", "seq": case["seq_at_open"] + 1,
                "ts": iso(world.clock.now()),
            })
            assert world.engine.case(case["id"])["status"] == "verified"
        finally:
            await world.close()

    asyncio.run(main())


def test_backup_requires_its_own_fresh_test_and_family_confirmation():
    async def main():
        world = World(direct_webhook=True)
        await world.build()
        world.sim.autopilot = False
        try:
            await simulate(world, world.outage["start"] + timedelta(minutes=10))
            case = world.engine.open_case("D102")
            payload = {"msisdn": "61400000102", "kind": "test", "seq": 99,
                       "route": "ethernet", "recipient": "family",
                       "ts": iso(world.outage["start"] - timedelta(minutes=1))}
            await world.engine.on_device_signal(payload)
            assert world.engine.device("D102")["backup_status"] != "verified"
            result = await world.engine.case_action(case["id"], "family_confirmed")
            assert not result["ok"]
            payload.update(seq=case["seq_at_open"] + 1, ts=iso(world.clock.now()))
            await world.engine.on_device_signal(payload)
            assert world.engine.case(case["id"])["family_test_pending"]
            assert world.engine.device("D102")["backup_status"] != "verified"
            result = await world.engine.case_action(case["id"], "family_confirmed")
            assert result["ok"]
            assert world.engine.device("D102")["backup_status"] == "verified"
            assert world.engine.case(case["id"])["status"] == "verified"
            assert not (await world.engine.case_action(case["id"], "family_confirmed"))["ok"]
        finally:
            await world.close()

    asyncio.run(main())


def test_unexplained_test_checks_case_time_sequence_and_recipient():
    async def main():
        world = World(direct_webhook=True)
        await world.build()
        world.sim.autopilot = False
        try:
            await simulate(world, world.outage["start"] + timedelta(minutes=45))
            case = world.engine.open_case("D104")
            assert case and not case["outage_id"]
            payload = {"msisdn": "61400000104", "kind": "test", "seq": case["seq_at_open"] + 1,
                       "recipient": "centre", "ts": case["opened_at"]}
            await world.engine.on_device_signal(payload)
            assert not world.engine.case(case["id"])["family_test_pending"]
            payload.update(ts=iso(world.clock.now()), recipient="family")
            await world.engine.on_device_signal(payload)
            assert not world.engine.case(case["id"])["family_test_pending"]
            payload.update(recipient="centre", seq=case["seq_at_open"])
            await world.engine.on_device_signal(payload)
            assert not world.engine.case(case["id"])["family_test_pending"]
            payload.update(seq=case["seq_at_open"] + 1)
            await world.engine.on_device_signal(payload)
            assert world.engine.case(case["id"])["status"] == "verified"
        finally:
            await world.close()

    asyncio.run(main())


@pytest.mark.parametrize("device_id, msisdn, recipient", [
    ("D101", "61400000101", "centre"), ("D102", "61400000102", "family"),
])
def test_routine_tests_update_device_baseline_without_an_open_case(device_id, msisdn, recipient):
    async def main():
        world = World(direct_webhook=True)
        await world.build()
        try:
            device = world.engine.device(device_id)
            timestamp = iso(world.clock.now())
            result = await world.engine.on_device_signal({
                "msisdn": msisdn, "recipient": recipient, "seq": device["last_test_seq"] + 1,
                "kind": "test", "ts": timestamp,
            })
            assert result["accepted"]
            updated = world.engine.device(device_id)
            assert updated["last_test_seq"] == device["last_test_seq"] + 1
            assert updated["last_test_at"] == timestamp
            assert world.engine.open_case(device_id) is None
        finally:
            await world.close()

    asyncio.run(main())
