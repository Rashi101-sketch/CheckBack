# Demonstration and submission runbook

## Start

Run `./start-demo.ps1` from the repository root after installing dependencies as described in README. Alternatively use `docker compose up --build -d` on a machine with Docker. Open `/` for the landing page, `/console` for operations and `/pitch` for the presentation. Default local port is 8000. Keep the server running.

The local map is the default; internet tiles are optional. The bundled dataset is synthetic and disposable. Public hosting must use the deployment settings in `deployment.md`.

## Two-minute proof point

1. Show the landing-page question: the network is back, but is the alarm?
2. Open `/console` and click **Run proof point**. This resets and runs the entire deterministic simulation, then pauses. It uses local fixtures and is disabled in live sandbox mode.
3. Show **Same outage, three ways**: 25 of 26 confirmed, seven people to contact and one unresolved case. The comparison baseline assumes contacting all 26 potentially affected clients.
4. Open Joan: a qualifying test reached the centre. Open Arthur: family receipt confirmation was required after a guided restart. Open Margaret: a failed test keeps the case open with Field support - R. Patel.
5. Show the API log. Explain how outage, loss and location signals changed decisions. Distinguish local fixtures and simulated actions from actual sandbox requests. A reconnect never verifies recovery.
6. Finish with the single-provider shadow-pilot ask. Do not claim achieved customer savings or production readiness.

## Dynamic walkthrough

Reset, choose 240x, leave **Scripted replies** on, click Outage start and Play. Show incident creation. At 05:40, Ken's loss outside the outage demonstrates a separate location investigation. Click Restore to move close to 07:00; let the recovery ladder run. Show automatic tests, independent Ethernet backup, family confirmation and the unresolved exception.

For hands-on operator actions, turn Scripted replies off. Record reached/unreachable, restart, failed test, ownership or notes in the case detail. Closing remains blocked until a qualifying confirmed test exists.

## Seven-minute pitch

Open `/pitch`. Arrow keys change slides; N toggles presenter notes. The deck follows problem, idea, demonstration, value, technical credibility and scale/pilot. The HTML also works as an offline file; its Open console link points to localhost:8000/console in that mode. The PDF is the sharing copy. Rehearse with `docs/pitch-notes.md`.

## Sandbox checks

Credentials stay in the ignored backend/.env or the terminal environment. A raw TELSTRA_ACCESS_TOKEN takes precedence over OAuth. Match the account, selected API key and full endpoint from the portal. The official event page has separate Australian and international account instructions; international participants may need to accept the hackathon account invitation and select its key. This is a setup path to verify, not a proven explanation for the current 401.

From backend, with TELSTRA_MODE=live:

```powershell
.\.venv\Scripts\python.exe scripts\smoke_telstra.py --api network --suburb Footscray --state VIC --postcode 3011
.\.venv\Scripts\python.exe scripts\smoke_telstra.py --api location --msisdn YOUR_AUTHORISED_SANDBOX_NUMBER
```

`--api all` additionally creates a subscription and requires `--callback YOUR_HTTPS_CALLBACK`. A successful subscription is not callback-delivery evidence. The sandbox is stateless. No carrier callback, production location access or successful backend authentication is claimed. See the API audit for the 51 portal presets.

## Verify locally

Run the backend tests, frontend production build and `backend/scripts/rehearse.py` after changes. Rehearsals use their own temporary database. Check HTTP routes and the full UI on the presentation computer. CI performs automated checks; its online execution is a separate result.

## Before Mark Complete

Use the existing NovaSync D1850 card. Supply an accessible package link, API description, elevator pitch and confirmed finale availability. Test the link from another browser/account. Include the architecture, API behaviour, impact summary, slides, source and this live-demo runbook. Recording a video is optional when a live demonstration is accepted; no recording is included here. Completing source code does not submit the portal form.
