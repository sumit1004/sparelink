# SpareLink debugging and verification report

17 December 2026 · Windows native development · starting revision b75cd01

## Executive summary

The first-navigation exception was reproduced in Chrome and fixed. Native FastAPI, Vite, MySQL, Redis, Celery and Beat were running at the end of verification. An unauthenticated session probe returned 401 through both the proxy and the API. Authenticated sessions persisted across reload, direct navigation and a controlled API restart.

Chrome exercised 19 public and identity routes and 44 signed-in route cases, including specific record URLs. Each case was opened directly and reloaded, then measured at 360, 768, 1024, 1440 and 1920 CSS pixels. All 630 checks completed without detected document overflow, error boundary, unexpected route change or recorded browser exception. These checks measure route rendering and document width. They cannot prove visual perfection, every interaction or every role combination.

The final isolated scenario run counted 380 HTTP responses with expected status codes, including polling reads. The count depends on timing. Separate browser, identity, administration and cleanup checks were also run. All eight requested scenario families completed for the cases below. Live third-party services, Docker execution and exhaustive manual coverage remain unverified. This report does not certify production readiness or engineering suitability.

## Isolation and evidence

- Native MySQL was inspected with the application user. Alembic reported 001 at head and no new upgrade operations. The database had 28 tables including the version table. The ORM metadata defined 27 application tables, 285 columns and 54 foreign keys. No migration, schema change, reset or fixture write was performed on that database. No existing native attachments were present.
- Windows MySQL 8.0.46 ran a separate disposable instance on 13386. Redis 3.0.504 ran separately on 16386. The audit API and Vite used 18008 and 15173. The audit stack explicitly bypassed native dotenv files and provider settings. Temporary credentials were independent of the application credentials. The isolated administrator was provisioned in the disposable schema. Test businesses, offers and orders went through the application APIs.
- Identity verification exercised the application's real token generation and redemption against the isolated schema. The test harness retrieved the proof locally, marked the mail jobs skipped and used no external delivery. The audit worker had no SMTP transport. No provider requests, sales, payments or external notifications were authorized or sent by the verification scripts.
- Isolated processes were stopped after the audit. Their ports were checked and the temporary database files were removed. The first failed Windows bootstrap left a monitored child process. It was identified by its audit port and data directory, stopped, and its temporary folder removed. The harness now uses --no-monitor and waits for database initialization before removing the bootstrap file.
- Test harnesses use fresh Chrome profiles. The native guest check is read-only. The signed-in browser checks target the disposable port. The route sweep preceded the last targeted eligibility, authorization and input changes. Affected flows were exercised again using the API and targeted Chrome scripts. The full width sweep was not repeated after every edit.

## Findings and corrections

| Severity | Initial observation or code defect | Correction and verification |
| --- | --- | --- |
| Critical | Home → sign-in threw TypeError “destroy is not a function”. The scroll effect returned a browser result that React later used as its cleanup callback. Direct registration worked. | Wrapped scrolling in an effect with no return value. First navigation, browser history, protected redirect and reload passed. |
| High | FastAPI was unreachable on 8000 at entry. The Vite proxy returned 500. A missing session was also thrown as a generic query error. | Explicit session initialization, guest null, authenticated and recoverable error states. Session probes handle guest 401 separately. Other unauthorized requests still fail. Requests use credentials and query abort signals. |
| High | Native backend/.env had a duplicated DATABASE_URL prefix, a raw at-sign in the password, Docker Redis/storage settings and port 8080 origins. No consistent file loading existed. | Corrected the private file without changing the existing secret or database password. Structured URL construction, dotenv precedence, origin checks and URL validation apply across CLI, API and workers. The native DB connection and migration comparison passed. No claim is made about the exact historical environment of the previously stopped API. |
| High | Beat scheduled work but the first worker left 91 queue entries and 254 unsent events. Kombu's control binding script attempted a write after a nondeterministic TIME call on Windows Redis. | Solo worker, no legacy Windows remote control queue, separate broker key prefix, scheduling lock and two task execution heartbeats. Actual timed routing and expiry succeeded. Later outbox and queue checks showed zero pending. |
| High | Previously selected targets could retain offer or conversation rights after peer sharing changed. Managed stock visibility and archived locations could change after submission. | Recheck live relationships, revision, visibility, location and stock at relevant decision points. A revoked peer lost conversation access and reservation eligibility. |
| High | Technical decisions could be made against obsolete category rules. Mandatory noncritical mismatches and inspection uploads needed stronger separation. | Require current rule and offer versions, reject mandatory conflicts, and count only supplier-origin PDFs toward documentation. Old rule decisions returned 409. |
| High | Duplicate acceptance could return success to the wrong participant or after cancellation. | Check supplier and state before the idempotent return. Verified buyer denial, duplicate acceptance, two concurrent MySQL connections and release. |
| Medium | Internal candidates included insufficient or unsuitable listings. Eligibility display could remain stale between scheduler ticks. | Filter quantity, condition, identity and required attributes. Recheck hard gates for the offer detail and ranking responses. Time-based counters can still lag until the next scheduling pass. |
| Medium | localhost resolved to IPv6 only. A request to 127.0.0.1 on port 5173 failed. | Bind a loopback-only GET/HEAD redirect when the dev server listens on ::1. Chrome reached the canonical localhost login page. Browser writes remain same-origin. |
| Medium | Several asynchronous actions had no error handling. Required checkbox groups could be empty. | Catch workspace, logout and export failures, validate required groups and password confirmation, key the shell to workspace identity and preserve the global error boundary. Tested report validation and submission. |
| Medium | Provider responses and malformed inputs could surface generic failures. | Added coordinate/routing parsing, timeouts, transport error handling, token format checks, category length checks, CSV extra-column rejection and missing-file handling. Absent-provider behavior was exercised. Live responses remain unverified. |
| Low | Initial installation instructions assumed a manual environment and Linux worker. | Added a native supervisor, environment example, repeatable audit commands and a lockfile-based frontend container install. |

