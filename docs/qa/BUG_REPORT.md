# SpareLink QA Bug Report

**Audit Date:** 2026-12-17  
**Repository:** `C:\Users\sumit\Desktop\sparelink`

Every issue listed below was reproduced against the live/isolated application, traced across frontend/backend/database layers, fixed without bypassing security controls or introducing mocks, and retested after final edits.

---

## BUG-01 — Guest Console `401` Errors and Brute-Force Rate-Limit Collision on `/api/v1/auth/session`
- **Severity:** Medium
- **Affected Module:** Authentication / Session Probe (`frontend/src/api/client.ts`, `backend/app/access.py`, `backend/app/main.py`)
- **Reproduction Steps:** Open landing or public routes while unauthenticated; `<App>` probes session status on initial mount (`GET /api/v1/users/me`).
- **Expected Behaviour:** Guest session probing must not pollute the browser console with `401 Unauthorized` network errors or exhaust the `/api/v1/auth` brute-force login rate limiter while still keeping `GET /api/v1/users/me` strictly `401` when unauthenticated.
- **Actual Behaviour:** Browser console reported `GET /api/v1/users/me 401 (Unauthorized)` on every public page load, and polling/probes counted against the `18/min` auth limiter.
- **Root Cause:** No neutral guest session introspection endpoint existed, and `/api/v1/auth` middleware rate-limited all `/api/v1/auth*` paths uniformly.
- **Modified Files:** `backend/app/access.py`, `backend/app/main.py`, `frontend/src/api/client.ts`
- **Fix Explanation:** Added `GET /api/v1/auth/session` returning `200 null` for unauthenticated callers (preserving `401` on `GET /api/v1/users/me`), excluded `/api/v1/auth/session` from the `/api/v1/auth` brute-force bucket in `main.py`, and switched frontend bootstrap session check to `/auth/session`.
- **Retest Result:** Passed (`qa-public-auth.mjs` across all 14 public/fallback routes and 6 auth routes with `0` console/page/5xx/unexpected-4xx errors).
- **Evidence:** `frontend/qa-public-auth.mjs`, `screenshots/public-home.png`, `screenshots/auth-login.png`

---

## BUG-02 — Onboarding Steps 2–8 Navigation Locked / Required Contact & Industry Prematurely and Rejected Valid Emails
- **Severity:** Critical
- **Affected Module:** Business Onboarding Wizard (`frontend/src/pages/Workspace.tsx`, `frontend/src/ui.tsx`, `backend/app/business.py`, `backend/app/schema_v1.py`, `backend/app/access.py`)
- **Reproduction Steps:** Register and verify a new business account, log in to `/app/onboarding`, click Step 2 (`Contact`) or try saving partial onboarding drafts, or save a valid business contact email with surrounding whitespace or uppercase characters.
- **Expected Behaviour:** Users should be able to navigate steps clearly (with clear messaging when prerequisites apply), save partial drafts per step without losing prior fields, pass valid normalized contact email addresses, and get accurate field-level validation errors rather than `"Check your email address"` or premature `422`.
- **Actual Behaviour:** Intermediate saves failed validation for unfilled later sections (`contact`, `phone`, `industry`), `Profile` schema enforced non-empty fields on draft saves, Contact field mapping omitted `contact:email`, and UI validation/form `onDone` had a React Query cache invalidation race before step advancement.
- **Root Cause:** `Profile` and `business_view` validated final-submission completeness on intermediate `submit=False` saves; Contact schema missed `:email` normalization/error mapping; `Form` invoked `onDone` before awaiting `cache.invalidateQueries()`.
- **Modified Files:** `backend/app/business.py`, `backend/app/assets.py`, `frontend/src/pages/Workspace.tsx`, `frontend/src/ui.tsx`
- **Fix Explanation:** Separated draft (`submit=False`) vs final submission (`submit=True`) validation rules in `business.py`, normalized/lower-cased/trimmed `contact` email, preserved existing draft fields across partial saves, awaiting `cache.invalidateQueries()` before invoking `onDone` in `ui.tsx`, added explicit field-level validation feedback, interactive `.stepsBar` controls, and Back / Save / Save & Continue navigation.
- **Retest Result:** Passed (`onboarding-audit.mjs` + `audit_more.py`).
- **Evidence:** `frontend/onboarding-audit.mjs`, `backend/audit_more.py`

---

