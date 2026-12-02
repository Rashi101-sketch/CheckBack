# Q&A prep and finale checklist

Short, honest answers. Each one has something to **show** if there's time. The judges: Simon Osmond (TelstraDev / Open APIs), David Aders (Core Network Resilience), Vineeta Srivastava (Telstra Enterprise, Mobile/IoT), Sendhil Kumar (Cisco).

## Likely questions

**1. What's actually live, and what's simulated?**
All four Telstra APIs are called from our server against the TDev sandbox; the outage itself is the sandbox's own Footscray record. Simulated, and labelled on screen: the provider's clients and alarms, loss events (the sandbox accepts subscriptions but never posts events), the outage ending, and people's replies unless a phone plays them. *Show:* API inspector → **Run live check**.

**2. Why not just use the outage data, or the provider's monitoring software?**
Outage data tells you a suburb was hit, so you'd call everyone (53 here). Monitoring software flags a silent alarm only after it misses its daily test, up to a day later. CheckBack joins both: Telstra's signals say which alarms were affected, and the provider's test feed proves which are back. *Show:* `/proof`.

**3. (Core network) Won't you cause a signalling storm after an outage?**
No. Most alarms reconnect on their own, and we wait 15 minutes first. A reconnect is only requested for a SIM the network still holds a stale session for (6 of 47 in the demo), never for one that is detached, where it could not work anyway. The API paces what it sends (4 a minute in the demo; Verizon's equivalent allows 40 an hour) and the pace is Telstra's to set. It also holds off while most of the area is still coming back. GSMA TS.34 asks exactly this of a platform talking to many devices, and Telstra's own March 2024 incident involved alarm devices registering at once. *Show:* a reconnect call in the API inspector with its queue position.

**3b. (Core network) A Cancel Location only reaches a registered SIM.**
Yes, and the API enforces it: `409 NOT_REGISTERED, nothing to reset`. For those alarms CheckBack skips the reconnect and the SMS and sends a person straight away. *Show:* `/lab` → Switched off → "Try a network reconnect anyway".

**3c. How do you know why an alarm is silent? Could it be medical?**
The network tells us whose problem it is: an outage, the SIM, a stale session, the device, or power. It cannot tell us about the person and we never claim it does. A silence nothing explains goes to a named person, by priority. Details: `docs/triage.md`.

**4. (Open APIs) Which API mattered most?**
Location Verification, for Ken. Without it his silence looks like the outage, and he waits hours. With it, plus Retrieval and Network Availability, a person calls his wife straight away. *Show:* `/story?step=ken`.

**5. Privacy: you're locating older people?**
Location Verification returns only in, out or partly in, never a position. Location Retrieval is used only when a silence isn't explained, and returns an area, not a point. Telstra only ever receives phone numbers and areas; names and risk flags stay with the provider. In a real deployment, consent sits in the provider's service terms.

**6. What if CheckBack says "protected" and the alarm actually fails?**
"Protected" needs a fresh test sent after restoration that reached its recipient (the centre, or a family member who confirms). Reconnecting isn't enough, and old buffered data isn't enough. CheckBack adds to the provider's monitoring and never switches an alarm off.

**7. Mixed fleets: what about alarms on other networks?**
They show as "not visible to Telstra" and wait for their daily test. That's honest, and it's the commercial point: on Telstra, recovery is proven in minutes.

**8. (IoT business) Who pays, and how much?**
The alarm provider, as an add-on on its Telstra IoT SIMs. Our estimate is A$0.50 to A$1.00 per alarm per month: 1 to 3% of what clients pay for monitoring (public prices run about A$31 to A$68 a month). Against that, calling 2,000 clients after one regional outage is about 200 staff-hours (about 6 minutes each, at A$48 to A$80 an hour fully loaded). Telstra earns the add-on, API usage on every outage, and SIMs won from other networks. All of these are labelled estimates; the pilot measures the real numbers. Sources: `docs/commercial-model.md`.

**8b. Has anyone built this already?**
Each piece exists somewhere: a UK security-alarm platform holds back "poll fail" alerts during outages, alarm platforms flag a missed heartbeat one device at a time, and SIM platforms send outage alerts. We found nothing that joins all three: Telstra's signals to work out who was affected, proof that each alarm works (a fresh test that reached a person, not just a reconnection), and a named person for every case left. So we say "we found nothing that does this", not "first in the world". Details: `docs/commercial-model.md`.

**8c. Is this a demo with hard-coded values, or an application?**
An application. The engine makes every decision from its inputs: Telstra's answers, loss events and the provider's test signals. The demo story is one way to run it (a synthetic fleet, with a simulator playing the alarms and people, labelled on screen). Operations mode is the other: `.\start.ps1 -Fleet my-fleet.csv` loads a provider's own fleet, runs in real time, polls Telstra for every postcode, takes Telstra's loss-event webhook and the provider's test feed, and simulates nothing. *Show:* `examples/fleet-example.csv` and the console's "Operations mode" bar.

**9. How would a provider adopt it?**
Shadow pilot: CheckBack reads their test feed (a CSV or API export from their monitoring platform) and Telstra's signals, and suggests actions; their staff still decide. After each outage their manager gets `/report`.

**10. What does the AI do? Is it safe?**
The Copilot explains cases, answers "who's still unprotected and why", and drafts texts, call scripts and handovers. Its tools only read data or write drafts; people approve every action, and every tool call is shown. It runs Google Gemini with a key (it moves to another Gemini model if one is busy), and rules without one (the same tools), so the stage demo can't depend on venue internet. *Show:* Ask the Copilot → "Why is Ken on the list?".

**11. (Cisco) Where does Control Center fit?**
Twice. Its session details (`sessionInfo`) are how we tell a stale session from a device that is gone. And the reconnect is its Cancel Location: Spotlight has it, the legacy SOAP API has `SendCancelLocation`, and we wrote that adapter from the public schema (not yet run against a live tenant). What we add is the guardrails and the pacing that make it safe to offer as an API.

**12. Couldn't a monitoring-software vendor just add this?**
They could add a dashboard, but they don't have the network signals. The value is Telstra's loss events, outage records and location checks joined to the recovery workflow. That's why we see Telstra as the partner, with the software vendors as the channel.

**13. What's left before a real pilot?**
A connector to the provider's test feed; a real SMS gateway; operator sign-in and audit retention; real loss-event callbacks to a public HTTPS endpoint; and provider-approved restart procedures per device model.

## Finale checklist (3 December, Melbourne)

- [x] Presenter in Melbourne: **Rashi Verma**. Who says which part in the video: see `video-script.md` for a split.
- [ ] Laptop + charger + HDMI and USB-C adapters; browser zoom tested on the venue screen.
- [ ] Two phones charged; one can be a hotspot. Run `.\start.ps1 -Phones` on the hotspot if the venue Wi-Fi blocks devices from seeing each other.
- [ ] Offline fallback ready: `.\start.ps1` without internet (recorded answers, same story).
- [ ] Backup: the demo video on the laptop **and** a USB stick; the hosted link opened once to wake it.
- [ ] Tabs ready: `/pitch` (deck), `/story`, `/console`. `?step=` links for any moment.
- [ ] Rehearsed twice end to end within 7 minutes, including the phone moment and the "Simulate it" fallback.
