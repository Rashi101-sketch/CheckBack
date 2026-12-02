import asyncio
import json
from datetime import datetime, timedelta, timezone

import httpx
import pytest
from pydantic import ValidationError

from app.diagnostics import Diagnostics, HealthReport
from app.health_reporter import HealthReporter
from app.store import Store


GOOD = {"battery": 90, "mains": True, "radio": True, "registered": True,
        "wifi": False, "self_test": "pass", "rsrp_dbm": -80, "shutdown": "none"}


class Clock:
    at = datetime(2026, 12, 2, 5, tzinfo=timezone.utc)

    def now(self):
        return self.at

    def advance(self, seconds):
        self.at += timedelta(seconds=seconds)


@pytest.fixture
def diagnostic():
    store, clock = Store(":memory:"), Clock()
    service = Diagnostics(store, clock)
    device = {"id": "A", "carrier": "Telstra", "connected": 0}
    client = {"postcode": "3011"}
    yield service, clock, device, client
    store.conn.close()


def report(clock, seq=1, metrics=None, session="boot1", **extra):
    return HealthReport(msisdn="61412345678", session=session, seq=seq,
                        ts=clock.now().isoformat(), metrics=GOOD if metrics is None else metrics, **extra)


def test_no_telemetry_or_healthy_history_cannot_identify_sudden_hardware_failure(diagnostic):
    service, clock, device, client = diagnostic
    assert service.analyze(device, client, None)["causes"][0]["code"] == "unknown"
    assert service.ingest("A", report(clock))["accepted"]
    clock.advance(30)
    service.loss("A", clock.now(), "carrier loss")
    answer = service.analyze(device, client, None)
    assert answer["summary"] == "Cause not established"
    assert answer["engineer"] == "undetermined"
    assert answer["last_healthy_at"] and not answer["delivery_verified"]
    # Later buffered/reconnected data must not change what was known at the last loss.
    clock.advance(10)
    service.ingest("A", report(clock, 2, {"battery": 0, "self_test": "fail"}))
    assert service.analyze(device, client, None)["summary"] == "Cause not established"
    assert service.analyze(device, client, None)["engineer"] == "recommended"
    assert service.analyze(device, client, None)["current_findings"]


def test_supported_causes_coexist_without_claiming_physical_root_cause(diagnostic):
    service, clock, device, client = diagnostic
    service.ingest("A", report(clock, metrics={**GOOD, "battery": 15, "mains": False}))
    clock.advance(300)
    service.ingest("A", report(clock, 2, {"battery": 5, "self_test": "fail", "rsrp_dbm": -125}))
    service.network("3011", True, "live")
    clock.advance(1)
    service.loss("A", clock.now(), "carrier loss")
    result = service.analyze(device, client, None)
    assert {c["code"] for c in result["causes"]} == {"hardware", "power", "coverage", "network"}
    assert result["engineer"] == "recommended"
    assert "declined from 15% to 5%" in result["causes"][1]["evidence"][1]
    assert all(c["certainty"] != "confirmed" for c in result["causes"])


def test_partial_deltas_keep_per_field_age_and_old_faults_do_not_become_current(diagnostic):
    service, clock, device, client = diagnostic
    service.ingest("A", report(clock, metrics={**GOOD, "battery": 5, "mains": False}))
    clock.advance(4000)
    service.ingest("A", report(clock, 2, {"registered": False}))
    service.loss("A", clock.now(), "missed check-in")
    result = service.analyze(device, client, None)
    assert result["causes"][0]["code"] == "unknown"
    assert not next(x for x in result["last_known_services"] if x["key"] == "battery")["fresh_at_loss"]
    assert next(x for x in result["last_known_services"] if x["key"] == "registered")["fresh_at_loss"]


def test_delayed_loss_does_not_use_health_or_outages_from_after_the_loss(diagnostic):
    service, clock, device, client = diagnostic
    loss_time = clock.now()
    clock.advance(60)
    service.ingest("A", report(clock, metrics={**GOOD, "self_test": "fail"}))
    service.loss("A", loss_time, "late carrier event", {"status": "outage", "source": "live",
                 "checked_at": clock.now().isoformat(), "started_at": clock.now().isoformat()})
    result = service.analyze(device, client, None)
    assert result["last_known_services"] == []
    assert result["causes"][0]["code"] == "unknown"
    assert result["current_findings"]  # the newer fault is still actionable, separately


