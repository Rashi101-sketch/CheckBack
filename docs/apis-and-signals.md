# How the APIs and signals drive CheckBack's behaviour

Every Telstra API changes a decision. If you removed any one of them, something specific would break.

| API | When CheckBack calls it | Sends → gets back | The decision it drives | Without it |
|---|---|---|---|---|
| **IoT Loss of Connectivity** | Once at start-up (subscribe every alarm SIM). Telstra then pushes events | `monitoringType: LOSS_OF_CONNECTIVITY`, MSISDNs and a callback URL → events with `msisdn`, `eventTime`, `lossOfConnectReason` | Opens a case the moment an alarm drops. The reason code shapes the first step: detached (0/1/6) suggests switched off or restarting; detection time expired (2/3/7) suggests lost signal; purged (4/5/8) suggests gone for a long time | Nobody knows an alarm is offline until the next daily test (monitoring software commonly alarms after about 25 hours) |
| **Network Availability** | Every 10 minutes per client postcode (every 5 during an outage), and immediately when an unexplained drop arrives | `suburb`, `state`, `postcode` → `past` / `current` / `near_future` / `far_future` outages with start, end, root cause, planned flag, technology and an `affected_area` polygon | Explained or unexplained silence. **The move from `current` to `past` starts the post-outage check.** The polygon decides which homes were inside | Can't tell an outage from a device fault, and can't know when to start checking. Every silence looks the same |
| **Location Verification** (CAMARA) | When an outage starts, for mobile pendants; and when a pendant drops during an outage | Phone number plus a circle covering the outage polygon (≥ 1 km) → `TRUE` / `FALSE` / `PARTIAL` | Is this pendant's silence explained by the outage? A wearer who is out of the area isn't covered, so their silence is escalated | Mobile clients would need constant GPS tracking, or would be wrongly assumed to be at home |
| **Location Retrieval** (CAMARA) | Only when a mobile pendant goes silent with no outage explaining it | Phone number and `maxAge` → an area (circle or polygon) | Turns the area into a suburb, re-checks Network Availability there, and gives responders a search area for the welfare check | Only the last GPS fix, often missing indoors |
| **Reconnect nudge** (*proposed*) | 15 minutes after restore, for alarms still silent, paced at N per minute | MSISDN → network forces the SIM to re-register (Cisco Control Center "Cancel Location") | Cheapest fix before involving a person | Every stuck alarm needs a call or visit |

## Signals from the alarm provider (simulated in the demo)

| Signal | What it means | Effect |
|---|---|---|
| **Fresh test** (new sequence number, sent after the case opened) to the monitoring centre | The alarm can raise an alert again | **Verified** |
| **Fresh test** to a family contact | The test left the device, but the family must confirm it arrived | **Reconnected · test pending** until the family confirms, then **Verified** |
| **Test over Ethernet** during the outage | Alerts are still getting through over a backup route | Backup marked *verified*. The alarm is verified as soon as service is restored |
| **Old stored data** after reconnecting | Connected, but no proof an alert would get through | **Reconnected · test pending**, and the ladder continues |

## New APIs we propose to Telstra

1. **Reconnect nudge:** expose Control Center's Cancel Location as an API, with rate limiting built in. This is the biggest saver of home visits.
2. **"Back online" event for Loss of Connectivity,** so recovery is confirmed by the network. CAMARA's Device Reachability Status subscriptions are the model.
3. **Settable detection time** for silent loss on life-safety SIMs. It's a standard 3GPP parameter.
4. **Outage webhooks** for chosen postcodes, instead of polling Network Availability.
5. **Fleet exposure:** "which of my SIMs are in an outage area right now?" This removes the postcode and polygon guesswork.

## API usage this creates (from the demo run)

In one simulated two-hour outage covering 26 alarms, CheckBack made about 180–210 Telstra API calls, most of them Network Availability polls. In production each alarm SIM is one Loss of Connectivity subscription, plus one Network Availability check per client postcode every few minutes.
