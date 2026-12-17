# SpareLink API Coverage & QA Reconciliation Matrix

**Audit Date:** 2026-12-17  
**OpenAPI Discovery Source:** `app.openapi()['paths']` -> **71 unique API paths / 81 HTTP operations** (expanded from `70` / `80` by adding `GET /api/v1/health`).

---

## 1. QA Count Reconciliation (Section 9 Audit Closure)

Earlier reports (`QA_SUMMARY.md`, `ROUTE_COVERAGE_MATRIX.md`, `browser-audit.mjs`) summarized overlapping metrics using slightly different grouping rules. They reconcile strictly as follows:

1. **12 Public Routes vs. 14–17 Public Browser Cases (`qa-public-auth.mjs`):**
   - Original `Public.tsx` omitted dedicated content arrays for `/for-buyers`, `/faq`, and `/security`, so `12` unique routes were listed in `ROUTE_COVERAGE_MATRIX.md` while `qa-public-auth.mjs` probed `14` public/error URLs (`/for-factories`, `/denied`, `/error`, `/maintenance`, unknown fallback).
   - After the UI redesign implemented dedicated sections for `/for-buyers`, `/faq`, and `/security`, `Public.tsx` serves **16 distinct public/error route patterns** (`/` plus 11 informational/legal/contact pages plus 4 status/fallback views `/denied`, `/error`, `/maintenance`, `/404` & `*`), and `qa-public-auth.mjs` explicitly exercises **17** public/error URL visits + `6` auth routes.
2. **62–66 Unique Route Patterns vs. 88 Views vs. 440 Responsive Checks:**
   - **Unique Frontend Route Patterns (`66` total):** `16` public/error + `6` auth (`/login`, `/register`, `/forgot`, `/reset`, `/verify`, `/invite`) + `8` workspace (`/app`, `/app/workspaces`, `/app/onboarding`, `/app/messages`, `/app/notifications`, `/app/team`, `/app/settings`, `/app/support`) + `15` factory + `10` supplier/dealer + `11` admin.
   - **Authenticated Route Views (`88` views in `browser-audit.mjs`):** `browser-audit.mjs` visits `44` authenticated URLs (`23` factory/workspace paths + `10` supplier paths + `11` admin paths), each twice (`initial load` + `browser reload`) = **`88` distinct page views**.
   - **Responsive Assertions (`440` checks in `browser-audit.mjs`):** Each of the `88` route views is checked across `5` viewports (`360`, `768`, `1024`, `1440`, `1920`) for zero horizontal overflow / broken renders (`88 × 5 = 440`), distinct from independent functional workflows. Separately, `qa-responsive-visual.mjs` verifies **`11` breakpoints** (`320`, `360`, `375`, `390`, `414`, `768`, `820`, `1024`, `1280`, `1440`, `1920`).
3. **Discovered vs. Exercised vs. Assertion-Verified OpenAPI Operations:**
   - All **81** OpenAPI operations are enumerated individually in Section 2 below and mapped to the exact automated test(s) that invoke them and assert their HTTP status and payload invariants.

---

## 2. Endpoint-Level Coverage Matrix (`81 / 81` Operations)

