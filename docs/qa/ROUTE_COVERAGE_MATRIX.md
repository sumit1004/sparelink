# SpareLink Route and Feature Coverage Matrix

**Audit Date:** 2026-12-17  
**Application Root:** `C:\Users\sumit\Desktop\sparelink`  
**Verified API Surface:** `71` OpenAPI paths (`81` HTTP operations from `app.openapi()`; mapped individually in `API_COVERAGE_MATRIX.md`)  
**Verified Browser Surface:** `66` unique frontend route patterns (`16` Public/Error, `6` Auth, `8` Workspace, `15` Factory, `10` Supplier/Dealer, `11` Admin) exercised in headless Chromium via Playwright (`88` authenticated route views × `5` widths = `440` checks in `browser-audit.mjs`, plus `11` viewports `320px`–`1920px` in `qa-responsive-visual.mjs`).

---

## 1. Public Routes

| # | Route | Required Role / State | Expected Functionality | Associated API Endpoints | Final Status | Evidence |
|---|---|---|---|---|---|---|
| 1 | `/` | Public / Guest | Marketing landing page, Rescue Ladder overview, CTAs to Register/Login | `GET /api/v1/auth/session` | Passed | `qa-public-auth.mjs`, `screenshots/public-home.png`, `screenshots/mobile-home.png` |
| 2 | `/how-it-works` | Public / Guest | Rescue Ladder workflow walkthrough | `GET /api/v1/auth/session` | Passed | `qa-public-auth.mjs` |
| 3 | `/for-factories` | Public / Guest | Factory maintenance & procurement overview | `GET /api/v1/auth/session` | Passed | `qa-public-auth.mjs` |
| 4 | `/for-buyers` | Public / Guest | Factory buyer value proposition and escalation summary | `GET /api/v1/auth/session` | Passed | `qa-public-auth.mjs`, `qa-responsive-visual.mjs` |
| 5 | `/for-suppliers` | Public / Guest | Supplier, dealer, and repair partner workflow overview | `GET /api/v1/auth/session` | Passed | `qa-public-auth.mjs` |
| 6 | `/pricing` | Public / Guest | Dynamic published pricing content | `GET /api/v1/public-content` | Passed | `qa-public-auth.mjs`, `qa-full-e2e.mjs` (Admin creates pricing -> visible on `/pricing`) |
| 7 | `/faq` | Public / Guest | Dynamic published + core FAQ accordion content | `GET /api/v1/public-content` | Passed | `qa-public-auth.mjs` |
| 8 | `/about` | Public / Guest | Platform background and scope | `GET /api/v1/auth/session` | Passed | `qa-public-auth.mjs` |
| 9 | `/contact` | Public / Guest | Public inquiry form (validation + persistent submission) | `POST /api/v1/contact` | Passed | `qa-public-auth.mjs` |
| 10 | `/security` | Public / Guest | Security and data-isolation disclosures | `GET /api/v1/auth/session` | Passed | `qa-public-auth.mjs`, `qa-responsive-visual.mjs` |
| 11 | `/terms` | Public / Guest | Terms of service page | `GET /api/v1/auth/session` | Passed | `qa-public-auth.mjs` |
| 12 | `/privacy` | Public / Guest | Privacy policy page | `GET /api/v1/auth/session` | Passed | `qa-public-auth.mjs` |
| 13–16 | `/denied`, `/error`, `/maintenance`, `/404` & `*` | Public / Guest | Graceful status & unknown fallback routes with home action | `GET /api/v1/auth/session` | Passed | `qa-public-auth.mjs` |

---

## 2. Authentication & Identity Routes

