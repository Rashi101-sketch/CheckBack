import asyncio
from itertools import permutations, product

import httpx

from app.main import app, world
from app.store import Store


HEALTHY = {"power": True, "radio": True, "wifi": False, "charging": False,
           "low_battery": False, "damaged": False}


def test_all_device_control_combinations_transitions_and_action_orders():
    async def run():
        original_store = world.store
        world.store = Store(":memory:")
        try:
            async with app.router.lifespan_context(app):
                transport = httpx.ASGITransport(app=app, client=("permutation-0", 12345))
                async with httpx.AsyncClient(transport=transport, base_url="http://localhost") as client:
                    scenario = 0

                    async def reset():
                        nonlocal scenario
                        scenario += 1
                        # Each isolated scenario gets its own normal API rate-limit budget.
                        transport.client = (f"permutation-{scenario}", 12345)
                        response = await client.post("/api/sim/reset", json={})
                        assert response.status_code == 200, response.text

                    async def change(device_id, values):
                        response = await client.post(f"/api/sim/device/{device_id}/conditions", json=values)
                        assert response.status_code == 200, (device_id, values, response.text)

                    async def step():
                        async with world.lock:
                            previous_id = world.store.one("SELECT MAX(id) AS id FROM events")["id"] or 0
                            reported_mobile = {device_id: demo.reported_mobile for device_id, demo in world.sim.battery_runs.items()}
                            for demo in world.sim.battery_runs.values():
                                if demo.due is not None:
                                    demo.due = 0
                            await world.sim.run_battery_due()
                            for device_id, demo in world.sim.battery_runs.items():
                                conditions = demo.conditions
                                if not conditions:
                                    continue
                                if demo.connected_route:
                                    assert conditions["power"] and not conditions["damaged"]
                                    assert conditions["radio" if demo.connected_route == "cellular" else "wifi"]
                                if not conditions["radio"]:
                                    assert not world.engine.device(device_id)["connected"]
                            for event in world.store.q("SELECT * FROM events WHERE id > ?", (previous_id,)):
                                if event["device_id"] not in world.sim.battery_runs:
                                    continue
                                demo = world.sim.battery_runs[event["device_id"]]
                                if event["source"] == "Loss of Connectivity" and event["kind"] == "signal":
                                    assert reported_mobile[event["device_id"]], event["text"]
                                    assert not world.engine.device(event["device_id"])["connected"]
                                if "Both connection modules are disabled" in event["text"]:
                                    assert not demo.conditions["radio"] and not demo.conditions["wifi"]
                                if "battery is empty" in event["text"]:
                                    assert world.sim.truth[event["device_id"]]["battery"] == 0
                                if event["kind"] == "verified":
                                    assert demo.connected_route and not demo.conditions["low_battery"]

                    async def settle():
                        for _ in range(32):
                            if not any(demo.due is not None for demo in world.sim.battery_runs.values()):
                                return
                            await step()
                        raise AssertionError("Automatic device recovery failed to settle")

                    def check(device_id, requested, context):
                        drained = requested["low_battery"] and not requested["charging"]
                        expected = {**requested, "low_battery": drained, "power": requested["power"] and not drained}
                        demo = world.sim.battery_runs.get(device_id)
                        current = demo.conditions if demo else HEALTHY
                        assert current == expected, (context, current, expected)
                        available = expected["power"] and not expected["damaged"]
                        route = ("cellular" if expected["radio"] else "wifi" if expected["wifi"] else None) if available else None
                        actual_route = demo.connected_route if demo else "cellular"
                        assert actual_route == route, (context, actual_route, route)
                        assert bool(world.engine.device(device_id)["connected"]) == (route == "cellular"), context
                        safe = bool(route) and not expected["low_battery"]
                        case = world.engine.case(demo.case_id) if demo and demo.case_id else None
                        if case:
                            assert bool(case["verified_at"]) == safe, (context, case["status"], case["next_action"])
                            if safe:
                                assert demo.stage == "verified", (context, demo.stage)
                                assert world.engine.device(device_id)["last_test_seq"] > case["seq_at_open"], context
                            else:
                                instructions = case["next_action"].lower()
                                for required, word in ((expected["damaged"], "repair"), (not requested["power"], "power"),
                                                       (expected["low_battery"], "charger"),
                                                       (not expected["radio"] and not expected["wifi"], "radio")):
                                    assert not required or word in instructions, (context, instructions, word)
                        else:
                            assert safe, context

                    keys = tuple(HEALTHY)
                    states = [dict(zip(keys, values)) for values in product((False, True), repeat=len(keys))]
                    faulted = {key: not value for key, value in HEALTHY.items()}
                    orders = tuple(permutations(keys))
                    for device_id in ("D101", "D102"):
                        for index, state in enumerate(states):
                            await reset()
                            await change(device_id, state)
                            await settle()
                            check(device_id, state, (device_id, "combination", index))
                        print(f"Passed {device_id}: all 64 control combinations", flush=True)

                        for index, state in enumerate(states):
                            for key in keys:
                                await reset()
                                await change(device_id, state)
                                # Change the next switch while the first response is still in flight.
                                target = {**state, key: not state[key]}
                                await change(device_id, {key: target[key]})
                                await settle()
                                check(device_id, target, (device_id, "transition", index, key))
                        print(f"Passed {device_id}: all 384 single-toggle transitions", flush=True)

                        for index, order in enumerate(orders):
                            await reset()
                            for key in order:
                                await change(device_id, {key: faulted[key]})
                                await step()
                            await settle()
                            check(device_id, faulted, (device_id, "fault order", order))
                            for key in reversed(order):
                                await change(device_id, {key: HEALTHY[key]})
                                await step()
                            await settle()
                            check(device_id, HEALTHY, (device_id, "recovery order", order))
                            if (index + 1) % 180 == 0:
                                print(f"Passed {device_id}: {index + 1}/720 fault orders and their recovery orders", flush=True)
        finally:
            world.store.conn.close()
            world.store = original_store

    asyncio.run(run())


