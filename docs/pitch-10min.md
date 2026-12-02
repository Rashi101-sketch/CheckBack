# The 10-minute pitch and demo (finale, 3 December)

One idea to leave in the room:

> **Today every silent alarm gets the same phone call: "please switch it off and on." The network already knows why it's silent. CheckBack asks the network first, takes the one step that can work, and proves the alarm is back.**

Everything below serves that sentence. If you run short, cut sections 5 and 7, never 3 or 4.

## Before you walk up

1. Restart the server so it runs the new code: `.\start.ps1` (add `-Telstra live` only if the venue internet is solid).
2. Open four tabs, in this order: `/pitch`, `/story`, `/lab`, `/report`.
3. In the `/lab` tab press **Run the outage to its end** once and wait for the four fault cards. Leave it there.
4. Zoom the browser so the lab's verdict title reads from the back of the room.

## Run sheet

| Time | Screen | What you say | What you do |
|---|---|---|---|
| 0:00 | `/pitch` slide 2 | "Arthur is 79 and lives alone. His alarm has a SIM in it. After a mobile outage the network comes back. His alarm doesn't. Nobody knows." | Point at the chain. |
| 0:45 | slide 2 | "We rang alarm providers. They told us two things. After an outage they call every customer: 53 calls for this one suburb. And on any normal day, when an alarm goes quiet, they ring and say *please switch it off and on*. Whatever is actually wrong." | Pause on that last line. |
| 1:30 | slide 4 (new) | "A restart can't fix a suspended SIM. It can't reach a flat battery. And for a stale session the network could fix it itself, without waking an 84-year-old. The network already knows which of these it is. So we ask it first." | Read one row: SIM suspended, nobody called. |
| 2:15 | `/story` | "Here's an outage. This is Telstra's own Network Availability record for Footscray." | Arrow through **The outage**, then **Ken**. |
| 3:00 | `/story` Ken | "Ken goes silent during the outage. Location Verification says he is not in the outage area. So he isn't explained by it, and a person calls his wife now instead of in six hours." | One sentence, move on. |
| 3:30 | `/story` Service back, Arthur | "Service is back. Most alarms prove themselves. For the ones that don't, watch what CheckBack does *not* do." | Open Arthur's case: show the diagnosis card and the two struck-through steps. |
| 4:15 | Arthur's case | "His SIM is active, but it never came back, and the neighbours did. A network reset can't reach a SIM that isn't registered. An SMS can't be delivered. So it skips both and texts his daughter Sam straight away." | Approve the text (or **Simulate it**). Arthur goes green. |
| 5:00 | `/lab` | "That was an outage. This is the part providers asked us for: an ordinary Tuesday. I'll break a working alarm four ways." | Click **Stale session**. |
| 5:20 | `/lab` | "Control Center shows a session opened hours ago that never ended. Stale session. CheckBack asks the network to reconnect it. Nobody is called. And there's the proof: a fresh test." | Wait for the green proof bar (a few seconds). |
| 6:00 | `/lab` | "Now a suspended SIM." | Click **SIM suspended**. |
| 6:15 | `/lab` | "Telstra's IoT Connectivity Service says the SIM is suspended. A restart can never fix that, so the customer is not called. It goes to the SIM administrator." | Click **Try a network reconnect anyway**. |
| 6:40 | `/lab` refusal | "This is the API we're proposing to Telstra, running. It says no: 409, SIM not active. **The refusal is a diagnosis.**" | Let the JSON sit on screen for two seconds. |
| 7:00 | `/lab` | "And one that does need a person." | Click **Switched off or flat**. |
| 7:15 | `/lab` | "It detached cleanly. That's what a device does when it's switched off. So the ask isn't *restart it*, it's *put it on the charger*. The right ask, first time." | Click **They charged it and switched it on**. |
| 7:45 | `/report` | "Same outage, measured. 47 alarms affected, 46 proven protected, 6 people needed instead of 53 calls. And the new part: 20 stuck alarms diagnosed, 14 fixed with nobody called, 9 useless steps never tried." | Point at **What was actually wrong**. |
| 8:30 | `/pitch` APIs slide | "Four featured Telstra APIs, each driving one decision. Two more for the diagnosis: Telstra's IoT Connectivity Service and Control Center session details. And one we propose: a guarded, paced reconnect. The operation already exists in Control Center. Verizon, emnify and 1NCE publish it. We built the safe version." | |
| 9:10 | impact slide | "Who pays: the alarm provider, as an add-on on Telstra IoT SIMs. Why Telstra: on Telstra you know why an alarm is silent in seconds. On any other network you wait for the daily test." | |
| 9:40 | last slide | "We're asking for one thing: a three-month shadow pilot with one Victorian provider. Thank you." | Stop talking. |