| # | Route | Required Role / State | Expected Functionality | Associated API Endpoints | Final Status | Evidence |
|---|---|---|---|---|---|---|
| 13 | `/login` | Guest (redirects if active session) | Credential login, Remember option, invalid credential rejection (`401`), guest protection on `/app/*` | `POST /api/v1/auth/login`, `GET /api/v1/auth/session`, `GET /api/v1/users/me` | Passed | `qa-public-auth.mjs`, `browser-audit.mjs`, `screenshots/auth-login.png` |
| 14 | `/register` | Guest | Business registration (`factory`, `supplier`, `both`, `dealer`), duplicate rejection (`409`), consent enforcement | `POST /api/v1/auth/register` | Passed | `qa-public-auth.mjs`, `onboarding-audit.mjs`, `qa-full-e2e.mjs` |
| 15 | `/forgot` | Guest | Password recovery request and verification resend | `POST /api/v1/auth/recovery` | Passed | `qa-public-auth.mjs`, `audit_identity.py` |
| 16 | `/reset` | Guest + reset token | Invalid token error (`422`), valid token password reset | `POST /api/v1/auth/redeem/reset` | Passed | `qa-public-auth.mjs`, `audit_identity.py` |
| 17 | `/verify` | Guest + verification token | Invalid token error handling, email verification redemption | `POST /api/v1/auth/redeem/verify` | Passed | `qa-public-auth.mjs`, `audit_identity.py` |
| 18 | `/invite` | Authenticated / Guest + invitation token | Invitation acceptance / invited staff registration | `POST /api/v1/invitations/accept`, `POST /api/v1/auth/register` | Passed | `qa-public-auth.mjs`, `audit_identity.py`, `audit_more.py` |

---

## 3. Workspace & Onboarding Routes (`/app`)

| # | Route | Required Role / State | Expected Functionality | Associated API Endpoints | Final Status | Evidence |
|---|---|---|---|---|---|---|
| 19 | `/app` | Authenticated | Redirects based on workspace (`admin` -> `/app/admin/overview`, unverified -> `/app/onboarding`, verified -> role dashboard) | `GET /api/v1/users/me` | Passed | `qa-full-e2e.mjs`, `onboarding-audit.mjs` |
| 20 | `/app/workspaces` | Authenticated | Switch between memberships / organizations | `POST /api/v1/businesses/{id}/switch` | Passed | `qa-roles-workflows.mjs`, `audit_identity.py` |
| 21 | `/app/onboarding` | Authenticated (`factory_admin` / `supplier_admin` / unverified biz) | 8-step wizard (Identity, Contact, Locations, Participation, Industry, Documents, Preferences, Verification), Save, Save & Continue, Back, locking, refresh persistence, single idempotent email on final submit | `GET/POST /api/v1/businesses/current`, `GET/POST /api/v1/locations`, `POST /api/v1/locations/{id}/archive`, `POST /api/v1/businesses/documents`, `POST /api/v1/users/preferences` | Passed | `onboarding-audit.mjs`, `qa-full-e2e.mjs`, `audit_more.py` |
| 22 | `/app/messages` | Authenticated (`verified` biz member) | Conversation sidebar, message thread, real-time SSE/WS updates, unread badge & read receipts | `GET /api/v1/conversations`, `GET/POST /api/v1/messages/{id}`, `POST /api/v1/messages/{id}/read`, `GET /api/v1/events` | Passed | `qa-full-e2e.mjs`, `live-audit.mjs`, `screenshots/messages-verified.png` |
| 23 | `/app/notifications` | Authenticated (biz member) | Notification feed, mark read & mark all read | `GET /api/v1/notifications`, `POST /api/v1/notifications/{id}/read` | Passed | `qa-full-e2e.mjs` |
| 24 | `/app/team` | Authenticated (`manage` permission) | Invite staff (`maintenance`, `procurement`, `technical`, `inventory`, `supplier_staff`), toggle/revoke memberships & invitations | `GET /api/v1/memberships`, `POST /api/v1/memberships/{id}`, `POST /api/v1/invitations`, `POST /api/v1/invitations/{id}/{action}` | Passed | `qa-roles-workflows.mjs`, `audit_more.py` |
| 25 | `/app/settings` | Authenticated (biz member) | Business profile settings (for `manage`), notification email/push preferences, account revocation; completely distinct from `/app/messages` | `GET/POST /api/v1/businesses/current`, `POST /api/v1/users/preferences`, `POST /api/v1/users/revoke`, `GET/POST /api/v1/locations` | Passed | `qa-full-e2e.mjs`, `screenshots/settings-verified.png` |
| 26 | `/app/support` | Authenticated (non-admin biz) | Open support case, inspect admin resolution notes | `GET/POST /api/v1/support` | Passed | `qa-full-e2e.mjs` |

