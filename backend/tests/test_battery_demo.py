import asyncio
import time

import httpx

from app.main import app, world


def test_device_demo_waits_for_a_fresh_test_and_the_right_recipient():
    async def run():
        async with app.router.lifespan_context(app):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, client=("device-delivery", 12345)), base_url="http://localhost") as client:
                initial = (await client.get("/api/state")).json()
                assert not initial["battery_demos"]
                assert all(e["kind"] == "setup" for e in initial["events"])

                for device_id, replay in (("D101", False), ("D102", False), ("D106", False),
                                          ("D101", True), ("D102", True)):
                    path = f"/api/sim/device/{device_id}/battery"
                    assert (await client.post(path, json={"action": "charge"})).status_code == 409
                    assert (await client.post(path, json={"action": "drain"})).status_code == 200
                    assert (await client.post("/api/sim/play", json={})).status_code == 409
                    assert (await client.post(path, json={"action": "drain"})).status_code == 409
                    demo = world.sim.battery_runs[device_id]

                    async def advance_to(stage):
                        async with world.lock:
                            demo.due = 0
                            await world.sim.run_battery_due()
                            assert demo.stage == stage, (device_id, demo.stage, stage)

                    await advance_to("checking")
                    await advance_to("off")
                    snapshot = (await client.get("/api/state")).json()
                    device = next(d for d in snapshot["devices"] if d["id"] == device_id)
                    assert not device["connected"]
                    assert bool(demo.network_call_id) == (device["carrier"] == "Telstra")
                    if demo.network_call_id:
                        assert any(r["id"] == demo.network_call_id and r["api"] == "Network Availability"
                                   for r in snapshot["api_log"])
                    assert world.engine.case(demo.case_id)["status"] == "awaiting_test"

                    action = "charge_with_replay" if replay else "charge"
                    assert (await client.post(path, json={"action": action})).status_code == 200
                    await advance_to("reconnecting")
                    await advance_to("testing")
                    assert world.engine.device(device_id)["connected"]
                    assert not world.engine.case(demo.case_id)["verified_at"]

                    if replay:
                        assert (await client.post(path, json={"action": "fresh_test"})).status_code == 409
                        baseline = world.engine.device(device_id)["last_test_seq"]
                        await advance_to("awaiting_fresh_test")
                        state = (await client.get("/api/state")).json()
                        case = next(c for c in state["cases"] if c["id"] == demo.case_id)
                        assert case["status"] == "reconnected_test_pending"
                        assert case["owner"] == "On-duty operator"
                        assert not case["verified_at"] and not case["family_test_pending"]
                        assert any(e["case_id"] == demo.case_id and "Old test" in e["text"]
                                   for e in state["events"])
                        assert world.engine.device(device_id)["last_test_seq"] == baseline
                        assert (await client.post(path, json={"action": "fresh_test"})).status_code == 200

                    if world.engine.client_for_device(device_id)["monitoring"] == "family":
                        await advance_to("family")
                        assert world.engine.case(demo.case_id)["family_test_pending"]
                        assert not world.engine.case(demo.case_id)["verified_at"]
                    await advance_to("verified")
                    case = world.engine.case(demo.case_id)
                    assert case["status"] == "verified"
                    assert world.engine.device(device_id)["last_test_seq"] > case["seq_at_open"]
                    assert not world.clock.running

                assert (await client.post("/api/sim/reset", json={})).status_code == 200
                assert not (await client.get("/api/state")).json()["battery_demos"]
                assert (await client.post("/api/sim/chapter", json={"id": "recovery"})).status_code == 200

    asyncio.run(run())


