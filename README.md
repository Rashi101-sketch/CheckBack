# CheckBack

**When the network comes back, CheckBack makes sure every alarm does too, and that a named person is fixing the ones that don't.**

Team NovaSync's entry for Telstra IoT Fest 2026 (card D1850), built on four Telstra IoT network APIs.

## Why it matters, and who it's for

About 400,000 Australians, many of them older people living alone, rely on a monitored personal alarm with a SIM inside ([MTAA](https://www.mtaa.org.au/3Gshutoff)). After a mobile outage, the network comes back, but some alarms don't. Providers told us they **phone every customer** to find out which ones, which can take hours or a full day. Meanwhile someone may be wearing an alarm that can't call for help.

CheckBack is for the **monitoring team at a personal-alarm provider**, and for **Telstra**, which can offer it on its IoT SIMs. It:
1. uses Telstra's network signals to work out **which alarms were affected**;
2. waits for each alarm to **prove it works**: a fresh test, sent after the network is back, that reached the monitoring centre or a family member;
3. **fixes what it can remotely**: a paced reconnect nudge, an SMS command, or restart steps texted to family;
4. gives **every remaining case to a named person**, highest risk first;
5. raises an **unexplained silence** (an alarm silent where there's no outage) as a welfare check straight away.

In our demo outage: **46 of 47 affected alarms proven protected, 6 people needed, instead of calling all 53.** The business case for Telstra is in [docs/commercial-model.md](docs/commercial-model.md).

## How it works

![CheckBack architecture](docs/submission/architecture-v3.png)

| # | Step | What CheckBack uses |
|---|---|---|
| 1 | Load the provider's fleet | CSV export (or the built-in demo fleet) |
| 2 | Spot outages in the fleet's postcodes | **Network Availability** |
| 3 | See which alarm SIMs dropped off, and why | **IoT Loss of Connectivity** (webhook) |
| 4 | Is the pendant inside the outage? | **Location Verification** (in / out / partly, never a position) |
| 5 | Where is a silent pendant, and is there an outage there? | **Location Retrieval** + Network Availability |
| 6 | Fix it, cheapest first | Wait → reconnect nudge (an API we propose) → SMS command → family text that an operator approves, or a call → visit |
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

Bad rows are reported by line number (for example `line 7: postcode '30x3' must be four digits`), and the server won't start on a bad file.

**2. Telstra's loss events.** Set `PUBLIC_WEBHOOK_URL` to the public HTTPS address of `/webhooks/loss-of-connectivity`. At startup, CheckBack subscribes every Telstra alarm SIM to it.

**3. The monitoring platform's test signals.** Send each test the centre receives (or a family member confirms) to:

```powershell
curl.exe -X POST http://127.0.0.1:8000/api/device-signals -H "Content-Type: application/json" -H "X-CheckBack-Key: <CHECKBACK_INGEST_TOKEN>" -d '{\"msisdn\":\"61400010004\",\"kind\":\"test\",\"seq\":42,\"ts\":\"2026-11-30T18:05:00+11:00\",\"route\":\"cellular\",\"recipient\":\"centre\"}'
```

- `seq` must increase with each test.
- `ts` is the time the test was sent. Only a test sent after the network was restored counts.
- The key header is only needed when `CHECKBACK_INGEST_TOKEN` is set, which it must be in deployment.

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
| `CHECKBACK_DB`, `PORT` | Database file (defaults to the temp folder) and port |

## What's real and what's simulated

| Real | Simulated in the demo (and labelled on screen) |
|---|---|
| All four Telstra APIs, called from our server. Verified live on 30 Nov 2026: [evidence](docs/evidence/live-2026-11-30/README.md) | The demo fleet's clients and alarms |
| The outage: the sandbox's own Network Availability record for Footscray 3011 | The outage ending (the sandbox record is always "current") |
| Location Verification TRUE / FALSE / PARTIAL and Location Retrieval areas, chosen by the sandbox's test numbers | Loss events: the sandbox accepts subscriptions but never sends events, so they're sent in Telstra's documented format |
| The Copilot's Gemini answers | People's replies when no phone is playing them; the reconnect nudge (a proposed API) |

Operations mode waits for provider signals and human replies. Without a messaging integration, drafts remain unsent and operators must contact families using their existing platform. Live API failures still fall back to recorded answers, so this mode remains an integration prototype until that behaviour and family access controls are hardened.

## Project layout

```
backend/app/      engine.py (recovery engine) · telstra.py (API adapters) · fleet.py (CSV loader)
                  ops.py (operations mode) · copilot.py (Gemini + rules) · realtime.py (WebSocket)
                  store.py (SQLite) · security.py · scenario.py + sim.py (demo story only)
backend/tests/    55 tests · backend/scripts/ rehearse.py, smoke_telstra.py, capture_fixtures.py
frontend/src/     pages/ (landing, console, story, proof, report, architecture, deck, phones) · components/
examples/         fleet-example.csv
docs/             architecture, commercial model, API evidence, demo runbook, Q&A, submission pack
```

## Tests

```powershell
cd backend; .\.venv\Scripts\python.exe -m pytest -q; .\.venv\Scripts\python.exe scripts\rehearse.py
cd ..\frontend; npm run build
```

The 55 tests cover the full story scenario, the phone-driven live moment, the Copilot, operations mode (fleet import, real-signal flow, demo controls switched off, restart persistence, fleet mismatch rejection and unsent actions), security and realtime. `rehearse.py` checks that two runs give identical results. `scripts/smoke_telstra.py --api all` checks the live sandbox.

## Deploy

There's a Render blueprint in `render.yaml` (one container, from the `Dockerfile`). See [docs/deployment.md](docs/deployment.md).

## More

- [Architecture](docs/architecture.md) · [Commercial case for Telstra](docs/commercial-model.md) · [How each API drives a decision](docs/apis-and-signals-v3.md)
- [Demo runbook](docs/demo-runbook.md) · [Q&A prep](docs/qa-prep.md) · [Pitch story](docs/pitch-story-v3.md) · [Video script](docs/video-script.md)
- [D1850 submission pack](docs/submission-v3.md) · [Two-page brief (PDF)](docs/submission/checkback-v3-brief.pdf) · [Live API evidence](docs/evidence/live-2026-11-30/README.md) · [Sandbox audit](docs/api-audit-2026-11-29.md)
- [Deployment](docs/deployment.md) · [Security](SECURITY.md) · [v3 spec](docs/v3-spec.md)

Built by Rashi Verma, Shivendra Prasad and Sonal Verma. This is an independent hackathon entry that uses synthetic data, and no provider endorses it. Nothing in this prototype certifies an alarm or a person's welfare.