## If something breaks

| Problem | Do this |
|---|---|
| Venue internet is down | Nothing: the default mode replays recorded sandbox answers. Don't mention it. |
| A phone won't connect for Arthur's moment | Press **Simulate it** in story mode. Same result. |
| The lab shows "Set the stage" | Press **Run the outage to its end** and talk through slide 4 while it runs (about 10 seconds). |
| A lab alarm doesn't go green | Say "and that one needs a person", click **They did it**, move on. |
| Everything is on fire | Play `hackathon_assets/CheckBack-NovaSync-TIF2026.mp4` and narrate over it. |

## What to say about what's real (they will ask)

Say it before they ask, in one breath:

> "All four featured Telstra APIs are called from our server against the sandbox. The fleet is synthetic. The network's answers in the diagnosis are simulated, in the documented format of Telstra's IoT Connectivity Service and Control Center's session API, because those need a production account. The rules, the reconnect API and its refusals are real code, and with a key the same adapters call the real endpoints."

## New questions this version invites

**"Cancel Location only works on a registered SIM. Do you know that?"** (core network)
Yes, and it's the centre of the design. The first version nudged every SIM that hadn't come back, which is the wrong half. Now a reconnect is only requested when the network still holds a session, and the API refuses with `NOT_REGISTERED` otherwise.

**"Won't resetting SIMs after an outage cause a storm?"**
Three guards. It only goes to stale sessions, six alarms in our outage, not the fleet. It's paced by the API, not the caller: four a minute here, and Verizon's version allows forty an hour. And the pace belongs to Telstra. GSMA TS.34 requires a platform talking to many devices to avoid synchronised behaviour; Telstra's own March 2024 incident involved alarm devices registering all at once.

**"Is the reconnect API real?"**
The operation is: Control Center's Spotlight has *Send Cancel Location*, and its legacy SOAP API has `SendCancelLocation`. We built the adapter from the public schema but have not run it against a live tenant, and we say so. What we add is the guardrails and the pacing. The reference implementation runs in the demo: you saw it answer 202 and 409.

**"How do you know it's medical?"**
We don't, and we never claim to. Silence is not evidence of a medical event; only a pressed button is. What the network can tell us is whose problem the silence is. When nothing explains it, it goes to a person, ranked by risk, lives alone and time unprotected.

**"What's the difference from the other alarm entries?"**
Others detect the silence and rank who to check. We do that too. The difference is the two steps after: naming the cause from network evidence so the fix fits it, and refusing to call an alarm protected until a fresh test reaches a person.

**"Which number should we remember?"**
53 calls become 6 people. And of the 20 alarms that got stuck, 14 were fixed without calling anyone.

## One thing to check before you say it

The README says "about 400,000 Australians" rely on a monitored alarm, citing MTAA. We could not find that figure at the source. The industry body PERSL says its members support **"more than 300,000"**. Say "more than 300,000" on stage unless one of you can open the MTAA page and point at 400,000.

## Optional beat: one alarm, by hand (console, 45 seconds)

Use this if a judge asks "show me one device", or in place of a lab fault. The point to make: **the server names the likeliest cause, so nobody is sent to do the wrong thing.**

1. In `/console`, click any green alarm. Five buttons, each something that really happens: *Switch it off*, *Drain the battery to 0%*, *Turn its mobile off*, *Connect a home internet backup*, *Drop it in water*.
2. Press **Drain the battery to 0%**. The alarm shuts itself down. Point at the green card: **Most likely cause: the battery ran flat**, because its last report was a low-battery warning. Outage: ruled out. Then read **Do** (ask them to charge it) and **Skip** (no technician, no restart).
3. Press **Charge the battery**. It switches itself on, rejoins, and the server asks for a fresh test, because being connected is not proof. About six seconds to **Proven**.
4. Press **Drop it in water**. No warning arrives this time, so the card changes: **Most likely: damaged or faulty**, by elimination. Now a technician is the right call.

## Optional beat: an area outage, and why not every alarm drops (console, 30 seconds)

1. In `/console` open **Outage simulator** and press **Start the outage**.
2. Point at the three lines in the panel: alarms with only a SIM go offline, alarms with a home internet backup stay connected and prove it with a fresh test over the backup, and alarms on another network are not affected at all.
3. Hover any pin: the tooltip says which of the three it is.
4. Press **End the outage**. Nothing turns green until each alarm has passed a fresh test.
