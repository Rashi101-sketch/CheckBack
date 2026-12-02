"""Operations mode: a provider's own fleet from a CSV file, real time, nothing simulated."""
import asyncio
from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.engine import iso
from app.fleet import FleetError, load_fleet
from app.replay import replay
from app.sim import na_ts

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "fleet-example.csv"


@pytest.fixture
def operations(tmp_path, monkeypatch):
    from app.main import world
    from app.store import Store
    old_path = settings.db_path
    object.__setattr__(settings, "db_path", str(tmp_path / "operations.db"))
    store = Store(settings.db_path)
    monkeypatch.setattr(world, "store", store)
    object.__setattr__(settings, "fleet_csv", str(EXAMPLE))  # settings are frozen; tests switch the mode
    yield
    object.__setattr__(settings, "fleet_csv", "")
    object.__setattr__(settings, "db_path", old_path)
    store.conn.close()


def test_fleet_file_loads_and_explains_bad_rows():
    clients, devices = load_fleet(EXAMPLE.read_text(encoding="utf-8"))
    assert len(clients) == 8 and len(devices) == 8
    kath = next(d for d in devices if d["id"] == "A007")
    assert kath["carrier"] == "Optus" and kath["msisdn"] == "61400010007"  # 04... written locally becomes 614...
    acme = next(d for d in devices if d["id"] == "A008")
    assert acme["kind"] == "mobile_pendant"  # an unknown model is accepted with generic restart steps
    with pytest.raises(FleetError, match="Missing columns"):
        load_fleet("name,suburb\nX,Y\n")
    with pytest.raises(FleetError, match="line 7: postcode"):
        load_fleet(EXAMPLE.read_text(encoding="utf-8").replace("VIC,3013", "VIC,30x3"))
    with pytest.raises(FleetError, match="appears twice"):
        text = EXAMPLE.read_text(encoding="utf-8")
        load_fleet(text + text.splitlines()[1] + "\n")


def test_operations_mode_runs_the_fleet_on_real_signals(operations):
    from app.main import World

    async def main():
        w = World(direct_webhook=True)
        await w.build()
        snap = w.snapshot()
        assert snap["config"]["operations"] and snap["chapters"] == [] and snap["speed"] == 1 and snap["running"]
        # Telstra's Footscray record (recorded sandbox answer) is found by polling the fleet's postcodes.
        assert [(o["postcode"], o["state_now"]) for o in snap["outages"]] == [("3011", "current")]
        assert snap["cases"] == []  # nothing happens until a real signal arrives

        now = lambda: iso(w.clock.now())  # noqa: E731
        await w.engine.on_loss_event({"msisdn": "61412345678", "eventTime": now(), "lossOfConnectReason": 1})  # Edna, 3011
        await w.engine.on_loss_event({"msisdn": "61400010006", "eventTime": now(), "lossOfConnectReason": 1})  # Jack, 3013
        for _ in range(5):
            await asyncio.sleep(0)  # let the investigation of Jack's silence run
        cases = {c["device_id"]: c for c in w.snapshot()["cases"]}
        assert cases["A001"]["status"] == "offline_explained"
        assert cases["A006"]["status"] != "offline_explained"  # outside the outage: not explained by it

        # Telstra reports the outage over; recovery starts and every affected alarm must prove itself.
        record = replay.network_status("3011")["current"][0]
        record["end_timestamp"] = na_ts(w.clock.now() - timedelta(minutes=1))
        await w.engine._upsert_outage(record, "ended")
        w.clock.jump_to(w.clock.now() + timedelta(minutes=2))
        result = await w.engine.on_device_signal({"msisdn": "61412345678", "kind": "test", "seq": 9, "ts": now(),
                                                  "route": "cellular", "recipient": "family"})
        assert result["accepted"]
        w.clock.jump_to(w.clock.now() + timedelta(minutes=40))
        # The recorded sandbox answer for 3011 is always "current": don't let this tick's poll re-open the
        # outage the test just ended (while Telstra reports an outage, CheckBack waits instead of texting).
        w.engine.last_poll = w.clock.now()
        await w.engine.tick()
        snap = w.snapshot()
        cases = {c["device_id"]: c for c in snap["cases"]}
        # Family texts are never sent automatically here: an operator approves them.
        assert cases["A005"]["owner"] == "Operator: approve text"
        assert any(m["direction"] == "draft" for m in snap["messages"])
        assert "A007" not in cases  # Optus: outside Telstra's view
        await w.close()

    asyncio.run(main())


