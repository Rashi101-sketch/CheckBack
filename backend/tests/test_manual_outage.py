import asyncio
from itertools import product

import httpx

from app import geo
from app.main import app, world
from app.store import Store


HEALTHY = {"power": True, "radio": True, "wifi": False, "charging": False,
           "low_battery": False, "damaged": False}


def test_manual_hexagon_is_local_and_restoration_requires_delivery_proof():
    async def run():
        original = world.store
        world.store = Store(":memory:")
        try:
            async with app.router.lifespan_context(app):
                async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, client=("manual-area", 12345)),
                                             base_url="http://localhost") as client:
                    async def post(path, data, status=200):
                        response = await client.post(path, json=data)
                        assert response.status_code == status, response.text

                    async def settle():
                        for _ in range(30):
                            if not any(r.due is not None for r in world.sim.battery_runs.values()):
                                return
                            for r in world.sim.battery_runs.values():
                                if r.due is not None:
                                    r.due = 0
                            await world.sim.run_battery_due()
                        raise AssertionError("Outage recovery did not settle")

                    baseline = {d["id"]: d["connected"] for d in world.snapshot()["devices"]}
                    area = {"on": True, "lat": -37.8015, "lon": 144.8975, "radius_m": 1000}
                    await post("/api/sim/outage", area)
                    affected = world.sim.manual_outage["device_ids"]
                    assert affected and len(affected) < len(baseline)
                    assert all(world.engine.device(d)["carrier"] == "Telstra" for d in affected)
                    assert len(world.sim.manual_outage["ring"]) == 6
                    assert world.snapshot()["manual_outage"]["active"]
                    assert not world.clock.running
                    event_count = len(world.store.q("SELECT * FROM events"))
                    await post("/api/sim/outage", area)  # retries are idempotent
                    assert len(world.store.q("SELECT * FROM events")) == event_count
                    await post("/api/sim/outage", {**area, "radius_m": 500}, 409)
                    await post("/api/sim/play", {}, 409)
                    await post("/api/sim/chapter", {"id": "proof"}, 409)
                    await settle()
                    backed = set(world.sim.manual_outage["backup_ids"])
                    assert backed and backed < set(affected)  # some alarms here have a backup link at home, most do not
                    assert world.sim.manual_outage["other_network_ids"]  # and some are on another network: unaffected
                    for dev in world.snapshot()["devices"]:
                        if dev["id"] in affected:
                            assert not dev["connected"]
                            demo = world.sim.battery_runs[dev["id"]]
                            assert demo.conditions["radio"]  # outage never changes the physical switch
                            if dev["id"] in backed:  # the backup carries a fresh test during the outage
                                assert demo.stage == "verified" and demo.connected_route == "wifi"
                                continue
                            assert world.engine.case(demo.case_id)["status"] == "offline_explained"
                            assert "Waiting for the area outage to end" in world.engine.case(demo.case_id)["next_action"]
                        else:
                            assert dev["connected"] == baseline[dev["id"]]
                    assert any(e["source"] == "Outage simulator" for e in world.snapshot()["events"])
                    assert not any("Both connection modules are disabled" in e["text"] for e in world.snapshot()["events"])

                    # A backup can prove delivery during the mobile outage.
                    backup = next(d for d in affected if d not in backed)
                    await post(f"/api/sim/device/{backup}/conditions", {"wifi": True})
                    await settle()
                    assert world.sim.battery_runs[backup].stage == "verified"
                    assert world.sim.battery_runs[backup].connected_route == "wifi"
                    assert not world.engine.device(backup)["connected"]
                    # A phone cannot bypass the outage after Wi-Fi delivery is verified.
                    await post(f"/api/twin/{backup}/claim", {"role": "pendant", "on": True}, 409)
                    await post(f"/api/twin/{backup}/restart", {}, 409)
                    await post(f"/api/twin/{backup}/test", {}, 409)

                    # Physical damage must survive restoring the network.
                    damaged = next(d for d in affected if d != backup and d not in backed)
                    await post(f"/api/sim/device/{damaged}/conditions", {"damaged": True})
                    await settle()
                    await post("/api/sim/outage", {"on": False})
                    assert not world.snapshot()["manual_outage"]["active"]
                    for dev_id in affected:
                        assert world.sim.battery_runs[dev_id].stage == "device_changed"
                    await settle()
                    for dev_id in affected:
                        demo = world.sim.battery_runs[dev_id]
                        if dev_id == damaged:
                            assert demo.stage == "attention" and demo.conditions["damaged"]
                            assert not demo.connected_route
                        else:
                            assert demo.stage == "verified" and demo.connected_route == "cellular"
                            case = world.engine.case(demo.case_id)
                            assert case["verified_at"]
                            assert world.engine.device(dev_id)["last_test_seq"] > case["seq_at_open"]
                    await post(f"/api/sim/device/{damaged}/conditions", {"damaged": False})
                    await settle()
                    assert world.sim.battery_runs[damaged].stage == "verified"
                    await post("/api/sim/outage", {"on": False})
                    await post("/api/sim/play", {})
                    assert world.snapshot()["manual_outage"] is None
                    await post("/api/sim/reset", {})
                    assert world.snapshot()["manual_outage"] is None
                    await post("/api/twin/D101/claim", {"role": "pendant", "on": True})
                    cl = world.engine.client_for_device("D101")
                    await post("/api/sim/outage", {**area, "lat": cl["lat"], "lon": cl["lon"]}, 409)
                    assert world.snapshot()["manual_outage"] is None
                    await post("/api/twin/D101/claim", {"role": "pendant", "on": False})
                    for invalid in ({"radius_m": 0}, {"radius_m": 2501}, {"lat": 0}, {"lon": 0}):
                        await post("/api/sim/outage", {**area, **invalid}, 422)
        finally:
            world.store = original
    asyncio.run(run())