## End-to-end scenario results

| Scenario | Evidence | Result |
| --- | --- | --- |
| A · Internal | Factory, membership, machine, listing, draft and revision, physical confirmation, reservation, handover, receipt, installation, successful test and explicit restart. Five units became three after issuing two. | Passed |
| B · Approved supplier | Separate accounts, accepted and approved relationship, documented target, offer, unit conversion, inspection, ranking, reservation, dispatch, transit, receipt and restoration. | Passed |
| C · Rescue Ladder | Parallel critical search and a separate timed request with one-minute stages. Four distinct suppliers or internal organizations, earliest target expired. One peer loan was accepted and released. | Fixed and verified |
| D · Technical rejection | Incompatible, missing, unsupported unit, unsuitable condition, unknown identity, insufficient quantity and unconfirmed offers excluded. Alternative rejected, revised, approved and withdrawn. Obsolete versions refused. | Fixed and verified |
| E · Stock conflict | Two reservations against two units, simultaneous acceptance. One 200 and one 409. Exactly two held, negative adjustment blocked, cancellation released both. | Passed |
| F · Expiry | Short-lived confirmation and accepted reservation expired through the real worker. Held quantity returned to zero. A separate rejected inspection was resumed as a new revision. | Fixed and verified |
| G · Access | Distinct businesses and roles, cross-business reads, attachment permissions, CSRF, workspace mismatch, session revocation, team suspension, user and business administration. | Fixed and verified |
| H · Live sessions | Two Chrome contexts, bidirectional messages, offline recovery, supplier offer, acceptance, readiness, cancellation and release without manual refresh. | Fixed and verified |

## Feature verification matrix

Paths below use F for /app/factory, S for /app/supplier and A for /app/admin. All operations use /api/v1. The API generated 79 method/path entries across 69 paths. Each result applies to the stated scenario. No aggregate endpoint coverage percentage is inferred.

