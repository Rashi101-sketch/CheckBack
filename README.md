# CheckBack

**An alarm goes silent. CheckBack asks the network whose problem it is, takes the one step that can work, and proves the alarm is back.**

Team NovaSync's entry for Telstra IoT Fest 2026 (card D1850), built on four featured Telstra IoT network APIs, two more for the diagnosis, and a working reference implementation of the API we propose.

> **For the finale:** the 10-minute run sheet is [docs/pitch-10min.md](docs/pitch-10min.md). What changed on 2 December and why is in [docs/audit-2026-12-02.md](docs/audit-2026-12-02.md).

## Why it matters, and who it's for

About 400,000 Australians, many of them older people living alone, rely on a monitored personal alarm with a SIM inside ([MTAA](https://www.mtaa.org.au/3Gshutoff)). After a mobile outage, the network comes back, but some alarms don't. Providers told us they **phone every customer** to find out which ones, which can take hours or a full day. Meanwhile someone may be wearing an alarm that can't call for help.

And on an ordinary day, when one alarm goes quiet, providers told us they ring the customer and ask them to **switch it off and on**, whatever is actually wrong. A restart can't fix a suspended SIM, can't reach a flat battery, and isn't needed for a stale session the network could clear itself.

CheckBack is for the **monitoring team at a personal-alarm provider**, and for **Telstra**, which can offer it on its IoT SIMs. It:
1. uses Telstra's network signals to work out **which alarms were affected**;
2. **diagnoses each silent alarm from network evidence**: is it the network, the SIM, a stale connection, the device, or power? ([how](docs/triage.md));
3. takes **the one step that can work for that cause**, and skips the ones that can't: a paced network reconnect, an SMS command, a SIM fix with Telstra, or a text to family with the right ask (charge it, press for a test, restart it);
4. waits for each alarm to **prove it works**: a fresh test, sent after the network is back, that reached the monitoring centre or a family member;
5. gives **every remaining case to a named person**, highest risk first;
6. raises an **unexplained silence** (an alarm silent where there's no outage) as a welfare check straight away. It never reads silence as a medical event.

In our demo outage: **46 of 47 affected alarms proven protected, 6 people needed, instead of calling all 53.** Of the 20 alarms that got stuck, **14 were fixed without contacting anyone**, and 9 remote steps that could not have worked were never tried. The business case for Telstra is in [docs/commercial-model.md](docs/commercial-model.md).

## How it works

![CheckBack architecture](docs/submission/architecture-v3.png)

| # | Step | What CheckBack uses |
|---|---|---|
| 1 | Load the provider's fleet | CSV export (or the built-in demo fleet) |
| 2 | Spot outages in the fleet's postcodes | **Network Availability** |
| 3 | See which alarm SIMs dropped off, and why | **IoT Loss of Connectivity** (webhook) |
| 4 | Is the pendant inside the outage? | **Location Verification** (in / out / partly, never a position) |
| 5 | Where is a silent pendant, and is there an outage there? | **Location Retrieval** + Network Availability |
| 6 | Diagnose: whose problem is it? | **IoT Connectivity Service** (SIM active, blocked, last connected) + **Control Center** session details + the reason code from Loss of Connectivity |
| 6b | Take the step that fits the cause | Reconnect nudge (the API we propose, running as a reference implementation) · SMS command · SIM fix with Telstra · family text that an operator approves, or a call · visit |
| 7 | Proof | The provider's test feed (`POST /api/device-signals`) |
| 8 | People decide | Console ranked by risk, evidence for every decision, Gemini Copilot (drafts only) |
| 9 | Report | Time to protected, people needed, calls avoided |

Full details, including data boundaries and what happens when something fails: [docs/architecture.md](docs/architecture.md).

## It's an application: two ways to run it

The same engine runs in both modes. Only the inputs change.

| | **Demo story** (default) | **Operations mode** (`-Fleet your.csv`) |
|---|---|---|
| Fleet | 59 synthetic alarms around Footscray 3011 | Your CSV (template: [examples/fleet-example.csv](examples/fleet-example.csv)) |
| Clock | Fast, with story chapters | Real time |
| Loss events and test signals | Simulated in Telstra's format, or played by two phones | Telstra's webhook and your monitoring platform's feed |
| People | Simulated, or played by phones | Real. Every family text waits for an operator to approve it |
| Telstra APIs | Live sandbox or recorded answers | The same |

## Install

You need **Python 3.11+** and **Node 22**. Run these from this folder in PowerShell, once:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt "pytest>=8,<10"
cd ..\frontend
npm ci
cd ..
```

**Keys** go in `backend\.env` (copy `backend\.env.example`; git ignores the file). Both are optional:
- `TELSTRA_CLIENT_ID` and `TELSTRA_CLIENT_SECRET`: your TelstraDev sandbox key (TelstraDev → API keys). The server fetches its own tokens. Without them, CheckBack replays real recorded sandbox answers.
- `GEMINI_API_KEY`: a Google AI Studio key for the Recovery Copilot. Without it, the Copilot answers with rules, using the same tools.

## Run

```powershell
.\start.ps1                                   # demo story, recorded Telstra answers (works offline)
.\start.ps1 -Telstra live                     # demo story, calling the Telstra sandbox now
.\start.ps1 -Fleet .\examples\fleet-example.csv -Telstra live   # operations mode: your own fleet
.\start.ps1 -Phones                           # let phones on the same Wi-Fi play the pendant and family
```

Then open http://127.0.0.1:8000. The script builds the web app first; add `-NoBuild` to skip that. On macOS or Linux, build with `cd frontend && npm run build`, then run `cd backend && TELSTRA_MODE=mock CHECKBACK_FLEET=../examples/fleet-example.csv .venv/bin/python -m uvicorn app.main:app` (leave out `CHECKBACK_FLEET` to run the demo story). With Docker: `docker compose up --build -d`.

| Page | What it is |
|---|---|
| `/` | Landing page: the problem, who it's for, how it works, the architecture |
| `/story` | **Story mode**: the 3-minute demo as a story driving the live system. Arrow keys move through it; `?step=ken` opens one moment |
| `/console` | Recovery console: map, priority queue, case evidence, Copilot, API inspector, phones |
| `/lab` | **Fault lab**: break a working alarm four ways (stale session, hung software, suspended SIM, switched off) and watch the evidence, the verdict, the step and the proof |
| `/proof` | The same outage, three ways: wait for the daily test, call everyone, or CheckBack |
| `/report` | The outage report for the provider's manager, with CSV export |
| `/architecture` | The architecture diagram, full screen |
| `/pitch` | Pitch deck (N shows notes; Ctrl+P saves a PDF) |
| `/pendant/<id>`, `/family/<id>` | Phone pages: a phone plays an alarm or a family member (QR codes in the console) |
| `/api/docs` | API reference (development mode) |

## Connect a provider (operations mode)

CheckBack accepts three inputs for evaluating a provider fleet. A production pilot also needs messaging delivery, access controls and carrier approval. Reconnect nudges are proposed; device commands and SMS delivery are not connected. Operations mode creates manual guidance tasks and preserves drafts instead of claiming those actions were sent.

Use a dedicated persistent `CHECKBACK_DB` for each provider fleet. Operations startup preserves cases, messages, device test history and queued work. A database with a different set of device IDs, SIM numbers or device-to-client assignments is rejected without deleting it. Demo startup still resets its disposable database; never point the demo at the provider database.

**1. The fleet: a CSV, one row per alarm.** Most monitoring platforms can export this.

| Column | Required | Notes |
|---|---|---|
| `client_id`, `device_id` | yes | 1–12 letters, digits, `-` or `_` |
| `name`, `suburb`, `state`, `postcode`, `lat`, `lon` | yes | Australian state code, 4-digit postcode, home coordinates |
| `msisdn` | yes | The alarm SIM's number (`61…` or `04…`) |
| `carrier` | yes | `Telstra`, or another network (shown as "not visible to Telstra") |
| `model` | yes | A known model, or any name (generic restart steps until you add your own) |
| `age`, `lives_alone`, `risk` | no | `lives_alone` is yes/no; `risk` is low, medium or high (sets priority) |
| `monitoring`, `contact_name`, `contact_phone` | no | `monitoring` is `centre` or `family` (family-monitored alarms send tests to family) |
| `kind`, `backup_route`, `battery_hours` | no | `home_unit` or `mobile_pendant`; `none`, `ethernet`, `wifi` or `unknown` |
| `iccid`, `imei` | no | `iccid` lets CheckBack read Control Center session details; `imei` lets it spot a SIM moved to another device |

Bad rows are reported by line number (for example `line 7: postcode '30x3' must be four digits`), and the server won't start on a bad file.

**2. Telstra's loss events.** Set `PUBLIC_WEBHOOK_URL` to the public HTTPS address of `/webhooks/loss-of-connectivity`. At startup, CheckBack subscribes every Telstra alarm SIM to it.

**3. The monitoring platform's test signals.** Send each test the centre receives (or a family member confirms) to:

```powershell
curl.exe -X POST http://127.0.0.1:8000/api/device-signals -H "Content-Type: application/json" -H "X-CheckBack-Key: <CHECKBACK_INGEST_TOKEN>" -d '{\"msisdn\":\"61400010004\",\"kind\":\"test\",\"seq\":42,\"ts\":\"2026-11-30T18:05:00+11:00\",\"route\":\"cellular\",\"recipient\":\"centre\"}'
```

- `seq` must increase with each test.
- `ts` is the time the test was sent. Only a test sent after the network was restored counts.
- The key header is only needed when `CHECKBACK_INGEST_TOKEN` is set, which it must be in deployment.

**4. Ask why an alarm is silent (optional, for a monitoring platform).** One call returns the SIM record, the session and the verdict, and changes nothing:

```powershell
curl.exe -X POST http://127.0.0.1:8000/api/v1/triage -H "Content-Type: application/json" -d '{\"msisdn\":\"61400010004\"}'
```

**The reconnect API we propose** runs at `POST /api/proposed/reconnect/v0/requests` (spec: [docs/api/reconnect-v0.yaml](docs/api/reconnect-v0.yaml)). It answers 202 with a queue position, or refuses and says why.

## Settings

| Variable | What it does |
|---|---|
| `TELSTRA_MODE` | `mock` (recorded sandbox answers, the default) or `live` |
| `TELSTRA_CLIENT_ID`, `TELSTRA_CLIENT_SECRET` | TelstraDev sandbox key |
| `CHECKBACK_FLEET` | Path to a fleet CSV, which turns on operations mode |
| `PUBLIC_WEBHOOK_URL` | Public HTTPS address for Telstra's loss events |
| `GEMINI_API_KEY`, `GEMINI_MODELS` | Copilot key, and the models to try in order (default `gemini-3.8-flash,gemini-3-flash-preview,gemini-3.1-flash-lite`) |
| `CHECKBACK_ENV` | `development` or `deployment` |
| `CHECKBACK_OPERATOR_TOKEN`, `CHECKBACK_INGEST_TOKEN` | Separate keys (32+ characters) for staff and for feeds |
| `CHECKBACK_PUBLIC_DEMO` | `1` for a public, read-mostly simulation (no live Telstra calls, no feeds) |
| `NUDGE_RATE_PER_MIN` | How many reconnect nudges per minute (protects the network) |
| `ICM_CLIENT_ID`, `ICM_CLIENT_SECRET` | Telstra IoT Connectivity Service key (production; needs an ICM account). Without it the demo's network twin answers in the same format |
| `CC_BASE_URL`, `CC_USERNAME`, `CC_API_KEY` | Cisco IoT Control Center REST, for session details |
| `CC_PASSWORD`, `CC_LICENSE_KEY` | Control Center SOAP, for Send Cancel Location (untested against a live tenant) |
| `CHECKBACK_DB`, `PORT` | Database file (defaults to the temp folder) and port |

## What's real and what's simulated

| Real | Simulated in the demo (and labelled on screen) |
|---|---|
| All four Telstra APIs, called from our server. Verified live on 30 Nov 2026: [evidence](docs/evidence/live-2026-11-30/README.md) | The demo fleet's clients and alarms |
| The outage: the sandbox's own Network Availability record for Footscray 3011 | The outage ending (the sandbox record is always "current") |
| Location Verification TRUE / FALSE / PARTIAL and Location Retrieval areas, chosen by the sandbox's test numbers | Loss events: the sandbox accepts subscriptions but never sends events, so they're sent in Telstra's documented format |
| The Copilot's Gemini answers | People's replies when no phone is playing them |
| The diagnosis rules, and the reconnect API with its guardrails and pacing | The network's answers to the diagnosis (a network twin, in the documented format of the IoT Connectivity Service and Control Center session APIs) |

Operations mode waits for provider signals and human replies. Without a messaging integration, drafts remain unsent and operators must contact families using their existing platform. Live API failures still fall back to recorded answers, so this mode remains an integration prototype until that behaviour and family access controls are hardened.

## Project layout

```
backend/app/      engine.py (recovery engine) · triage.py (diagnosis rules) · reconnect.py (proposed API)
                  nettwin.py (demo network twin) · telstra.py (API adapters) · fleet.py (CSV loader)
                  ops.py (operations mode) · copilot.py (Gemini + rules) · realtime.py (WebSocket)
                  store.py (SQLite) · security.py · scenario.py + sim.py (demo story only)
backend/tests/    121 tests · backend/scripts/ rehearse.py, smoke_telstra.py, capture_fixtures.py
frontend/src/     pages/ (landing, console, story, proof, report, architecture, deck, phones) · components/
examples/         fleet-example.csv
docs/             architecture, commercial model, API evidence, demo runbook, Q&A, submission pack
```

## Tests

```powershell
cd backend; .\.venv\Scripts\python.exe -m pytest -q; .\.venv\Scripts\python.exe scripts\rehearse.py
cd ..\frontend; npm run build
```

The 121 tests cover the diagnosis rules, the cause ranking, the reconnect API's refusals, the fault lab, the full story scenario, the phone-driven live moment, the Copilot, operations mode (fleet import, real-signal flow, demo controls switched off, restart persistence, fleet mismatch rejection and unsent actions), security and realtime. `rehearse.py` checks that two runs give identical results. `scripts/smoke_telstra.py --api all` checks the live sandbox.

## Deploy

There's a Render blueprint in `render.yaml` (one container, from the `Dockerfile`). See [docs/deployment.md](docs/deployment.md).

## More

- [How a silent alarm is diagnosed](docs/triage.md) · [Reconnect API spec](docs/api/reconnect-v0.yaml) · [Audit and rebuild, 2 Dec](docs/audit-2026-12-02.md) · [10-minute run sheet](docs/pitch-10min.md)
- [Architecture](docs/architecture.md) · [Commercial case for Telstra](docs/commercial-model.md) · [How each API drives a decision](docs/apis-and-signals-v3.md)
- [Demo runbook](docs/demo-runbook.md) · [Q&A prep](docs/qa-prep.md) · [Pitch story](docs/pitch-story-v3.md) · [Video script](docs/video-script.md)
- [D1850 submission pack](docs/submission-v3.md) · [Two-page brief (PDF)](docs/submission/checkback-v3-brief.pdf) · [Live API evidence](docs/evidence/live-2026-11-30/README.md) · [Sandbox audit](docs/api-audit-2026-11-29.md)
- [Deployment](docs/deployment.md) · [Security](SECURITY.md) · [v3 spec](docs/v3-spec.md)

Built by Rashi Verma, Shivendra Prasad and Sonal Verma. This is an independent hackathon entry that uses synthetic data, and no provider endorses it. Nothing in this prototype certifies an alarm or a person's welfare.