def test_outage_and_restoration_with_every_device_condition_combination():
    async def run():
        original = world.store
        world.store = Store(":memory:")
        try:
            async with app.router.lifespan_context(app):
                transport = httpx.ASGITransport(app=app)
                async with httpx.AsyncClient(transport=transport, base_url="http://localhost") as client:
                    async def post(path, data):
                        response = await client.post(path, json=data)
                        assert response.status_code == 200, response.text

                    async def settle():
                        for _ in range(30):
                            if not any(r.due is not None for r in world.sim.battery_runs.values()):
                                return
                            for r in world.sim.battery_runs.values():
                                if r.due is not None:
                                    r.due = 0
                            await world.sim.run_battery_due()
                        raise AssertionError("Recovery failed to settle")

                    for dev_id in ("D101", "D102"):
                        for index, values in enumerate(product((False, True), repeat=6)):
                            transport.client = (f"outage-{dev_id}-{index}", 12345)
                            await post("/api/sim/reset", {})
                            cl = world.engine.client_for_device(dev_id)
                            await post("/api/sim/outage", {"on": True, "lat": cl["lat"], "lon": cl["lon"], "radius_m": 250})
                            await settle()
                            requested = dict(zip(HEALTHY, values))
                            await post(f"/api/sim/device/{dev_id}/conditions", requested)
                            await settle()
                            demo = world.sim.battery_runs[dev_id]
                            expected_low = requested["low_battery"] and not requested["charging"]
                            available = requested["power"] and not requested["damaged"] and not expected_low
                            assert demo.connected_route == ("wifi" if available and requested["wifi"] else None)
                            assert not world.engine.device(dev_id)["connected"]
                            assert demo.conditions["low_battery"] == expected_low
                            assert (demo.stage == "verified") == bool(available and requested["wifi"] and not expected_low)
                            await post("/api/sim/outage", {"on": False})
                            await settle()
                            demo = world.sim.battery_runs[dev_id]
                            route = ("cellular" if requested["radio"] else "wifi" if requested["wifi"] else None) if available else None
                            assert demo.connected_route == route
                            assert (demo.stage == "verified") == bool(route and not expected_low)
                            for key in ("power", "radio", "wifi", "damaged", "charging"):
                                assert demo.conditions[key] == (requested[key] and not expected_low if key == "power" else requested[key])
                            await post(f"/api/sim/device/{dev_id}/conditions", HEALTHY)
                            await settle()
                            assert world.sim.battery_runs[dev_id].stage == "verified"
        finally:
            world.store = original
    asyncio.run(run())


def test_hexagon_distance_and_geographic_boundary():
    ring = geo.hexagon(-37.8015, 144.8975, 1000)
    assert len(ring) == 6
    assert geo.point_in_area(-37.8015, 144.8975, [ring])
    assert not geo.point_in_area(-37.78, 144.8975, [ring])
    for lon, lat in ring:
        assert abs(geo.haversine_m(-37.8015, 144.8975, lat, lon) - 1000) < 0.001
