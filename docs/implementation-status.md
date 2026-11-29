# Implementation status

## Submission build update

The current release adds the landing page at `/`, recovery workspace at `/console`, a deterministic proof-point control, seven-slide presentation, bounded HTTP security controls, public/restricted deployment modes, pinned runtime requirements, container/Compose recipes and CI configuration. All 42 backend tests pass, the production frontend builds, both rehearsals match, Python dependency consistency passes, and the PDFs have been rendered and visually checked. See [release verification](submission/release-verification.json), [judging evidence](judging-and-session-review.md) and [deployment](deployment.md).

Current limits: the browser cannot reach this environment's running localhost service; Docker is unavailable; external vulnerability auditing is blocked by DNS; backend API authentication still returns 401 in the user-supplied terminal output. No successful hosted deployment or carrier callback is claimed. The three session links/availability were checked, with Session 3 content grounded in supplied slides; unavailable transcripts are not invented.

Earlier status entries below are historical.

Updated 29 November 2026: the [API audit](api-audit-2026-11-29.md) records 51 portal scenarios across all four project APIs. Expected JSON outcomes were observed for 50; delete-success returned the documented empty body without independently exposed transport status. Direct backend access still fails with ConnectError. The adapter now preserves 207 partial success, uses location x-correlator headers and default sandbox paths, and explicitly labels the simulated network timeline. Backend validation is now 31 passing tests; the frontend production build and two deterministic rehearsals pass. Interactive local browser verification remains incomplete after connection refusal. Earlier completion notes below are historical.

Completed on 28 November 2026 against the CheckBack development plan.

| Work | Result |
|---|---|
| Fresh-test recovery rule | Enforces timestamp, sequence, route and recipient checks. Delayed tests and invalid timestamps leave verification pending. |
| Backup and family evidence | Backup has a separate test record. Family-monitored cases require confirmation. Earlier databases receive additive schema updates. |
| Routine monitoring | Tests received before a case opens still update the device baseline. |
| Follow-up ownership | Unverified cases remain open. A fresh confirmed test is required before closure. |
| Offline demo | Local map geometry, accurate API mode labels, and Windows launcher implemented. |
| Rehearsal | Two deterministic runs give the same outcome after reset. |
| Sandbox check | CLI reports missing configuration and treats API fallback as failure. Direct portal-token and OAuth authentication are supported. The exact sandbox URL is configured. Portal responses have succeeded, while this runtime cannot complete outbound requests. |
| Materials | Architecture, API explanation, impact summary, HTML slides, PDF slides and presenter notes generated. |
| Packaging | Source and materials package includes a verified Git bundle of the local commit history. |

## Verification

All 25 backend tests passed, including the provider HTTP feed, reset, and presentation route. The frontend production build succeeded. Two complete local rehearsals each verified 25 of 26 devices, with seven people needing contact and one assigned to field support. The measured median among verified cases was eight simulated minutes after restoration.

The architecture, API explanation, impact summary and all six presentation PDF pages were rendered and visually reviewed. Browser UI verification remains incomplete because the available headless browser could not launch and desktop browser control was unavailable. The local map fallback is implemented and the frontend compiles, while its interactive browser rehearsal still needs confirmation on the presentation laptop.

## External completion

The team needs TDev credentials, authorised sandbox device details and a public callback to verify carrier integration. The D1850 owner needs to upload the package, check access, complete the development fields and confirm Melbourne attendance. An advance recording can be made on the presentation laptop if required by organisers.

Git history is local in the checkback repository. A remote repository has not been configured. The source package includes history.gitbundle for recovery of the committed source.
