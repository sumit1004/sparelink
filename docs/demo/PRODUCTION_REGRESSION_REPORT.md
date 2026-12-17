# Normal application regression · 17 December 2026

## Checkpoint and scope

The working tree was clean at ff3632d before demo work. The previous UI report recorded 62 route patterns and the prior QA brief referred to 80 operations. The current normal router has 81 decorated GET/POST operations. The browser harness covers the shared catch-all router, public pages, auth, onboarding, details, admin and both portals. The existing four participation types are factory, supplier, dealer and both. Seven staff role definitions supply permissions independently of the platform administrator flag.

The pre-change native public baseline passed 38 views and 190 layout checks. The enabled-link native rerun also passed 38 views and 190 checks. Authenticated mutation tests used the disposable audit MySQL on 13386, broker on 16386 and API on 18008. Their UI uses 127.0.0.1:15173, which does not match the configured marketing origin. Real users and their mail, files and jobs were excluded.

## Commands

From the project root in PowerShell, with dependencies installed as described in README, run one audit stack at a time.

```powershell
Set-Location frontend
npm.cmd run typecheck
npm.cmd run build
npm.cmd audit
node browser-audit.mjs --native
Set-Location ../backend
.\.venv\Scripts\python.exe -m compileall -q app migrations demo_server.py demo_instance.py demo_checks.py demo_lifecycle.py audit_browser.py audit_stack.py
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe test_delivery.py
.\.venv\Scripts\python.exe -m alembic check
.\.venv\Scripts\python.exe -u audit_stack.py --background-check --regression
.\.venv\Scripts\python.exe -u audit_stack.py --browser-check
```

The background command migrates a fresh instance, checks schema parity, runs audit_flow.py and audit_background.py, then runs audit_more.extra and audit_identity.py in separate processes followed by the normal browser scripts. The browser command is a faster isolated rerun with audit_flow fixtures. The tests intentionally exercise failed SMTP and missing providers without sending any real mail. The application test client emitted a deprecation warning about its HTTP transport.

## Results

* Python compilation, dependency consistency, five delivery tests, Alembic schema comparison, TypeScript and Vite build passed. npm audit found zero reported vulnerabilities. The built main JS was 433.92 kB, 140.26 kB gzip. The previous UI report recorded 139.82 kB gzip. The lazy demo chunk was 7.91 kB gzip.
* The isolated background run completed 383 API assertions including timed escalation, concurrent holds returning one 200 and one 409, inspection rejection, expiry and stock release. The snapshot showed 84 completed assessments, one expiration, zero unpublished events, queue depth zero and two active task heartbeats. The extra tests passed draft persistence, one logical onboarding confirmation, invitation and permission changes, retry and orphan cleanup. The identity tests passed verification, reset, invitation, workspace change, suspension, revocation and expiry.
* A read-only native check returned HTTP 200 on the public site and healthy MySQL and Redis. Memurai reported API 8.2.13 on 6380. Outbox and schedule heartbeat TTLs were 44 and 64 seconds. Previously recovered identity jobs 5 and 6 remained done at attempt 6 with no unpublished events. No additional live identity messages were sent during demo QA.
* The repository had no CI workflow, configured secret scanner or ESLint command. A local pattern scan covered tracked and nonignored files for common private keys, service tokens and literal long environment credentials. It found no matches. Local .env files were excluded. This is a limited heuristic check. The environment had no dedicated Python vulnerability scanner.

## Browser matrix

**All nine existing scripts passed together** on the final isolated compiled run. The overlapping backend flow completed 378 API assertions. See [selected console output](normal-results.txt).

| Existing script | Scope |
| --- | --- |
| qa-public-auth.mjs | Public pages, registration, login, logout, failed link and provider handling, browser storage |
| onboarding-audit.mjs | Eight steps, validation, navigation, reload, submission and verification gates |
| qa-full-e2e.mjs | Factory, supplier, dual business, dealer, admin, RBAC and responsive checks |
| qa-roles-workflows.mjs | Staff permissions and cross-organization alternative review through closure |
| browser-audit.mjs | 88 authenticated views at five widths, 440 checks with zero failures |
| qa-responsive-visual.mjs | Eleven widths, keyboard, dialog, drawer and form checks |
| actions-audit.mjs | Report wizard, evidence, compare, cancel, sort, export and permission enforcement |
| live-audit.mjs | Message streaming, reconnection, persisted state, logout and onboarding |
| transaction-audit.mjs | Cross-session offer updates, reservation, cancellation and stock release |

## Failures investigated

An early logout could race loading queries. The client now closes the active stream and cancels queries before logout. Onboarding and settings treat canceled, still-pending queries as loading. The original auth script passed on retest.

The disposable Vite development process exited on Windows with code 3221226505 during repeated proxy sessions. The new automated audit modes serve the compiled SPA directly alongside the same FastAPI routes, without a second Vite development proxy. The regular native development command remains unchanged. Overlapping fixture creation and parallel browser runs also exhausted shared loopback request windows. The runner now checks the isolated Redis counters and waits for a fresh minute when needed. No application throttle, permission or test assertion was relaxed. Windows logged occasional client connection resets during browser navigation. The public native smoke passed. Extended authenticated development-proxy stability is unverified.

## Changes by area

* backend/demo_server.py, demo_instance.py, demo_checks.py and demo_lifecycle.py provide the owner control plane, per-user runtime, seed, integration and lifecycle checks.
* backend/app/core.py, access.py, business.py, workers.py and delivery.py enforce isolated configuration and synthetic adapters. There is no new production authentication endpoint or schema change.
* backend/audit_stack.py and audit_browser.py add repeatable browser and backend execution.
* frontend/src/main.tsx, demoConfig.ts, pages/Public.tsx and pages/Workspace.tsx integrate entry, session cleanup and pending-state fixes. pages/Demo.tsx, pages/demo.css, pages/scenarios.ts and public/sample-bearing.pdf provide the sandbox UI, workflow and sample evidence.
* frontend/demo-audit.mjs, demo-scenarios.mjs, demo-isolation.mjs and demo-identity.mjs exercise real Chromium. README, .env.demo.example, .gitignore, .gitattributes and docs/demo contain setup, handling rules and test evidence. Local runtime settings are excluded from Git.
