# D1850 submission handoff

Use [NovaSync D1850](https://telstra.brightidea.com/D1850). The owner checks membership, required fields and Melbourne availability, adds an accessible deliverables link, and completes the Development action. The public event page lists 30 November end of day Australia time. Confirm the exact portal cutoff. Noon IST on 30 November is the team's suggested buffer.

## Elevator pitch

After a mobile outage, personal-alarm providers need to know which clients' devices can deliver an alert again. CheckBack joins Telstra outage, loss-of-connectivity and location signals with the provider test feed. A fresh test confirms recovery. A paced sequence of recovery attempts and guided restarts helps staff focus on unresolved cases, each with an owner. In our reproducible simulation, 25 of 26 alarms were verified and seven people needed contact against a 26-person call-everyone baseline. A provider pilot would measure the actual reduction in operator time and visits.

## API description

Loss of Connectivity opens device cases. Network Availability explains related drops and starts recovery when service returns. Location Verification checks whether pendants were inside the outage area. Location Retrieval supports investigation of unexplained losses. Provider tests and family confirmation establish that a qualifying alert arrived.

The verified rehearsals use local fixtures. Update the submission with specific live calls only after sandbox smoke checks succeed. The reconnect nudge is proposed. Recovery actions and replies are simulated.

## Deliverables

Current code package includes source, compiled frontend assets, Git history, seven-slide presentation, architecture/API/impact PDFs, deployment and security guides, commercial assumptions, test evidence and judging alignment. Use the landing page at `/` and the working demonstration at `/console`. The source code supports a permitted functional-simulation submission; real backend authentication and carrier callbacks remain unverified. Session recording/transcript availability and supplied-slide evidence are recorded in `judging-and-session-review.md`.

- README.md and start-demo.ps1 for setup and the working console.
- docs/demo-runbook.md for the live demo and sandbox checks.
- docs/submission/architecture.pdf for components and flows.
- docs/submission/apis-and-signals.pdf for API decisions and evidence.
- docs/submission/use-case-and-impact.pdf for outcomes and the pilot.
- docs/submission/pitch.html for editable offline slides, and pitch.pdf for sharing.
- docs/submission/simulation-results.json for both measured rehearsal runs.

## Remaining external actions

- Verify the sandbox with team credentials and an authorised test number.
- Confirm a carrier-originated callback if claimed.
- Record an advance demo if the organisers request one.
- Have the D1850 owner upload the package, test the shared link, mark complete, and confirm the presenter.

These account and presentation actions require the team's access and attendance details.
