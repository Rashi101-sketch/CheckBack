# CheckBack

IoT Fest 2026 - Team Hackathon Project

**Post-outage recovery for personal alarms.** When Telstra's network comes back after an outage, CheckBack finds which alarms didn't come back with it, fixes what it can remotely, and gives the alarm provider a short, ranked list of the people who still need a check, each with an owner.

Built for Telstra IoT Fest 2026 with the four featured APIs: IoT Loss of Connectivity, Network Availability, Location Verification and Location Retrieval.

- [Architecture and flows](docs/architecture.md)
- [How the APIs and signals drive behaviour](docs/apis-and-signals.md)
- [Live demo and sandbox runbook](docs/demo-runbook.md)
- [Submission handoff](docs/submission.md)
- [Presentation PDF](docs/submission/pitch.pdf)
- [Architecture PDF](docs/submission/architecture.pdf)

## Run it

You need Python 3.11+ and Node 18+.

```bash
cd checkback/backend
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
```

```bash
cd checkback/frontend
npm ci
npm run build
```

```bash
cd checkback/backend
.venv/Scripts/python -m uvicorn app.main:app --port 8000
```

Open http://localhost:8000 and press **Play**. (On macOS or Linux, use `.venv/bin/python`.)

On Windows, after installing the dependencies, run `./start-demo.ps1` from the `checkback` directory. It builds the frontend and starts the console with a dedicated temporary demo database. The **Presentation** button opens the offline HTML slides at `/pitch`. Use the arrow keys to change slides and N to show presenter notes.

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

You can also set `TELSTRA_ACCESS_TOKEN` to a token generated in the sandbox. It takes precedence over OAuth credentials and should contain the raw token value. Replace it locally when it expires. Use the full request URL and parameters copied from the sandbox cURL example to verify the endpoint.

- Every call shows in the console's API log as **live**, **mock**, **live failed - mock used**, or **proposed API (simulated)**.
- If a live call fails, the mock answer in the documented format keeps the demo running.
- Sandbox data is canned. CheckBack keeps the sandbox's outage area and places it on the demo clock.
- To receive real Loss of Connectivity pushes, expose the server over HTTPS (for example `cloudflared tunnel --url http://localhost:8000`) and set `PUBLIC_WEBHOOK_URL`.

## What is live and what is simulated

- **Sandbox verification:** inspect each API log row. The verified rehearsals currently use local fixtures. Live calls and carrier-originated callbacks need team credentials and separate checks.
- **Simulated:** the clients, the alarms and how each recovers, the outage timeline, the provider's test feed, and family and operator replies.
- **Proposed, not yet a Telstra API:** the reconnect nudge.
- **Examples only:** restart steps. Each provider loads its own approved procedure per device model.

## Tests

```bash
cd checkback/backend
.venv/Scripts/python -m pytest -q
```

The tests cover the complete scenario, timestamp and sequence checks, backup evidence, family confirmation, sandbox fallback labels, provider HTTP feed and reset. A case requires a qualifying confirmed test before it can be closed.

From `backend`, run `.venv/Scripts/python scripts/rehearse.py --output ../docs/submission/simulation-results.json` for two deterministic rehearsals. Both reproduce 25 of 26 alarms verified, with seven people needing contact. Recovery effects are simulated, and the 26-person baseline assumes contacting everyone affected.

## Submission materials

The `docs/submission` directory contains the architecture diagram, API explanation, impact summary, six-slide HTML presentation and PDF, and measured simulation output. The HTML deck works offline.

To regenerate the documents, install `tools/requirements.txt` into a development environment, then run `python tools/build_submission.py` from `checkback`. The generator reads the rehearsal output and checks text fit while writing the PDFs.

To create a source and presentation package with Git history, run `python tools/package_submission.py --output PATH_TO_ZIP` from `checkback`. It includes tracked project files and a Git bundle. Environment credentials, databases and installed dependencies are excluded.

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