---

## 4. Factory Portal Routes (`/app/factory/*`)

| # | Route | Required Role / State | Expected Functionality | Associated API Endpoints | Final Status | Evidence |
|---|---|---|---|---|---|---|
| 27 | `/app/factory/overview` | `verified` factory/both | Metrics cards, breakdowns-by-month chart, quick links | `GET /api/v1/reports?side=factory`, `GET /api/v1/breakdowns` | Passed | `qa-full-e2e.mjs`, `browser-audit.mjs`, `screenshots/factory-overview.png` |
| 28 | `/app/factory/breakdowns` | `verified` factory/both | Filterable paginated breakdown list, CSV export | `GET /api/v1/breakdowns` | Passed | `actions-audit.mjs`, `browser-audit.mjs`, `screenshots/factory-breakdowns.png` |
| 29 | `/app/factory/breakdowns/new` | `buy` / `maintain` (`verified`) | 4-step breakdown wizard (Breakdown, Part, Sourcing, Review), validation, Back, Submit | `POST /api/v1/breakdowns`, `GET /api/v1/locations`, `GET /api/v1/machines`, `GET /api/v1/categories`, `POST /api/v1/evidence` | Passed | `actions-audit.mjs`, `qa-full-e2e.mjs`, `audit_flow.py` |
| 30 | `/app/factory/breakdowns/:id` | `verified` factory/both | Breakdown summary, Rescue Ladder status, attachments, escalation (`Resume` / `Expand` / `Escalate`), `Cancel`, `Close` | `GET /api/v1/breakdowns/{id}`, `POST /api/v1/breakdowns/{id}/{action}` | Passed | `qa-full-e2e.mjs`, `qa-roles-workflows.mjs`, `screenshots/breakdown-closed.png` |
| 31 | `/app/factory/breakdowns/:id/compare` | `verified` factory/both | Ranked offers comparison, scoring breakdown, Reserve flow | `GET /api/v1/rankings/{id}`, `POST /api/v1/reservations` | Passed | `actions-audit.mjs`, `qa-roles-workflows.mjs`, `transaction-audit.mjs` |
| 32 | `/app/factory/machines` | `verified` factory/both | Machine list + Create machine modal + pagination | `GET/POST /api/v1/machines` | Passed | `qa-full-e2e.mjs`, `actions-audit.mjs` |
| 33 | `/app/factory/machines/:id` | `verified` factory/both | Machine detail, breakdown history, associate spare parts, archive | `GET /api/v1/machines/{id}`, `POST /api/v1/parts`, `POST /api/v1/{kind}/{id}/archive` | Passed | `qa-full-e2e.mjs` |
| 34 | `/app/factory/inventory` | `verified` factory/both | Inventory table, create stock, CSV batch import, export, archive | `GET/POST /api/v1/inventory`, `POST /api/v1/inventory/imports` | Passed | `qa-full-e2e.mjs`, `actions-audit.mjs` |
| 35 | `/app/factory/inventory/:id` | `verified` factory/both | Inventory detail, quantity adjustment / cycle count confirmation | `GET /api/v1/inventory/{id}`, `POST /api/v1/inventory/{id}/adjust` | Passed | `qa-full-e2e.mjs` |
| 36 | `/app/factory/network` | `network` / `factory_admin` (`verified`) | Tabs (`approved`, `peer`, `discover`), search filter, map/list toggle, invite/status transitions | `GET /api/v1/network`, `POST /api/v1/network/{id}/invite`, `POST /api/v1/network/{id}/change/{action}` | Passed | `qa-full-e2e.mjs`, `browser-audit.mjs`, `screenshots/factory-network.png` |
| 37 | `/app/factory/reservations` | `verified` factory/both | Factory reservation tracking and cancellation | `GET /api/v1/reservations`, `POST /api/v1/reservations/{id}/{action}` | Passed | `transaction-audit.mjs`, `browser-audit.mjs` |
| 38 | `/app/factory/fulfillment` | `verified` factory/both | Factory fulfillment steps (`Collection arranged` -> `Received` -> `Inspection pending` -> `Accepted` / `Inspection failed`) | `GET /api/v1/fulfillments`, `POST /api/v1/fulfillments/{id}/{action}` | Passed | `qa-roles-workflows.mjs`, `audit_flow.py` |
| 39 | `/app/factory/approvals` | `buy` / `review` (`verified`) | Technical assessment table with pagination (`Assess`, `Approve` / `Reject` alternatives) | `GET /api/v1/assessments`, `POST /api/v1/approvals/{id}/{action}` | Passed | `qa-roles-workflows.mjs`, `audit_flow.py` |
| 40 | `/app/factory/restoration` | `verified` factory/both | Restoration lifecycle (`Installed` -> `Test passed` / `Test failed` -> `Restored`) | `GET /api/v1/restorations`, `POST /api/v1/restorations/{id}/{action}` | Passed | `qa-roles-workflows.mjs`, `audit_flow.py` |
| 41 | `/app/factory/reports` | `report` (`verified`) | Date/severity filtering, Recharts visualizations, CSV export | `GET /api/v1/reports?side=factory` | Passed | `qa-full-e2e.mjs`, `browser-audit.mjs` |

