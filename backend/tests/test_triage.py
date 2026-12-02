"""Diagnosis-led recovery: the evidence decides the step, steps that cannot work are skipped,
and the reconnect API refuses what would be useless or harmful."""
import asyncio
import json
from datetime import datetime, timedelta, timezone

import httpx
import pytest

from app import triage
from app.main import World, app, world
from app.nettwin import cc_time, icm_time

NOW = datetime(2026, 12, 3, 4, 0, tzinfo=timezone.utc)
REF = NOW - timedelta(minutes=20)
SIM_OK = {"serviceStatus": "AC", "isBlocked": False, "lastConnected": icm_time(REF - timedelta(hours=2)), "imei": "356938030000001"}
ENDED = {"dateSessionStarted": cc_time(REF - timedelta(hours=9)), "dateSessionEnded": cc_time(REF - timedelta(hours=2))}
OPEN_OLD = {"dateSessionStarted": cc_time(REF - timedelta(hours=9)), "dateSessionEnded": None}
OPEN_NEW = {"dateSessionStarted": cc_time(REF + timedelta(minutes=3)), "dateSessionEnded": None}


def verdict(**kw) -> dict:
    base = dict(now=NOW, reference=REF, outage="restored", sim=SIM_OK, session=ENDED, can_reset=True)
    return triage.diagnose(triage.Evidence(**{**base, **kw}))


@pytest.mark.parametrize("evidence, code, action, contact", [
    (dict(outage="current"), "AREA_OUTAGE", "wait", False),
    (dict(sim={**SIM_OK, "serviceStatus": "TS"}), "SIM_BLOCKED", "sim_admin", False),
    (dict(sim={**SIM_OK, "isBlocked": True}), "SIM_BLOCKED", "sim_admin", False),
    (dict(known_imei="356938039999999"), "SIM_MOVED", "person", True),
    (dict(session=OPEN_OLD), "STALE_SESSION", "nudge", False),
    (dict(session=OPEN_OLD, can_reset=False, can_command=True), "STALE_SESSION", "device_command", False),
    (dict(session=OPEN_OLD, tried=("nudge",)), "STALE_SESSION", "guided_restart", True),
    (dict(session=OPEN_NEW, can_command=True), "CONNECTED_NO_TEST", "device_command", False),
    (dict(session=OPEN_NEW), "CONNECTED_NO_TEST", "guided_restart", True),
    (dict(feed_connected=True, can_command=True, tried=("device_command",)), "CONNECTED_NO_TEST", "guided_restart", True),
    (dict(), "DEVICE_NOT_RETURNING", "guided_restart", True),
    (dict(battery=6, mains=False), "POWERED_DOWN", "guided_charge", True),
    (dict(outage="none", loss_reason=0), "POWERED_DOWN", "guided_charge", True),
    (dict(outage="none", loss_reason=2), "DEVICE_NOT_RETURNING", "guided_restart", True),
    (dict(restart_confirmed=True), "DEVICE_FAULT", "visit", True),
    (dict(peers_total=10, peers_back=2, now=REF + timedelta(minutes=16)), "AREA_STILL_RECOVERING", "wait", False),
    (dict(peers_total=10, peers_back=2, now=REF + timedelta(minutes=45)), "DEVICE_NOT_RETURNING", "guided_restart", True),
    (dict(sim=None, session=None), "NO_NETWORK_VIEW", "guided_restart", True),
    (dict(on_telstra=False, can_command=True), "NOT_VISIBLE", "device_command", False),
])
def test_each_cause_gets_the_step_that_can_work(evidence, code, action, contact):
    v = verdict(**evidence)
    assert (v["code"], v["action"], v["customer_contact"]) == (code, action, contact)
    assert v["evidence"] and all(line["source"] for line in v["evidence"])


def test_steps_that_cannot_work_are_skipped_with_a_reason():
    gone = verdict(can_command=True)
    assert {s["rung"]: s["minutes"] for s in gone["skipped"]} == {"nudge": 8, "device_command": 8}
    assert "registered" in gone["skipped"][0]["why"]
    blocked = verdict(sim={**SIM_OK, "serviceStatus": "DE"})
    assert blocked["skipped"][0]["rung"] == "guided_restart"  # nobody is asked to restart it
    assert any("SIM or plan" in line for line in gone["ruled_out"])