| Module and feature | Client route | Backend operation | Scenario | Initial issue | Change | Result | Remaining requirement |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Public navigation | /, /how-it-works, /for-factories, /for-suppliers, /about | GET public-content | Direct, refresh, first sign-in link, back/forward | Effect teardown | Void effect | Fixed and verified | Full keyboard and screen-reader pass |
| Content and pricing | /pricing, /privacy, /terms, /contact | GET public-content, POST contact | Guest render and isolated enquiry | No launch content assumed | Retain honest states | Passed | Publish real policies and pricing |
| Error screens | /404, /denied, /maintenance, /error | Client routes | Rendering at all widths and admin denial | Generic failure lacked retry | Add retry and development diagnostics | Passed | Forced rendering crash after fix not tested |
| Registration | /register | POST auth/register | Browser registration, duplicate email rejection | First navigation failed | Effect, confirmation validation | Fixed and verified | Live verification mail |
| Login | /login, /app | POST auth/login, GET users/me | Guest probe, wrong password, first login, reload, restart | 401 and transport errors conflated | Explicit states, credentials and invalidation | Fixed and verified | Hosted HTTPS cookie deployment |
| Account recovery | /forgot, /reset, /verify | auth/recovery, auth/redeem | Expiring single-use links, replay rejection, password reset and revocation | Transport unavailable in audit | Isolate proof retrieval and skip delivery | Passed | Real delivery and inbox links |
| Team | /invite, /app/team, /app/workspaces | invitations, memberships, businesses/:id/switch | Invite, resend, revoke, accept, role denial, switch, suspend | Potential stale workspace UI | Remount shell, surface failures | Passed | Every combination of roles |
| Business | /app/onboarding, /app/settings | businesses/current, businesses/documents, locations, users/preferences | Locations, verification, document access, time zone | Native storage path wrong | Writable private path | Fixed and verified | Real certifications |
| Factory dashboard | F/overview | reports, notifications | Verified tenant and fresh metrics, record-driven history | Worker updates stalled | Restored distribution | Passed | Independent reconciliation at scale |
| Machines | F/machines, F/machines/:id | machines, parts, archive | Create, edit, associate, read, archive and unrelated-party denial | None observed | Retained ownership checks | Passed | Large lists |
| Inventory | F and S inventory, inventory/:id | inventory, imports, adjust, archive | Valid and invalid rows, movements, search, sort, CSV download and allocation protection | Malformed extra CSV columns | Reject extra fields | Passed | Maximum-size import stress |
| Network | F and S network | network/invite, change, network/route | Approval, peer policy, discovery, geographic routing | Revocation gap | Current relationship checks | Fixed and verified | Live route provider |
| Breakdown reporting | F/breakdowns/new, F/breakdowns/:id/edit | POST breakdowns | Browser required fields, structured units, document upload, review/back, publish, API draft and revision | Missing required group checks | Form validation | Fixed and verified | Concurrent edits from two operators |
| Request list and details | F/breakdowns, F/breakdowns/:id | GET breakdowns, progress actions | Filtered export API, cancellation, manual escalation, stop, resume, close | Stale options after changes | Recheck current eligibility | Passed | Every filter combination |
| Comparison | F/breakdowns/:id/compare | rankings, offers/history | Eligibility gates, mixed currencies, unknown history, on-time before late | Stale stored ranking | Recheck live blockers | Fixed and verified | Benchmark scoring at scale |
| Approvals | F/approvals | assessments, approvals/:id/approve and reject | Review and reject, stale rule version, new approval | Rule version missing | Require rules ID and offer version | Fixed and verified | Domain review of configured tolerances |
| Supplier dashboard | S/overview, S/performance | reports?side=supplier | Browser rendering and supplier-only API reports | None observed | Retained actual metrics | Passed | Accounting reconciliation |
| Requests and offers | S/requests, S/requests/:id, S/offers | sourcing-targets, offers | Review, decline, browser submission from stock, API revision and withdrawal | Network permission drift | Live target and pickup checks | Fixed and verified | All attachment permutations |
| Reservations | F and S reservations | reservations, accept, reject, cancel | Buyer and supplier controls, expiry, concurrency and role denial | Repeat acceptance guard | State and identity checks | Fixed and verified | Sustained multi-worker load |
| Fulfillment | F and S fulfillment | fulfillments/:id/:action | Pickup, dispatch, handover, transit, receipt, inspection acceptance and failure | None observed | Retain explicit transitions | Passed | Every misdescription category |
| Restoration | F/restoration | restorations/:id/:action | Premature restart rejected, installation, test and restart recorded | None observed | Retain sequencing | Passed | Failed installation and failed test variants not individually exercised |
| Communication | /app/messages, /app/notifications | messages, conversations, notifications, events | Attachments, unread, individual and bulk reads, isolated access and live recovery | Broker incompatibility | Native worker changes | Fixed and verified | Every notification deep link |
| Support | /app/support, A/support | support, contact, admin/support | Create and resolve issue, enquiry, internal history | None observed | Retain scoped views | Passed | Every intermediate case state |
| Administration | A/overview, A/users, A/businesses | admin/users, admin/businesses | Session revocation, suspension, reactivation, document request and renewed verification | None observed | Preserve admin checks | Passed | Every administrative button in browser |
| Configuration | A/categories, A/routing, A/content | POST admin/categories, routing, content | Rule versions, delay changes, real published fixture FAQ | Stale approval | Version binding | Fixed and verified | Final policies and production content |
| Monitoring | A/requests, A/reservations, A/jobs, A/audit | GET admin/:section, POST admin/jobs/:id/retry | Monitoring views, requeue isolated failed cleanup, orphan removed | Jobs stalled | Compatible queue settings | Fixed and verified | Fault injection at every transaction boundary |
| External storage | Any attachment page | S3 adapter | No S3 bucket configured | Missing S3_BUCKET and AWS credentials or workload role | Retained private local storage | Blocked by external configuration | Authorized private S3 test |
| External geography | Network, settings | geocode, network/route, Leaflet | Missing adapter responses verified separately | GEOCODER_URL absent | Clear failure messages | Blocked by external configuration | Configure geocoder, optional token |
| Live providers | Authentication, geography, notifications | SMTP, router, map tiles | Settings present on native host | No authorized provider run | No live delivery or requests | Not verified | Authorized provider checks |
| Push | Settings and notifications | PUSH_WEBHOOK | Missing endpoint and secret | No relay configured | Retain unavailable state | Blocked by external configuration | PUSH_WEBHOOK, PUSH_SECRET and recipient mapping |
| Containers | Deployment | Docker Compose | Static review only | Docker command unavailable | Separate environment mode and npm ci | Not verified | Build and run on Docker host |