## BUG-03 — Intermediate Onboarding Section Saves Triggered Unwanted Confirmation Emails; Final Submission Email Lacked Cycle Idempotency
- **Severity:** High
- **Affected Module:** Onboarding Notifications / Celery Outbox (`backend/app/business.py`, `backend/app/assets.py`, `backend/app/access.py`, `backend/app/workers.py`)
- **Reproduction Steps:** Save Steps 1–7 individually during business onboarding, then submit Step 8 twice concurrently or click repeatedly.
- **Expected Behaviour:** Saving individual steps must emit zero onboarding emails. Final submission (`submit=True`) transitioning the business to `'submitted'` must enqueue exactly one idempotent confirmation email accurately stating verification is pending.
- **Actual Behaviour:** Intermediate step `log()` events generated `email` outbox jobs on every save, while final submission lacked a dedicated idempotent confirmation key per submission cycle.
- **Root Cause:** Audit events emitted during onboarding did not set `skip_email=True` (`notify` triggers outbox emails by default), and `onboarding_mail` job enqueueing did not exist/key on `(business_id, cycle)`.
- **Modified Files:** `backend/app/business.py`, `backend/app/assets.py`, `backend/app/workers.py`
- **Fix Explanation:** Added `skip_email=True` on intermediate onboarding events (`Profile updated`, `Location saved`, `Business documents attached`), introduced `onboarding_mail` job keyed on `onboarding_submitted:<business_id>:<cycle>` enqueued atomically once per submission transition, and verified email body states verification is pending and business is not yet verified.
- **Retest Result:** Passed (zero intermediate emails, concurrent `ThreadPoolExecutor` submit produces `[200, 200]` with exactly `1` `onboarding_mail` job, failed SMTP retries cleanly without corrupting state in `audit_more.py`).
- **Evidence:** `backend/audit_more.py`

---

## BUG-04 — `/app/messages` and `/app/settings` Rendered Overlapping/Identical Flow Under Onboarding Redirection
- **Severity:** High
- **Affected Module:** Frontend Workspace Routing (`frontend/src/main.tsx`, `frontend/src/pages/Workspace.tsx`)
- **Reproduction Steps:** Navigate between `/app/messages`, `/app/settings`, and `/app/onboarding` and compare rendered UI content and sidebar active states.
- **Expected Behaviour:** `/app/onboarding` (`OnboardingPage`), `/app/settings` (`SettingsPage`), and `/app/messages` (`Messages`) must be distinct routes rendering separate modules with isolated state, independent headings, and accurate active sidebar highlighting.
- **Actual Behaviour:** Route handling reused overlapping page flows and failed to cleanly separate unverified onboarding from settings/messaging responsibilities.
- **Root Cause:** Missing dedicated route split and shared/reused view wiring in `main.tsx` and `Workspace.tsx`.
- **Modified Files:** `frontend/src/main.tsx`, `frontend/src/pages/Workspace.tsx`
- **Fix Explanation:** Split explicit components `OnboardingPage`, `SettingsPage`, and `Messages` in `Workspace.tsx`, wired separate routes `/app/onboarding`, `/app/settings`, `/app/messages` in `main.tsx`, added distinct headings, business/notification/revocation forms in `SettingsPage`, and live conversation list + composer + unread indicator in `Messages`.
- **Retest Result:** Passed (`qa-full-e2e.mjs` + `live-audit.mjs`).
- **Evidence:** `screenshots/settings-verified.png`, `screenshots/messages-verified.png`

---

## BUG-05 — Missing Favicon Caused `404` Console Error on Every Route
- **Severity:** Low
- **Affected Module:** Frontend HTML Shell (`frontend/index.html`)
- **Reproduction Steps:** Load any page in a fresh Chromium browser and monitor console/network events.
- **Expected Behaviour:** Browser requests for favicon should resolve without `404 Not Found`.
- **Actual Behaviour:** Chrome logged `Failed to load resource: 404 (Not Found)` for `/favicon.ico`.
- **Root Cause:** `frontend/index.html` did not define an `<link rel="icon">` icon.
- **Modified Files:** `frontend/index.html`
- **Fix Explanation:** Added an inline SVG SpareLink `<link rel="icon" type="image/svg+xml" href="...">` in `frontend/index.html`.
- **Retest Result:** Passed (`0` console errors across `qa-public-auth.mjs`, `qa-full-e2e.mjs`, `qa-roles-workflows.mjs`, and `browser-audit.mjs`).
- **Evidence:** `frontend/index.html`, `qa-public-auth.mjs`

---

## BUG-06 — Cross-Organization State / Version `409` Leak Before Authorization Check on `POST /api/v1/approvals/{id}/{action}` and `/offers/{id}/{action}`
- **Severity:** High (Security / Authorization Ordering)
- **Affected Module:** Backend Sourcing & Approvals API (`backend/app/sourcing.py`)
- **Reproduction Steps:** Authenticate as a `maintenance` user in Organization B (`ob_client`) and call `POST /api/v1/approvals/1/approve` targeting Organization A's (`factory`) offer with stale `version`.
- **Expected Behaviour:** Server must enforce organization ownership (`r.business == a.bid` or `o.supplier == a.bid`) and role permission (`a.need('review')`) FIRST and return `403 Forbidden`, revealing nothing about another organization's offer/request state or version.
- **Actual Behaviour:** Endpoint executed `require(r.state in ACTIVE and o.version==p.version ..., 409)` and even `assess(s, r, o)` BEFORE checking `require(r.business==a.bid)` and `a.need('review')`, returning `409 Conflict` to an unauthorized cross-org / unauthorized-role caller.
- **Root Cause:** `decide()` in `backend/app/sourcing.py` placed state/version conflict validation (`line 278`) above role/tenancy checks (`lines 283–301`).
- **Modified Files:** `backend/app/sourcing.py`
- **Fix Explanation:** Reordered `decide()` so role capability checks (`a.need(...)`) and tenancy checks (`require(o.supplier==a.bid)` / `require(r.business==a.bid)` / `require(a.bid!=o.supplier)`) always execute BEFORE request/offer state checks (`409`) and BEFORE `assess(s, r, o)`.
- **Retest Result:** Passed (`audit_more.py` verified `maintenance` receives `403` on `/approvals/1/approve`, alongside `procurement`, `technical`, `inventory`, and `supplier_staff` RBAC boundary checks).
- **Evidence:** `backend/app/sourcing.py`, `backend/audit_more.py`