def test_control_center_and_telstra_timestamps_parse():
    assert triage.parse_time("2026-12-03 03:40:00.000+0000") == datetime(2026, 12, 3, 3, 40, tzinfo=timezone.utc)
    assert triage.parse_time("2026-12-03T03:40:00Z") == datetime(2026, 12, 3, 3, 40, tzinfo=timezone.utc)
    assert triage.parse_time("") is None and triage.parse_time("nonsense") is None


async def run_story() -> World:
    w = World(direct_webhook=True)
    await w.build()
    await w.fast_forward(w.outage["end"] + timedelta(minutes=90))
    return w


def test_the_outage_story_is_decided_by_diagnosis():
    async def main():
        w = await run_story()
        try:
            snap = w.snapshot()
            m = snap["metrics"]
            causes = {c["code"]: c for c in m["causes"]}
            # Stale sessions are cleared by the network; connected-but-silent alarms by an SMS command.
            assert causes["STALE_SESSION"]["count"] == 6 and causes["STALE_SESSION"]["contacted"] == 0
            assert causes["CONNECTED_NO_TEST"]["count"] == 8 and causes["CONNECTED_NO_TEST"]["contacted"] == 0
            # Devices that never came back go straight to a person: no nudge, no SMS first.
            assert causes["DEVICE_NOT_RETURNING"]["contacted"] == causes["DEVICE_NOT_RETURNING"]["count"] == 5
            assert causes["DEVICE_FAULT"]["count"] == 1
            assert m["steps_skipped"] == 9 and m["minutes_not_wasted"] == 72
            # Exactly the six stale SIMs were nudged, and every nudge worked.
            nudges = w.store.q("SELECT status, response FROM api_log WHERE api = 'Reconnect nudge'")
            assert len(nudges) == 6 and all(n["status"] == 202 for n in nudges)
            assert json.loads(nudges[0]["response"])["status"] == "QUEUED"
            assert {r["status"] for r in w.engine.reconnect.requests.values()} == {"REATTACHED"}
            arthur = w.engine.case_detail(next(c["id"] for c in snap["cases"] if c["device_id"] == "D102"))
            ladder = {r["id"]: r for r in arthur["ladder"]}
            assert ladder["nudge"]["state"] == "skipped" and "registered" in ladder["nudge"]["why"]
            assert arthur["case"]["diagnosis"]["code"] == "DEVICE_NOT_RETURNING"
            # Simulated evidence is never counted as a Telstra call.
            assert m["telstra_api_calls"] == w.store.one("SELECT COUNT(*) AS n FROM api_log WHERE mode = 'replay'")["n"]
        finally:
            await w.close()

    asyncio.run(main())


@pytest.mark.parametrize("device_id, fault, code, rung, fixed_by", [
    ("D101", "sim_suspended", "SIM_BLOCKED", "sim_admin", None),
    ("D105", "stale_session", "STALE_SESSION", "nudge", "network nudge"),
    ("D107", "powered_off", "POWERED_DOWN", "guided_restart", "guided restart"),
])
def test_fault_lab_is_diagnosed_from_network_evidence(device_id, fault, code, rung, fixed_by):
    async def main():
        w = await run_story()
        try:
            await w.sim.inject_fault(device_id, fault)
            for _ in range(5):
                await asyncio.sleep(0)
            await w.fast_forward(w.clock.now() + timedelta(minutes=1))
            case = w.store.one("SELECT * FROM cases WHERE device_id = ? ORDER BY id DESC LIMIT 1", (device_id,))
            assert json.loads(case["diagnosis"])["code"] == code and case["rung"] == rung
            if fault == "sim_suspended":
                assert case["owner"] == "SIM administrator"
                # A reconnect and a restart are both refused or skipped: neither can fix a suspended SIM.
                status, answer = await w.engine.reconnect.request(w.engine.device(device_id)["msisdn"])
                assert (status, answer["code"]) == (409, "SIM_NOT_ACTIVE")
                await w.sim.clear_fault(device_id)
            await w.fast_forward(w.clock.now() + timedelta(minutes=14))
            case = w.engine.case(case["id"])
            assert case["status"] == "verified"
            if fixed_by:
                assert case["fixed_by"] == fixed_by
        finally:
            await w.close()

    asyncio.run(main())