| # | Method | Path | Test Suite / Assertion Coverage | Status |
|---|---|---|---|---|
| 1 | `POST` | `/api/v1/admin/businesses/{id}/{action}` | `audit_flow.py`, `audit_more.py`, `qa-full-e2e.mjs` (verify/reject/suspend) | Verified |
| 2 | `POST` | `/api/v1/admin/categories` | `audit_flow.py`, `qa-full-e2e.mjs` | Verified |
| 3 | `POST` | `/api/v1/admin/content` | `audit_flow.py`, `qa-full-e2e.mjs` | Verified |
| 4 | `POST` | `/api/v1/admin/jobs/{id}/retry` | `audit_more.py`, `qa-full-e2e.mjs` | Verified |
| 5 | `POST` | `/api/v1/admin/routing` | `audit_flow.py`, `qa-full-e2e.mjs` | Verified |
| 6 | `POST` | `/api/v1/admin/support/{id}` | `audit_flow.py`, `qa-full-e2e.mjs` | Verified |
| 7 | `POST` | `/api/v1/admin/users/{id}/{action}` | `audit_identity.py`, `audit_more.py`, `qa-full-e2e.mjs` | Verified |
| 8 | `GET` | `/api/v1/admin/{section}` | `audit_flow.py`, `audit_more.py`, `browser-audit.mjs` (11 sections), `security_audit.py` (`403` RBAC) | Verified |
| 9 | `POST` | `/api/v1/approvals/{id}/{action}` | `audit_flow.py`, `qa-roles-workflows.mjs`, `security_audit.py` (`403` tenant check) | Verified |
| 10 | `GET` | `/api/v1/assessments` | `audit_flow.py`, `qa-roles-workflows.mjs`, `bench_api.py`, `load_test.py` | Verified |
| 11 | `POST` | `/api/v1/auth/login` | `audit_flow.py`, `audit_identity.py`, `qa-public-auth.mjs` (`401` + `200`), `load_test.py` | Verified |
| 12 | `POST` | `/api/v1/auth/logout` | `audit_identity.py`, `live-audit.mjs`, `onboarding-audit.mjs` | Verified |
| 13 | `POST` | `/api/v1/auth/recovery` | `audit_identity.py`, `qa-public-auth.mjs`, `resilience_test.py` | Verified |
| 14 | `POST` | `/api/v1/auth/redeem/{purpose}` | `audit_identity.py`, `qa-public-auth.mjs` (`422` invalid + valid), `resilience_test.py` | Verified |
| 15 | `POST` | `/api/v1/auth/register` | `audit_identity.py`, `qa-public-auth.mjs` (`409` dup + `200`), `onboarding-audit.mjs` | Verified |
| 16 | `GET` | `/api/v1/auth/session` | `qa-public-auth.mjs`, `audit_identity.py`, `security_audit.py` | Verified |
| 17 | `GET` | `/api/v1/breakdowns` | `audit_flow.py`, `actions-audit.mjs`, `bench_api.py`, `load_test.py` | Verified |
| 18 | `POST` | `/api/v1/breakdowns` | `audit_flow.py`, `actions-audit.mjs`, `qa-full-e2e.mjs`, `load_test.py` (10 concurrent writes) | Verified |
| 19 | `GET` | `/api/v1/breakdowns/{id}` | `audit_flow.py`, `qa-full-e2e.mjs`, `qa-roles-workflows.mjs` | Verified |
| 20 | `POST` | `/api/v1/breakdowns/{id}/{action}` | `audit_flow.py` (escalate/resume/cancel/close), `actions-audit.mjs`, `qa-roles-workflows.mjs` | Verified |
| 21 | `GET` | `/api/v1/businesses/current` | `onboarding-audit.mjs`, `qa-full-e2e.mjs`, `audit_more.py` | Verified |
| 22 | `POST` | `/api/v1/businesses/current` | `onboarding-audit.mjs` (all draft/submit steps), `audit_more.py` | Verified |
| 23 | `POST` | `/api/v1/businesses/documents` | `onboarding-audit.mjs`, `audit_more.py` | Verified |
| 24 | `POST` | `/api/v1/businesses/{id}/switch` | `audit_identity.py`, `qa-roles-workflows.mjs` | Verified |
| 25 | `GET` | `/api/v1/categories` | `audit_flow.py`, `actions-audit.mjs`, `onboarding-audit.mjs` | Verified |
| 26 | `POST` | `/api/v1/contact` | `qa-public-auth.mjs`, `audit_more.py` | Verified |
| 27 | `GET` | `/api/v1/conversations` | `audit_flow.py`, `live-audit.mjs`, `qa-full-e2e.mjs`, `bench_api.py` | Verified |
| 28 | `GET` | `/api/v1/events` | `live-audit.mjs` (SSE live updates), `transaction-audit.mjs`, `security_audit.py` (`401` unauth) | Verified |
| 29 | `POST` | `/api/v1/evidence` | `audit_flow.py`, `actions-audit.mjs`, `security_audit.py` (magic-byte/mime) | Verified |
| 30 | `GET` | `/api/v1/evidence/{id}` | `audit_flow.py`, `security_audit.py` (CSP sandbox + cross-org `403` + orphan block) | Verified |
| 31 | `GET` | `/api/v1/fulfillments` | `audit_flow.py`, `qa-roles-workflows.mjs` | Verified |
| 32 | `POST` | `/api/v1/fulfillments/{id}/{action}` | `audit_flow.py`, `qa-roles-workflows.mjs` (`ready`, `handed_over`, `received`, `accepted`, `failed`) | Verified |
| 33 | `GET` | `/api/v1/health` | `security_audit.py` (`Check 6 PASS` DB + Redis check) | Verified |
| 34 | `GET` | `/api/v1/inventory` | `audit_flow.py`, `perf_deep_dive.py` (300/1300/5000 rows), `bench_api.py`, `load_test.py` | Verified |
| 35 | `POST` | `/api/v1/inventory` | `audit_flow.py`, `qa-full-e2e.mjs` | Verified |
| 36 | `POST` | `/api/v1/inventory/imports` | `audit_flow.py`, `perf_deep_dive.py` (300/1000/3700 rows + invalid row), `actions-audit.mjs` | Verified |
| 37 | `GET` | `/api/v1/inventory/{id}` | `audit_flow.py`, `qa-full-e2e.mjs`, `browser-audit.mjs` | Verified |
| 38 | `POST` | `/api/v1/inventory/{id}/adjust` | `audit_flow.py`, `qa-full-e2e.mjs` | Verified |
| 39 | `POST` | `/api/v1/invitations` | `audit_identity.py`, `qa-roles-workflows.mjs` | Verified |
| 40 | `POST` | `/api/v1/invitations/accept` | `audit_identity.py`, `qa-roles-workflows.mjs` | Verified |
| 41 | `POST` | `/api/v1/invitations/{id}/{action}` | `audit_more.py` (resend/revoke), `qa-roles-workflows.mjs` | Verified |
| 42 | `GET` | `/api/v1/locations` | `audit_flow.py`, `onboarding-audit.mjs`, `actions-audit.mjs` | Verified |
| 43 | `POST` | `/api/v1/locations` | `audit_flow.py`, `onboarding-audit.mjs` | Verified |
| 44 | `GET` | `/api/v1/locations/geocode` | `audit_more.py`, graceful unconfigured behavior verified in `EXTERNAL_INTEGRATION_REPORT.md` | Verified |
| 45 | `POST` | `/api/v1/locations/{id}/archive` | `audit_more.py`, `onboarding-audit.mjs` | Verified |
| 46 | `GET` | `/api/v1/machines` | `audit_flow.py`, `actions-audit.mjs`, `qa-full-e2e.mjs` | Verified |
| 47 | `POST` | `/api/v1/machines` | `audit_flow.py`, `actions-audit.mjs`, `qa-full-e2e.mjs` | Verified |
| 48 | `GET` | `/api/v1/machines/{id}` | `audit_flow.py`, `qa-full-e2e.mjs` | Verified |
| 49 | `GET` | `/api/v1/memberships` | `audit_flow.py`, `qa-roles-workflows.mjs` | Verified |
| 50 | `POST` | `/api/v1/memberships/{id}` | `audit_identity.py`, `qa-roles-workflows.mjs` | Verified |
| 51 | `GET` | `/api/v1/messages/{id}` | `audit_flow.py`, `live-audit.mjs`, `security_audit.py` (`403` cross-org) | Verified |
| 52 | `POST` | `/api/v1/messages/{id}` | `audit_flow.py`, `live-audit.mjs`, `qa-full-e2e.mjs` | Verified |
| 53 | `POST` | `/api/v1/messages/{id}/read` | `audit_flow.py`, `qa-full-e2e.mjs` | Verified |
| 54 | `GET` | `/api/v1/network` | `audit_flow.py`, `bench_api.py`, `qa-full-e2e.mjs` | Verified |
| 55 | `GET` | `/api/v1/network/route` | `audit_more.py`, unconfigured fallback inspected in `business.py` | Verified |
| 56 | `POST` | `/api/v1/network/{id}/change/{action}` | `audit_flow.py` (accept/approve/share/private/block/unblock/remove), `qa-full-e2e.mjs` | Verified |
| 57 | `POST` | `/api/v1/network/{id}/invite` | `audit_flow.py`, `qa-full-e2e.mjs` | Verified |
| 58 | `GET` | `/api/v1/notifications` | `audit_flow.py`, `qa-full-e2e.mjs` | Verified |
| 59 | `POST` | `/api/v1/notifications/{id}/read` | `audit_flow.py`, `qa-full-e2e.mjs` | Verified |
| 60 | `GET` | `/api/v1/offers` | `audit_flow.py`, `bench_api.py`, `load_test.py` | Verified |
| 61 | `POST` | `/api/v1/offers` | `audit_flow.py`, `qa-roles-workflows.mjs`, `transaction-audit.mjs` | Verified |
| 62 | `GET` | `/api/v1/offers/{id}/history` | `audit_flow.py` | Verified |
| 63 | `POST` | `/api/v1/offers/{id}/{action}` | `audit_flow.py` (withdraw/unavailable), `security_audit.py` (`403` tenant check) | Verified |
| 64 | `GET` | `/api/v1/parts` | `audit_flow.py`, `qa-full-e2e.mjs` | Verified |
| 65 | `POST` | `/api/v1/parts` | `audit_flow.py`, `qa-full-e2e.mjs` | Verified |
| 66 | `GET` | `/api/v1/public-content` | `qa-public-auth.mjs`, `qa-full-e2e.mjs` | Verified |
| 67 | `GET` | `/api/v1/rankings/{id}` | `audit_flow.py`, `actions-audit.mjs`, `qa-roles-workflows.mjs` | Verified |
| 68 | `GET` | `/api/v1/reports` | `audit_flow.py`, `bench_api.py`, `load_test.py` (`buyer` & `supplier`) | Verified |
| 69 | `GET` | `/api/v1/reservations` | `audit_flow.py`, `bench_api.py`, `qa-roles-workflows.mjs` | Verified |
| 70 | `POST` | `/api/v1/reservations` | `audit_flow.py`, `qa-roles-workflows.mjs`, `transaction-audit.mjs` | Verified |
| 71 | `POST` | `/api/v1/reservations/{id}/{action}` | `audit_flow.py` (`[200, 409]` race), `transaction-audit.mjs`, `qa-roles-workflows.mjs` | Verified |
| 72 | `GET` | `/api/v1/restorations` | `audit_flow.py`, `qa-roles-workflows.mjs` | Verified |
| 73 | `POST` | `/api/v1/restorations/{id}/{action}` | `audit_flow.py`, `qa-roles-workflows.mjs` | Verified |
| 74 | `GET` | `/api/v1/sourcing-targets` | `audit_flow.py`, `bench_api.py`, `load_test.py`, `qa-roles-workflows.mjs` | Verified |
| 75 | `POST` | `/api/v1/sourcing-targets/{id}/{action}` | `audit_flow.py`, `qa-roles-workflows.mjs` (confirm/decline/unavailable) | Verified |
| 76 | `GET` | `/api/v1/support` | `audit_flow.py`, `qa-full-e2e.mjs` | Verified |
| 77 | `POST` | `/api/v1/support` | `audit_flow.py`, `qa-full-e2e.mjs` | Verified |
| 78 | `GET` | `/api/v1/users/me` | `qa-public-auth.mjs`, `qa-full-e2e.mjs`, `security_audit.py` | Verified |
| 79 | `POST` | `/api/v1/users/preferences` | `onboarding-audit.mjs`, `qa-full-e2e.mjs`, `audit_more.py` | Verified |
| 80 | `POST` | `/api/v1/users/revoke` | `audit_identity.py`, `qa-full-e2e.mjs` | Verified |
| 81 | `POST` | `/api/v1/{kind}/{id}/archive` | `audit_flow.py`, `qa-full-e2e.mjs` | Verified |
