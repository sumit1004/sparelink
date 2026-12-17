# Demo verification · 17 December 2026

Local Windows, Python 3.13, MySQL 8.0, Memurai Developer 8.2.3 with Redis API 8.2.13, Celery 5.7, Node 24, React, Vite and installed Chromium through Playwright. All test mutations used disposable data. No public deployment, paid service or external delivery was used for these exercises.

## Reproduce

Build and start the local gateway as described in [setup](DEMO_SETUP.md). Run each command from the project root. The normal API is read only in the demo checks. When a disposable normal stack with .audit-routes is also running, the API test additionally tries a real non-demo session against the sandbox.

```powershell
Set-Location backend
.\.venv\Scripts\python.exe demo_checks.py
Set-Location ../frontend
node demo-audit.mjs
node demo-scenarios.mjs
node demo-identity.mjs
node demo-isolation.mjs
```

Stop the gateway before running `./.venv/Scripts/python.exe demo_lifecycle.py` from the backend directory. That test owns port 13387 and launches a disposable gateway with a ten-second idle interval and one slot. Restart normally afterwards.

| Check | Result and evidence |
| --- | --- |
| Fresh Chromium context | Entered from the normal public site. Visited factory machines and inventory. Submitted the prepared incident, offered a documented replacement, reviewed evidence, approved, reserved, accepted, dispatched, received, inspected, installed, tested, restored and closed. The resulting reservation was fulfilled. The report opened under a factory administrator. |
| Session navigation | Switched through all twelve seeded identities, including the two verification states. Visited admin business review and audit, used the guide and checked all ten stops. Reset restored the initial case list. Exit returned to normal login and registration. |
| Messaging | A browser message saved, then an independent HTTP client wrote a second message. The open browser showed it without navigation through SSE. |
| Other guided cases | The internal transfer, approved vendor, peer loan and timed dealer fallback all reached closure. The vendor was recorded expired before the dealer offer. Local fallback was observed after about 61.5 to 81 seconds. |
| Competing stock | First acceptance succeeded. The competing acceptance returned 409. After releasing the first, the second hold succeeded. A second evaluator still had both original pending holds. |
| Isolation | Two independent cookie jars provisioned simultaneously. A second admin could not read the new breakdown, evidence or messages. An unrelated owner CSRF value failed switch and reset. Mixed owner and login cookies, stale identity, invalid role, bad origin and missing valid CSRF were rejected. A maintenance user could not reserve. |
| Two independent Chrome contexts | Both cold sandboxes reached the hub in 19.84 seconds total. Host-only HttpOnly cookies were distinct. Judge B could not fetch Judge A's case or reuse A's reset token. B switched to admin, could not see the new case and exited. A stayed signed in as maintenance with the case intact. |
| Token separation | The native API rejected a real demo login value supplied under its normal cookie name. The demo rejected an isolated normal-stack session. No operational user session was exported. |
| Delivery and storage | Synthetic invitations, push previews, verification, onboarding and recovery stayed in the evaluator inbox. Non-example recipients and invalid PDF content were rejected. A valid linked fixture was readable only in its own sandbox. |
| Identity browser journey | All eight draft steps, reload, PDF upload, one logical confirmation, platform approval, synthetic registration, verification and recovery links, and login with the replacement password passed in Chrome. |
| Cleanup | Concurrent resets returned one success and one rejection. The other judge stayed active. Expiry removed the generated directory and schema, stopped both child processes and rejected the former owner. Startup without required settings failed closed. Capacity and per-IP start limits returned 503 and 429. |

## Observed timings

See [raw browser timings](journey-metrics.json). Times include Chromium automation waits, navigation and render settling. The script waits 350 ms for stable UI after actions. This is one workstation run, with no network round trip to a public host.

| Operation | Measured |
| --- | --- |
| Public click to demo entry | 0.92 s |
| Cold allocation to hub | 6.49 s |
| First dashboard including settle | 0.43 s |
| Identity switches | 0.46–0.62 s |
| Assisted action including settle | 0.57–1.27 s |
| Guided incident to reports, scripted | 17.41 s |
| Reset to fresh hub | 6.48 s |
| Full Chromium script | 64.27 s |
| Two concurrent cold allocations, wall time | 15.20 s and 16.99 s on two runs |
| Seed schema directory, files only | 5,980,160 bytes |

A [second complete judge run](journey-concurrent.json) overlapped other test workloads. Entry took 1.04 s, cold provisioning 17.87 s, dashboard 0.59 s, workflow 28.23 s, reset 23.11 s and the full scripted journey 125.76 s. This run also recorded zero page, network or console errors. Provisioning and reset speed under load are the main usability limitations. Allow time for a cold start before presenting.

The scripted session is faster than a person reading and deciding. The database sample excludes shared engine, logs, OS overhead and broker memory. These results do not establish public capacity. The gateway allows three local sessions by default.

## Browser evidence and limits

[Landing](screenshots/landing.png) · [Entry](screenshots/entry.png) · [Hub](screenshots/hub.png) · [Roles](screenshots/roles.png) · [Factory](screenshots/factory.png) · [Supplier](screenshots/supplier.png) · [Dealer](screenshots/dealer.png) · [Admin](screenshots/admin.png) · [Audit](screenshots/audit.png) · [Ladder](screenshots/ladder.png) · [Assessment](screenshots/technical.png) · [Hold](screenshots/reservation.png) · [Fulfillment](screenshots/fulfillment.png) · [Restoration](screenshots/restoration.png) · [Reports](screenshots/reports.png) · [Messaging](screenshots/messages.png) · [Inbox](screenshots/inbox.png) · [Toolbar](screenshots/toolbar.png) · [Mobile hub](screenshots/mobile-hub.png) · [Mobile case](screenshots/mobile.png)

Landing, entry and hub passed horizontal bounds at 320, 360, 390, 768, 1024, 1280, 1440 and 1920 pixels. The mobile exercise repeated the bearing path through technical approval and switched to the dealer. The recorded judge run had no console, HTTP or page errors. A narrow table title now wraps above its explanatory copy. The guide uses labeled controls, native buttons, focusable step headings, visible focus and a minimize control. The full interaction was tested in Chromium. Screen reader certification, real touch devices, other engines, sustained abuse, host crash drills and a public HTTPS deployment remain unverified.

Corrections during testing included using policy order for the ladder, releasing SSE slots on disconnect, delaying workspace remount until role navigation completes and starting the onboarding draft at step one. A repeat of the timeout scenario originally waited for a dealer switch even when the dealer workspace had already opened. The corrected script checks the live supplier expiry, local request and available action in either state. The repeated run completed all four paths. The regular UI has separate [regression evidence](PRODUCTION_REGRESSION_REPORT.md).
