# Q&A prep and finale checklist

Short, honest answers. Each one has something to **show** if there's time. The judges: Simon Osmond (TelstraDev / Open APIs), David Aders (Core Network Resilience), Vineeta Srivastava (Telstra Enterprise, Mobile/IoT), Sendhil Kumar (Cisco).

## Likely questions

**1. What's actually live, and what's simulated?**
All four Telstra APIs are called from our server against the TDev sandbox; the outage itself is the sandbox's own Footscray record. Simulated, and labelled on screen: the provider's clients and alarms, loss events (the sandbox accepts subscriptions but never posts events), the outage ending, and people's replies unless a phone plays them. *Show:* API inspector → **Run live check**.

**2. Why not just use the outage data, or the provider's monitoring software?**
Outage data tells you a suburb was hit, so you'd call everyone (53 here). Monitoring software flags a silent alarm only after it misses its daily test, up to a day later. CheckBack joins both: Telstra's signals say which alarms were affected, and the provider's test feed proves which are back. *Show:* `/proof`.

**3. (Core network) Won't you cause a signalling storm after an outage?**
No. Most alarms reconnect on their own, and we wait 15 minutes first. Nudges only go to SIMs that are still detached, paced at a configurable rate (4 per minute in the demo), and they're a proposed API that Telstra would control. *Show:* a nudge line in the activity feed ("3 still queued at 4/min").

**4. (Open APIs) Which API mattered most?**
Location Verification, for Ken. Without it his silence looks like the outage, and he waits hours. With it, plus Retrieval and Network Availability, a person calls his wife straight away. *Show:* `/judge?step=ken`.

**5. Privacy: you're locating older people?**
Location Verification returns only in, out or partly in, never a position. Location Retrieval is used only when a silence isn't explained, and returns an area, not a point. Telstra only ever receives phone numbers and areas; names and risk flags stay with the provider. In a real deployment, consent sits in the provider's service terms.

**6. What if CheckBack says "protected" and the alarm actually fails?**
"Protected" needs a fresh test sent after restoration that reached its recipient (the centre, or a family member who confirms). Reconnecting isn't enough, and old buffered data isn't enough. CheckBack adds to the provider's monitoring and never switches an alarm off.

**7. Mixed fleets: what about alarms on other networks?**
They show as "not visible to Telstra" and wait for their daily test. That's honest, and it's the commercial point: on Telstra, recovery is proven in minutes.

**8. (IoT business) Who pays, and how much?**
The alarm provider, per device per month. Our hypothesis is well under A$1, to be validated in the pilot, against hours of staff calls after every outage. Telstra earns API calls on every outage, plus SIM migration. ⟨team: add provider figures if you get them⟩

**9. How would a provider adopt it?**
Shadow pilot: CheckBack reads their test feed (a CSV or API export from their monitoring platform) and Telstra's signals, and suggests actions; their staff still decide. After each outage their manager gets `/report`.

**10. What does the AI do? Is it safe?**
The Copilot explains cases, answers "who's still unprotected and why", and drafts texts, call scripts and handovers. Its tools only read data or write drafts; people approve every action, and every tool call is shown. It runs Claude Opus 5.5 with a key, and rules without one (the same tools), so the stage demo can't depend on venue internet. *Show:* Ask the Copilot → "Why is Ken on the list?".

**11. (Cisco) Where does Control Center fit?**
The reconnect nudge: Control Center's Cancel Location, exposed as a paced, rate-limited API, makes a stuck SIM re-register without a truck roll.

**12. Couldn't a monitoring-software vendor just add this?**
They could add a dashboard, but they don't have the network signals. The value is Telstra's loss events, outage records and location checks joined to the recovery workflow. That's why we see Telstra as the partner, with the software vendors as the channel.

**13. What's left before a real pilot?**
A connector to the provider's test feed; a real SMS gateway; operator sign-in and audit retention; real loss-event callbacks to a public HTTPS endpoint; and provider-approved restart procedures per device model.

## Finale checklist (3 December, Melbourne)

- [ ] Presenter in Melbourne confirmed (the Australia-based teammate); who says which part (see `video-script.md` for a split).
- [ ] Laptop + charger + HDMI and USB-C adapters; browser zoom tested on the venue screen.
- [ ] Two phones charged; one can be a hotspot. Run `.\start-demo.ps1 -Phones` on the hotspot if the venue Wi-Fi blocks devices from seeing each other.
- [ ] Offline fallback ready: `.\start-demo.ps1` without internet (recorded answers, same story).
- [ ] Backup: the demo video on the laptop **and** a USB stick; the hosted link opened once to wake it.
- [ ] Tabs ready: `/pitch` (deck), `/judge`, `/console`. `?step=` links for any moment.
- [ ] Rehearsed twice end to end within 7 minutes, including the phone moment and the "Simulate it" fallback.
