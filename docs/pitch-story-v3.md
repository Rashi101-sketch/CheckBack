# CheckBack pitch story (draft, Day 3)

Built on the muru-D structure from Info Session 3: Problem → Idea → Demonstrate → Value → Scale.
Every number is either **measured in the demo** (simulated fleet, labelled), **from a source**, or **an assumption** (labelled). Replace the placeholders marked ⟨team⟩ with what providers told you.

---

## 1. Problem (one number)

> "After a mobile outage, the network comes back, but personal alarms don't always. Today the only way to know is to wait for each alarm's daily test, or to ring every customer.
> Two of the alarm providers we spoke to **call every customer** after an outage. For one suburb, that's **53 calls**."

- Source for "call every customer": our provider conversations (⟨team: names or "two Victorian providers"⟩).
- Senate line (optional): Telstra told the Senate in July 2026 that alarms look like "ordinary data connections" to the network.

## 2. Idea ("Imagine if…")

> "Imagine if, the moment service is restored, every alarm had to **prove** it works, the ones that can be fixed remotely were fixed, and every alarm that's still silent had a **named person** on it.
> That's CheckBack. Telstra's APIs can already tell you *why* a device went quiet. CheckBack makes sure the people relying on those devices are **protected again**."

## 3. Demonstrate (one proof point)

**Same outage, three ways** (Footscray 3011, the sandbox's own outage record):

| | Today | Outage data only | CheckBack |
|---|---|---|---|
| What you know | Nothing until the daily test | Which suburb was hit | Which alarm is back, and proven |
| What you do | Wait up to a day | **Call all 53** (~8.8 staff-hours*) | **6 people needed**, each with an owner |
| Result | Unknown | Slow | **46 of 47 protected**, median **8 min** after restore (simulated) |

\* Assumption: 10 minutes per check-in call.

**The live moment:** Arthur's pendant (a real phone) is stuck. CheckBack texts his daughter Sam (a second phone) with the approved restart steps → she taps DONE → the pendant sends a fresh test → Arthur turns green on the big screen.

**The API moment:** Ken's pendant goes silent *during* the outage. Location Verification says he is **not** in the outage area, Location Retrieval finds him in the city, and Network Availability shows no outage there. So instead of waiting hours, a person calls his wife now. Three Telstra APIs changed one decision.

## 4. Value ("from __ to __")

> "Providers go from **calling everyone and waiting a day** to **calling 6 named people, within minutes**.
> Families go from **not knowing** to **a text that tells them exactly what to do**.
> Telstra goes from **'alarms look like ordinary data'** to **a reason to put life-safety fleets on Telstra**: on Telstra, CheckBack proves recovery in minutes; on other networks you still wait for the daily test."

## 5. Scale (start with the realistic slice)

- **SOM (start):** one Victorian monitoring provider, 3 postcodes, a 3-month shadow pilot (CheckBack runs alongside their current process; nothing is switched off).
- **SAM:** Australian personal-alarm and lone-worker fleets on mobile SIMs. ⟨team: device counts from providers⟩.
- **TAM:** any connected safety device where "back online" isn't the same as "working": alarms, lone-worker devices, lift phones, fire panels.
- **Telstra revenue:** API calls per device per outage + SIM migration from other networks (the "not visible" panel).

## Judge checklist (Session 3)

Can the judges repeat: the problem (53 calls), the proof (same outage, three ways: 6 people), the value (from a day to minutes), and why it needs Telstra (loss events, location checks and outage records are Telstra-only signals)?