def test_reconnect_api_refuses_what_cannot_work_or_would_do_harm():
    async def main():
        w = await run_story()
        try:
            api, dev = w.engine.reconnect, w.engine.device
            assert (await api.request("61499999999"))[1]["code"] == "UNKNOWN_DEVICE"
            assert (await api.request(dev("D106")["msisdn"]))[1]["code"] == "UNKNOWN_DEVICE"  # another network's SIM
            assert (await api.request(dev("D101")["msisdn"]))[1]["code"] == "NOT_SILENT"      # a working alarm
            assert (await api.request(dev("D103")["msisdn"]))[1]["code"] == "NOT_REGISTERED"  # Margaret: nothing to reset
            await w.sim.inject_fault("D105", "stale_session")
            for _ in range(5):
                await asyncio.sleep(0)
            status, answer = await api.request(dev("D105")["msisdn"])  # CheckBack has already asked
            assert status == 409 and answer["code"] == "ALREADY_REQUESTED" and answer["requestId"]
            assert api.get(answer["requestId"])[1]["status"] in ("QUEUED", "SENT")
            assert api.get("nope")[0] == 404
            refused = w.store.q("SELECT status, response FROM api_log WHERE api = 'Reconnect nudge' AND status <> 202")
            assert len(refused) == 5 and all(json.loads(r["response"])["message"] for r in refused)
        finally:
            await w.close()

    asyncio.run(main())


def test_http_triage_reconnect_lab_and_telstra_callback_shape(monkeypatch):
    monkeypatch.setattr(world, "direct_webhook", True)

    async def main():
        async with app.router.lifespan_context(app):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
                # Telstra's documented callback body, answered with 202.
                await world.fast_forward(world.outage["start"] - timedelta(minutes=5))
                r = await client.post("/webhooks/loss-of-connectivity", json={
                    "subscriptionId": "b7c2", "monitoringEventReports": [{
                        "monitoringType": "LOSS_OF_CONNECTIVITY", "msisdn": "61400000154",
                        "lossOfConnectReason": 0, "eventTime": world.clock.now().isoformat(timespec="seconds")}]})
                assert r.status_code == 202 and r.json()["results"][0]["accepted"]
                for _ in range(5):
                    await asyncio.sleep(0)
                report = (await client.post("/api/v1/triage", json={"msisdn": "61400000154"})).json()
                assert report["silent"] and report["network"]["sim"]["serviceStatus"] == "AC"
                assert report["verdict"]["action"] in ("guided_restart", "guided_charge", "nudge", "device_command")
                healthy = (await client.post("/api/v1/triage", json={"msisdn": "61400000155"})).json()
                assert healthy["silent"] is False and healthy["verdict"] is None
                assert (await client.post("/api/v1/triage", json={"msisdn": "61499999999"})).status_code == 404

                r = await client.post("/api/proposed/reconnect/v0/requests", json={"device": {"phoneNumber": "+61400000155"}})
                assert r.status_code == 409 and r.json()["code"] == "NOT_SILENT"
                assert (await client.post("/api/proposed/reconnect/v0/requests", json={"device": {}})).status_code == 422
                assert (await client.get("/api/proposed/reconnect/v0/requests/unknown")).status_code == 404

                r = await client.post("/api/sim/network/D156", json={"fault": "sim_blocked"})
                assert r.status_code == 200
                for _ in range(5):
                    await asyncio.sleep(0)
                case = next(c for c in (await client.get("/api/state")).json()["cases"] if c["device_id"] == "D156")
                assert case["diagnosis"]["code"] == "SIM_BLOCKED" and case["owner"] == "SIM administrator"
                assert (await client.post("/api/sim/network/D156", json={"fault": "stale_session"})).status_code == 409
                assert (await client.post("/api/sim/network/D156", json={"fault": "nonsense"})).status_code == 422
                assert (await client.post("/api/sim/network/D156", json={"fault": "clear"})).status_code == 200
                assert (await client.get("/lab")).status_code == 200
                await client.post("/api/sim/reset")

    asyncio.run(main())