def test_interactive_device_waits_for_sos_and_family_receipt():
    async def run():
        async with app.router.lifespan_context(app):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, client=("interactive-device", 12345)), base_url="http://localhost") as client:
                for device_id in ("D101", "D102"):
                    path = f"/api/sim/device/{device_id}/battery"

                    async def action(name, expected=200):
                        response = await client.post(path, json={"action": name})
                        assert response.status_code == expected, response.text

                    async def advance_to(stage):
                        async with world.lock:
                            world.sim.battery_runs[device_id].due = 0
                            await world.sim.run_battery_due()
                            assert world.sim.battery_runs[device_id].stage == stage

                    await action("drain")
                    await action("fresh_test", 409)
                    await advance_to("checking")
                    await advance_to("off")
                    await action("charge_manual")
                    await advance_to("reconnecting")
                    await advance_to("ready")
                    demo = world.sim.battery_runs[device_id]
                    assert demo.due is None
                    assert world.engine.device(device_id)["connected"]
                    assert not world.engine.case(demo.case_id)["verified_at"]
                    await action("confirm_receipt", 409)
                    await action("replay_test")
                    await advance_to("awaiting_fresh_test")
                    assert not world.engine.case(demo.case_id)["verified_at"]
                    await action("fresh_test")
                    await action("fresh_test", 409)
                    family = world.engine.client_for_device(device_id)["monitoring"] == "family"
                    await advance_to("family" if family else "verified")
                    if family:
                        assert demo.due is None
                        assert world.engine.case(demo.case_id)["family_test_pending"]
                        assert not world.engine.case(demo.case_id)["verified_at"]
                        await action("confirm_receipt")
                        await action("confirm_receipt", 409)
                    assert world.engine.case(demo.case_id)["verified_at"]
                    assert not world.sim.active_devices

    asyncio.run(run())


def test_device_conditions_combine_faults_and_delay_verification():
    async def run():
        async with app.router.lifespan_context(app):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, client=("combined-faults", 12345)), base_url="http://localhost") as client:
                device_id = "D101"

                async def conditions(**changes):
                    response = await client.post(f"/api/sim/device/{device_id}/conditions", json=changes)
                    assert response.status_code == 200, response.text

                async def action(name, expected=200):
                    response = await client.post(f"/api/sim/device/{device_id}/battery", json={"action": name})
                    assert response.status_code == expected, response.text

                async def advance(*stages):
                    for stage in stages:
                        async with world.lock:
                            demo = world.sim.battery_runs[device_id]
                            demo.due = 0
                            await world.sim.run_battery_due()
                            assert demo.stage == stage, (demo.stage, stage)

                await conditions(radio=False)
                demo = world.sim.battery_runs[device_id]
                assert demo.stage == "device_changed" and demo.due > time.monotonic() + 1
                assert not world.engine.open_case(device_id)
                await world.sim.run_battery_due()
                assert not world.engine.open_case(device_id)
                await advance("checking")
                case_id = demo.case_id
                assert not demo.network_call_id
                await advance("routing", "attention")
                assert demo.network_call_id
                assert world.sim.device_demo_route(device_id) is None

                await conditions(wifi=True)
                await advance("routing", "reconnecting", "ready")
                assert demo.case_id == case_id
                assert world.sim.device_demo_route(device_id) == "wifi"
                assert not world.engine.device(device_id)["connected"]
                await action("fresh_test")
                assert demo.stage == "sending"
                await advance("testing", "verifying")
                assert not world.engine.case(case_id)["verified_at"]
                delivered_seq = world.engine.device(device_id)["last_test_seq"]

                # A new fault while proof is being checked cancels the pending verification.
                await conditions(damaged=True, power=False, low_battery=True)
                await advance("routing", "attention")
                case = world.engine.case(case_id)
                assert not case["verified_at"] and case["seq_at_open"] == delivered_seq
                assert case["status"] == "needs_follow_up" and case["owner"] == "Field support - R. Patel"
                await action("fresh_test", 409)
                await conditions(damaged=False)
                await advance("routing", "attention")
                assert not demo.conditions["power"]
                await conditions(power=True)
                await advance("routing", "attention")
                await action("fresh_test", 409)
                assert not world.engine.case(case_id)["verified_at"]
                assert demo.conditions["low_battery"]

                await conditions(charging=True)
                await advance("routing", "charging")
                assert demo.conditions["low_battery"]
                await advance("restarting", "routing", "reconnecting", "ready")
                assert not demo.conditions["low_battery"]
                assert world.sim.battery_snapshot()[device_id]["battery_percent"] == 90
                await action("fresh_test")
                await advance("testing", "verifying", "verified")
                assert "Wi-Fi" in world.engine.case(case_id)["fixed_by"]
                assert not world.sim.active_devices
                await conditions(radio=True)
                await advance("routing", "reconnecting", "ready")
                await action("fresh_test")
                await advance("testing", "verifying", "verified")

                device_id = "D102"
                await conditions(radio=False, wifi=True)
                await advance("checking", "routing", "reconnecting", "ready")
                family_demo = world.sim.battery_runs[device_id]
                await action("fresh_test")
                await advance("testing", "family")
                assert not world.engine.case(family_demo.case_id)["verified_at"]
                await conditions(wifi=False)
                assert not world.engine.case(family_demo.case_id)["family_test_pending"]
                await action("confirm_receipt", 409)
                await advance("routing", "attention")
                await conditions(wifi=True)
                await advance("routing", "reconnecting", "ready")
                await action("fresh_test")
                await advance("testing", "family")
                await action("confirm_receipt")
                assert family_demo.stage == "confirming"
                assert not world.engine.case(family_demo.case_id)["verified_at"]
                await advance("family_verifying")
                assert not world.engine.case(family_demo.case_id)["verified_at"]
                await advance("verified")
                assert "Wi-Fi" in world.engine.case(family_demo.case_id)["fixed_by"]

    asyncio.run(run())


