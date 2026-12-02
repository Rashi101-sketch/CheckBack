# Demo video script (about 3:05)

The narrated video is made by `tools/make_video.py`, which drives the running app, records it and adds the voice and captions. To change the video, edit the narration in that file and run it again (`python tools/make_video.py --base http://127.0.0.1:8000`, against a server nobody else is using). `--voice en-AU-NatashaNeural` switches to an Australian voice.

Words the voice is given differently from the captions, so it says them as people do: SIM → "sim", SIMs → "sims", IoT → "I o T", CheckBack → "Check Back", API → "A P I".

| # | Chapter | Judging criterion | Narration |
|---|---|---|---|
| 1 | The problem | Customer value | More than three hundred thousand Australians rely on a personal alarm. Most are older, and many live alone. Each alarm has a SIM card inside. When the mobile network goes down, the alarm goes silent. When the network comes back, some alarms don't. |
| 2 | The problem | Customer value | It happens. One outage in twenty twenty-five lasted thirteen hours. This July, Telstra ran three hundred and ninety-five welfare checks in a day. So providers phone every customer: fifty-three calls for one suburb. And when a single alarm goes quiet, the script never changes: please switch it off and on. |
| 3 | The idea | Innovation and system thinking | But a restart cannot fix a suspended SIM, or charge a flat battery. The network already knows which problem it is. So CheckBack asks the network first, takes the one step that can work, and makes the alarm prove it is back. |
| 4 | The outage | Use of network APIs | Here is an outage, from Telstra's own Network Availability record. Loss of Connectivity shows exactly which alarm SIMs dropped: forty-seven. Nobody is called. The outage explains it. |
| 5 | Ken | Use of network APIs | Ken's pendant is silent too, but Location Verification says he is not in the outage area. His silence is unexplained, so a person calls his wife now, not hours later. |
| 6 | Service returns | Innovation and system thinking | Service returns. Reconnecting is not proof: each alarm must send a fresh test that reaches a person. For the twenty that don't, CheckBack reads the SIM record and the session, and diagnoses each one. |
| 7 | Arthur | Innovation and system thinking | Arthur's SIM is active, but it never came back. A network reset cannot reach it, and a text message cannot be delivered. Both steps are skipped, and his daughter is asked to restart it straight away. |
| 8 | One alarm, by hand | Technical execution and demo | Now one alarm. Its battery drains to zero. The server names the most likely cause: a flat battery, because its last message was a low battery warning. So the ask is simply: charge it. No technician. Once charged, it switches itself on and passes a fresh test. |
| 9 | One alarm, by hand | Technical execution and demo | Drop it in water, and no warning arrives. Now the likeliest cause is damage, and a technician is the right call. |
| 10 | The API we propose | Bonus: new APIs | A suspended SIM is different again. Nobody is called, because a restart can never fix it. And the reconnect API we propose to Telstra refuses to act. The refusal is itself a diagnosis. |
| 11 | Architecture | Use of network APIs | Underneath, six network signals feed one rule engine: signal, diagnosis, action, proof. Telstra only sees SIM numbers and areas. Names stay with the provider. |
| 12 | Measured | Customer value | The same outage, measured. Forty-six of forty-seven alarms proven protected. Six people needed, instead of fifty-three calls. Fourteen stuck alarms fixed without contacting anyone. |
| 13 | Feasibility | Feasibility and commercial | For a provider with two thousand clients, calling everyone after one outage costs about two hundred staff hours. CheckBack would cost fifty cents to a dollar per alarm, per month, as an add-on to Telstra's IoT SIMs. |
| 14 | The ask | Feasibility and commercial | Other tools notice the silence. CheckBack names the cause, fixes what it can, and proves the alarm works. Fewer calls for providers. Peace of mind for families. We are asking for a three-month pilot with one Victorian provider. |

Every number spoken is on screen with its source or is measured in the demo. The fleet is synthetic, and the network's answers to the diagnosis are simulated in the real API formats; the video says so in the top corner throughout.
