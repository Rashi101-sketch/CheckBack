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
def operations():
    object.__setattr__(settings, "fleet_csv", str(EXAMPLE))  # settings are frozen; tests switch the mode
    yield
    object.__setattr__(settings, "fleet_csv", "")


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
