# Demo runbook (v3)

## Before you present (10 minutes before)

1. Laptop on the venue Wi-Fi **or** your phone's hotspot. Both phones join the same network as the laptop.
2. Start the server:
   - With internet and the Telstra key in `backend\.env`: `.\start.ps1 -Telstra live -Phones`
   - Without reliable internet: `.\start.ps1 -Phones` (recorded sandbox answers; the story is identical)
3. Open `http://127.0.0.1:8000/console` and choose **More → Connect demo phones**. Scan:
   - QR 1 with **phone A** → it becomes Arthur's pendant.
   - QR 2 with **phone B** → it becomes Sam, his daughter.

   Both pages say they are playing their role; the console's activity feed logs it.
4. Open `http://127.0.0.1:8000/story` in a full-screen window (F11). Arrow keys move through the story.
5. Hosted backup: the Render link (if deployed) opened once to wake it up.

If something goes wrong: the reset button in the console's timeline, or any `/story?step=…` link, puts the demo back at a known moment. Every step can be shown again in the same way.

## Judge-controlled opening (about 45 seconds)

On `/console`, open a green alarm before starting the fleet story. Use a device without a linked phone. Ask a judge, “The green light is back. Would you close this case?”

1. Toggle **Power** off. The simulated device changes immediately. The loss signal, network check and recovery decision arrive roughly two seconds apart.
2. Toggle **Power** on. CheckBack reconnects, receives check-in, requests a fresh test and verifies delivery automatically. The connection LED turns green after check-in. The delivery badge turns green after the fresh test reaches its recipient.
3. To demonstrate rejection, choose **Replay old test** while the automatic test is queued. The old test is rejected and CheckBack automatically requests a fresh one.
4. Transmission, receipt and verification appear in sequence. The **SOS** button can send the queued test immediately. Family receipt is simulated automatically when **Simulated people reply by themselves** is enabled. Otherwise choose **Confirm receipt**.

The six switches can be combined. **Battery drained** sets the battery to 0% and powers the alarm off. Enable **Charger** to recharge to 90%; it then restarts, reconnects and verifies delivery automatically. A deliberate manual Power-off remains off after charging. **Damage** creates a named repair task. Switch it off to simulate repair. Recovery testing then runs automatically when power and a connection are available. Disable **Mobile radio** to simulate a Telstra detach. Enable **Wi-Fi (demo)** to test delivery over a simulated backup path. Telstra's API describes the mobile path. Wi-Fi and hardware telemetry are labelled as simulated.

Changes that affect the active connection or introduce a hardware or battery fault cancel pending proof. Enabling an unused Wi-Fi backup while mobile is active, or toggling a charger with a healthy battery, preserves the current connection and test. The latest conditions determine the next step. Several device simulations can run independently. Close a device panel to open another alarm, or use the map's resume selector to return to a running simulation. The fleet story stays paused until the active device recoveries complete or the demo is reset.

The connection indicator and the device's network LED are green after check-in. A pending connection shows amber, and an offline connection shows grey. Enabling Wi-Fi starts its registration sequence. It does not create another mobile detach or repeat the area outage query. A new Telstra loss event and outage check occur when an established mobile connection is lost.

Say, “CheckBack closes the loop on the alarm, all the way to the person receiving the test.” For the Telstra API story, continue to Ken's scene and show how the location and outage results change the next action.

## The 3-minute story (story mode)

| Step | Say (one or two sentences) | On screen |
|---|---|---|
| Problem | "After an outage, providers told us they call every customer, because the network coming back doesn't mean the alarm did." | Big statement |
| Idea | "Imagine if every alarm had to prove it works, and every one that doesn't had a named person on it." | Signal → Verify |
| Before | "One provider's alarms in Footscray, all checked in. Most on Telstra, five on another network." | Map, counters |
| Outage | "Telstra's Network Availability API reports this outage. It's the sandbox's own record, live. Loss of Connectivity tells us exactly which alarm SIMs dropped." | Grey pins, API cards |
| Ken | "Ken's pendant goes silent. Three Telstra APIs say he's not in the outage, he's in the city, and there's no outage there. So a person calls his wife now, instead of waiting hours." | Ken red, CBD area on the map |
| Restore | "Service is back. Reconnecting isn't enough: only a fresh test that reaches someone counts." | Counters turn green |
| Recovery (live moment) | "Arthur's pendant is stuck. CheckBack drafted a text to his daughter Sam; I approve it." Click **Approve**. Phone B shows the steps. Teammate holds phone A, taps **Restart pendant**, waits for green, taps **SOS/TEST**. Phone B: **Yes, I got the test**. "Arthur is protected." | Arthur turns green |
| Proof | "Same outage, three ways: unknown for a day; call all 53; or six people, each named." | Proof cards |
| Scale | "Pilot ask: one Victorian provider, three postcodes, three months, alongside their current process." | From → to, pilot |

No phones, or a phone fails? On the Recovery step press **No phones? Simulate it**: the same flow runs with simulated people (about 10 seconds).

## Manual hexagon outage on the console map

Open **Outage simulator** on the map. Choose **Place hexagon on map**, click an area, and select a radius from 250 m to 2.5 km. The outline previews the number of Telstra alarms inside it. Press **Start outage** to interrupt their simulated mobile service; alarms outside the hexagon and other carriers stay unchanged.

Open an affected alarm and enable **Wi-Fi** to demonstrate backup delivery while the area is down. Choose **Restore area service** on the map to start paced check-ins and fresh delivery tests. An alarm becomes protected only after its recipient receives the test. Manual power, a drained battery, disabled radios and hardware damage remain independent conditions and must also be resolved.

These actions are labelled **Outage simulator** in the event history. They do not represent a live Telstra outage report. Fleet story playback stays paused until the area is restored and device recovery has settled. **Reset demo** clears the area and all simulated device conditions.

## Questions judges may ask

- **What's live?** Open the console's **APIs** panel: every call is badged *Live sandbox*, *Recorded sandbox* or *Simulated*. The **Check sandbox** button calls all four APIs on the spot.
- **What does the AI do?** Open **Ask the Copilot** → "Why is Ken on the list?". Every tool call is shown. It reads data and writes drafts; it can't send or close anything. (Google Gemini with a key; rules without one.)
- **How would a provider adopt it?** Shadow pilot: CheckBack reads their test feed and Telstra's signals, and suggests; their staff still decide. `/report` is what their manager gets after each outage.
- **What would you need from Telstra?** The **Suggested APIs** tab in the inspector: reconnect nudge, back-online event, settable detection time, outage webhooks, outage polygons.

## Checks after any code change

```powershell
cd backend; .\.venv\Scripts\python.exe -m pytest -q; .\.venv\Scripts\python.exe scripts\rehearse.py
cd ..\frontend; npm run build
```
