# Deploy and operate the hackathon demonstration

CheckBack is a single-process demonstration using synthetic clients and SQLite. Startup and reset rebuild its dataset. It must not be used to store live customer records or operate real alarms.

## Public demo link on Render (about 10 minutes, free)

1. Sign in at render.com with a GitHub account that can see `Rashi101-sketch/CheckBack`.
2. **New → Blueprint**, pick the repository. Render reads `render.yaml` and builds the Dockerfile.
3. Wait for the first deploy (the build installs Node and Python packages: about 5–8 minutes).
4. Open `https://<service>.onrender.com/`. The phone QR codes use that address automatically (Render sets `RENDER_EXTERNAL_HOSTNAME`, which CheckBack trusts as its only public hostname).
5. Optional: in the service's **Environment** tab add `ANTHROPIC_API_KEY` to switch the Recovery Copilot from rules to Claude.

The hosted demo runs in public-demo mode: shared synthetic workspace, recorded Telstra sandbox answers (no Telstra credentials on the server), webhook and provider-feed endpoints disabled, requests rate-limited. The free plan sleeps after ~15 minutes idle; open the link a minute before judges do. Verified locally on 30 Nov 2026 with the same settings (host check, blocked ingestion, CSP, phone links); the container build itself was not run because Docker isn't installed on the authoring laptop.

## Recommended reproducible demo

From the repository root, with Docker Engine/Compose installed:

```sh
docker compose up --build -d
```

Open `http://localhost:8000/` for the landing page, `/console` for the operator workspace and `/pitch` for the offline presentation. Check `http://localhost:8000/api/health`. To stop: `docker compose down`.

The image builds React with Node 22 and serves its static assets from FastAPI on Python 3.12. It uses a non-root runtime user, pinned Python runtime dependencies and the npm lockfile. Compose binds only to localhost, uses a read-only root filesystem, drops Linux capabilities and puts the disposable SQLite database in tmpfs. The image uses one worker because the simulation clock and work queue are in memory.

Docker was not available in the authoring environment. Container build/run and external-host deployment remain to be verified; the source backend, frontend build and HTTP tests are separately validated. This is a deployment recipe, not a claim that a hosted URL exists.

## Internet hosting on a container service

Use a host that can run this Dockerfile as a long-lived web service. Configure one instance/worker, port 8000 and HTTPS termination. Set the exact service hostname in `CHECKBACK_ALLOWED_HOSTS`; for example `checkback.example.com,localhost,127.0.0.1`. Do not use a wildcard for a restricted deployment. Allow at least 384 MB RAM and a writable temporary directory. The health path is `/api/health`.

Public demonstration configuration:

```text
CHECKBACK_ENV=deployment
CHECKBACK_PUBLIC_DEMO=1
TELSTRA_MODE=mock
CHECKBACK_ALLOWED_HOSTS=YOUR_HOSTNAME,localhost,127.0.0.1
CHECKBACK_DB=/tmp/checkback-demo.db
```

The public console is a shared synthetic workspace. A visitor can run or reset the shared scenario. Requests are bounded and rate-limited; public mode blocks webhook and provider-feed endpoints, and it refuses live Telstra mode. No API credentials are required. Do not load private client data into this configuration.

## Restricted sandbox workspace

Use `CHECKBACK_ENV=deployment`, `CHECKBACK_PUBLIC_DEMO=0`, an independently generated operator key of at least 32 characters, and a different ingestion key of at least 32 characters. Supply keys through the hosting secret manager, never in Git, URLs or the frontend bundle.

```text
CHECKBACK_OPERATOR_TOKEN=<independent random operator secret>
CHECKBACK_INGEST_TOKEN=<different random ingestion secret>
```

The landing page, presentation, health check and non-sensitive configuration are public. `/api/state` and operator controls require `X-CheckBack-Key` with the operator key. The console unlock form stores it only in tab-scoped sessionStorage; Lock workspace removes it. Ingestion requires the ingestion key in the same header. A browser XSS vulnerability could expose sessionStorage, so this is a restricted demonstration mechanism, not production IAM.

External ingestion is disabled unless a key is configured in deployment mode. The carrier must actually support the selected header authentication or terminate at a separately authenticated adapter; this project does not claim Telstra supports custom callback authentication. Production needs carrier-supported message authentication, replay controls, consent, tenancy and operational review.

For Telstra sandbox tests, set `TELSTRA_MODE=live` and supply the current authorised token privately. Keep real credentials away from public demo hosts. The deterministic proof-point control is available only in mock mode. Full sandbox responses retain their evidence separately from the accelerated recovery timeline.

## Local development

Python 3.11+ and Node 22 are supported targets. Install `backend/requirements-lock.txt` plus pytest for development; run `npm ci` in frontend. Build frontend, then run `python -m uvicorn app.main:app --host 127.0.0.1 --port 8000` from backend. `start-demo.ps1` performs the frontend build and launches the local server with a disposable database.

Default development mode expects loopback access and allows the local operator workflow without a key. Never bind a development server to a public interface. Deployment mode validates its authentication configuration at startup.

## Operational limits

- This is a single-tenant, single-process synthetic demo. Restarts intentionally reset the scenario; no customer retention or backup policy is implied.
- HTTP changes are capped at 90 requests per client address per minute, payloads at 64 KiB and notification batches at 100. Configure edge rate limits for internet traffic. Forwarded client addresses are not blindly trusted.
- The API logs record correlation IDs, status and provenance, not credentials. Reverse-proxy logs should not record access-key headers.
- Street maps are off by default. Local geometry works without internet; opting into street maps contacts OpenStreetMap tile servers.
- Apply dependency vulnerability scans in an internet-enabled CI environment. This build does not claim a successful external vulnerability scan.
- For a provider pilot, separate real-time event handling and persistent operational data from this resettable simulator before accepting real customer feeds.