---

## BUG-07 — `job()` Outbox Insertion Race Raised Unhandled `IntegrityError (1062 Duplicate entry)` Under Concurrent Outbox Flushing
- **Severity:** Medium (Concurrency / Data Integrity)
- **Affected Module:** Background Job Enqueueing (`backend/app/access.py`)
- **Reproduction Steps:** Trigger concurrent event flushing via Celery Beat `flush()` while another transaction inserts a `scheduled_jobs` row with the same deterministic idempotency `key` (e.g., `email:<event_id>:<user_id>`).
- **Expected Behaviour:** Duplicate `job()` enqueue attempts with the same idempotency `key` must safely no-op without rolling back the enclosing database transaction.
- **Actual Behaviour:** MySQL `REPEATABLE READ` snapshot allowed a concurrent `INSERT` after `.first()` returned `None`, raising `pymysql.err.IntegrityError: (1062, "Duplicate entry ... for key 'scheduled_jobs.key'")`.
- **Root Cause:** Non-atomic check-then-insert (`if not rows(s,Job,Job.key==key).first(): add(...)`) without savepoint / duplicate-key handling in `job()`.
- **Modified Files:** `backend/app/access.py`
- **Fix Explanation:** Wrapped `Job` insertion inside `with s.begin_nested(): try: add(...) except IntegrityError: pass` in `job()` so duplicate keys under concurrent workers safely roll back only the nested savepoint and remain idempotent.
- **Retest Result:** Passed (`audit_more.py` + `audit_stack.py --background-check` exited cleanly with zero `IntegrityError`).
- **Evidence:** `backend/app/access.py`, `backend/audit_more.py`

---

## BUG-08 — Mobile `360px` Horizontal Overflow on Recharts Analytics Dashboards During Viewport Shrinking
- **Severity:** Medium (UI / Responsive Layout)
- **Affected Module:** Frontend CSS Layout (`frontend/src/styles.css`)
- **Reproduction Steps:** Open `/app/factory/overview`, `/app/factory/reports`, `/app/supplier/overview`, or `/app/supplier/performance` at desktop viewport (`1440px`/`1920px`) and resize viewport to `360px` width.
- **Expected Behaviour:** `document.documentElement.scrollWidth - window.innerWidth <= 1` on `360px` mobile width across all routes.
- **Actual Behaviour:** `browser-audit.mjs` detected `6` mobile overflow failures (`171px` on `/app/factory/overview`, `340px` on `/app/factory/overview`, `/app/factory/reports` x2, `/app/supplier/overview`, `/app/supplier/performance`) because `.recharts-wrapper` SVG width momentarily exceeded `.panel` width before `ResizeObserver` settled, expanding `documentElement.scrollWidth`.
- **Root Cause:** `.panel` lacked `overflow-x: clip` and `.recharts-responsive-container` lacked `max-width: 100%; overflow: hidden`.
- **Modified Files:** `frontend/src/styles.css`
- **Fix Explanation:** Added `.panel{overflow-x:clip}` and `.recharts-responsive-container{max-width:100%;overflow:hidden}` in `frontend/src/styles.css`.
- **Retest Result:** Passed (`browser-audit.mjs` measured `views: 88, checks: 440, failures: [], totalFailures: 0` across all `360/768/1024/1440/1920` viewports).
- **Evidence:** `frontend/src/styles.css`, `frontend/browser-audit.mjs`, `screenshots/factory-overview.png`, `screenshots/supplier-overview.png`

---

## Non-Product Test Script Issues Found & Fixed During QA Automation
- **`frontend/qa-roles-workflows.mjs` & `frontend/qa-full-e2e.mjs` Table Pagination:** Because `Table` paginates at `15` rows per page, multi-run E2E tests failed until helper pagination functions (`clickPaged` / `findPaged`, waiting specifically for `table tbody tr` before paginating via `Next`) and form-scoped Close button selectors were added.
- **`backend/audit_more.py` Supplier Auth Under Mocked SMTP & Rate Limit Spacing:** Updated line 211 to reuse the authenticated `seller` session and spaced the extra 5-staff-role auth cycle by `62s` so one suite run stays cleanly within the `18/min` per-IP brute-force limit.
- **`backend/audit_stack.py` Windows Trigger Handling:** Confirmed `Set-Content` TOCTOU empty-read race on `.audit-command`; used atomic temporary file + `Move-Item` for daemon control commands.
