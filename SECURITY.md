# Security and deployment scope

CheckBack is a hackathon prototype. All bundled people, contact details, devices and outputs are synthetic. It augments an operator's recovery worklist and does not certify an alarm, person's safety or welfare.

Implemented boundaries include separate operator and ingestion keys, constant-time key comparison, fail-closed restricted-deployment configuration, host validation, same-origin checks for browser changes, strict control inputs, bounded request bodies and batches, bounded in-memory rate limits, security headers and server-only carrier credentials. Public demo mode blocks external ingestion and live API mode. The default container runs as an unprivileged user; Compose restricts filesystem writes and capabilities.

Do not commit `.env`, access keys, API credentials, real client data or database files. Examples contain placeholders only. Use a secret manager for restricted hosting and rotate demo keys when access should end. The environment file is excluded from both Git and container context.

Production gaps are explicit: carrier-supported callback signatures/authentication and replay protection; user accounts and role-based authorisation; multi-tenant isolation; persistent non-resetting operational data; approval policies and audit retention; consent and privacy review; alerting, disaster recovery and incident response. Restart examples must be replaced by provider-approved instructions. Network nudge and device command effects are simulated, never executed against real alarms.

The full pitch has inline script/style permitted only on `/pitch` for offline presentation. Other application pages restrict scripts to same-origin assets. Leaflet requires inline styles. Public synthetic state is intentionally visible; private sandbox state requires an operator key.

Report a suspected vulnerability privately to the repository maintainers through an agreed private channel. Do not put secrets or personal data in a public issue. There is no security certification or guaranteed response-time claim.

See [deployment modes and limits](docs/deployment.md) and the regression tests in `backend/tests/test_security.py`. External dependency auditing and container execution require an internet-enabled build environment; their completion is reported separately.
