# Live Telstra sandbox check, 30 November 2026

This is the first time **our own backend server** (not the TDev portal) called all four Telstra IoT APIs and got real responses back. Every earlier backend attempt failed with 401 or a connection error.

Command (from `backend/`, with `TELSTRA_CLIENT_ID` and `TELSTRA_CLIENT_SECRET` in `.env`):

```powershell
$env:TELSTRA_MODE="live"; .venv\Scripts\python.exe scripts\smoke_telstra.py --api all --msisdn +61412345678 --callback https://example.com/notifications
```

## Results

| File | API | HTTP | What came back |
|---|---|---|---|
| `all-apis-oauth.json` | All four, with the token our server fetched itself | 200/201/200/200 | `verified: true` |
| `all-apis-true.json` | All four, with the portal token | 200/201/200/200 | `verified: true` |
| `network-*.json` | Network Availability | 200 | Footscray 3011 current (4G, planned) · Scarborough 6019 past · Prospect 5082 near future · Parramatta 2150 none |
| `location-false.json` | Location Verification + Retrieval | 200 | `+61400002001` → FALSE, polygon area |
| `location-partial.json` | Location Verification + Retrieval | 200 | `+61400002002` → PARTIAL (74%), circle 800 m |

None of these files contains a token or secret.

## What we learned (and fixed)

1. **Token endpoint.** The sandbox issues tokens at
   `https://prod.okapi.ogw.evolve.okapi.telstra.com/telstradev/v1/sandbox/oauth/token`
   (form body: `grant_type=client_credentials`, `client_id`, `client_secret`). The `og-network-auth-prod` realm URL the code used before returns `invalid_client` for TDev keys. The default is now fixed in `app/config.py` and `.env.example`.
2. **Loss of Connectivity number format.** Subscriptions reject `+61…` with `FIELD_INVALID msisdnFormat`; they need digits only (`61412345678`). The location APIs need the `+`. `TelstraClient.loc_subscribe` now strips the `+`.
3. **Sandbox times move with the clock.** Footscray's current outage today ran 15:45 to 19:36 Melbourne time. Yesterday's audit saw different times for the same record, so the demo must read the times from the response, not hard-code them.
4. **Loss of Connectivity is still stateless.** The subscription is accepted (201) but the sandbox never posts loss events to a webhook. Loss events in the demo still come from our simulator, in Telstra's documented format, and are labelled as simulated.