---

## 5. Supplier / Dealer Portal Routes (`/app/supplier/*`)

| # | Route | Required Role / State | Expected Functionality | Associated API Endpoints | Final Status | Evidence |
|---|---|---|---|---|---|---|
| 42 | `/app/supplier/overview` | `verified` supplier/dealer/both | Supplier KPI cards, response chart, active requests | `GET /api/v1/reports?side=supplier` | Passed | `qa-full-e2e.mjs`, `browser-audit.mjs`, `screenshots/supplier-overview.png` |
| 43 | `/app/supplier/requests` | `sell` (`verified`) | Incoming sourcing targets queue + filter | `GET /api/v1/sourcing-targets` | Passed | `qa-full-e2e.mjs`, `browser-audit.mjs` |
| 44 | `/app/supplier/requests/:id` | `sell` (`verified`) | Inspect target requirements, submit offer with PDF proof, decline / mark unavailable | `POST /api/v1/sourcing-targets/{id}/{action}`, `POST /api/v1/offers`, `POST /api/v1/evidence` | Passed | `qa-roles-workflows.mjs`, `transaction-audit.mjs` |
| 45 | `/app/supplier/offers` | `sell` (`verified`) | Submitted offers list, withdraw, mark unavailable, version history | `GET /api/v1/offers`, `GET /api/v1/offers/{id}/history`, `POST /api/v1/offers/{id}/{action}` | Passed | `qa-full-e2e.mjs`, `audit_flow.py` |
| 46 | `/app/supplier/inventory` | `stock` (`verified`) | Supplier catalog stock list + CSV import | `GET/POST /api/v1/inventory`, `POST /api/v1/inventory/imports` | Passed | `qa-full-e2e.mjs`, `browser-audit.mjs` |
| 47 | `/app/supplier/inventory/:id` | `stock` (`verified`) | Stock adjustment / cycle count confirmation | `GET /api/v1/inventory/{id}`, `POST /api/v1/inventory/{id}/adjust` | Passed | `browser-audit.mjs`, `qa-full-e2e.mjs` |
| 48 | `/app/supplier/network` | `network` (`verified`) | Buyer relationship status, accept/decline network invites | `GET /api/v1/network`, `POST /api/v1/network/{id}/change/{action}` | Passed | `qa-full-e2e.mjs`, `browser-audit.mjs` |
| 49 | `/app/supplier/reservations` | `verified` supplier/dealer/both | Accept / decline reservations | `GET /api/v1/reservations`, `POST /api/v1/reservations/{id}/{action}` | Passed | `qa-roles-workflows.mjs`, `transaction-audit.mjs` |
| 50 | `/app/supplier/fulfillment` | `verified` supplier/dealer/both | Mark `Ready` and `Handed over` | `GET /api/v1/fulfillments`, `POST /api/v1/fulfillments/{id}/{action}` | Passed | `qa-roles-workflows.mjs` |
| 51 | `/app/supplier/performance` | `report` (`verified`) | Fulfillment reliability & response-time charts and metrics | `GET /api/v1/reports?side=supplier` | Passed | `qa-full-e2e.mjs`, `browser-audit.mjs` |

