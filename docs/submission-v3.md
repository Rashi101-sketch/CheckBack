# D1850 submission pack (v3)

Everything to paste into the D1850 card and to put in the Drive folder. Replaces the first-prototype drafts.

## Drive folder: "NovaSync - CheckBack - Telstra IoT Fest 2026" (Anyone with the link → Viewer)

| File | Source | Status |
|---|---|---|
| Demo video (2–3 min) | Record with `docs/video-script.md` | **To record** (team) |
| Architecture diagram | `docs/submission/architecture-v3.png` (+ `.pdf`) | Ready |
| How the APIs and signals drive behaviour + use case and impact | `docs/submission/checkback-v3-brief.pdf` | Ready |
| Live API evidence | `docs/evidence/live-2026-11-30/` (zip or link to GitHub) | Ready |
| Source code | GitHub link or a zip of `checkback/` without `node_modules`, `.venv`, `.env` | Ready |
| Hosted demo link | Render (see `docs/deployment.md`) | **To deploy** (needs the team's Render sign-in) |

## Field: "Please describe which APIs you have used"

> CheckBack uses all four featured APIs, called live from our server against the TDev sandbox (evidence in the Drive folder). Each one changes a decision:
>
> - **Network Availability**: tells us whether an alarm's silence is explained by a Telstra outage, and when service is restored, which starts the "prove you work" check for every affected alarm. The demo is built on the sandbox's own Footscray 3011 record.
> - **IoT Loss of Connectivity**: every alarm SIM is subscribed (201 live). A loss event opens a case the moment an alarm drops; the reason code shapes the first step. (The sandbox never posts events, so the demo simulates them in Telstra's documented format, labelled.)
> - **Location Verification (CAMARA)**: is this mobile pendant inside the outage area? FALSE means the silence isn't explained, so a person acts now instead of waiting.
> - **Location Retrieval (CAMARA)**: roughly where an unexplained pendant is, so the welfare call starts with a place. In the demo, Ken is found in the city, where Network Availability shows no outage.
>
> We also propose five APIs: a paced reconnect nudge (Control Center Cancel Location), a back-online event, settable detection time for life-safety SIMs, outage webhooks, and outage polygons.

## Field: "Please write down your elevator pitch for the solution"

> After a mobile outage, the network comes back, but personal alarms don't always. Providers told us they call every customer to check.
>
> CheckBack makes every alarm prove it works. It uses Telstra's Network Availability, Loss of Connectivity and location APIs to know which alarms were affected, waits for a fresh test from each one, fixes what it can remotely (a paced network nudge, an SMS command), sends families the approved restart steps, and gives every remaining case a named person. A Recovery Copilot explains any case and drafts messages; people approve every action.
>
> In our demo on the sandbox's own Footscray outage, 46 of 47 affected alarms were proven protected and 6 people needed a call, instead of calling all 53 clients. On Telstra SIMs recovery is proven in minutes; alarms on other networks still wait for their daily test.
>
> We're asking for a three-month shadow pilot with one alarm provider.

**Short version:** After an outage, providers call every customer to check their alarm. CheckBack uses Telstra's network APIs to make every alarm prove it works, fixes what it can remotely and gives the rest a named person. On the sandbox's Footscray outage: 6 calls instead of 53.

## Field: technology used (if asked)

> Python + FastAPI backend (recovery engine, Telstra API adapters with OAuth client credentials, recorded-answer replay for offline use, WebSocket live updates), React + TypeScript + Tailwind frontend with Leaflet maps, phone pages that turn real phones into the pendant and the family contact, and a Recovery Copilot (Google Gemini with read-only tools, rule-based offline), and an operations mode that runs a provider's own fleet from a CSV on real signals. 52 automated tests; all four Telstra APIs verified live from the server on 30 Nov 2026.

## Use case, outcomes and impact (also in the brief PDF)

- **User:** the team leader at a personal-alarm monitoring centre (and families of self-monitored clients). **Payer:** the alarm provider. **Protected:** older people, often living alone.
- **Outcome in the demo** (synthetic fleet, Telstra's real outage record): 47 affected; 27 proved themselves, 14 fixed remotely, 5 by a guided restart; 1 open with a named owner; median 8 simulated minutes from restore to protected; 6 people needed vs 53 calls (≈8.8 vs 1 staff-hours at 10 min per call, an assumption).
- **Why it matters:** a silently failed alarm can go unnoticed for up to a day; CheckBack closes that gap in minutes and puts staff time on the few people who need it.
- **For Telstra:** four network APIs called on every outage, and a reason for life-safety fleets to choose Telstra SIMs, since only there is recovery proven in minutes.
- **Pilot:** one Victorian provider, three postcodes, three months, alongside their current process; measure time to all-protected, calls avoided, visits avoided.
- **Said openly:** clients, alarms, loss events, the outage ending, and people's replies are simulated (or played by real phones in the live demo); the nudge is a proposed API; restart steps are examples a provider would replace.
