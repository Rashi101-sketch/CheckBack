# Live demonstration runbook

## Prepare the laptop

From the checkback directory, install dependencies once.

```powershell
python -m venv backend/.venv
backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.txt
npm.cmd ci --prefix frontend
.\start-demo.ps1
```

Open http://127.0.0.1:8000/. The launcher builds the frontend and uses a dedicated temporary demo database. Reset restores the synthetic scenario. Default mode uses local fixtures.

## Present the recovery

1. Open http://127.0.0.1:8000/pitch for the slide deck. Arrow keys change slides. N toggles presenter notes.
2. Switch to the console. Set Speed to 240x and keep Autopilot on for scripted replies.
3. Click Reset, Outage start, and Play. Loss notifications and the outage response create an incident.
4. Let the scenario reach 05:40 to include Ken's loss outside the outage area. Show the separate investigation and location area, then use Restore to move forward.
5. After restoration, open Joan's verified case and show the fresh test.
6. Open Arthur's case and show the guided restart, family reply and confirmed test.
7. Open Margaret's case. Her failed test leaves a named field-support owner.
8. Open Same outage, three ways. Final result is 25 of 26 verified and seven people to contact against the demonstration's 26-person call-everyone baseline.
9. Use Telstra API log to show individual modes. State that clients, timing, recovery effects and replies are simulated.

Use local map to rehearse without external street tiles. Device positions and outage geometry remain interactive. Keep the backend running during internet loss.

## Repeatable checks

```powershell
Push-Location backend
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe scripts\rehearse.py --output ..\docs\submission\simulation-results.json
Pop-Location
```

The rehearsal uses its own temporary database, performs two full runs, checks spotlight cases, and requires identical results after reset.

## Verify TDev

Copy backend/.env.example to backend/.env. Fill in credentials and exact endpoints from TDev. Keep the file local. From backend, run the smallest check first.

For a token generated in the portal, set TELSTRA_ACCESS_TOKEN to the raw token in backend/.env. This supports calls without a client ID and secret. A configured token takes precedence over OAuth credentials and must be replaced locally when it expires. Copy the full request URL, parameters and any scenario headers from the portal's cURL example before testing the connection.

```powershell
$env:TELSTRA_MODE = 'live'
.\.venv\Scripts\python.exe scripts\smoke_telstra.py --api network
```

For all APIs, provide an authorised sandbox number and the running server's public HTTPS callback.

```powershell
.\.venv\Scripts\python.exe scripts\smoke_telstra.py --api all --msisdn YOUR_SANDBOX_NUMBER --callback YOUR_HTTPS_WEBHOOK_URL
```

The all-API check creates a Loss of Connectivity subscription. Success requires all live responses and no subscription errors. Record a carrier-originated callback separately. Set PUBLIC_WEBHOOK_URL and launch with -Mode live for the console.

The portal request supplied by the team uses the base URL https://prod.okapi.ogw.evolve.okapi.telstra.com/telstradev/v1/sandbox. The default network smoke check uses Footscray, VIC, 3011. To test another example, pass --suburb, --state and --postcode. The script retains the raw network response in its report. The console's accelerated scenario remains a simulation.

For the past-issue example, use Box Hill with VIC and 3128. Query encoding uses %20 for spaces. A validation error also occurred for the single-word suburb Scarborough in the portal, so the portal error alone does not establish the cause. Test a complete matching location tuple after resetting the scenario parameters. The team received successful current and planned responses in the portal. Backend verification is still blocked by connection failure in this execution environment.

## Recording and submission

Use the console as the main presentation. If an advance recording is required, capture the same flow on the presentation laptop. The package includes architecture, API explanation, impact summary, editable HTML slides, and slide PDF. The D1850 owner completes the external submission and confirms Melbourne attendance.
