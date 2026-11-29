# Seven-minute presentation notes

## The network is back. Is the alarm?

0:00-0:35. Problem and hook. Introduce Margaret as a synthetic persona. A network restore leaves the provider with the task of checking individual alarms. Team NovaSync: Rashi, Shivendra and Sonal.

## The monitoring team's recovery task

0:35-1:15. Customer value. Evidence comes from the team's 26 November provider-feedback notes. Keep providers anonymous. Two conversations establish workflow needs, not market-wide recovery rates or willingness to pay.

## Live recovery demonstration

1:15-3:00. Demonstrate one proof point at /console. Use Run proof point for the bounded complete scenario; inspect Joan, Arthur and Margaret, then the comparison board. For a longer dynamic walkthrough use Reset, 240x, Outage start, Play, Restore. All recovery effects in this run are simulated. Do not claim carrier-originated callbacks.

## How network signals drive decisions

3:00-4:00. Network APIs and system thinking. Show API log provenance. All four adapters have decision roles. Portal requests were observed, but backend authentication still returns 401; local fixture demonstration is valid and labelled. Raw API evidence differs from simulated timeline. Reconnect nudge is proposed.

## Reproduced simulation results

4:00-4:50. Value. Source is simulation-results.json. The call-everyone baseline is an assumption; clients, recovery effects and replies are synthetic. Five remote recoveries depend on simulated nudge/device actions. Actual savings require a pilot.

## Built to keep uncertainty visible

4:50-5:40. Technical quality. Explain request limits, validation, security headers, server-only credentials and the offline map. A single-process resettable demo is not a production alarm platform. Container runtime and full browser QA still require independent verification; refer to the release report.

## Provider pilot and commercial model

5:40-7:00. Commercial thinking and scale. Start with one provider and a few postcodes in shadow mode. An illustrative 500-device cohort at AUD 0.50/device/month is AUD 250 monthly revenue, not a validated price. Integration and API costs must be measured. Avoid invented TAM. Ask for one provider introduction and a technical integration discussion. Finish: verify the alarm, own the exception.