def test_multiple_device_simulations_progress_independently():
    async def run():
        async with app.router.lifespan_context(app):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, client=("multiple-devices", 12345)), base_url="http://localhost") as client:
                async def conditions(device_id, **changes):
                    response = await client.post(f"/api/sim/device/{device_id}/conditions", json=changes)
                    assert response.status_code == 200, response.text

                async def action(device_id, name):
                    response = await client.post(f"/api/sim/device/{device_id}/battery", json={"action": name})
                    assert response.status_code == 200, response.text

                async def advance(device_id, *stages):
                    for stage in stages:
                        async with world.lock:
                            demo = world.sim.battery_runs[device_id]
                            demo.due = 0
                            await world.sim.run_battery_due()
                            assert demo.stage == stage, (device_id, demo.stage, stage)

                await asyncio.gather(conditions("D101", power=False), conditions("D102", damaged=True))
                assert world.sim.active_devices == {"D101", "D102"}
                await advance("D101", "checking", "routing", "attention")
                await advance("D102", "checking", "routing", "attention")
                first = world.sim.battery_runs["D101"]
                second = world.sim.battery_runs["D102"]
                assert first.case_id != second.case_id
                assert world.engine.case(second.case_id)["status"] == "needs_follow_up"
                await conditions("D101", power=True)
                await advance("D101", "routing", "reconnecting", "ready")
                await action("D101", "fresh_test")
                await advance("D101", "testing", "verifying", "verified")
                assert world.sim.active_devices == {"D102"}
                assert world.engine.case(first.case_id)["verified_at"]
                assert not world.engine.case(second.case_id)["verified_at"]
                assert world.engine.case(second.case_id)["owner"] == "Field support - R. Patel"

                # A legacy battery run can coexist with a device controlled by switches.
                await action("D106", "drain")
                assert world.sim.active_devices == {"D102", "D106"}
                await conditions("D102", damaged=False)
                await advance("D102", "routing", "reconnecting", "ready")
                await action("D102", "fresh_test")
                await advance("D102", "testing", "family")
                await action("D102", "confirm_receipt")
                await advance("D102", "family_verifying", "verified")
                assert world.sim.active_devices == {"D106"}
                state = (await client.get("/api/state")).json()
                for event in state["events"]:
                    if event["case_id"] == first.case_id:
                        assert event["device_id"] == "D101"
                    if event["case_id"] == second.case_id:
                        assert event["device_id"] == "D102"
                assert (await client.post("/api/sim/reset", json={})).status_code == 200
                assert not world.sim.active_devices

    asyncio.run(run())


