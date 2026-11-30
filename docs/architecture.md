# CheckBack architecture

![CheckBack architecture](submission/architecture-v3.png)

The diagram is also a live page at `/architecture`, in light and dark. The numbers on it follow the story: 1 is the fleet loading, 9 is the manager's report.

## The idea in one line

Telstra's network signals tell CheckBack **which alarms were affected**. The provider's test feed tells it **which have proven they work again**. Everything in between is a recovery ladder that ends with a **named person** for each case that's left.

**The rule:** an alarm counts as *protected* only when a fresh test, sent after the network came back, has reached the monitoring centre or a family member who confirms it. Reconnecting isn't enough, and neither is old data the device had stored up.

## Components

| Part | What it does | Code |
|---|---|---|
| **Telstra adapters** | Gets OAuth client-credential tokens. Calls the four APIs, with retries. Logs every call for the API inspector. If a call fails, it uses a recorded answer and labels it. | `backend/app/telstra.py`, `replay.py` |
| **Recovery engine** | Signal → Insight → Decision → Action → Verify. It runs outage tracking, case opening, the recovery ladder, priority, owners and proof. | `backend/app/engine.py` |
| **Case store** | SQLite: fleet, outages, cases, the evidence trail (every event with its source), messages and the API log. | `backend/app/store.py` |
| **Recovery Copilot** | Google Gemini with five read-only tools: fleet status, open cases, one case, a Network Availability check, and drafting a message. It writes drafts and never acts. When there's no key or no internet, the same tools run on rules. | `backend/app/copilot.py` |
| **Live updates** | A WebSocket hub that pushes snapshots to the console, the story page and the phone pages (at most twice a second), with polling as a fallback. | `backend/app/realtime.py` |
| **Web app** | React + TypeScript + Tailwind: landing page, console, story mode, proof, report, architecture, deck, and the pendant and family phone pages. | `frontend/src` |
| **Fleet loader** (operations mode) | Reads a provider's CSV export and checks every row (postcodes, coordinates, phone numbers, duplicates). | `backend/app/fleet.py` |
| **Demo simulator** (demo only) | Plays the synthetic Footscray fleet, the people and the monitoring feed on a fast clock. It isn't used in operations mode. | `backend/app/sim.py`, `scenario.py` |

## The flow, step by step

| # | Step | API or input | The decision it drives |
|---|---|---|---|
| 1 | Load the fleet | CSV (operations mode) or the synthetic fleet (demo) | Which postcodes to watch, and which SIMs are on Telstra |
| 2 | Watch for outages | **Network Availability**, polled for every postcode in the fleet (every 10 min; every 5 min during an outage) | A *current* outage starts tracking. When it moves to *past*, recovery starts and every affected alarm must prove itself |
| 3 | Alarm drops off | **IoT Loss of Connectivity**, a webhook to `/webhooks/loss-of-connectivity` | Opens a case with Telstra's reason code (no signal, switched off, detection timer) |
| 4 | Is it the outage? | **Location Verification** for mobile pendants; the home address for home units | Inside the outage: explained, so wait for restore. Outside: unexplained |
| 5 | Unexplained silence | **Location Retrieval**, then **Network Availability** for that area | If there's no outage where the pendant is, a person checks on them now (welfare check) instead of waiting hours |
| 6 | Recovery ladder | Wait 15 min → paced **reconnect nudge** (proposed API) → SMS command → guided restart (family text that an operator approves, or a call) → visit | The cheapest fix first. Every step that needs a person has an owner |
| 7 | Proof | The provider's monitoring feed: `POST /api/device-signals` | Only a fresh test after the restore, which reached a person, marks the alarm protected |
| 8 | People | Console, Copilot, family page | Ranked by risk: lives alone, high risk, no backup, time silent. People approve every message |
| 9 | Report | `/report` and CSV | Time to protected, people needed, calls avoided |

## Two ways to run, one engine

| | Demo story (default) | Operations mode (`-Fleet my-fleet.csv`) |
|---|---|---|
| Fleet | 59 synthetic alarms in and around Footscray 3011 | The provider's CSV (template: `examples/fleet-example.csv`) |
| Clock | Simulated and fast, with story chapters you can jump between | Real time |
| Outage | Telstra's own sandbox record for Footscray, put on the demo clock | Whatever Network Availability reports for the fleet's postcodes |
| Loss events | Simulated, in Telstra's documented format (the sandbox never sends them) | Telstra's webhook |
| Test signals | Simulated, or a phone acting as Arthur's pendant | The provider's monitoring platform posts them |
| People | Simulated, or two phones (pendant, family) | Real: family texts always wait for an operator's approval |
| Telstra API calls | Live sandbox (`-Telstra live`) or recorded answers | The same |

The demo's controls (chapters, play and pause, reset, phone pretend-restarts) return `409` in operations mode.

## Trust boundaries and data

- **Inside the provider's boundary:** names, ages, risk, contacts and the case history.
- **To Telstra:** SIM numbers (MSISDNs) and postcodes only. Location Verification answers in, out or partly. Location Retrieval returns an area, never a point, and is only called for an unexplained silence.
- **To Gemini:** case facts from the read-only tools, never phone numbers (the prompt forbids them, and the tools leave numbers out).
- **Keys** are kept in `backend/.env`, which git ignores. The server gets its own Telstra tokens. In deployment, the operator key and the ingestion key are separate (see `SECURITY.md`).

## When something fails

| Failure | What happens |
|---|---|
| A Telstra API is down or slow | It uses the recorded sandbox answer, labelled "live failed, recorded answer used" in the inspector |
| There's no Telstra data about an alarm | It leans toward contacting people: a high-risk client is treated as exposed |
| Gemini is busy or rate-limited | It tries the next model in `GEMINI_MODELS`, then falls back to rules, and says so on screen |
| There's no internet at the venue | It runs fully offline on recorded answers and rules. The story is identical |
| A test signal is old or comes before the restore | It's refused: "Only a fresh test after restore counts" |

## Tech stack

- **Backend:** Python 3.11+, FastAPI, httpx, SQLite and uvicorn. Telstra and Gemini are called over HTTPS, with no AI SDK.
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS (light and dark), Leaflet with OpenStreetMap tiles, and lucide icons.
- **Tests:** 52 pytest tests: the full story scenario, live-moment phones, Copilot tools, operations mode, security and realtime. `scripts/rehearse.py` checks that two runs give identical results.
- **Hosting:** a single container (`Dockerfile`), with a Render blueprint (`render.yaml`).

## From prototype to pilot

- **Already done:** the engine, the four API adapters, operations mode with fleet import, the webhook and the test-feed endpoints.
- **Still to do:**
  - Records that last across restarts. Today the store resets at startup, so use Postgres.
  - Operator sign-in and an audit trail.
  - A real SMS gateway.
  - A public HTTPS address for Telstra's callbacks.
  - A connector for each monitoring platform.
  - Restart steps approved by the provider for each device model.
