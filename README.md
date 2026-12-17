# SpareLink

SpareLink coordinates an industrial breakdown from the first maintenance report through sourcing, reservation, handover, inspection and restart. The React and TypeScript client uses Vite, React Router, TanStack Query, React Hook Form, Zod, Recharts, Leaflet and standard CSS. The FastAPI application and Celery processes share one SQLAlchemy model and one MySQL database.

See [the Windows audit, fixes and verification matrix](AUDIT.md) for evidence, scope and remaining gaps. The application starts without business data. Test fixtures require the separate disposable stack.

## Cloud deployment preparation

Cloud configuration is prepared but no cloud account has been provisioned. The production target uses Netlify for the SPA and Render for the API, Celery worker, Beat and Redis-compatible Key Value. Keep MySQL on Railway MySQL 8 or a separately operated persistent service. Cloudinary is the configured production storage provider. See the [deployment guide](docs/deployment/DEPLOYMENT_GUIDE.md), [release assessment](docs/deployment/RELEASE_READINESS.md), and [remaining manual steps](docs/deployment/READY_TO_DEPLOY_CHECKLIST.md). Live website: not deployed. Public demo: not deployed. Demo video: not recorded.

GitHub Actions CI checks frontend type/build and backend adapter tests; it does not replace MySQL-backed integration or hosted provider verification.

## Live Demo

