# Explaining an alarm's last disconnection

CheckBack now keeps a small evidence record for each alarm and explains supported causes. It does not infer a physical component failure from silence alone. Open **Why it dropped** in a device popup or recovery case to see the last received service readings, observation times, possible causes, next checks and whether technical/engineer review is indicated.

## The investigation

1. **Observe locally.** A provider adapter or supported firmware reads battery, external power, radio state, registration, backup connection, self-test/fault code, signal strength, registration failures and boot reason. Unsupported sensors stay unknown. A functioning modem does not establish that the SOS button or speaker works.
2. **Report sparingly.** A full health snapshot defaults to every 15 minutes with jitter. Between these reports, send meaningful state changes and threshold crossings, with a 10-second emission gate. Sampling does not itself produce network traffic. The provider can piggyback reports on its existing uplink or batch up to 100 reports in one request.
3. **Keep the last received evidence.** Each metric retains its own measurement time. A new battery reading does not refresh the last self-test. Retries do not create new observations. New boot sessions cannot silently inherit unmeasured old states.
4. **Freeze a loss snapshot.** The carrier/provider loss time and server receipt time are separate. On loss, preserve exactly the health evidence already received. Later buffered data cannot rewrite the explanation of that earlier event. Current health alerts are displayed separately.
5. **Correlate and discriminate.** Reuse cached Network Availability and location evidence. Check for nearby losses on the same carrier. Present every supported hypothesis with evidence, uncertainty and the next discriminating check. Diagnosis reads make no extra Telstra or AI calls.
6. **Verify the outcome.** A reconnection or healthy status report does not prove alarm delivery. Preserve the existing fresh-test, timestamp, sequence and recipient checks; family-monitored tests require receipt acknowledgement.

## What the evidence supports

| Evidence available near the loss | Explanation | Next check |
|---|---|---|
| A shutdown request arrived before detach | Reported power/radio shutdown intent | Confirm settings, restore, test delivery |
| Recent low battery, no fresh external-power confirmation, declining battery readings | Battery/power loss is likely | Confirm the approved charger and power locally |
| Current outage matches this alarm's location | Area outage is likely contributing | Restore service or prove the backup route |
| Multiple nearby same-carrier devices fail together | Shared network/infrastructure issue is possible | Check outage and provider-feed health |
| Weak reported RSRP | Coverage/antenna issue is possible | Inspect signal at the installation; threshold alone is not a hardware diagnosis |
| Repeated reported registration failures | SIM/provisioning/modem problem is possible | Technical support checks registration logs and provisioning |
| Recent failed self-test, optionally an OEM fault code | A device fault was reported | Provider technical review; engineer/replacement if the fault is confirmed |
| A watchdog/brownout boot was reported | A previous unexpected reset may be relevant | Check firmware logs and power stability |
| Previously healthy readings followed by abrupt silence | Current cause remains unconfirmed | Investigate remotely, contact the responsible person, then escalate on evidence |

These are deterministic, explainable rules, not trained probability estimates. Multiple causes can coexist. No reported area outage does not prove a hardware defect. A server timeout describes an observation gap, not the physical cause or exact failure time. A vendor's last-gasp report is useful only if it actually reaches the server before power/network loss.

## Low-traffic reference adapter

`backend/app/health_reporter.py` is a transport-independent reference for a provider or firmware integration. `observe(time, **metrics)` records actual measurement times; `prepare(time)` returns a full snapshot or delta. Call `acknowledge(seq, time)` after acceptance. On failure, `failed(time)` applies capped exponential backoff and jitter while retaining one bounded pending packet. `resync()` requests a fresh full snapshot after a stale-buffer rejection. A reboot creates a new reporter/session.

The automated 24-hour quiet-device test samples every second but emits **97 reports, totalling 25,405 bytes of JSON** with its fixed seed. This measures application payload only. HTTP, TLS, MQTT keep-alives and cellular signalling add overhead; real fault events increase traffic. Prefer an existing provider connection over waking a radio just for health data. The interval is configurable (60–3,600 seconds); deployments must choose their monitoring interval with the provider rather than treating the demo default as a safety guarantee.

The server stores one current-health row and one last-loss snapshot per device, plus one cached network result per postcode. Diagnosis is calculated only for the selected device and cached; the open panel coalesces live changes to at most one read every two seconds, and refreshes every 30 seconds when idle. Existing case history remains available. This avoids an AI call or full-fleet calculation on every heartbeat.

## Ingestion contract

POST `/api/device-health` using the provider ingestion key (`X-CheckBack-Key`). Operator keys cannot submit device evidence, and external ingestion is disabled in the public demo. The trusted provider adapter authenticates its devices before forwarding reports; the shared provider key should not be embedded in commercial device firmware.

```json
{
  "msisdn": "61412345678",
  "session": "boot-19",
  "seq": 42,
  "ts": "2026-12-02T05:30:00+00:00",
  "interval_s": 900,
  "metrics": {
    "battery": 5,
    "mains": false,
    "registered": false,
    "self_test": "pass"
  },
  "observed_at": {
    "self_test": "2026-12-02T05:15:00+00:00"
  }
}
```

Omitted metrics remain unknown or retain their previous observation time. `observed_at` is optional; a metric without an explicit time uses `ts`. Use explicit times when repackaging cached sensor readings. Timestamps require a timezone. Out-of-order sequences, older sessions, future/invalid readings and empty packets cannot overwrite current evidence. Reports buffered for over a day require resynchronisation. Batch as `{ "reports": [ ... ] }`, bounded to 100 reports and the existing request-size limit.

GET `/api/devices/{device_id}/diagnosis` returns the evidence and recommendations. It does not dispatch an engineer, restart hardware or close a case.

## Demo and production boundaries

The demo seeds synthetic healthy reports, labelled **Device simulator**. Graceful power/radio shutdown can send an intent before disconnecting. Sudden damage cannot upload a diagnostic result after losing both routes; it leaves an unexplained loss. The Battery drained control can send a final low-battery warning while a route is still available, then sets actual battery to 0% and cuts power. Charging restores 90%, restarts the alarm automatically and continues verification; an explicit manual power-off is preserved. The compatible API field remains named low_battery. Recovery publishes a new observation after check-in.

The backend, ingestion contract, diagnostic rules, UI and reference reporter are implemented. Reading real battery/sensor/OEM fault information still requires an alarm manufacturer's supported interface or the provider's telemetry integration. The project does not install firmware on existing commercial alarms, and cannot guarantee that every physical failure has remotely observable evidence.

Protocol reference: [OASIS MQTT 5.0](https://docs.oasis-open.org/mqtt/mqtt/v5.0/os/mqtt-v5.0-os.html) explains keep-alive and Will notifications. Those indicate connection loss; they do not reveal a failed physical component. CheckBack's new ingestion remains HTTP/provider-adapter based; it does not claim to deploy an MQTT broker.
