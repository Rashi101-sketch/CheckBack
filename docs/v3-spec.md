# CheckBack v3: build spec

Locked 30 Nov 2026 (Day 1). This is what Days 2–9 build. The plan behind it is in `CheckBack-rebuild-plan.md` (team folder).

**One line:** when the network comes back, CheckBack makes sure every alarm does too, and that a named person is fixing the ones that don't.

---

## 1. The scenario: "Footscray, this afternoon"

The demo is built on the sandbox's **real** answers, so live mode and offline mode tell the same story.

| What | Source | Live or simulated |
|---|---|---|
| A 4G outage in **Footscray VIC 3011**, with its start time, estimated end, root cause, planned flag | Network Availability (the sandbox's sample "current" record) | **Live** (times change on every call, so we read them, never hard-code them) |
| No outage in Melbourne 3000, West Footscray 3012 | Network Availability | **Live** |
| Pendants inside the outage area | Location Verification → TRUE (any number) | **Live** |
| **Ken's** pendant is *not* in the outage area | Location Verification → FALSE for `+61400002001` | **Live** |
| Where Ken's pendant is: the CBD | Location Retrieval → polygon for `+61400002001` | **Live** |
| A pendant at the edge of the area (**Dev**) | Location Verification → PARTIAL for `+61400002002` | **Live** |
| Alarm SIMs subscribed for loss events | Loss of Connectivity → 201 | **Live** |
| Loss events when alarms drop | Loss of Connectivity (Telstra's documented format) | Simulated: the sandbox never posts events |
| Service restored (the record moves from current to past) | Network Availability | Simulated: the sandbox's Footscray record is always "current". We use its **end time** as the restore time |
| Alarms, people, test signals, family replies | The provider's systems | Simulated (or a real phone, in the live moment) |

Offline mode replays `backend/app/fixtures/sandbox.json`, which holds the real sandbox answers recorded on 30 Nov, with the outage dates moved to today.

### The fleet

One provider, mixed fleet (as providers told us):

| Group | Count | Notes |
|---|---|---|
| Telstra alarms in Footscray 3011 | ~48 | Home units (centre-monitored), mobile pendants (some family-monitored) |
| Other-network alarms in Footscray | 5 | "Not visible to Telstra": they wait for the daily test. This is the Telstra sales point |
| Alarms in neighbouring suburbs | 6 | Not affected; they show that CheckBack doesn't over-call |

### Spotlight people (the story)

| Person | Device | What happens | Why it matters |
|---|---|---|---|
| **Arthur**, 79, lives alone | Pendant, monitored by daughter **Sam** | Stuck after the outage → family link → restart on a **real phone** → green | The live moment |
| **Margaret**, 88 | Mobile pendant, centre-monitored | Restart fails → field support, **R. Patel**, visit booked | Every exception has an owner |
| **Joan**, 84 | Home unit | Comes back by itself with a fresh test | Most alarms need nobody |
| **Ken**, 76 | Pendant, out in the city | Drops *during* the outage, but LV says he is **not** in it → LR finds him in the CBD → NA says no outage there → **welfare check now** | APIs change the decision: without them we'd wait hours |
| **Rose**, 81 | Home unit with Ethernet backup | Tests arrive over Ethernet during the outage → protected | Backup recorded and proven |
| **Dev**, 72 | Pendant at the edge (PARTIAL) | Treated as possibly affected, comes back by itself | We lean towards checking |
| **Bill**, 90 | Other network | Not visible to Telstra; waits for the daily test | Mixed fleets: a reason to choose Telstra |

### The recovery ladder (kept from the v2 engine)

Wait 15 min → network nudge (proposed API) → SMS command to the device → guided restart (family link or operator call) → visit, with a named owner. **Only a fresh test that reached its recipient counts as protected.**

---

## 2. Plain-language statuses (used everywhere)

| Engine state | On screen | Colour |
|---|---|---|
| `offline_explained` | **Offline: outage** | grey |
| `offline_unexplained` | **Silent: no outage here** | red |
| `awaiting_test`, `reconnected_test_pending` | **Checking** ("back online, waiting for a test") | blue |
| `needs_follow_up` | **Needs a person** (+ owner) | amber |
| `verified`, `closed` | **Protected** | green |
| other network | **Not visible** ("waits for daily test") | slate |

---

## 3. Screens and wireframes

### 3.1 Command view: `/console`

```
┌───────────────────────────────────────────────────────────────────────────────┐
│ CheckBack   Footscray 3011 · 4G outage · restored 20:22        ● LIVE sandbox │
│ ─ Signal ── Insight ── Decision ── Action ── Verify ─  (stage lights up)      │
├──────────────┬──────────────┬──────────────┬──────────────┬───────────────────┤
│ PROTECTED 38 │ CHECKING 6   │ NEEDS A      │ NOT VISIBLE 5│ 0:42 since restore│
│ ▓▓▓▓▓▓▓▓░░░  │ auto-fixing  │ PERSON 3     │ other network│                   │
├──────────────┴──────────────┴──────────────┴──────────────┴───────────────────┤
│                                   │ RECOVERY QUEUE (priority)                 │
│        MAP                        │ ┌───────────────────────────────────────┐ │
│   outage area (postcode, approx)  │ │ ● Ken  Silent: no outage here   92    │ │
│   pins coloured by status         │ │   Welfare check · On-duty operator    │ │
│   Ken's search area (polygon)     │ │ ● Margaret  Needs a person      81    │ │
│                                   │ │   Visit · R. Patel                    │ │
│                                   │ │ ● Arthur  Checking: family restart    │ │
│                                   │ └───────────────────────────────────────┘ │
├───────────────────────────────────┴───────────────────────────────────────────┤
│ Timeline  ●──────●────────────●──────────●  Before · Outage · Restore · Proof │
│ Activity feed (plain language) · API inspector · Copilot                      │
└───────────────────────────────────────────────────────────────────────────────┘
```

### 3.2 Case drawer (opens over the console)

```
┌ Arthur, 79 · lives alone · pendant (LiveLife-type) ───────────── × ┐
│ Status: CHECKING: waiting for Sam to restart it                    │
│ Why it's on the list:  ▸ lost signal 16:02 (LoC code 2)            │
│                        ▸ inside outage (Location Verification TRUE)│
│                        ▸ no fresh test 15 min after restore        │
│ Ladder:  ✓ Wait  ✓ Nudge  – Command (n/a)  ● Guided restart  ○ Visit│
│ Owner: Family: Sam (daughter)                                      │
│ [Approve family text]  [Call script]  [Assign]  [Add note]         │
│ Evidence trail (every signal and action, with time and source)     │
└────────────────────────────────────────────────────────────────────┘
```

### 3.3 Pendant twin: `/pendant/:deviceId` (phone)

```
┌─────────────────────┐
│  Arthur's pendant   │
│   ◉ No network      │  ← turns green "Connected" when it reconnects
│                     │
│   ( SOS / TEST )    │  big round button: sends a test signal
│                     │
│  [ Restart device ] │  power-cycle: offline 5 s, then reconnects
│  battery 61%        │
└─────────────────────┘
```

### 3.4 Family app: `/family/:caseId` (phone)

```
┌─────────────────────┐
│ Messages · CheckBack│
│ ┌─────────────────┐ │
│ │Hi Sam, Arthur's │ │
│ │alarm hasn't...  │ │
│ └─────────────────┘ │
│ Steps: 1 2 3        │
│ [ DONE, restarted ] │
│ ✓ Test received     │
└─────────────────────┘
```

The console shows a QR code for each phone page, so a judge can scan and follow along.

### 3.5 Proof: `/proof` ("same outage, three ways", full screen)

```
 TODAY                    OUTAGE DATA ONLY           CHECKBACK
 Unknown until the        Call all 53 clients in     45 protected automatically
 next daily test          Footscray                  7 people needed, each named
 (up to 24 h)             (~9 staff-hours)           median 12 min to protected
```

### 3.6 Judge mode: `/judge`

Full-screen story with captions, following the muru-D structure: Problem → Idea → Demonstrate → Value → Scale. Chapter buttons: **Before · Outage · Restore · Recovery · Proof**. "Next" moves the simulated clock to the next moment and shows a one-sentence caption. It pauses at the live moment (Arthur), so a presenter can use the phones. If nobody acts, it continues by itself after 20 s.

### 3.7 Also

- `/report`: outage report for the provider manager: time to protected, fixes by type, people needed, models that got stuck, full audit trail, CSV export.
- `/` landing: what it is, the 90-second story, "Open the demo", "Judge mode", "Run live check".
- **API inspector** (drawer): every Telstra call with method, path, status, live/replay/simulated badge, and the real response body. Plus a "Run live check" button that calls all four APIs now.
- **Proposed APIs** panel: reconnect nudge, "back online" event, settable detection time, outage webhooks, outage areas as polygons.
- **Copilot** panel (Day 6): briefing, "why is this person on the list?", ask anything, draft messages. People approve every action.

---

## 4. Live updates

The backend pushes a snapshot over a **WebSocket** (`/ws`) whenever something changes, at most 4 times a second. This replaces 1-second polling and makes the phones react instantly. If the socket drops, the client falls back to polling `/api/state`.

## 5. Backend layout (after Day 2)

```
app/
  main.py          app factory, routes wiring, static files
  config.py        settings (unchanged contract)
  telstra.py       4 API adapters + inspector log (live → replay fallback)
  replay.py        offline answers from fixtures/sandbox.json (NEW)
  scenario.py      fleet, spotlight people, timeline from the NA record (NEW, replaces catalog + scenario parts of sim)
  sim.py           clock, device behaviour, scripted people
  engine.py        recovery engine (kept), plain-language labels
  realtime.py      WebSocket hub (NEW)
  twin.py          pendant + family endpoints (NEW)
  copilot.py       Copilot tools, Claude call, rule fallback (Day 6)
  store.py, geo.py, security.py
  fixtures/sandbox.json
```

## 6. Frontend layout (Day 4 onward)

React 18 + Vite + **TypeScript** + **Tailwind CSS**, Leaflet maps, lucide icons, QR codes. Routes: `/`, `/console`, `/judge`, `/proof`, `/report`, `/pendant/:id`, `/family/:id`. The old UI stays at `/legacy` until the new one is complete.

## 7. Definition of done for the demo

- One click (Judge mode) runs the full story in under 3 minutes, and it's the same every time.
- Every Telstra answer shown is labelled **Live sandbox**, **Recorded sandbox** (offline replay) or **Simulated**.
- A phone can be Arthur's pendant and a second phone can be Sam, and the console reacts within a second.
- Works with no internet (replay + offline map).