def test_shutdown_intent_and_delivery_proof_are_independent(diagnostic):
    service, clock, device, client = diagnostic
    service.ingest("A", report(clock))
    clock.advance(1)
    service.ingest("A", report(clock, 2, {"shutdown": "radio_off"}))
    clock.advance(1)
    service.loss("A", clock.now(), "detached")
    result = service.analyze(device, client, None)
    assert result["causes"][0]["code"] == "shutdown" and not result["delivery_verified"]
    case = {"verified_at": clock.now().isoformat()}
    assert not service.analyze(device, client, case)["delivery_verified"]  # equal time is insufficient
    clock.advance(1)
    case["verified_at"] = clock.now().isoformat()
    assert service.analyze(device, client, case)["delivery_verified"]
    assert service.analyze(device, client, case)["engineer"] == "not_indicated"


def test_retries_sessions_validation_and_old_losses_preserve_evidence(diagnostic):
    service, clock, device, client = diagnostic
    assert service.ingest("A", report(clock))["accepted"]
    version = service.store.version
    assert not service.ingest("A", report(clock, metrics={"battery": 0}))["accepted"]
    assert service.store.version == version
    clock.advance(3)
    service.loss("A", clock.now(), "first loss")
    service.loss("A", clock.now() - timedelta(seconds=1), "old loss")
    assert service.analyze(device, client, None)["loss_reason"] == "first loss"
    clock.advance(1)
    assert service.ingest("A", report(clock, metrics={"battery": 80}, session="boot2"))["accepted"]
    fields = json.loads(service.store.one("SELECT fields FROM device_health")["fields"])
    assert set(fields) == {"battery"}
    future = report(clock, 2, session="boot2").model_copy(update={"ts": (clock.now() + timedelta(minutes=3)).isoformat()})
    assert not service.ingest("A", future)["accepted"]
    with pytest.raises(ValidationError):
        report(clock, metrics={"battery": 101})
    with pytest.raises(ValidationError):
        report(clock, metrics={"invented_fault": True})


def test_repackaging_old_sensor_readings_does_not_refresh_their_age(diagnostic):
    service, clock, device, client = diagnostic
    old = clock.now().isoformat()
    service.ingest("A", report(clock))
    clock.advance(4000)
    packet = report(clock, 2, {"battery": 5, "registered": False}).model_copy(update={"observed_at": {"battery": old}})
    assert service.ingest("A", packet)["accepted"]
    service.loss("A", clock.now(), "loss")
    assert service.analyze(device, client, None)["causes"][0]["code"] == "unknown"
    bad = report(clock, 3).model_copy(update={"observed_at": {"battery": (clock.now() + timedelta(seconds=1)).isoformat()}})
    assert not service.ingest("A", bad)["accepted"]


def test_heartbeat_overdue_is_a_symptom_and_cluster_is_only_a_hypothesis(diagnostic):
    service, clock, device, client = diagnostic
    service.ingest("A", report(clock))
    clock.advance(2000)
    assert any(c["code"] == "telemetry_timeout" for c in service.analyze(device, client, None)["causes"])
    service.loss("A", clock.now(), "lost")
    for index in range(2):
        cid, did = f"C{index}", f"D{index}"
        service.store.insert("clients", {"id": cid, "postcode": "3011"})
        service.store.insert("devices", {"id": did, "client_id": cid, "carrier": "Telstra"})
        service.loss(did, clock.now(), "lost")
    result = service.analyze(device, client, None)
    assert result["causes"][0]["code"] == "cluster"
    assert result["causes"][0]["certainty"] == "possible"


