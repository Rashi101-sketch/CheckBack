# Demo video script (2:45)

Record the laptop screen (judge mode, full screen) **and** film the two phones with a second phone or camera. Cut between them. Each teammate narrates one part (Session 2: split the pitch). Captions in brackets.

| Time | Picture | Narration |
|---|---|---|
| 0:00–0:15 | `/judge?step=problem` | "After a mobile outage the network comes back, but personal alarms don't always. The providers we spoke to call every customer to check." [Source: our provider conversations] |
| 0:15–0:30 | `?step=idea` | "CheckBack makes every alarm prove it works, fixes what it can remotely, and gives every remaining case to a named person." |
| 0:30–0:50 | `?step=outage` | "This outage is Telstra's own sandbox record for Footscray, from the Network Availability API. Loss of Connectivity tells us exactly which alarm SIMs dropped." [Live Telstra sandbox] |
| 0:50–1:15 | `?step=ken`, zoom on the three API cards and the map | "Ken's pendant goes silent. Location Verification says he isn't in the outage area. Location Retrieval finds him in the city. Network Availability shows no outage there. So instead of waiting with everyone else, a person checks on him now." |
| 1:15–1:30 | `?step=restore` | "Service is back. Reconnecting isn't enough. Only a fresh test that reaches someone counts. Most alarms prove themselves; stuck SIMs get a paced network nudge or a command." |
| 1:30–2:10 | `?step=recovery` + **phone footage** | "Arthur's pendant is stuck. CheckBack drafted a text to his daughter, and I approve it. [phone B lights up] Sam gets the approved restart steps. [phone A: Restart, then SOS] The pendant restarts and sends a test, and Sam confirms it arrived. [console: Arthur turns green] Arthur is protected." (Optional: an ESP32 with a button and LED instead of phone A.) |
| 2:10–2:20 | Console → **Ask the Copilot** "Who is still unprotected, and why?" | "The Copilot answers from the same evidence and drafts messages. People approve every action." |
| 2:20–2:35 | `?step=proof` | "Same outage, three ways: unknown for a day; call all 53; or six people, each named." [Synthetic fleet; 10-minute call assumption] |
| 2:35–2:45 | `?step=scale` | "We're asking for a three-month shadow pilot with one provider. On Telstra, recovery is proven in minutes. CheckBack." |

Recording tips: browser at 1920×1080, zoom 110%; run `.\start-demo.ps1 -Mode live -Phones` so the inspector shows *Live sandbox*; do a full dry run first, then record each step separately using the `?step=` links.
