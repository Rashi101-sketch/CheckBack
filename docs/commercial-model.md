# CheckBack as a Telstra product: the commercial case

CheckBack isn't just a hackathon demo. It's a feature Telstra could sell on its IoT SIMs, starting with personal alarms. This page sets out who has the problem, who pays, how Telstra earns, and how it gets from a pilot to a product.

**How to read the numbers:** anything marked **[Estimate]** is our own calculation from the published figures beside it. Everything else has a source link. Research done 30 November 2026. The working notes, with every link, are in the team's research folder (`research/v3-market-novelty-architecture.md`, outside this repo).

## 1. The problem, and why it's Telstra's to solve

- **About 400,000 Australians** use a monitored medical alarm. This is an industry estimate ([MTAA](https://www.mtaa.org.au/3Gshutoff)). Up to 200,000 of those alarms were on 3G before the switch-off ([HiTech](https://hitech.net.au/2024/10/27/critical-alert-3g-shutdown-threatens-vital-medical-devices-experts-warn/)).
- **Many alarms use a Telstra SIM only.** For example: Seniors Alarm, Guardian, Rosie and Safe Life ([Guardian](https://guardianpa.com.au/family-friends-vs-professional-monitoring/), [Rosie](https://rosie.help/)).
- **Outages keep happening.**
  - Telstra, 8 July 2026: at its peak, about 45% of mobile calls and data sessions were affected, and 604 calls to 000 failed ([ABC](https://www.abc.net.au/news/2026-07-17/telstra-national-outage-senate-inquiry/106927200)).
  - Optus, September 2025: a 000 failure lasting about 14 hours ([ABC](https://www.abc.net.au/news/2025-12-18/optus-releases-triple-zero-report/106157268)).
  - Optus, November 2023: a national outage ([review](https://www.infrastructure.gov.au/media-communications-arts/phone/review-optus-outage-8-november)).
- **There's a gap in the rules.** Carriers must now follow up on failed 000 calls. But the outage-communication rules leave out "internet of things data-only services" ([ACMA](https://www.acma.gov.au/rules-significant-and-major-outages)). Telstra told senators these devices look like "ordinary data connections" ([TelSoc/CommsDay](https://telsoc.org/news/telsoc-newsletter-commsday-story-of-the-week-17-2-2-2-2/)). So nobody owns the question **"which alarms are still not working after the outage?"** Providers answer it by phoning every customer.
- **Other providers have faced the same problem.** After the 2025 blackout in Spain, Legrand Care reported "thousands of user calls the following day" just to confirm that devices worked ([Legrand Care](https://legrandcareblog.wordpress.com/2025/04/30/legrand-care-improving-lives-even-during-outages/)).

## 2. Has anyone built this? (honest answer)

We found each piece somewhere, but **no product or hackathon entry that joins all of them** for personal alarms:

| What exists | Example | What it doesn't do |
|---|---|---|
| Holds back "poll fail" alerts during an outage, for security alarms | [CSL Gemini (UK)](https://www.csl-group.com/support/digiair/) | It uses its own polling, not the carrier's signals. "Back" only means the device reconnected. Nobody is put in charge of the devices that don't come back. |
| Flags a missed heartbeat, one device at a time | [Tunstall device management](https://manuals.plus/tunstall/lifeline-smart-hub-and-device-management-platform-manual-pdf) | It doesn't know about carrier outages, and it can take up to a day. |
| SIM-level outage alerts; switching to another network | [emnify](https://www.emnify.com/product), [rSIM](https://www.rsim.com/news/how-a-telecare-service-stayed-connected-during-a-major-network-outage-and-what-it-meant-for-a-92-year-old-alone-at-1am/) | It keeps a SIM connected, but doesn't prove the alarm works end to end. |
| A carrier API that says whether a device is reachable | [CAMARA Device Reachability Status](https://camaraproject.org/device-reachability-status/) | It's a building block, not a product. It supports our "back online" API proposal. |
| Hackathon "is the network up here?" checks | [FILO Asset Sentinel (Nokia)](https://github.com/yazanz22/Nokia) | It looks at why a device is silent during the outage, never at whether it works afterwards. |

**What CheckBack adds** is three things together:
1. Telstra's signals work out which alarms were affected (outage area, loss events, location).
2. **Proof** that each alarm works: a fresh test sent after the network is back, which reached the monitoring centre or a family member.
3. **A named person** for every case that's left, plus a welfare check when an alarm goes silent where there's no outage.

On stage we say "we found nothing that does this", not "first in the world". The paid alarm-centre platforms publish little about their features.

There are signs of demand. New UK guidance asks for alarm connectivity data to be available to providers "using data export or an application programming interface (API)" ([GOV.UK](https://www.gov.uk/government/publications/digital-telecare-commissioning-guidelines-personal-alarm-devices/digital-telecare-commissioning-guidelines-personal-alarm-devices)).

## 3. Who uses it, who pays, how Telstra earns

- **Who uses it:** monitoring-centre team leaders at personal-alarm providers.
- **Who pays:** the provider. The cost sits inside the monitoring fee, which the client or a funder pays: Support at Home's assistive-technology scheme, Personal Alert Victoria, DVA or NDIS ([health.gov.au](https://www.health.gov.au/our-work/support-at-home/delivering-services-for-support-at-home/assistive-technology-and-home-modifications-at-hm-scheme?language=en)).
- **How it's sold:** with the alarm-centre software makers (for example Patriot, Tunstall PNC, Chiptech and Appello) as partners. CheckBack reads their test-signal feed, so they gain a feature instead of a competitor.

**What providers charge now** (public prices for monthly monitoring):

| Provider | Price per month |
|---|---|
| MePACS | $42 ([MePACS](https://mepacs.com.au/personal-alarms/)) |
| Tunstall, through MedicAlert | $31.30 ([MedicAlert](https://www.medicalert.org.au/personal-alarms)) |
| VitalCALL | $46.80 to $67.60 ([VitalCALL](https://vitalcall.au/)) |
| Rosie | $59 ([Rosie](https://rosie.help/)) |

**How Telstra earns:**
1. **A per-SIM add-on**, "outage recovery assurance" on Telstra IoT SIMs: **A$0.50 to A$1.00 per alarm per month [Estimate]**. That's 1 to 3% of the monitoring fee.
   - Telstra's IoT revenue was A$308M in FY26 ([results](https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf-i/financial-results-fy26-presentation-slides.pdf)) from about 11 million connections.
   - That averages about A$2.40 per SIM per month [Estimate]. A value-added service lifts that.
2. **API usage.** Network Availability is already sold to enterprise and IoT customers on "consumption-based pricing" ([Telstra](https://www.telstra.com.au/business-enterprise/products/mobility-solutions/messaging-and-apis/outage-api)). Telstra pitches it for feeding "device management platforms" ([Telstra](https://www.telstra.com.au/business-enterprise/news-research/articles/helping-turn-network-visibility-into-operational-advantage)). CheckBack is exactly that kind of customer, and it also uses Loss of Connectivity and both location APIs on every outage.
3. **Winning SIMs.** Alarm fleets on other networks get a reason to move, because recovery is proven in minutes only on Telstra.
4. **Trust.** After July 2026, Telstra can show it looks after the devices that vulnerable people depend on.
5. **New APIs.** CheckBack shows what's missing: a back-online event, a paced reconnect nudge and outage webhooks. These are products Telstra could put on TelstraDev and Aduna.

## 4. The value to a provider [Estimate]

Published inputs:
- **Call length:** Australian contact-centre calls average about 9 minutes ([ACXPA](https://acxpa.com.au/2024-australian-contact-centre-industry-best-practice-report/)).
- **Staff cost:** A$48 to A$80 per hour, fully loaded ([Matchboard](https://www.matchboard.com.au/call-centre-outsourcing-pricing-australia/)).
- **Our working assumption:** about 6 minutes of staff time per client, or about 10 clients per staff-hour.

| Outage | Call everyone | With CheckBack (call only alarms that don't prove themselves) |
|---|---|---|
| Regional outage, 2,000 clients | about 200 staff-hours, A$9,600 to A$16,000 | 100 to 300 calls: 10 to 30 staff-hours |
| National event like 8 July 2026, a 50,000-client provider, about 45% exposed | about 2,250 staff-hours, A$108,000 to A$180,000 | 1,125 to 3,375 calls: 110 to 340 staff-hours |

The table assumes 85 to 95% of alarms recover by themselves. **That's an assumption.** Measuring it is the pilot's first job.

Time matters more than money. Monitoring software typically notices a silent alarm only after it misses its daily test, up to about a day later. CheckBack's design target is a named person on every affected alarm within about 30 minutes of the network coming back (a target, not yet measured).

## 5. Size, honestly [Estimate]

- **The add-on:** 100,000 alarm SIMs on Telstra at A$0.75 a month comes to about **A$0.9M a year**.
- **Moved SIMs:** 30,000 SIMs moving from other networks add about A$0.9M a year in connectivity.
- **Total:** about **A$2M a year**. That's small next to Telstra's IoT revenue, so **personal alarms are the first market, not the whole business.**
- **The bigger opportunity:** the same proof-of-recovery engine works for any IoT fleet where "it reconnected" isn't the same as "it works". Examples are security-alarm communicators, lift emergency phones, EV chargers and smart meters, across Telstra's roughly 11 million IoT connections.

## 6. From pilot to product

| Stage | What | How we measure success |
|---|---|---|
| **Pilot (3 months)** | One provider with 2,000 to 5,000 Telstra-SIM alarms, in **shadow mode**. CheckBack runs alongside the provider's normal process after each outage (operations mode: their fleet file, their test feed, Telstra's live signals). Their staff still decide everything. | Time until every affected alarm is confirmed or has an owner; staff-hours; alarms CheckBack found that the old process missed or found later; false alarms |
| **Paid launch (year 1)** | Two or three providers, through one alarm-centre software partner. The per-device add-on on Telstra IoT SIMs. | Renewals; SIMs won from other networks |
| **Scale (years 2 to 3)** | A product on TelstraDev and Aduna. Other life-safety fleets. The proposed back-online and reconnect APIs. | API calls; number of add-on SIMs |

**What's left to build before the pilot** (the prototype has the rest):
- a connector to the provider's test feed (beyond CSV and the HTTP feed);
- a real SMS gateway;
- operator sign-in and keeping the records over time;
- Telstra's loss-event callbacks to a public HTTPS address;
- restart steps approved by the provider for each device model.

## 7. Risks we name before the judges do

1. **Multi-network SIMs and mandatory domestic roaming.** The Senate inquiry recommended roaming ([ABC](https://www.abc.net.au/news/2026-09-21/triple-zero-senate-inquiry-recommendations/107162636)). Alarms that can switch networks drop off less often, but proving each one works afterwards is still needed.
2. **Software makers add the feature themselves.** They don't have Telstra's signals, so we partner with them.
3. **Nobody has proven providers will pay.** Only the pilot can show that.
4. **Talking about the July outage.** CheckBack wouldn't have prevented it. Our point is that Telstra can help providers recover faster, not that "Telstra failed".
