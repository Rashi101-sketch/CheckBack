# How Telstra's APIs and signals drive CheckBack (v3)

Every API changes a decision. All four were called **from the CheckBack server against the Telstra TDev sandbox** on 30 Nov 2026 (evidence: `docs/evidence/live-2026-11-30/`). Offline, the same answers are replayed from those recordings.

| Signal | Telstra API | What CheckBack decides with it | In the demo |
|---|---|---|---|
| An outage started, where, why, until when | **Network Availability** `GET /network-availability/v1/status` (suburb, state, postcode) | Is a silent alarm explained by an outage? Which clients' postcodes are affected? When service is restored, start the "prove you work" check for every affected alarm | Footscray 3011: the sandbox's own record (live: start, estimated end, root cause, 4G). Melbourne 3000: no outage, so Ken's silence is unexplained |
| An alarm SIM dropped, and how | **IoT Loss of Connectivity** `POST /loss-of-connectivity/v0/subscriptions` + loss notifications (`msisdn`, `eventTime`, `lossOfConnectReason`) | Open a case the moment an alarm drops; the reason code (detached, lost signal, purged) shapes the first step | 54 alarm SIMs subscribed live (201). The sandbox never posts events, so loss events are simulated in Telstra's documented format and labelled |
| Is this mobile pendant in the outage area? | **Location Verification** (CAMARA 3.0) `POST /location-verification/verify` (phone number + circle ≥ 1 km) | TRUE or PARTIAL: explained by the outage, wait for restore. FALSE: not explained, a person acts now | Pendants TRUE; Dev PARTIAL (treated as possibly affected); Ken FALSE |
| Roughly where is an unexplained pendant? | **Location Retrieval** (CAMARA 0.5) `POST /location-retrieval/retrieve` | Turn the area into a suburb, re-check Network Availability there, and give the welfare call a place to start | Ken: a polygon in the CBD, no outage there, so: call his wife now |
| A fresh test reached its recipient | The provider's own monitoring feed (not Telstra) | The **only** thing that makes an alarm "protected". Reconnecting is not enough | Simulated feed; or a real phone pressing SOS/TEST |
| Stuck SIM re-registers | **Proposed** reconnect nudge (Cisco Control Center Cancel Location as an API) | Step 2 of the ladder, paced at 4 per minute to protect signalling | Simulated, labelled "Proposed API" |

## The rules that turn signals into actions

Device-level cause investigation is implemented in the [low-traffic health and diagnostic layer](device-diagnostics.md). Provider telemetry retains per-metric observation times and a snapshot frozen at the last loss. The diagnosis panel distinguishes reported conditions, likely causes and unresolved possibilities; it never treats missing outage records as proof of hardware damage. Reading real device health requires a supported provider/manufacturer integration.

1. **Signal**: loss events, outage records and location answers arrive; each line in a case's history records which one it came from.
2. **Insight**: a silence is *explained* only if Telstra reports an outage where the alarm is (postcode for home units, Location Verification for pendants). An alarm is *back* only when a fresh test sent after restoration reaches its recipient (the centre, or a family member who confirms).
3. **Decision**: the recovery ladder (wait 15 min → network nudge → SMS command → guided restart → visit), skipping steps a device can't use, and a priority score (risk, lives alone, no working backup, time unprotected, unexplained, night).
4. **Action**: nudges are paced; family texts and call scripts use the provider's approved steps; when a real person is in the loop an operator approves the text first; every open case has a named owner.
5. **Verify**: only the fresh-test rule closes a case. Alarms on other networks are shown as "not visible to Telstra", waiting for their daily test.

## What we learned from the live sandbox (and handled)

- Token endpoint: `…/telstradev/v1/sandbox/oauth/token`, client credentials in a form body.
- Network Availability needs `Correlation-Id`, `Content-Language` and `Accept-Charset` headers; spaces must be `%20`; the first block of a correlation ID can trigger scripted errors, so we send random UUIDs.
- Loss of Connectivity rejects `+61…` numbers (digits only) and accepts only an `https` callback.
- The Footscray record's times and planned flag change on every call: the demo reads them at startup and never hard-codes them.
- The sandbox returns no `affected_area` polygons, so matching is by postcode and the map's outline is labelled approximate.

## APIs we propose to Telstra

1. **Reconnect nudge**: Control Center's Cancel Location as a rate-limited API.
2. **Back-online event** for Loss of Connectivity (today there's loss but no restore).
3. **Settable detection time** for life-safety SIMs.
4. **Outage webhooks** for Network Availability (started, restored).
5. **Outage areas as polygons** on every record, or a fleet-exposure query.
