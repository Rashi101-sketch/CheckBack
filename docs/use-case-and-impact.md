# CheckBack use case and impact

CheckBack helps personal-alarm monitoring teams verify recovery after a mobile outage. The team needs to know which devices can deliver alerts and which clients need follow-up. In two provider conversations recorded by the team, recovery involved customer contact, restarts, testing and technical support. Use anonymous descriptions until providers agree to be named.

The prototype joins outage, connectivity loss and location evidence with the provider's test feed. It waits for a fresh test, schedules recovery attempts in a paced sequence, and assigns unresolved cases to an operator or field support.

| Outcome | Reproduced simulation |
|---|---:|
| Potentially affected alarms | 26 |
| Verified automatically, including Ethernet backup | 14 |
| Verified after simulated remote action | 5 |
| Verified after guided restart | 6 |
| Unresolved with field-support owner | 1 |
| People to contact | 7 |
| Call-everyone comparison baseline | 26 |
| Median among verified cases after restoration | 8 simulated minutes |

Clients, alarms, outage timing, device feeds, recovery effects and replies are simulated. The baseline assumes contacting every affected client. Actual savings and recovery rates need a provider pilot.

The proposed buyer is an alarm provider. A per-device subscription is a pricing hypothesis. Value equals measured operator time saved plus visits avoided, assessed against software, integration and API costs. Start with one provider and a few postcodes in shadow mode alongside existing monitoring. Measure verification time, operator minutes, contacts, false escalations and unresolved cases.

A pilot requires an approved provider feed, restart procedures, permissions for data used, carrier access and agreed operating limits. The reconnect nudge needs carrier approval and implementation. Other connected safety devices are a later expansion.