def test_demo_controls_are_off_in_operations_mode(operations):
    from app.main import app

    with TestClient(app) as client:
        assert client.get("/api/health").json()["operations"] is True
        for path, body in [("/api/sim/chapter", {"id": "ken"}), ("/api/sim/play", None), ("/api/sim/reset", None),
                           ("/api/twin/A001/test", None), ("/api/sim/rehearse", None),
                           ("/api/sim/outage", {"on": True})]:
            r = client.post(path, json=body)
            assert r.status_code == 409, path
        # The provider's feed still works.
        r = client.post("/api/device-signals", json={"msisdn": "61400010004", "kind": "test", "seq": 1,
                                                       "ts": client.get("/api/state").json()["now"]})
        assert r.status_code == 200


def test_restart_preserves_open_cases_tests_and_history(operations):
    from app.main import World

    async def run():
        first = World(direct_webhook=True)
        await first.build()
        await first.engine.on_loss_event({"msisdn": "61412345678", "eventTime": iso(first.clock.now()),
                                          "lossOfConnectReason": 1})
        case = first.engine.open_case("A001")
        first.store.update("cases", "id", case["id"], {"owner": "Operator Jane"})
        first.store.update("devices", "id", "A001", {"last_test_seq": 17})
        first.engine.log("note", "Keep this audit note", case_id=case["id"])
        await first.close()
        first.store.conn.close()
        second = World(direct_webhook=True)
        try:
            await second.build()
            assert second.engine.open_case("A001")["owner"] == "Operator Jane"
            assert second.engine.device("A001")["last_test_seq"] == 17
            assert second.store.one("SELECT id FROM events WHERE text = ?", ("Keep this audit note",))
        finally:
            await second.close()
            second.store.conn.close()
    asyncio.run(run())


def test_different_fleet_is_rejected_without_erasing_data(operations):
    from app.main import World

    async def run():
        world = World(direct_webhook=True)
        await world.build()
        world.store.update("devices", "id", "A001", {"msisdn": "61499999999"})
        try:
            with pytest.raises(RuntimeError, match="different fleet"):
                await world.build()
            assert world.engine.device("A001")["msisdn"] == "61499999999"
        finally:
            await world.close()
            world.store.conn.close()
    asyncio.run(run())


def test_unconnected_actions_never_claim_delivery(operations):
    from app.main import World

    async def run():
        world = World(direct_webhook=True)
        await world.build()
        try:
            dev = world.engine.device("A001")
            case = world.engine._new_case(dev, None, "awaiting_test", False, None, world.clock.now(), "Test")
            # No reconnect API is connected here: the proposed API says so, and the diagnosis goes to a person.
            status, answer = await world.engine.reconnect.request(dev["msisdn"])
            assert (status, answer["code"]) == (501, "NOT_AVAILABLE")
            world.store.x("UPDATE outages SET state_now = 'ended'")  # during an outage the diagnosis would wait
            await world.engine._triage(case, dev)
            assert world.engine.case(case["id"])["rung"] == "guided_restart"
            assert not world.store.one("SELECT id FROM events WHERE text LIKE 'Network nudge sent%'")
            world.engine._enter_command(world.engine.case(case["id"]), dev)
            result = await world.engine.approve_family_text(case["id"])
            assert not result["ok"] and "not configured" in result["error"]
            assert world.store.one("SELECT id FROM messages WHERE direction = 'draft'")
            assert not world.store.one("SELECT id FROM messages WHERE direction = 'out'")
            assert not world.store.one("SELECT id FROM events WHERE text LIKE '%SMS command sent%'")
        finally:
            await world.close()
            world.store.conn.close()
    asyncio.run(run())
