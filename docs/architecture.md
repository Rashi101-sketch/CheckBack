# CheckBack architecture

CheckBack sits between Telstra's network signals and an alarm provider's monitoring. After an outage it works out which alarms are really working again, fixes what it can remotely, and gives people a short, ranked list with an owner for each case.

## System components and flows

```mermaid
flowchart LR
  subgraph TEL["Telstra (TDev sandbox in live mode)"]
    NA["Network Availability<br/>outages by suburb + postcode<br/>past / current / next 24 h / later"]
    LOC["IoT Loss of Connectivity<br/>subscribe SIMs, push events<br/>lossOfConnectReason"]
    LV["Location Verification (CAMARA)<br/>is the pendant inside a circle?"]
    LR["Location Retrieval (CAMARA)<br/>rough area of a silent pendant"]
    NUDGE["Proposed: Reconnect nudge<br/>(Control Center Cancel Location)"]
  end

  subgraph PROV["Alarm provider (simulated in the demo)"]
    FEED["Monitoring feed<br/>test signals, old-data uploads"]
    PEOPLE["Operators, carers, family<br/>calls and SMS replies"]
  end

  subgraph CB["CheckBack backend (Python FastAPI, SQLite)"]
    TC["Telstra client<br/>OAuth token cache, Correlation-Id,<br/>mock fallback, API log"]
    WH["Webhook endpoint<br/>/webhooks/loss-of-connectivity"]
    OUT["Outage watcher<br/>polls Network Availability, detects<br/>start and restore"]
    TRI["Silence triage<br/>explained vs unexplained"]
    LAD["Recovery ladder<br/>wait → nudge → device command →<br/>guided restart → visit"]
    VER["Verification rule<br/>fresh test reached its recipient"]
    PRI["Priority + owners<br/>risk, lives alone, backup, minutes unprotected"]
    DB[("SQLite<br/>clients, devices, outages,<br/>cases, events, API log, messages")]
  end

  UI["Operator console (React + Leaflet)<br/>map, recovery board, case detail,<br/>same outage three ways, API log"]

  LOC -- "loss event (push)" --> WH
  WH --> TRI
  OUT -- "suburb, state, postcode" --> TC
  TC --> NA
  TC --> LV
  TC --> LR
  TRI -- "pendant inside outage?" --> TC
  TRI -- "where is it, any outage there?" --> TC
  OUT -- "service restored" --> LAD
  TRI -- "unexplained → welfare follow-up" --> PRI
  FEED -- "test / data" --> VER
  VER --> LAD
  LAD -- "paced nudges" --> NUDGE
  LAD -- "SMS command, guided restart SMS, call task" --> PEOPLE
  PEOPLE -- "reached, restarted, test failed, DONE" --> LAD
  LAD --> PRI
  PRI --> DB
  CB <--> UI
```

## What happens, step by step

| Step | Signal | Insight | Decision | Action |
|---|---|---|---|---|
| 1. Device drops | Loss of Connectivity webhook (`msisdn`, `eventTime`, `lossOfConnectReason`) | Is a Telstra outage covering this device? (Network Availability for its area; Location Verification for mobile pendants) | Explained: wait. Unexplained: check now | Case opened as **Offline · outage ongoing** or **Offline · unexplained** |
| 2. Unexplained silence | Location Retrieval area → nearest suburb → Network Availability there | No outage where the device is | A person checks on the client first | **Needs follow-up** with owner "On-duty operator" and a search area on the map |
| 3. Service restored | Network Availability moves the outage from `current` to `past` | Every Telstra alarm in the outage area is potentially affected | Start the post-outage check | Each case → **Awaiting test** or **Reconnected · test pending** |
| 4. Comes back by itself | Fresh test (new sequence number, sent after the case opened) | It's working | Verified | Close with "came back by itself" |
| 5. Still silent after 15 min | No fresh test | Probably stuck on a stale network session | Cheapest fix first | **Network nudge**, paced at N per minute (proposed API, simulated) |
| 6. Still silent after the nudge | No fresh test | Modem may be stuck | If the model supports it | **SMS command** to the device (STATUS / REBOOT) |
| 7. Still silent | No fresh test | Needs a person | Family-monitored: SMS the family. Centre-monitored: call task | **Guided restart** with the provider's approved steps for that model |
| 8. Test fails or nobody reachable | Operator records the outcome | Needs hands-on support | Keep the case open with an owner | **Needs follow-up**: visit or replacement |

## Rules that protect people

- **Verified means a fresh test reached its recipient.** That's the monitoring centre, or the family, who must confirm. Reconnecting, or uploading old stored data, isn't enough.
- **Backup is recorded three ways.** Network route (Ethernet, Wi-Fi, second SIM), battery hours, and monitoring-centre continuity are separate fields. Only a network route keeps alerts flowing in a mobile outage, and a backup counts as *verified* only when a test actually arrives over it.
- **Missing or stale Telstra data never hides a problem.** Unexplained silences are escalated faster, not ignored.
- **CheckBack adds to the provider's own monitoring.** It never switches off or hides an alarm. People make every call, visit and replacement decision.
- **Privacy:**
  - Telstra receives SIM numbers, a suburb and postcode, or a circle, never names or health details.
  - Location Verification answers "in or out", not "where".
  - Location Retrieval is used only for an unexplained silence.

## Live vs simulated (say this in the demo)

| Live (in live mode) | Simulated |
|---|---|
| OAuth token and calls to Network Availability, Loss of Connectivity subscribe, Location Verification, Location Retrieval | Clients, alarms, the outage timeline (the sandbox data is canned, so times are re-based to the demo clock) |
| The real webhook endpoint the loss events go through | The provider's test-signal feed, and family and operator replies (autopilot) |
| | The reconnect nudge (an API we propose) and SMS device commands |

Every API call appears in the console's API log with its correlation ID and whether it was live, mock, a live call that fell back to mock, or a proposed API.