---

## 6. Platform Administration Routes (`/app/admin/*`)

| # | Route | Required Role / State | Expected Functionality | Associated API Endpoints | Final Status | Evidence |
|---|---|---|---|---|---|---|
| 52 | `/app/admin/overview` | Platform `admin` | Platform metrics & administrative activity stream | `GET /api/v1/admin/overview` | Passed | `qa-full-e2e.mjs`, `browser-audit.mjs`, `screenshots/admin-overview.png` |
| 53 | `/app/admin/businesses` | Platform `admin` | Inspect onboarding profiles/docs, Verify / Reject / Suspend businesses | `GET /api/v1/admin/businesses`, `POST /api/v1/admin/businesses/{id}/{action}` | Passed | `qa-full-e2e.mjs`, `audit_more.py` |
| 54 | `/app/admin/users` | Platform `admin` | Inspect users, Suspend / Unsuspend / Verify users | `GET /api/v1/admin/users`, `POST /api/v1/admin/users/{id}/{action}` | Passed | `qa-full-e2e.mjs`, `audit_more.py`, `browser-audit.mjs` |
| 55 | `/app/admin/categories` | Platform `admin` | Create/update category schemas and technical attribute definitions | `GET /api/v1/admin/categories`, `POST /api/v1/admin/categories` | Passed | `qa-full-e2e.mjs`, `browser-audit.mjs` |
| 56 | `/app/admin/routing` | Platform `admin` | Configure & publish Rescue Ladder pool delays/rules & version history | `GET /api/v1/admin/routing`, `POST /api/v1/admin/routing` | Passed | `qa-full-e2e.mjs`, `audit_flow.py` |
| 57 | `/app/admin/requests` | Platform `admin` | Platform-wide breakdown requests overview | `GET /api/v1/admin/requests` | Passed | `qa-full-e2e.mjs`, `browser-audit.mjs` |
| 58 | `/app/admin/reservations` | Platform `admin` | Platform-wide reservation oversight | `GET /api/v1/admin/reservations` | Passed | `qa-full-e2e.mjs`, `browser-audit.mjs` |
| 59 | `/app/admin/jobs` | Platform `admin` | Inspect Celery / outbox background jobs, manually retry failed jobs | `GET /api/v1/admin/jobs`, `POST /api/v1/admin/jobs/{id}/retry` | Passed | `qa-full-e2e.mjs`, `audit_more.py` |
| 60 | `/app/admin/support` | Platform `admin` | Assign & resolve workspace support cases | `GET /api/v1/admin/support`, `POST /api/v1/admin/support/{id}` | Passed | `qa-full-e2e.mjs` |
| 61 | `/app/admin/content` | Platform `admin` | Create & publish dynamic public Pricing/FAQ content | `GET /api/v1/admin/content`, `POST /api/v1/admin/content` | Passed | `qa-full-e2e.mjs` |
| 62 | `/app/admin/audit` | Platform `admin` | Filterable cross-tenant audit log | `GET /api/v1/admin/audit` | Passed | `qa-full-e2e.mjs`, `browser-audit.mjs` |
