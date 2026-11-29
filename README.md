# CheckBack

**The network is back. Is the alarm?**

NovaSync's Telstra IoT Fest 2026 prototype helps personal-alarm teams verify recovery after an outage and give unresolved cases an owner. The project includes a polished landing page, operator console, deterministic recovery simulation, offline presentation, evidence PDFs, deployment recipe and regression tests.

## Start the demonstration

With Docker Engine and Compose installed, from this directory:

```sh
docker compose up --build -d
```

Open **http://localhost:8000/**. Choose **Open demo**, then **Run proof point**. The complete deterministic scenario finishes with 25 of 26 alarms verified and one unresolved case assigned to support. Those are simulated results. Docker execution still needs confirmation in an environment with Docker; source-level checks are recorded in the completion report.

| Route | Purpose |
|---|---|
| `/` | Project landing page and interactive workflow preview |
| `/console` | Operator workspace, map, case evidence, actions and API log |
| `/pitch` | Offline-capable presentation with presenter notes |
| `/api/health` | Service health, mode and version |
| `/api/config` | Non-sensitive workspace access configuration |

## Run without Docker

Use Python 3.11+ and Node 22. On Windows:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt "pytest>=8,<10"
cd ..\frontend
npm ci
cd ..
.\start-demo.ps1
```

On Linux/macOS, use `.venv/bin/python` to install backend dependencies, run `npm ci && npm run build` in frontend, and run `python -m uvicorn app.main:app --host 127.0.0.1 --port 8000` from backend. Use one worker. The app intentionally rebuilds a synthetic dataset at startup/reset.

## One clear proof point

The same outage is shown three ways: wait for a scheduled check, contact all 26 potentially affected clients, or use CheckBack's network context and fresh-test evidence to identify seven people needing contact. Two deterministic rehearsals reproduce 14 verified automatically including backup, five after simulated remote actions, six after guided restarts and one unresolved case. The median among verified cases is eight simulated minutes after restoration. The comparison baseline assumes calling everyone affected; actual savings need a pilot.

Joan demonstrates an automatic test, Arthur demonstrates family receipt confirmation, Margaret demonstrates a failed test with a named follow-up owner, Ken demonstrates unexplained loss outside the outage, and Rose demonstrates an independently verified Ethernet backup.

## APIs and honesty about evidence

Loss of Connectivity opens a case; Network Availability supplies outage context; Location Verification checks exposure; Location Retrieval supports investigation. A provider test receipt verifies recovery. Location or reconnection alone cannot verify safety.

The portal audit exercised 51 scenarios across the four APIs. Direct backend requests on the user's terminal reached the gateway but returned 401; current authentication and real carrier callbacks remain unverified. Logs identify `live`, `live partial`, `live + simulated timeline`, local fixtures, failed requests with fallback and proposed actions separately. The accelerated console deliberately uses a synthetic timeline; raw Network Availability is the adapter default.

All bundled clients, feeds, outage timing, recovery effects, messages and replies are synthetic. Reconnect nudge is a proposed API. The location sandbox returns fixed sample data and is not production tracking. Nothing in this prototype certifies an alarm or person's welfare.

## Security and deployment

Public deployment defaults to fixture-only synthetic mode with external ingestion disabled. Restricted deployment requires a server-side operator key; ingestion uses a separate key. Requests have bounded bodies, rates and inputs, with security headers and host/origin checks. Credentials stay outside Git and frontend assets. See [SECURITY.md](SECURITY.md) and [deployment instructions](docs/deployment.md). This is a resettable demo, not a production monitoring system.

## Verify

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe scripts\rehearse.py
cd ..\frontend
npm run build
```

CI runs the same checks on Ubuntu. Live checks must use authorised current credentials. From backend, `python scripts/smoke_telstra.py --api network --suburb Footscray --state VIC --postcode 3011` fails if fallback is used. A supplied `TELSTRA_ACCESS_TOKEN` overrides OAuth; use its raw value privately. Never put credentials in chat, a URL or Git.

## Judge-facing materials

- [Judging evidence and session availability](docs/judging-and-session-review.md)
- [Architecture](docs/architecture.md) and [diagram PDF](docs/submission/architecture.pdf)
- [API/signal behaviour](docs/apis-and-signals.md) and [51-scenario audit](docs/api-audit-2026-11-29.md)
- [Use case and impact](docs/use-case-and-impact.md)
- [Commercial assumptions and pilot](docs/commercial-model.md)
- [Demo runbook](docs/demo-runbook.md) and [presentation notes](docs/pitch-notes.md)
- [Pitch PDF](docs/submission/pitch.pdf) and [HTML slides](docs/submission/pitch.html)
- [Submission handoff](docs/submission.md) and [completion checklist](docs/completion-plan.md)

Regenerate materials with `python tools/build_submission.py` after installing `tools/requirements.txt`. Create a clean source package with Git history using `python tools/package_submission.py --output PATH_TO_ZIP` after committing. The package excludes credentials and dependencies.

Built by Rashi Verma, Shivendra Prasad and Sonal Verma. Independent hackathon entry; no provider endorsement or production affiliation is implied.
