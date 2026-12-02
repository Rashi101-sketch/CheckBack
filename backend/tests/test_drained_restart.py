import asyncio

import httpx

from app.main import app, world
from app.store import Store


def test_drained_battery_charges_restarts_and_verifies_without_manual_power():
    async def run():
        original = world.store
        world.store = Store(":memory:")
        try:
            async with app.router.lifespan_context(app):
                async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, client=("drained-auto", 12345)), base_url="http://localhost") as client:
                    async def change(device, **values):
                        response = await client.post(f"/api/sim/device/{device}/conditions", json=values)
                        assert response.status_code == 200, response.text

                    async def settle():
                        stages = []
                        for _ in range(32):
                            pending = [r for r in world.sim.battery_runs.values() if r.due is not None]
                            if not pending:
                                return stages
                            for r in pending:
                                r.due = 0
                            await world.sim.run_battery_due()
                            stages += [r.stage for r in pending]
                            for did, r in world.sim.battery_runs.items():
                                if world.sim.truth[did]["battery"] == 0:
                                    assert not r.conditions["power"] and not r.connected_route
                        raise AssertionError("Recovery did not settle")

                    for device in ("D101", "D102"):
                        await change(device, low_battery=True)
                        demo = world.sim.battery_runs[device]
                        assert not demo.conditions["power"] and demo.power_requested
                        assert world.sim.truth[device]["battery"] == 0
                        await settle()
                        assert "Turn Power on" not in world.engine.case(demo.case_id)["next_action"]
                        assert not world.engine.case(demo.case_id)["verified_at"]
                        await change(device, charging=True)
                        stages = await settle()
                        assert "restarting" in stages
                        assert demo.conditions["power"] and not demo.conditions["low_battery"]
                        assert world.sim.truth[device]["battery"] == 0.9
                        assert demo.stage == "verified"
                        assert world.engine.case(demo.case_id)["verified_at"]

                    # Explicitly switching off before battery drain is a separate user choice.
                    await change("D101", power=False)
                    await settle()
                    await change("D101", low_battery=True)
                    await settle()
                    await change("D101", charging=True)
                    stages = await settle()
                    demo = world.sim.battery_runs["D101"]
                    assert not demo.power_requested and not demo.conditions["power"]
                    assert not demo.conditions["low_battery"] and "restarting" not in stages
                    assert demo.stage == "attention" and not demo.connected_route
                    await change("D101", power=True)
                    await settle()
                    assert world.sim.battery_runs["D101"].stage == "verified"

                    # Removing a charger during charging cancels completion.
                    await change("D102", charging=False, low_battery=True)
                    await settle()
                    await change("D102", charging=True)
                    demo = world.sim.battery_runs["D102"]
                    for _ in range(2):
                        demo.due = 0
                        await world.sim.run_battery_due()
                    assert demo.stage == "charging"
                    await change("D102", charging=False)
                    await settle()
                    assert demo.conditions["low_battery"] and not demo.conditions["power"]
                    assert world.sim.truth["D102"]["battery"] == 0
                    await change("D102", charging=True, radio=False, damaged=True)
                    await settle()
                    assert demo.conditions["power"] and not demo.connected_route
                    assert demo.stage == "attention"  # charging never repairs hardware or enables radios
                    await change("D102", damaged=False, wifi=True)
                    await settle()
                    assert world.sim.battery_runs["D102"].stage == "verified"
                    assert world.sim.battery_runs["D102"].connected_route == "wifi"
                    # An off request while the depleted battery already has power off must
                    # still cancel the automatic restart intent.
                    await change("D102", low_battery=True)
                    demo = world.sim.battery_runs["D102"]
                    for _ in range(3):
                        if demo.stage == "charging":
                            break
                        demo.due = 0
                        await world.sim.run_battery_due()
                    assert demo.stage == "charging"
                    await change("D102", power=False)
                    await settle()
                    assert not demo.power_requested and not demo.conditions["power"]
                    assert world.sim.truth["D102"]["battery"] == 0.9
                    assert demo.stage == "attention"
        finally:
            world.store.conn.close()
            world.store = original
    asyncio.run(run())
