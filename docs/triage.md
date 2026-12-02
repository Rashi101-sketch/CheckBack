# How CheckBack decides what happened to a silent alarm

Providers told us that when an alarm stops reporting they ring the customer and ask them to restart it. That works for some causes, cannot work for others, and always costs a call. CheckBack asks the network first.

The rules are in `backend/app/triage.py`: about 200 lines, no model, no hidden state. The engine gathers evidence, the rules return a verdict, and the engine takes the step the verdict names. After every wait it looks again.

## The evidence

| Evidence | Source | What it settles |
|---|---|---|
| Is there an outage where the alarm is, and has it ended? | Telstra **Network Availability** (plus **Location Verification** for pendants) | Network problem, or not |
| How the SIM dropped: it detached (0, 1, 6) or it vanished (2, 3, 7) | Telstra **Loss of Connectivity** `lossOfConnectReason` | A clean detach with no outage points to power |
| `serviceStatus` (AC, TS, TD, DE), `isBlocked`, `lastConnected`, `imei` | Telstra **IoT Connectivity Service** `GET /v2/services?msisdn=` | A SIM problem; whether the SIM has been seen since; a SIM moved to another device |
| `dateSessionStarted`, `dateSessionEnded` | Cisco **Control Center** `GET /rws/api/v1/devices/{iccid}/sessionInfo` | A stale session (resettable) or no session (only the device can return) |
| Has the monitoring platform heard anything since? | The provider's own feed | Connected but not reporting |
| How many of the other alarms in this outage are back | The fleet itself | Whether the area is still recovering |
| Last battery, mains and shutdown readings, where the provider sends them | Provider telemetry (optional) | Power |

In the demo the IoT Connectivity Service and Control Center answers come from a network twin in the documented format, labelled on every call. With `ICM_*` and `CC_*` settings the same adapters call the real endpoints. In operations mode without those keys the rules still run on what is real (outage, reason code, feed, fleet) and say "cause not established" rather than guess.

## The verdicts

| Verdict | Evidence that leads to it | Step | Contact |
|---|---|---|---|
| `AREA_OUTAGE` | A current outage covers the alarm | Wait | None |
| `SIM_BLOCKED` | `serviceStatus` is not AC, or `isBlocked` | SIM administrator fixes it with Telstra | None |
| `SIM_MOVED` | The IMEI differs from the provider's record | A person checks | Yes |
| `CONNECTED_NO_TEST` | A session started, or `lastConnected` moved, after the reference time; no fresh test | SMS command if the model accepts one; otherwise one test press | None, or one press |
| `STALE_SESSION` | A session from before the interruption is still open; nothing since | Network reconnect; then SMS command; then a person | None |
| `AREA_STILL_RECOVERING` | Fewer than half of the other alarms are back, within 30 minutes of restoration | Wait 5 minutes | None |
| `POWERED_DOWN` | Reported power-off; or battery at 15% or less off the charger; or a clean detach with no outage | A person charges it and switches it on | Yes |
| `DEVICE_NOT_RETURNING` | SIM fine, no session, not seen since, neighbours are back | A person restarts it now | Yes |
| `DEVICE_FAULT` | Restarted and still not seen | Technician or replacement | Yes |
| `NO_NETWORK_VIEW` | No SIM record and no session evidence | A person checks | Yes |

The reference time is when the alarm should have been back: restoration for an outage case, the loss itself otherwise.

## Why steps are skipped

- A network reconnect is an HSS Cancel Location. It reaches a SIM the network still has registered. For a SIM that is gone there is nothing to cancel, so the step is skipped instead of costing 8 minutes.
- An SMS is delivered to an attached device. To a detached one it waits at the message centre.
- A restart clears a modem that has locked itself out. Under 3GPP TS 24.301 a device may treat its SIM as invalid "until switching off" or until a 24 to 48 hour timer expires. It clears nothing on a suspended SIM, so nobody is asked.

Each skipped step is recorded on the case with its reason, shown struck through in the console, and counted in the report.

## What it does not decide

Anything about the person. Silence is never read as a medical event. When no cause is established, the case goes to a named person, ranked by risk, living alone, no working backup and time unprotected. And no verdict closes a case: only a fresh test that reached its recipient does.

## The API for a monitoring platform

`POST /api/v1/triage` with `{"msisdn": "614..."}` returns the SIM record, the session and the verdict, and changes nothing. One call per silent alarm instead of one phone call per customer.

## The proposed reconnect API

Spec: [api/reconnect-v0.yaml](api/reconnect-v0.yaml). Reference implementation: `backend/app/reconnect.py`. Sources and the wider audit: [audit-2026-12-02.md](audit-2026-12-02.md).
