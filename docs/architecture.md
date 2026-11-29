# CheckBack architecture

The application is served at `/` (landing), `/console` (operations) and `/pitch` (presentation). Public deployment mode uses synthetic fixtures and disables external ingestion. A restricted sandbox workspace separates operator and ingestion keys, validates hosts/origins and bounds inputs, bodies and mutation rates. See [deployment](deployment.md) and [security scope](../SECURITY.md).

The demonstrator is intentionally single-process and resets its synthetic SQLite records at startup or reset. A production pilot must separate live event processing and persistent records from the simulation clock. A container recipe is included; container execution and interactive browser checks remain external verification items.

CheckBack joins carrier outage evidence with the alarm provider's test feed. It ranks unresolved devices and records a responsible person for follow-up. The verified prototype runs with synthetic clients and local fixtures. Each sandbox request is identified individually in the API log.

```mermaid
flowchart TD
  subgraph Sources["Incoming signals"]
    Carrier["Telstra outage, loss and location APIs"]
    Provider["Provider tests and family confirmation"]
  end
  subgraph Backend["FastAPI backend"]
    Adapter["OAuth adapters and loss webhook"]
    Triage["Outage correlation and location checks"]
    Verify["Timestamp, sequence, route and recipient checks"]
    Recovery["Paced recovery and priority queue"]
    Store[("SQLite cases, evidence and API log")]
  end
  Console["React console and local map"]
  People["Operator or carer follow-up"]
  Carrier --> Adapter --> Triage
  Provider --> Verify
  Triage --> Recovery
  Verify --> Recovery
  Recovery --> Store
  Store --> Console
  Recovery --> People
  People --> Provider
```

| Component | Responsibility |
|---|---|
| Telstra adapter | OAuth token caching, four API request shapes, correlation IDs, and visible fallback results |
| Loss webhook | Receives loss notifications at /webhooks/loss-of-connectivity. The simulator uses the endpoint in the running server. |
| Outage watcher | Polls Network Availability and detects service restoration from the outage status. |
| Triage | Associates a loss with an outage area, checks mobile pendant location, and raises a task for unexplained loss. |
| Verification | Requires a newer sequence and a device timestamp after restoration for cellular recovery. Unexplained loss and Ethernet backup use the case-open time. Future, missing and malformed timestamps cannot verify a case. The recipient must match the monitoring arrangement. |
| Recovery | Waits for a test, then schedules simulated nudges, device commands, guided restarts, and field follow-up. |
| Store | Keeps records, cases, backup test evidence, messages, and API history locally. Additive upgrades support earlier databases. |
| Console | Recovery board, evidence history, API log, and scenario comparison. A local grid preserves geometry when street tiles are unavailable. |

Family-monitored alarms require confirmation that the qualifying test arrived. Ethernet backup keeps its own test timestamp and sequence. Battery capacity is recorded separately from network backup.

The reconnect nudge is a proposed API capability. Its effect, SMS commands, device feeds, family replies, and operator replies are simulated. Live sandbox calls and carrier-originated callbacks remain to be verified with team credentials. Starting or resetting the demo reseeds its synthetic database.
