import asyncio
from datetime import timedelta

import httpx

from app.engine import iso
from app.main import app, world
from app.sim import OUTAGE
from test_checkback import simulate


def test_provider_feed_rejects_stale_test_and_reset_clears_cases(monkeypatch):
    monkeypatch.setattr(world, "direct_webhook", True)
    async def main():
        async with app.router.lifespan_context(app):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
                assert (await client.get("/api/health")).status_code == 200
                assert (await client.get("/pitch")).status_code == 200
                await simulate(world, OUTAGE["start"] + timedelta(minutes=10))
                case = world.engine.open_case("D103")
                world.clock.jump_to(OUTAGE["end"] + timedelta(minutes=1))
                await world.engine.tick()
                body = {"msisdn": "61400000103", "kind": "test", "seq": case["seq_at_open"] + 1,
                        "ts": iso(OUTAGE["start"] + timedelta(minutes=5))}
                response = await client.post("/api/device-signals", json=body)
                assert response.status_code == 200 and not response.json()["verified"]
                response = await client.post(f"/api/cases/{case['id']}/action", json={"action": "close"})
                assert response.status_code == 400
                assert world.engine.open_case("D103")
                body["ts"] = iso(world.clock.now())
                assert (await client.post("/api/device-signals", json=body)).status_code == 200
                assert world.engine.case(case["id"])["status"] == "verified"
                assert (await client.post("/api/sim/reset")).status_code == 200
                state = (await client.get("/api/state")).json()
                assert not state["cases"] and not state["running"]

    asyncio.run(main())


def test_judge_proof_point_routes_and_invalid_inputs():
    async def main():
        async with app.router.lifespan_context(app):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
                for route in ("/", "/console", "/api/config", "/pitch"):
                    response = await client.get(route)
                    assert response.status_code == 200
                    assert "content-security-policy" in response.headers
                for path, body in [("/api/sim/speed", {"speed": -1}),
                                   ("/api/sim/speed", {"speed": 999999}),
                                   ("/api/sim/jump", {"target": "unknown"}),
                                   ("/api/sim/jump", {"minutes": -10}),
                                   ("/api/device-signals", {"msisdn": "invalid"})]:
                    assert (await client.post(path, json=body)).status_code == 422
                assert (await client.post("/webhooks/loss-of-connectivity", json=[None, {}])).status_code == 422
                response = await client.post("/api/sim/rehearse", json={})
                assert response.status_code == 200
                metrics = response.json()["metrics"]
                assert metrics["potentially_affected"] == 26
                assert metrics["still_open"] == 1 and metrics["people_needed"] == 7
                assert response.json()["running"] is False
                assert (await client.post("/api/sim/reset", json={})).status_code == 200
                assert not (await client.get("/api/state")).json()["cases"]
    asyncio.run(main())
