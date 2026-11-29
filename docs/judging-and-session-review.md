# Judging evidence and session review

Checked 29 November 2026. Sources: the [official event page](https://telstra.brightidea.com/TIF2026) and the six Session 3 screenshots supplied by the team. The screenshots show pages 4, 6, 7, 8 and 10 of the session deck, including requirements, storytelling and judges.

## Three-session availability

| Session | Official resource | What could be verified |
|---|---|---|
| 1 | [Recording](https://www.youtube.com/watch?v=pSGpbvlaj0I) | Linked directly from the event page. The recording fetch was blocked; a transcript could not be retrieved here. No claim is made that its spoken content was reviewed. |
| 2 | [Recording](https://www.youtube.com/watch?v=rQXrJ8InGT0) | Linked directly from the event page. The recording fetch was blocked; a transcript could not be retrieved here. No claim is made that its spoken content was reviewed. |
| 3 | Event page still links a Teams meeting rather than a recording | The team's supplied slides were reviewed directly. A separate recording/transcript was not found in the focused search. |

Browser navigation to the event page timed out; its current text and recording links were retrieved through a separate web read. Transcript access remains a research limitation, not an invented source. The official page confirms the submission date as 30 November, end of day Australia time, but does not specify a precise timezone cutoff.

## Evidence for each criterion from the supplied Session 3 slides

| Judging criterion | Evidence the judge can inspect | Pitch moment |
|---|---|---|
| Innovation & System Thinking | Loss, outage, location and provider-test signals change the recovery state and next action. Reconnection alone cannot verify a case. | Explain the gap; show Margaret's case staying open. |
| Customer Value & Use Case | A personal-alarm monitoring team needs an individual recovery worklist. Two team-recorded provider conversations support the workflow, not market-wide savings. | Introduce the operator and one synthetic client. |
| Use of Network APIs & Signals | Each of four API adapters has a distinct decision role. Logs distinguish local fixtures, sandbox success, fallback, partial success and simulated timeline. | Open the API log after the proof point. |
| Technical Execution & Demo Quality | Runnable frontend and backend; deterministic full proof-point control; regression/security tests; container and CI configuration; offline map. | Run `/console`, inspect family confirmation and named follow-up. |
| Feasibility & Commercial Thinking | Single-provider shadow pilot, explicit permissions, integration work, operating assumptions and per-device commercial hypothesis. | Ask for one pilot introduction and a technical integration discussion. |

The Session 3 framework supplied by the team is applied as problem, idea, demonstrate, value and scale. The pitch has one central proof point: the same outage under three information conditions. It avoids a feature tour and identifies simulated outcomes on every slide.

## Judge context from the team's screenshot

The screenshot identifies Simon Osmond (Telstra developer/OpenAPI product leadership), David Aders (core network resilience), Vineeta Srivastava (mobile/IoT enterprise leadership) and Sendhil Kumar (Cisco service-provider leadership). These are supplied roles, not independently verified current biographies or assumptions about personal preferences.

Presentation inference: balance the network design and failure behaviour, operator benefit, feasible carrier/provider integration and operating economics. Do not add unverified AI claims or use additional APIs solely to increase their count.

## Submission deliverables

| Required item shown in the supplied checklist | Package evidence |
|---|---|
| Working prototype, simulation or functional demo | Source; README; Dockerfile; Compose; `/console` |
| Demo video or live demonstration | Working console; bounded proof-point control; two-minute and seven-minute scripts. No video recording is claimed. |
| Architecture diagram with components and flows | `architecture.pdf`, `architecture.png`, `docs/architecture.md` |
| API/signal behaviour description | `apis-and-signals.pdf`, API audit, source adapters and tests |
| Real-world use case, outcomes and impact | `use-case-and-impact.pdf`, commercial assumptions, simulated rehearsal results |

Submitting the package does not confirm attendance. A team member must separately confirm finale availability and complete the Brightidea Development fields. This build does not submit an external form.