## Changed files and architecture

- backend/app/core.py, access.py, main.py and requirements.txt handle environment resolution, identity, CSRF, Redis and API initialization. The untracked backend/.env was repaired locally and is excluded from Git.
- backend/app/business.py, assets.py, engine.py, sourcing.py, recovery.py and operations.py contain the network, storage, validation, technical assessment and reservation fixes. No database migration was necessary.
- backend/app/workers.py and native.py implement the Windows worker setup, scheduling coordination, SMTP transport selection, worker health signals and supervisor.
- frontend/src/main.tsx, api/client.ts, ui.tsx and pages/Sourcing.tsx address rendering, session lifecycle, form validation, export errors and technical decisions. frontend/vite.config.js and tsconfig.json set the proxy, loopback behavior and Vite types. Standard CSS and the existing design were preserved.
- frontend/package.json and package-lock.json include Playwright Core for the installed Chrome browser. frontend/Dockerfile, docker-compose.yml, both .dockerignore files, .gitignore, .env.native.example and README.md cover packaging and startup.
- backend/audit_stack.py, audit_flow.py, audit_background.py, audit_identity.py, audit_more.py and frontend/browser-audit.mjs, live-audit.mjs, actions-audit.mjs, transaction-audit.mjs are the isolated regression harnesses.

## Reproduction and restart

From C:/Users/sumit/Desktop/sparelink after dependency setup, use the [native startup and Docker instructions](README.md). For a normal native restart with MySQL80 and Redis running and the old supervisor stopped, wait for any previous Beat heartbeat to expire. Use separate terminals.

```powershell
Set-Location C:\Users\sumit\Desktop\sparelink\backend
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m app.native
```

```powershell
Set-Location C:\Users\sumit\Desktop\sparelink\frontend
npm.cmd run dev
```

The following regression commands assume the project root, an installed Chrome browser, Windows MySQL Server 8.0 binaries and redis-server on PATH. Start the temporary harness in its own terminal and wait for “Isolated services ready”.

```powershell
.\backend\.venv\Scripts\python.exe -u backend\audit_stack.py
```

Use a second terminal for the following commands. Run the extra administrative checks after the browser runs because they revoke fixture sessions. Wait for each background command's result in the harness terminal before sending the next.

```powershell
.\backend\.venv\Scripts\python.exe -u backend\audit_flow.py
Push-Location frontend
node browser-audit.mjs --native
node browser-audit.mjs
node live-audit.mjs
node actions-audit.mjs
node transaction-audit.mjs
Pop-Location
Set-Content backend\.audit-identity verify
Set-Content backend\.audit-command background
# Wait for the identity result.
Set-Content backend\.audit-more more
Set-Content backend\.audit-command background
# Wait for cleanup verification.
Set-Content backend\.audit-command stop
```

## Residual risks

TypeScript, Vite production build, Python compilation, module import, pip check, npm dependency listing, Alembic comparison and git diff whitespace checks passed. There was no pre-existing lint or automated test script. The production JS chunk is about 1.1 MB before compression, about 332 KB gzip. Vite warned about its size. The installed TestClient emitted a future httpx deprecation warning. Windows Redis emits a RESP3 fallback warning from Kombu. The installed MySQL and Redis services listened on wildcard interfaces. Firewall reachability was not tested and system service bindings were left unchanged. Restrict access to trusted interfaces and prefer maintained infrastructure for deployment.

The exercise did not cover every possible button, failure, browser, visual alignment, time zone boundary, concurrency interleaving or permission permutation. It was not a penetration test, formal security certification, sustained load test, legal review or live-provider acceptance run.
