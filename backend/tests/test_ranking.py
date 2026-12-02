"""The server names the likeliest reason an alarm is silent, so staff start with the right thing."""
import asyncio

import httpx
import pytest

from app.diagnostics import rank_causes
from app.main import app, world
from app.store import Store

NO_OUTAGE, OUTAGE = {"status": "no_reported_outage"}, {"status": "outage"}
LOW = [{"code": "power"}]
FAULT = [{"code": "hardware"}]
NOTHING = [{"code": "unknown"}]


@pytest.mark.parametrize("fresh, net, causes, top, ruled_out", [
    ({"battery": 5}, NO_OUTAGE, LOW, "battery", "outage"),                        # a low-battery warning came first
    ({"battery": 90, "shutdown": "power_off"}, NO_OUTAGE, NOTHING, "switched_off", "outage"),
    ({"battery": 90, "shutdown": "radio_off"}, NO_OUTAGE, NOTHING, "mobile_off", "outage"),
    ({"battery": 90}, OUTAGE, [{"code": "network"}], "outage", None),
    ({"battery": 90}, NO_OUTAGE, NOTHING, "damage", "outage"),                    # silent with no warning: by elimination
    ({"battery": 90}, NO_OUTAGE, FAULT, "damage", "outage"),                      # the self-test said so
])
def test_the_likeliest_cause_comes_first(fresh, net, causes, top, ruled_out):
    ranking = rank_causes(fresh, net, causes, silent=True)
    assert ranking["top"]["code"] == top and ranking["ranked"][0]["rank"] == "Most likely"
    assert len(ranking["ranked"]) == 5 and ranking["do"] and ranking["dont"]
    if ruled_out:
        assert next(r for r in ranking["ranked"] if r["code"] == ruled_out)["rank"] == "Ruled out"


def test_two_causes_can_both_be_true_and_a_working_alarm_has_none():
    both = rank_causes({"battery": 5}, OUTAGE, [{"code": "power"}, {"code": "network"}], silent=True)
    assert [r["rank"] for r in both["ranked"][:2]] == ["Most likely", "Also true"]
    assert {r["code"] for r in both["ranked"][:2]} == {"battery", "outage"}
    assert rank_causes({"battery": 90}, NO_OUTAGE, NOTHING, silent=False) == {
        "silent": False, "ranked": [], "top": None, "do": "", "dont": ""}


def test_drained_battery_is_named_and_an_instant_charge_brings_the_alarm_back():
    async def run():
        original = world.store
        world.store = Store(":memory:")
        try:
            async with app.router.lifespan_context(app):
                async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, client=("ranking", 12345)),
                                             base_url="http://localhost") as client:
                    async def settle():
                        for _ in range(32):
                            if not any(r.due is not None for r in world.sim.battery_runs.values()):
                                return
                            async with world.lock:
                                for r in world.sim.battery_runs.values():
                                    if r.due is not None:
                                        r.due = 0
                                await world.sim.run_battery_due()
                        raise AssertionError("did not settle")

                    path = "/api/sim/device/D101/conditions"
                    assert (await client.post(path, json={"low_battery": True})).status_code == 200
                    await settle()
                    demo = world.sim.battery_runs["D101"]
                    assert demo.stage == "attention" and not demo.conditions["power"]  # it shut itself down
                    ranking = (await client.get("/api/devices/D101/diagnosis")).json()["ranking"]
                    assert ranking["top"]["code"] == "battery" and "charge" in ranking["do"].lower()
                    assert next(r for r in ranking["ranked"] if r["code"] == "outage")["rank"] == "Ruled out"
                    said = [e["text"] for e in world.store.q("SELECT text FROM events WHERE case_id = ?", (demo.case_id,))]
                    assert any(t.startswith("Most likely cause: the battery ran flat") for t in said)

                    # One press charges it. It switches itself on, rejoins and proves itself with a fresh test.
                    assert (await client.post(path, json={"low_battery": False})).status_code == 200
                    await settle()
                    assert demo.stage == "verified" and demo.conditions["power"] and demo.connected_route == "cellular"
                    assert not (await client.get("/api/devices/D101/diagnosis")).json()["ranking"]["silent"]

                    # A damaged alarm sends no warning: named by elimination, and a technician is the right call.
                    assert (await client.post("/api/sim/device/D102/conditions", json={"damaged": True})).status_code == 200
                    await settle()
                    ranking = (await client.get("/api/devices/D102/diagnosis")).json()["ranking"]
                    assert ranking["top"]["code"] == "damage" and "technician" in ranking["do"]
        finally:
            world.store.conn.close()
            world.store = original

    asyncio.run(run())
