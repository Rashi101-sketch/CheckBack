# Demo runbook (v3)

## Before you present (10 minutes before)

1. Laptop on the venue Wi-Fi **or** your phone's hotspot. Both phones join the same network as the laptop.
2. Start the server:
   - With internet and the Telstra key in `backend\.env`: `.\start.ps1 -Telstra live -Phones`
   - Without reliable internet: `.\start.ps1 -Phones` (recorded sandbox answers; the story is identical)
3. Open `http://127.0.0.1:8000/console` and click **Phones**. Scan:
   - QR 1 with **phone A** → it becomes Arthur's pendant.
   - QR 2 with **phone B** → it becomes Sam, his daughter.

   Both pages say they are playing their role; the console's activity feed logs it.
4. Open `http://127.0.0.1:8000/story` in a full-screen window (F11). Arrow keys move through the story.
5. Hosted backup: the Render link (if deployed) opened once to wake it up.

If something goes wrong: the reset button in the console's timeline, or any `/story?step=…` link, puts the demo back at a known moment. Every step can be shown again in the same way.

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

## Questions judges may ask

- **What's live?** Open the console's **API inspector**: every call is badged *Live sandbox*, *Recorded sandbox* or *Simulated*. The **Run live check** button calls all four APIs on the spot.
- **What does the AI do?** Open **Ask the Copilot** → "Why is Ken on the list?". Every tool call is shown. It reads data and writes drafts; it can't send or close anything. (Google Gemini with a key; rules without one.)
- **How would a provider adopt it?** Shadow pilot: CheckBack reads their test feed and Telstra's signals, and suggests; their staff still decide. `/report` is what their manager gets after each outage.
- **What would you need from Telstra?** The **APIs we propose** tab in the inspector: reconnect nudge, back-online event, settable detection time, outage webhooks, outage polygons.

## Checks after any code change

```powershell
cd backend; .\.venv\Scripts\python.exe -m pytest -q; .\.venv\Scripts\python.exe scripts\rehearse.py
cd ..\frontend; npm run build
```