Open [the local landing page](http://localhost:5173), select **Explore Live Demo**, then **Start sandbox**. The [local demo](http://127.0.0.1:8787/demo) is a separate service (`backend/demo_server.py`) with hosted Linux container packaging in [`Dockerfile.demo`](Dockerfile.demo) and Netlify build-time origin gating (`VITE_PUBLIC_ORIGIN` + `VITE_DEMO_ORIGIN`). See [setup](docs/demo/DEMO_SETUP.md) and [deployment](docs/demo/DEMO_DEPLOYMENT_GUIDE.md).

Choose **Complete workflow simulation** for the alternative bearing exercise. Inspect the ladder, switch to supplier staff, offer a replacement, review the evidence as technical staff and request a hold as procurement. Accept, dispatch, inspect and restore before opening reports. Other exercises cover internal transfers, exact supply, dealer fallback, peer loans, competing reservations and business approval.

The hub also provides a ten-stop tour and free exploration. Try factory administration, maintenance, procurement, technical review, inventory, supplier administration and staff, dealer, dual business, platform administration and two onboarding states. Each evaluator receives a private synthetic database schema, broker, worker, files and session. Mail and push stay in the preview inbox. Geocoding is simulated and road routing is unavailable. Reset replaces the entire exercise. Use disposable credentials and fictional data only. The service is temporary and capacity limited.

Read the [judge guide](docs/demo/JUDGE_EVALUATION_GUIDE.md), [scenarios](docs/demo/DEMO_SCENARIOS.md), [test report](docs/demo/DEMO_TEST_REPORT.md) and [normal regression report](docs/demo/PRODUCTION_REGRESSION_REPORT.md).

## Native Windows development

The audited host uses Windows, Python 3.13, Node 24, MySQL 8.0.46, Redis and Chrome. From PowerShell in the project root run the following setup only on first install or after a dependency change.

```powershell
Set-Location C:\Users\sumit\Desktop\sparelink
if (!(Test-Path backend\.venv\Scripts\python.exe)) { py -3.13 -m venv backend\.venv }
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
npm.cmd ci --prefix frontend
if (!(Test-Path backend\.env)) { Copy-Item .env.native.example backend\.env }
```

For a fresh machine, initialize an empty utf8mb4 MySQL database and create a dedicated local user with privileges only on that schema. Supply MYSQL_DATABASE, MYSQL_USER, MYSQL_PASSWORD and a stable random SESSION_SECRET in backend/.env. Keep DATABASE_URL empty to use the structured fields. Special characters in passwords require no URL encoding with this approach. Quote dotenv values containing a space followed by a hash. Use the intended native directory for STORAGE_PATH or leave it blank to use backend/private. Preserve that directory when moving an installation.

The API, Alembic, CLI, worker and scheduler all import app/core.py. Process variables take priority over backend/.env, followed by root .env for missing variables. Interpolation is disabled for native files. Use a fresh terminal without stale process overrides. Compose and the audit stack skip native files. The Compose environment belongs in the repository root, separately from native settings.

### Restart the complete native stack

Stop any previous supervisor with Ctrl+C in its terminal and stop the old Vite terminal before restarting. Stop standalone API, worker or Beat processes for this project if previously launched separately. Leave the Windows database services running. Allow the previous Beat heartbeat up to 75 seconds to expire. In the first terminal run

```powershell
Set-Location C:\Users\sumit\Desktop\sparelink\backend
Get-Service MySQL80, Memurai
if ((Get-Service MySQL80).Status -ne 'Running') { Start-Service MySQL80 }
if ((Get-Service Memurai).Status -ne 'Running') { Start-Service Memurai }
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m app.native
```

Service startup may need an elevated PowerShell window. For a fresh database run ` .\.venv\Scripts\python.exe -m alembic upgrade head ` before the supervisor. For the very first administrator only run ` .\.venv\Scripts\python.exe -m app.bootstrap ` in the backend directory. Back up existing databases before applying new revisions.

In a second terminal run

```powershell
Set-Location C:\Users\sumit\Desktop\sparelink\frontend
npm.cmd run dev
```

Use [the native UI](http://localhost:5173) and [API docs](http://127.0.0.1:8000/api/docs). The Vite proxy forwards /api to 127.0.0.1. When Windows resolves localhost only to ::1, the IPv4 listener redirects browser visits on port 5173 to the same localhost origin. Cookies are host-only. An anonymous GET to /users/me normally returns 401. A server outage produces a retryable error. Logging out or revoking the session invalidates access. Use HTTPS for hosted deployments.

The supervisor runs the commands below internally. For troubleshooting, use one terminal per command in backend **only when the supervisor is stopped**.

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
.\.venv\Scripts\python.exe -m celery -A app.workers:celery worker --pool=solo --without-mingle --without-gossip --without-heartbeat --loglevel=WARNING
.\.venv\Scripts\python.exe -m celery -A app.workers:celery beat -s celerybeat-schedule --loglevel=WARNING
```

Use Memurai Developer on loopback port 6380 for local development. Keep the legacy Redis instance on 6379 separate. The Developer service stops after ten days and needs a restart. Use a production-licensed broker for public service. To validate and save a new SMTP app password from the backend folder, run ` .\.venv\Scripts\python.exe -m app.smtp_config ` and restart the supervisor. Review uncertain delivery with the provider before resending. Never replay the entire outbox.

The Windows development worker uses a single process. Its optional remote control queue is disabled because legacy Windows Redis rejects Kombu's expiring control binding script. Confirm actual task execution with the TTLs of sparelink:outbox-heartbeat and sparelink:schedule-heartbeat in the configured Redis database. Positive values indicate recent execution. Use Linux and current Redis for hosted workloads. The broker now uses the sparelink: key prefix. Do not run a second scheduler. MySQL retains the outstanding jobs.

## Start locally with Docker Compose

Use Docker Engine with Compose v2 and Linux containers. On Windows use Docker Desktop with its Linux backend. Reserve TCP port 8080 on loopback. Run these PowerShell commands in the repository root.

```powershell
Copy-Item .env.example .env
```

Edit the private .env file before starting. Set MYSQL_PASSWORD, MYSQL_ROOT_PASSWORD and SESSION_SECRET to independent high-entropy values. Use at least 32 random bytes for the session secret. A password manager can generate hex strings. Keep the application database password distinct from the root password. Do not commit this file. Changing MYSQL_PASSWORD on an initialized volume also requires rotating the actual MySQL account password.

```powershell
docker compose up -d --build
docker compose exec backend python -m app.bootstrap
```

The one-time migrate service waits for MySQL and runs Alembic before the API, worker and scheduler start. Allow the first initialization to complete before running bootstrap. The command prompts for a new administrator email address, name and password twice. It refuses to elevate an existing user or run once an administrator exists. There is no default login.

Open [SpareLink](http://localhost:8080) and [API documentation](http://localhost:8080/api/docs). The application is served on one origin. Use localhost consistently. Sign in at [/login](http://localhost:8080/login). Run the individual commands below when operating on an existing deployment.

```powershell
docker compose run --rm migrate
docker compose up -d backend worker scheduler frontend
docker compose logs -f backend worker scheduler
docker compose stop
```

MySQL, Redis and private files have named volumes. Keep off-host database backups and coordinated private file backups. Avoid volume deletion. Revision 001 creates the empty InnoDB schema using app/schema_v1.py. Preserve that migration snapshot when evolving the model. Add future revisions under backend/migrations/versions. The initial downgrade intentionally requires restoring a backup.

## Configuration

| Variable | Behavior |
| --- | --- |
| MYSQL_DATABASE, MYSQL_USER, MYSQL_PASSWORD, MYSQL_ROOT_PASSWORD | Compose database and separate application and administrative credentials |
| DATABASE_URL | Optional SQLAlchemy mysql+pymysql URL for an existing MySQL 8.4 instance. Otherwise the API builds the URL from MYSQL_HOST and MYSQL_* |
| REDIS_URL | Redis broker, rate limiting and event distribution. Use a private endpoint |
| APP_URL, ALLOWED_ORIGINS | Browser origin used in email links and comma-separated exact permitted origins without trailing slashes. Browser POSTs require an allowed Origin |
| SESSION_SECRET | HMAC key for session identifiers, CSRF and one-time links. Rotation invalidates existing sessions and links |
| ENVIRONMENT | Set production for hosted use. APP_URL must use HTTPS for secure cookies |
| SMTP_HOST, SMTP_PORT, SMTP_FROM, SMTP_USER, SMTP_PASSWORD | Outbound SMTP with STARTTLS on port 587 or implicit TLS on 465 and certificate verification |
| PUSH_WEBHOOK, PUSH_SECRET | Trusted HTTPS notification relay with bearer authentication. Receives user_id, notification_id, url and an Idempotency-Key header. Configure the recipient mapping in the relay |
| STORAGE_PATH, MAX_UPLOAD_MB, ORPHAN_HOURS | Private directory, maximum individual upload and unbound file retention. Defaults in Compose are /data/private, 12 MB and 24 hours. Align the nginx body limit for larger uploads |
| S3_BUCKET, S3_ENDPOINT, AWS_DEFAULT_REGION, AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY | A bucket selects S3-compatible storage. The endpoint is optional for AWS. Use workload credentials or credentials scoped to that private bucket. Deny public access |
| GEOCODER_URL, GEOCODER_TOKEN | Nominatim-compatible search endpoint returning display_name, lat and lon. Optional bearer token. Confirm coordinates before saving |
| ROUTER_URL, ROUTER_TOKEN | OSRM-compatible route base including profile, ending in /route/v1/driving. Optional bearer token. Used only for a requested route between permitted coordinates |
| MAP_TILES, MAP_CREDIT | Licensed HTTPS Leaflet tile template with {z}, {x}, {y} and provider attribution. Both values are public to signed-in clients. Use a public HTTPS template without credentials, query parameters or fragments. Keep secrets out of the path |

Configure genuine providers before relying on them. Geocoding sends address queries to the configured endpoint. Route requests transmit the selected coordinates. Without those services use manual coordinates and straight-line radius filtering. The map requires a tile source. Route estimates are independent of supplier-entered delivery estimates.

Email verification is required for ordinary sign-in when SMTP is configured. Without SMTP, registration can proceed with an unverified email. Password reset, verification links and invitations require SMTP. Existing users can request a verification link through the recovery screen when mail becomes available. Single-use links put the proof in a URL fragment. Resetting a password revokes sessions. Email jobs record relay acceptance, which cannot establish inbox receipt. Push requires a real relay and recipient registration outside this application.

`GET /api/v1/auth/session` returns `null` (HTTP 200) for guests and the signed-in profile payload for authenticated sessions, while `GET /api/v1/users/me` returns HTTP 401 when unauthenticated.

## Provision the first organization

1. Sign in as the bootstrap administrator. Define actual part categories and technical rules in Administration. Only use authoritative requirements. Configure routing and publish approved privacy, terms, contact, FAQ and pricing content when available.
2. Register the first real business with a different work email. Sign in to `/app/onboarding` and complete the eight-step Business Onboarding Wizard (`Identity`, `Contact`, `Locations`, `Participation`, `Industry`, `Documents`, `Preferences`, `Verification`). Individual section saves (`Save` / `Save & Continue`) validate inputs, persist draft progress in MySQL (`Business.profile` / `Business.policies` / `Location` / `Document`), and do **not** trigger onboarding emails. Only the final `submit=True` transition into `submitted` queues one idempotent `onboarding_mail` confirmation stating verification is pending. Only mark a location address visible if network disclosure is intended.
3. Approve the submission with the administrator account (`/app/admin/businesses`). Verification approval or rejection notifications use the event outbox. Team administrators can invite colleagues once SMTP is configured. A user already registered can open an invitation, sign in and accept. The workspace selector changes the server-side session context.
4. Shared workspace routes are independent: `/app/messages` handles sourcing conversations (and shows a verification-required notice until the business is verified), `/app/settings` manages account profile, notification preferences, security, and verified organization settings, and `/app/onboarding` hosts the onboarding wizard.
5. Factory teams register machines and record internal stock. Supply teams set relevant categories, locations, availability and discoverability. Businesses participating in both roles can use one identity. The Supply view also handles internal inventory confirmations and authorized peer responses.
6. In the network, a buyer invites a business. The recipient accepts, then the buyer approves it. Peer routing also requires the recipient to enable sharing, the receiving profile to permit peers and the request to authorize peer contact. Local dealer escalation requires confirmed coordinates and a visible dealer site.
7. A maintenance or procurement user reports a breakdown and selects source pools. Drafts can be reopened and published through the revision screen. A matching internal listing creates a confirmation request in Supply. A responsible user confirms quantity and submits the actual offer.
8. Technical reviewers record decisions for alternatives. Procurement compares eligible offers and requests a reservation. The supplier accepts agreed terms or rejects with a reason. Changes to quantity or the expiry agreement require a new reservation.
9. The supplying team records readiness and handover. The buyer records receipt and inspection. Maintenance records installation, testing and explicit restoration. Failed work can return to sourcing. Use support cases for discrepancies requiring administrator intervention.

## Routes

| Experience | Client paths |
| --- | --- |
| Public | /, /how-it-works, /for-factories, /for-suppliers, /pricing, /about, /contact, /privacy, /terms, /404, /denied, /error, /maintenance |
| Identity | /login, /register, /forgot, /reset, /verify, /invite, /app/workspaces, /app/onboarding |
| Factory under /app/factory | overview, breakdowns, breakdowns/new, breakdowns/:id, breakdowns/:id/edit, breakdowns/:id/compare, machines, machines/:id, inventory, inventory/:id, network, approvals, reservations, fulfillment, restoration, reports |
| Supplier under /app/supplier | overview, requests, requests/:id, offers, inventory, inventory/:id, network, reservations, fulfillment, performance |
| Shared under /app | team, settings, messages, notifications, support |
| Platform under /app/admin | overview, businesses, users, categories, routing, requests, reservations, jobs, support, content, audit |

All REST operations use /api/v1. The generated OpenAPI schema is at /api/openapi.json. Login sets an HttpOnly cookie and returns a CSRF proof. Send X-CSRF and X-Workspace from the signed-in response with writes. The client never persists business records to localStorage.

## Data and engineering decisions

- The relational model normalizes businesses, memberships, locations, relationships, categories, parts, machines, stock, movements, requests, targets, responses, reservations, messages, attachments, cases and jobs. Role grants are defined in app/access.py. Memberships store assigned role names. Identity links share a single-use token table. Immutable record_versions hold requirement, offer, policy, category and support revisions. Domain events provide the activity, audit and notification log with per-user read receipts.
- Original engineering values and versioned assessment outcomes are JSON on their owning records. A numeric unit factor multiplies the supplied value into a category-defined common unit. Empty factors mean dimensionless. No implicit unit equivalence is applied. Tolerances are absolute in the common unit. Technical recommendations are decision support. Uploaded evidence cannot certify authenticity or replace qualified engineering judgment.
- CSV imports accept UTF-8 with the header below. Use numeric category and location IDs, nonnegative whole quantities, and a JSON object for specs. Each named attribute contains value and unit. Quote JSON using normal CSV escaping. Valid rows commit while invalid rows receive row numbers and reasons. Limits are 5 MB and 5,000 rows. Use new, used or refurbished for condition. Visibility can be private, approved, peer or network.
- Monetary amounts use DECIMAL(18,4). Ranking uses unit price only and omits comparison across currencies. Other price components are shown for review. Externally managed stock cannot be locked outside SpareLink. Internal stock is allocated under row locks on acceptance, released on pre-handover cancellation or expiry and consumed once on dispatch or handover.
- Timestamps are stored as UTC. Browser date inputs use the device time zone and send ISO timestamps. The account preference controls table and detail time presentation.

```csv
location,category,manufacturer,number,specs,condition,quantity,bin,visibility
```

## Orchestration and reporting

Each incident captures a policy snapshot. A zero-minute urgency runs all allowed levels concurrently. Other urgencies advance at the configured interval. Manual escalation opens the remaining levels. A new requirement revision supersedes previous targets and needs fresh confirmation. Target uniqueness is per business and revision. One selected reservation is active at a time per request.

Hard technical, stock, confirmation and quantity gates precede ranking. Expected deadline compliance groups offers before score. Time uses 1 / (1 + lead time / deadline window). When ETA is unavailable, pickup readiness may apply to pickup requests. Otherwise distance uses 1 / (1 + km / 50). Price uses the lowest compatible unit price divided by the offered price. Zero price gets full price credit. Evidence factors range from zero through 0.25 for claims, 0.65 for submitted evidence and 1 for independent inspection. Reliability uses fulfilled outcomes among terminal accepted reservations with at least three outcomes. Available weights are renormalized. Default weights are policy choices without scientific validation.

Reports use stored records. A useful response is the earliest submission of an offer that subsequently reached eligibility. Time to eligibility uses the first eligible timestamp. Response rate counts submissions and explicit declines. Confirmation accuracy uses accepted inspections among recorded inspections as a proxy. Estimate error is mean absolute receipt versus reported delivery ETA. Values are grouped by currency and exclude unstructured charges. These are operational indicators with no revenue recognition or billing.

Celery Beat wakes scheduling every 20 seconds and outbox processing every two seconds. MySQL stores deadlines, allocation state, pending work, retry counts and permanent failures. Workers lock jobs and requests, apply transitions and distribute refresh signals through Redis. One scheduler should run per deployment. EventSource reconnects automatically and refreshes authorized queries. Persistent notifications and activity cover missed signals. External delivery has at-least-once semantics. Use idempotent relays where possible. Administrators can requeue failed jobs after correcting provider configuration.

## Separate development processes

Use Python 3.12 or 3.13, Node.js 22.12 or later, MySQL 8.0.46 or 8.4 and Redis. Use the native environment file described above or export environment values into each process. Compose loads root .env itself. For a native install set DATABASE_URL and REDIS_URL to reachable private endpoints, STORAGE_PATH to a local writable directory, and APP_URL and ALLOWED_ORIGINS to http://localhost:5173. Leave TRUST_PROXY unset for direct API access.

```powershell
Set-Location backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
alembic upgrade head
python -m app.bootstrap
uvicorn app.main:app --port 8000
```

Use separate Linux or WSL terminals with the backend environment activated for Celery.

```sh
celery -A app.workers:celery worker --loglevel=INFO
celery -A app.workers:celery beat --loglevel=INFO
```

In a separate terminal from the repository root, Vite proxies /api requests to port 8000.

```powershell
Set-Location frontend
npm.cmd install
npm.cmd run dev
npm.cmd run build
npm.cmd run preview
```

## Deployment boundaries

Terminate TLS at a trusted ingress. Forward the original browser Origin and preserve SSE streaming. The bundled nginx proxy overwrites X-Real-IP. Configure trusted proxy handling for any additional ingress before relying on per-address limits. Keep Redis, MySQL and the API on private networks. Protect or restrict API documentation at the ingress. Set provider credentials via a secret manager, configure backups and retention, and review role assignments and policy content before launch.

The application validates upload signatures and size. Malware scanning, legal retention decisions, TLS certificates, enterprise identity integrations and managed infrastructure are outside this source delivery. Bound evidence is preserved. Only abandoned uploads are automatically removed. Several workspace lists filter and paginate the fetched data in the browser, while breakdown and audit lists use database pagination. The initial scheduling pass scans active requests, so capacity planning and load validation remain necessary before a large deployment.