def test_device_events_follow_the_changed_connection_and_preserve_unaffected_tests():
    async def run():
        async with app.router.lifespan_context(app):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, client=("connection-transitions", 12345)), base_url="http://localhost") as client:
                device_id = "D101"

                async def conditions(**changes):
                    response = await client.post(f"/api/sim/device/{device_id}/conditions", json=changes)
                    assert response.status_code == 200, response.text

                async def advance(*stages):
                    for stage in stages:
                        async with world.lock:
                            demo = world.sim.battery_runs[device_id]
                            demo.due = 0
                            await world.sim.run_battery_due()
                            assert demo.stage == stage, (demo.stage, stage)

                async def test_press():
                    response = await client.post(f"/api/sim/device/{device_id}/battery", json={"action": "fresh_test"})
                    assert response.status_code == 200, response.text

                def connection():
                    return world.sim.battery_snapshot()[device_id]

                def network_checks():
                    return world.store.one("SELECT COUNT(*) AS n FROM api_log WHERE api = 'Network Availability'")["n"]

                def detaches():
                    return world.store.one("SELECT COUNT(*) AS n FROM events WHERE device_id = ? "
                                           "AND source = 'Loss of Connectivity' AND kind = 'signal'", (device_id,))["n"]

                before = network_checks()
                await conditions(radio=False)
                assert connection()["route"] is None
                await advance("checking", "routing", "attention")
                assert detaches() == 1 and network_checks() == before + 1

                await conditions(wifi=True)
                assert connection()["route"] is None
                assert connection()["connecting_route"] == "wifi"
                await advance("routing", "reconnecting")
                assert connection()["route"] is None
                await advance("ready")
                assert connection()["route"] == "wifi" and connection()["connecting_route"] is None
                assert detaches() == 1 and network_checks() == before + 1
                await test_press()
                demo = world.sim.battery_runs[device_id]
                last_event = world.store.one("SELECT text FROM events WHERE device_id = ? ORDER BY id DESC LIMIT 1", (device_id,))
                assert last_event["text"] == "SOS pressed. Preparing a fresh alarm test."
                deadline = demo.due
                await conditions(charging=True)
                assert demo.stage == "sending" and demo.due == deadline
                assert connection()["route"] == "wifi"
                await advance("testing", "verifying", "verified")
                verified_at = world.engine.case(demo.case_id)["verified_at"]
                await conditions(charging=False)
                assert connection()["stage"] == "verified"
                assert world.engine.case(demo.case_id)["verified_at"] == verified_at

                await conditions(wifi=False)
                assert connection()["route"] is None
                await advance("routing", "attention")
                assert detaches() == 1 and network_checks() == before + 1
                await conditions(radio=True)
                assert connection()["route"] is None and connection()["connecting_route"] == "cellular"
                await advance("routing", "reconnecting", "ready")
                assert connection()["route"] == "cellular"
                await test_press()
                current = world.sim.battery_runs[device_id]
                deadline = current.due
                await conditions(wifi=True)
                assert current.stage == "sending" and current.due == deadline
                assert connection()["route"] == "cellular"
                await advance("testing", "verifying", "verified")
                assert detaches() == 1 and network_checks() == before + 1

                await conditions(low_battery=True)
                assert connection()["route"] is None and connection()["battery_percent"] == 0
                await advance("checking", "routing", "attention")
                await conditions(charging=True)
                await advance("routing", "charging", "restarting", "routing", "reconnecting", "ready")
                assert connection()["route"] == "cellular"
                assert connection()["battery_percent"] == 90
                assert detaches() == 2 and network_checks() == before + 2
                await conditions(power=False)
                assert connection()["route"] is None
                await advance("checking", "routing", "attention")
                assert detaches() == 3 and network_checks() == before + 3

    asyncio.run(run())


def test_switch_controls_keep_an_empty_legacy_battery_offline_until_charged():
    async def run():
        async with app.router.lifespan_context(app):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, client=("empty-battery", 12345)), base_url="http://localhost") as client:
                path = "/api/sim/device/D101"
                assert (await client.post(path + "/battery", json={"action": "drain"})).status_code == 200
                demo = world.sim.battery_runs["D101"]

                async def advance(*stages):
                    for stage in stages:
                        async with world.lock:
                            demo.due = 0
                            await world.sim.run_battery_due()
                            assert demo.stage == stage, (demo.stage, stage)

                await advance("checking", "off")
                assert (await client.post(path + "/conditions", json={"power": True})).status_code == 200
                await advance("routing", "attention")
                snapshot = world.sim.battery_snapshot()["D101"]
                assert snapshot["route"] is None and snapshot["connecting_route"] is None
                assert snapshot["battery_percent"] == 0
                assert (await client.post(path + "/conditions", json={"charging": True})).status_code == 200
                await advance("routing", "charging", "restarting", "routing", "reconnecting", "ready")
                assert world.sim.battery_snapshot()["D101"]["route"] == "cellular"
                assert world.sim.battery_snapshot()["D101"]["battery_percent"] == 90

    asyncio.run(run())
