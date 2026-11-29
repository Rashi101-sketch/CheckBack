# Submission completion plan

Goal: deliver a secure, deployable, clearly labelled hackathon prototype with a polished landing page, operator console, presentation, documentation and repeatable verification.

## Acceptance checklist

- [x] Check official requirements, all three session resources and supplied Session 3 slides; transcript-access limits are documented.
- [x] Map all five judging criteria to visible product and presentation evidence.
- [x] Harden HTTP boundaries, credentials, mutation access, ingestion, validation and deployment defaults.
- [x] Deliver responsive landing page, operator workspace and demonstration controls.
- [x] Preserve separation of network evidence, sandbox fixtures and simulated recovery.
- [x] Provide container deployment recipe, health check, environment template and operator instructions.
- [x] Verify 42 backend tests, frontend build and deterministic rehearsals. Browser QA is explicitly blocked.
- [x] Refresh architecture, API behaviour, commercial assumptions, pitch and submission handoff.
- [x] Commit coherent security and UI milestones; repository synchronization remains subject to network availability.
- [x] Prepare source, compiled UI, documentation, deck and Git-history package; verify archive before delivery.

## External verification and completion limits

- [ ] Run the container on a host with Docker, inspect the complete UI and verify the hosted address.
- [ ] Complete an internet-enabled dependency vulnerability audit.
- [ ] Resolve sandbox 401 authentication and demonstrate any claimed carrier-originated callback.
- [ ] Retrieve session transcripts if later made accessible; do not imply they were reviewed.
- [ ] Confirm finale availability and complete the existing Brightidea Development action.

These limits do not prevent presenting the labelled functional simulation, but they prevent describing this prototype as a production monitoring system or a fully verified live integration.

## Scope boundaries

Build on the existing FastAPI, SQLite, React/Vite and Leaflet project. Avoid a framework migration that would discard working recovery logic. Hosted instances contain synthetic clients only. A public demo may use local fixtures; Telstra hackathon credentials remain server-only and are not production authorisation. Actual alarm recovery and real carrier callback delivery require separate pilot evidence.

Final external submission and real-world safety claims require independently confirmed evidence. A working code package does not prove delivery into the organisers' portal.

## Work log

- Start: repository clean at eff25ab; GitHub remote configured. Existing 31-test suite and prior API audit retained.
- Official event page checked on 29 November 2026; supplied Session 3 images provide the five judging criteria and storytelling framework.
- A separate Goal command is not available in this session; this tracked checklist is the completion record.
