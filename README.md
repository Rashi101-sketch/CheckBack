# CheckBack

**Post-outage recovery for personal alarms.** When Telstra's network comes back after an outage, CheckBack finds which alarms didn't come back with it, fixes what it can remotely, and gives the alarm provider a short, ranked list of the people who still need a check, each with an owner.

Built for Telstra IoT Fest 2026 with the four featured APIs: IoT Loss of Connectivity, Network Availability, Location Verification and Location Retrieval.

- [Architecture and flows](docs/architecture.md)
- [How the APIs and signals drive behaviour](docs/apis-and-signals.md)

## Run it

You need Python 3.11+ and Node 18+.

```bash
cd checkback/backend
python -m venv .venv
.venv/Scripts/python -m pip install fastapi "uvicorn[standard]" httpx pytest
```

```bash
cd checkback/frontend
npm install
npm run build
```

```bash
cd checkback/backend
.venv/Scripts/python -m uvicorn app.main:app --port 8000
```

Open http://localhost:8000 and press **Play**. (On macOS or Linux, use `.venv/bin/python`.)

For frontend development with hot reload, run `npm run dev` in `frontend/` and open http://localhost:5173. It forwards `/api` and `/webhooks` to the backend.

## The demo (about 90 seconds at 240×)

The scenario: an unplanned Telstra 4G outage over the Melbourne CBD from 05:00 to 07:00, the same area as the TDev sandbox's sample outage, with 33 alarm clients (32 on Telstra SIMs, 1 on Optus, which Telstra's APIs can't see).

1. **05:00, outage.** Loss of Connectivity events arrive through the webhook. Network Availability confirms the outage and its polygon turns red on the map. Location Verification checks which mobile pendants are inside it.
2. **05:40, Ken.** His pendant drops while he's out in Carlton. Location Verification says he's outside the outage. Location Retrieval plus Network Availability for Carlton finds no outage there, so his silence is **unexplained** and a welfare follow-up is raised straight away.
3. **07:00, restore.** Network Availability reports the outage in `past`, and the post-outage check starts for 26 alarms.
4. **Recovery ladder.**
   - **Joan** sends a fresh test by herself and is verified.
   - Stuck alarms get a paced **network nudge** or an **SMS command**.
   - **Arthur's** family get a guided-restart SMS, reply DONE, and confirm the test arrived.
   - **Rose's** alarm kept working over Ethernet backup.
   - **Margaret's** test fails after a restart, so her case stays open with *Field support - R. Patel*.
5. **Same outage, three ways** (bottom tab):
   - Today: unknown until the next daily test.
   - With Network Availability alone: call all 26 clients.
   - With CheckBack: 7 people to contact, 25 of 26 confirmed.

Controls: Play/Pause, Speed, ⏭ Outage start, ⏭ Restore, Autopilot (scripted family and operator replies; switch it off to click the case actions yourself), Reset.

## Live Telstra sandbox

Copy `backend/.env.example` to `backend/.env`, set `TELSTRA_MODE=live`, and fill in your TDev client credentials plus the exact URLs from the sandbox cURL commands. Never commit `.env`.

- Every call shows in the console's API log as **live**, **mock**, **live failed - mock used**, or **proposed API (simulated)**.
- If a live call fails, the mock answer in the documented format keeps the demo running.
- Sandbox data is canned. CheckBack keeps the sandbox's outage area and places it on the demo clock.
- To receive real Loss of Connectivity pushes, expose the server over HTTPS (for example `cloudflared tunnel --url http://localhost:8000`) and set `PUBLIC_WEBHOOK_URL`.

## What is live and what is simulated

- **Live (in live mode):** OAuth and the four Telstra API calls, plus the webhook endpoint.
- **Simulated:** the clients, the alarms and how each recovers, the outage timeline, the provider's test feed, and family and operator replies.
- **Proposed, not yet a Telstra API:** the reconnect nudge.
- **Examples only:** restart steps. Each provider loads its own approved procedure per device model.

## Tests

```bash
cd checkback/backend
.venv/Scripts/python -m pytest -q
```

The tests run the whole outage headless and check each spotlight alarm's outcome. They also check the "old stored data is not a fresh test" rule.

## Layout

```
checkback/
  backend/app/
    main.py       FastAPI app: webhook, provider feed, sim controls, case actions, state
    engine.py     recovery engine: triage, ladder, verification rule, priority, metrics
    telstra.py    Telstra API client (live with mock fallback, API log)
    sim.py        demo world: clock, outage, alarm behaviour, scripted people, mock answers
    catalog.py    device models (approved steps) and synthetic clients
    geo.py        WKT polygons, point-in-polygon, distances
    store.py      SQLite
  backend/tests/  scenario tests
  frontend/src/   React console (map, recovery board, case detail, tabs)
  docs/           architecture and API/signal docs
```
