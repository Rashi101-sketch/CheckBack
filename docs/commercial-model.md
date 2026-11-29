# Commercial and pilot assumptions

## Initial buyer and job

Buyer hypothesis: an Australian personal-alarm provider's monitoring or operations team. The job is to confirm individual alarm recovery after a mobile outage and route unresolved cases to a responsible person. CheckBack runs alongside monitoring, rather than replacing the alarm path or emergency procedures.

The team's two provider conversations support the existence of contact, restart, test and support steps. They do not establish failure frequency, willingness to pay, a representative recovery rate or the number of addressable providers. Named endorsements and customer logos are deliberately absent.

## Initial obtainable scope

Start with one consenting provider, one approved test feed, a few postcodes and an agreed cohort of compatible Telstra-connected alarms. A cohort of 500 devices is an illustrative planning assumption, not a contracted pilot. Rollout is subject to carrier/API access, data permissions, provider procedures and demonstrated benefit.

Size from this small obtainable scope upward. A reliable national market estimate is not available in this build, so the pitch does not present an invented TAM or multiply unverified device counts into revenue.

## Transparent economics example

All values below are editable hypotheses, not market prices or achieved savings.

| Assumption | Illustrative value |
|---|---:|
| Pilot devices | 500 |
| Proposed monthly software fee per device | AUD 0.50 |
| Monthly recurring revenue at that cohort | AUD 250 |
| Operator hourly cost for evaluation | AUD 45 |
| Time saved per avoided contact | 5 minutes |
| Contacts avoided in the demonstrated scenario | 19, from the 26-person comparison baseline |
| Illustrative staff time value for that scenario | 19 × 5/60 × 45 = AUD 71.25 |

Do not convert the scenario result into monthly ROI without measuring incident frequency and actual work. API, messaging, integration, training, hosting and support costs remain to be quoted. Simulated remote actions must not be counted as real truck-roll savings. A one-off integration charge and per-device subscription are pricing hypotheses to test with the provider.

## Shadow pilot and gates

1. Agree scope, permissions, data minimisation, approved test semantics and escalation owners.
2. Integrate an authenticated provider feed and verify carrier access; run read-only shadow triage alongside existing monitoring.
3. Compare verification time, operator minutes, contacts, false escalations and unresolved cases against the provider's actual process.
4. Proceed only if the provider accepts evidence quality, operating effort and measured economics. Any device action requires a separate approved integration.

Expansion to more devices or providers follows those gates. Additional resilience domains are a future hypothesis, not present customer traction.
