# How APIs and signals drive CheckBack

For the 29 November portal test results, request contracts and remaining limitations, see [the four-API audit](api-audit-2026-11-29.md). The 51 presets include negative tests. Location responses are fixed sample data, and the connectivity sandbox does not store subscriptions or verify callback delivery. A successful API response is not evidence that an alarm can deliver a fresh test.

| API | Input and response | Decision and action |
|---|---|---|
| IoT Loss of Connectivity | SIM numbers and callback URL. Loss notification with SIM, event time and reason. | Opens a device case and checks whether an outage explains the loss. |
| Network Availability | Suburb, state and postcode. Outage area, timing and status. | Groups related drops. Moving from current to past starts recovery using the recorded restore time. |
| Location Verification | Mobile number and a circle. TRUE, FALSE or PARTIAL. | An out-of-area pendant receives a separate investigation. PARTIAL remains potentially exposed and requires a fresh test. |
| Location Retrieval | Mobile number and maximum age. Approximate network area. | Rechecks outages around unexplained loss and gives an operator an approximate area for follow-up. |

Network Availability is polled every 10 simulated minutes, or every five during an outage, plus loss-triggered checks. The console requires provider test evidence before verification.

| Provider signal | Effect |
|---|---|
| Cellular test | Newer sequence and valid timestamp strictly after restoration verify a centre-monitored case. Unexplained losses use case-open time. |
| Family test | Remains pending until the family confirms receipt of the qualifying test. |
| Ethernet test | Must be newer than the case baseline and sent after case opening. Backup has separate timestamp and sequence evidence. Family confirmation still applies. |
| Buffered data or reconnect | Leaves verification pending. |
| Failed test or unreachable client | Creates follow-up with an owner. |

The ladder uses a 15-minute grace period, paced simulated nudges, simulated device commands, guided restarts, and field follow-up. The reconnect nudge is proposed. Restart instructions are examples that a pilot provider replaces with approved procedures.

## Verification status

Two full local rehearsals each produced 26 affected devices, 25 verified devices, seven people to contact, and one unresolved case assigned to field support. The median among verified cases was eight simulated minutes after restoration. Recovery actions and their effects are simulated.

Inspect each API log row to distinguish live success from fallback. The smoke script fails when a fallback is used. A successful subscription and a carrier-originated callback need separate evidence.

## Pilot extensions

The team's portal examples returned current Footscray and planned Prospect records without an affected_area polygon. Those records support postcode-based matching. State comes from the response bucket, while is_planned separately describes whether the outage is planned. Prospect timestamps use Australia/Adelaide. The parser uses IANA timezones, including daylight-saving changes. Direct smoke checks preserve raw responses, while the accelerated console uses the simulated timeline.

Integrate a provider test feed, approved restart procedures, permissions, and an operator workflow. Carrier extensions could include reachability notifications, outage subscriptions, and an approved rate-limited recovery action. Measure time to verification, operator minutes, contacts, false escalations and unresolved cases.