def test_restored_connection_automatically_rejects_replay_and_verifies_a_fresh_test():
    async def run():
        async with app.router.lifespan_context(app):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, client=("automatic-recovery", 12345)),
                                         base_url="http://localhost") as client:
                path = "/api/sim/device/D101"

                async def advance(*stages):
                    for stage in stages:
                        async with world.lock:
                            demo = world.sim.battery_runs["D101"]
                            demo.due = 0
                            await world.sim.run_battery_due()
                            assert demo.stage == stage, (demo.stage, stage)

                assert (await client.post(path + "/conditions", json={"radio": False})).status_code == 200
                await advance("checking", "routing", "attention")
                assert (await client.post(path + "/conditions", json={"radio": True})).status_code == 200
                await advance("routing", "reconnecting", "ready")
                assert world.sim.battery_snapshot()["D101"]["auto_test_pending"]
                assert (await client.post(path + "/battery", json={"action": "replay_test"})).status_code == 200
                await advance("awaiting_fresh_test")
                demo = world.sim.battery_runs["D101"]
                assert not world.engine.case(demo.case_id)["verified_at"]
                await advance("sending")
                duplicate = await client.post(path + "/battery", json={"action": "fresh_test"})
                assert duplicate.status_code == 200 and duplicate.json()["pending"]
                await advance("testing", "verifying", "verified")
                assert world.engine.case(demo.case_id)["verified_at"]
                assert world.engine.device("D101")["last_test_seq"] > world.engine.case(demo.case_id)["seq_at_open"]

    asyncio.run(run())


def test_family_manual_setting_and_duplicate_confirmation_during_auto_recovery():
    async def run():
        async with app.router.lifespan_context(app):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, client=("family-recovery", 12345)),
                                         base_url="http://localhost") as client:
                path = "/api/sim/device/D102"

                async def advance(*stages):
                    for stage in stages:
                        async with world.lock:
                            demo = world.sim.battery_runs["D102"]
                            demo.due = 0
                            await world.sim.run_battery_due()
                            assert demo.stage == stage, (demo.stage, stage)

                assert (await client.post(path + "/conditions", json={"radio": False})).status_code == 200
                await advance("checking", "routing", "attention")
                assert (await client.post(path + "/conditions", json={"radio": True})).status_code == 200
                await advance("routing", "reconnecting", "ready", "sending", "testing", "family")
                demo = world.sim.battery_runs["D102"]
                assert (await client.post("/api/sim/autopilot", json={"on": False})).status_code == 200
                await advance("family")
                assert demo.due is None
                assert not world.engine.case(demo.case_id)["verified_at"]
                assert not world.sim.battery_snapshot()["D102"]["auto_receipt_pending"]
                for _ in range(2):
                    response = await client.post(path + "/battery", json={"action": "confirm_receipt"})
                    assert response.status_code == 200
                await advance("family_verifying", "verified")
                assert world.engine.case(demo.case_id)["verified_at"]

    asyncio.run(run())
