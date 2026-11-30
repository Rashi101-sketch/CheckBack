# CheckBack

**When the network comes back, CheckBack makes sure every alarm does too, and that a named person is fixing the ones that don't.**

Team NovaSync's entry for Telstra IoT Fest 2026 (card D1850). Built for personal-alarm providers, on Telstra's four IoT network APIs.

After a mobile outage, providers told us they call every customer, because the network coming back doesn't mean each alarm did. CheckBack uses Telstra's network signals to work out which alarms were affected, waits for each one to **prove** it works (a fresh test that reached its recipient), fixes what it can remotely, and gives every remaining case to a named person.

## See it

| Route | What it is |
|---|---|
| `/` | Landing page: the problem, how it works, what each API decides |
| `/story` | **Story mode**: the 3-minute demo as a story, Arthur's world on the left and what the network and CheckBack see on the right, driving the live system (Problem → Idea → Demonstrate → Value → Scale). Arrow keys; `?step=ken` opens a moment |
| `/pitch` | Pitch deck (8 slides, N for notes, Ctrl+P for PDF) |
| `/architecture` | Full-screen architecture diagram |
| `/console` | Recovery console: map, priority queue, case evidence, Copilot, API inspector, phones |
| `/proof` | Same outage, three ways |
| `/report` | Outage report for the provider's manager, with CSV export |
| `/pendant/D102`, `/family/D102` | A phone becomes Arthur's pendant / his daughter Sam (scan the QR codes in the console) |
| `/legacy` | The first prototype, kept for comparison |

## What's real and what's simulated

| Real | Simulated (and labelled as such) |
|---|---|
| All four Telstra APIs, called from our server (verified 30 Nov 2026, see `docs/evidence/live-2026-11-30/`) | The provider's clients and alarms (a synthetic fleet in Footscray) |
| The outage: the sandbox's own Network Availability record for Footscray 3011, read at startup | The outage moving from current to past (the sandbox record is always current) |
| Location Verification TRUE / FALSE / PARTIAL and Location Retrieval areas, chosen by the sandbox's test numbers | Loss-of-connectivity events (the sandbox accepts subscriptions but never posts events), sent in Telstra's documented format |
| Offline mode replays the **recorded** sandbox answers (`backend/app/fixtures/sandbox.json`) | People's replies when no phone is playing them; the reconnect nudge (a proposed API) |

## The demo story (one run, same every time)

47 Telstra alarms in Footscray are affected, 5 more are on another network. **46 of 47 are proven protected, with 6 people needed, versus calling all 53** (median 8 simulated minutes after restore).

- **Ken**: his pendant goes silent during the outage, but Location Verification says FALSE, Location Retrieval finds it in the CBD, and Network Availability shows no outage there. So a person checks on him now, instead of waiting hours.
- **Arthur**: stuck after the outage. CheckBack drafts a text to his daughter Sam; an operator approves it; a real phone (Sam) gets the restart steps, a second phone (the pendant) is restarted and pressed, and Arthur turns green.
- **Margaret**: the restart fails, so she stays open with a named owner (field support).
- **Rose**: an Ethernet backup keeps her alerts getting through during the outage.
- **Bill**: on another network, so Telstra can't see him; he waits for his daily test.

## Run it

Python 3.11+ and Node 22. On Windows, from this folder:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt "pytest>=8,<10"
cd ..\frontend
npm ci
cd ..
.\start-demo.ps1                 # offline: recorded sandbox answers
.\start-demo.ps1 -Mode live      # live Telstra sandbox (needs the API key in backend\.env)
.\start-demo.ps1 -Phones         # let phones on the same Wi-Fi open the pendant and family pages
```

Open http://127.0.0.1:8000/story. Light theme by default; the moon button switches to dark (or add `?theme=dark`). With Docker: `docker compose up --build -d`. Hosted: see [docs/deployment.md](docs/deployment.md) (Render blueprint in `render.yaml`).

**Keys** (never commit them; `backend/.env` is git-ignored):
- `TELSTRA_CLIENT_ID` / `TELSTRA_CLIENT_SECRET`: the TDev sandbox API key. The server fetches its own tokens.
- `ANTHROPIC_API_KEY` (optional): switches the Recovery Copilot from rules to Claude Opus 5.5. Without it the Copilot still answers, using the same read-only tools.

## How it's built

- **Backend** (`backend/app`): FastAPI. `telstra.py` (the four API adapters with an inspector log), `replay.py` (recorded sandbox answers), `scenario.py` (fleet and story), `engine.py` (Signal → Insight → Decision → Action → Verify, the recovery ladder, priority, owners, provenance), `sim.py` (device behaviour, people, phone twins), `copilot.py` (read-only tools, Claude or rules), `realtime.py` (WebSocket live updates).
- **Frontend** (`frontend/src`): React + TypeScript + Tailwind (light and dark themes), Leaflet maps, live updates over WebSocket with polling fallback.
- **Tests**: `cd backend; .\.venv\Scripts\python.exe -m pytest -q` (49 tests, including the full scenario, the phone-driven live moment and the Copilot). `scripts/rehearse.py` checks two runs give identical results. `scripts/smoke_telstra.py --api all ...` checks the live sandbox.

## More

- **Submission:** [D1850 submission pack](docs/submission-v3.md) · [architecture diagram](docs/submission/architecture-v3.png) · [two-page brief (PDF)](docs/submission/checkback-v3-brief.pdf) · [how the APIs drive decisions](docs/apis-and-signals-v3.md)
- [v3 spec and wireframes](docs/v3-spec.md) · [Live API evidence](docs/evidence/live-2026-11-30/README.md) · [51-scenario sandbox audit](docs/api-audit-2026-11-29.md)
- [Demo runbook](docs/demo-runbook.md) · [Pitch story](docs/pitch-story-v3.md) · [Video script](docs/video-script.md)
- [Deployment](docs/deployment.md) · [Security](SECURITY.md)
- First-prototype materials (superseded by v3): `docs/submission/`, `docs/architecture.md`, `docs/use-case-and-impact.md`, `docs/commercial-model.md`

Built by Rashi Verma, Shivendra Prasad and Sonal Verma. Independent hackathon entry; synthetic data only; no provider endorsement is implied. Nothing in this prototype certifies an alarm or a person's welfare.