def test_reference_reporter_sends_a_small_bounded_daily_budget_and_keeps_ack_state():
    reporter = HealthReporter("61412345678", seed=4)
    start = datetime(2026, 12, 2, tzinfo=timezone.utc)
    messages, payload_bytes = 0, 0
    for second in range(86400):
        now = start + timedelta(seconds=second)
        reporter.observe(now, **{**GOOD, "rsrp_dbm": -80 - second % 5})  # noise inside one band
        packet = reporter.prepare(now)
        if packet:
            HealthReport(**packet)
            messages += 1
            payload_bytes += len(json.dumps(packet, separators=(",", ":")).encode())
            reporter.acknowledge(packet["seq"], now)
    assert 85 <= messages <= 110
    assert payload_bytes < 40_000  # application JSON only; transport overhead is additional
    print(f"24-hour reference budget: {messages} reports, {payload_bytes} JSON bytes", flush=True)
    now = start + timedelta(days=1)
    reporter.observe(now, battery=5)
    packet = reporter.prepare(now)
    assert packet["metrics"]["battery"] == 5
    reporter.failed(now)
    reporter.observe(now, self_test="fail")
    assert reporter.prepare(now + timedelta(seconds=1)) is None
    retry = reporter.prepare(now + timedelta(seconds=4))
    assert retry == packet
    reporter.acknowledge(packet["seq"], now + timedelta(seconds=4))
    next_packet = reporter.prepare(now + timedelta(seconds=15))
    assert next_packet["metrics"]["self_test"] == "fail"


def test_diagnostic_api_uses_received_evidence_and_never_leaks_sudden_damage():
    from app.main import app, world

    async def run():
        original = world.store
        world.store = Store(":memory:")
        try:
            async with app.router.lifespan_context(app):
                async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, client=("diagnostic-device", 12345)),
                                             base_url="http://localhost") as client:
                    first = (await client.get("/api/devices/D101/diagnosis")).json()
                    assert first["last_healthy_at"]
                    assert (await client.post("/api/sim/device/D101/conditions", json={"damaged": True})).status_code == 200
                    result = (await client.get("/api/devices/D101/diagnosis")).json()
                    assert result["last_loss_at"]
                    assert result["causes"][0]["code"] == "unknown"
                    assert next(x for x in result["last_known_services"] if x["key"] == "self_test")["value"] == "pass"
                    before = world.store.one("SELECT COUNT(*) AS n FROM api_log")["n"]
                    for _ in range(5):
                        assert (await client.get("/api/devices/D101/diagnosis")).status_code == 200
                    assert world.store.one("SELECT COUNT(*) AS n FROM api_log")["n"] == before
                    assert (await client.get("/api/devices/missing/diagnosis")).status_code == 404
                    assert (await client.post("/api/sim/reset", json={})).status_code == 200
                    assert (await client.post("/api/sim/device/D101/conditions", json={"radio": False})).status_code == 200
                    result = (await client.get("/api/devices/D101/diagnosis")).json()
                    assert result["causes"][0]["code"] == "shutdown"
                    # Production ingestion is accepted through the provider adapter, not a client-side toggle.
                    fresh = HealthReport(msisdn=world.engine.device("D101")["msisdn"], session="real-adapter", seq=1,
                                         ts=(world.clock.now() + timedelta(seconds=1)).isoformat(), metrics=GOOD)
                    response = await client.post("/api/device-health", json=fresh.model_dump())
                    assert response.status_code == 200 and response.json()["accepted"]
                    fresh = fresh.model_copy(update={"seq": 2, "ts": (world.clock.now() + timedelta(seconds=2)).isoformat()})
                    response = await client.post("/api/device-health", json={"reports": [fresh.model_dump()]})
                    assert response.status_code == 200 and response.json()["received"] == 1
                    assert response.json()["results"][0]["accepted"]
                    assert (await client.post("/api/device-health", json={"reports": []})).status_code == 422
        finally:
            world.store.conn.close()
            world.store = original
    asyncio.run(run())


def test_reporter_refreshes_after_buffered_delivery_and_deltas_do_not_defer_full_health():
    start = datetime(2026, 12, 2, tzinfo=timezone.utc)
    reporter = HealthReporter("61412345678", seed=1)
    reporter.observe(start, **GOOD)
    packet = reporter.prepare(start)
    reporter.failed(start)
    later = start + timedelta(hours=1)
    reporter.observe(later, **GOOD)
    reporter.acknowledge(packet["seq"], later)
    packet = reporter.prepare(later)
    assert set(packet["metrics"]) == set(GOOD)
    reporter.acknowledge(packet["seq"], later)
    deadline = reporter.next_heartbeat
    reporter.observe(later + timedelta(seconds=30), radio=False)
    delta = reporter.prepare(later + timedelta(seconds=30))
    assert delta["metrics"] == {"radio": False}
    reporter.acknowledge(delta["seq"], later + timedelta(seconds=30))
    assert reporter.next_heartbeat == deadline
    reporter.resync()
    assert set(reporter.prepare(later + timedelta(seconds=31))["metrics"]) == set(GOOD)
