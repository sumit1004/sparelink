# SpareLink End-to-End Test Execution Report

**Audit Date:** 2026-12-17  
**Workspace:** `C:\Users\sumit\Desktop\sparelink`

---

## 1. Environment Details

- **OS:** Windows 11 (`10.0.26300-SP0`)
- **Frontend Stack:** React 19, TypeScript (`tsc --noEmit`), Vite (`v7.3.8`), Pure CSS (`frontend/src/styles.css`)
- **Backend Stack:** Python 3.13 (`backend\.venv\Scripts\python.exe`), FastAPI + Uvicorn (`--no-access-log`), SQLAlchemy, PyMySQL, Alembic
- **Databases & Brokers:**
  - **Isolated Disposable Audit Stack (`backend/audit_stack.py`):** Dedicated temporary MySQL `8.0.46` (`127.0.0.1:13386`, DB `sparelink_audit`), Memurai/Redis `8.2.3` API `8.2.13` (`127.0.0.1:16386`), Uvicorn (`127.0.0.1:18008`), Vite (`127.0.0.1:15173`), Celery Solo Worker + Celery Beat. Strips `AWS_`, `S3_`, `SMTP_`, `ROUTER_`, `PUSH_`, `GEOCODER_`, `MAP_` env vars to avoid external side effects.
  - **Live Native Stack (`app.native` + Vite):** MySQL (`3306`), Memurai (`6379`/`6380`), Uvicorn (`127.0.0.1:8000`), Celery Worker + Beat, Vite (`localhost:5173`). Preserved intact without touching user business records.
- **Browser Automation:** Playwright (`playwright-core`) driving Google Chrome headless (`channel: 'chrome'`).

---

## 2. Tested User Roles and Organization Types

| Category | Verified Subjects | Test Scope |
|---|---|---|
| **Organization Types** | `factory`, `supplier`, `dealer`, `both` | Registration, onboarding step workflows, portal redirection (`/app/factory/overview` vs `/app/supplier/overview`), dual-portal switcher (`Factory` / `Supply`), admin verification |
| **Factory Roles** | `factory_admin`, `maintenance`, `procurement`, `technical`, `inventory` | Breakdown creation, machine/part association, inventory cycle counts & CSV import, technical alternative approval, restoration lifecycle, breakdown closing, strict RBAC `403` enforcement (`maintenance` denied `/approvals/1/approve`, `procurement` & `inventory` denied `POST /machines`, `technical` denied `GET /network`, non-admins denied `/memberships`) |
| **Supplier / Dealer Roles** | `supplier_admin`, `supplier_staff` | Incoming sourcing target responses, alternative/exact offer submission + PDF upload, reservation accept/decline, fulfillment handoff (`Ready`, `Handed over`), offer withdrawal/version history, strict RBAC `403` enforcement (`supplier_staff` denied `/memberships` and `/reports?side=supplier`) |
| **Platform Administration** | Platform `admin` | Business review/verify/suspend, user suspend/unsuspend, category attribute schema authoring, Rescue Ladder routing policy publishing, jobs queue & manual job retry, support case assignment/resolution, dynamic public Pricing/FAQ publishing, cross-tenant audit log filtering |
| **Public / Guest** | Unauthenticated | Landing, marketing, FAQ/Pricing dynamic sync, Contact inquiry form, protected `/app/*` redirect to `/login`, brute-force auth rate limit, token verification/reset/invite redemption |

---

## 3. Executed Test Commands and Actual Results (Post-Final-Edit)

All automated checks below were executed cleanly **after the final code edits** (`backend/app/sourcing.py`, `backend/app/access.py`, `frontend/src/styles.css`) and observed to pass with exit code `0`:

### 3.1 Final 8-Suite Browser E2E Regression Sweep (Isolated Stack `127.0.0.1:15173`)
Executed consecutively with rate-limit spacing (`task-915`, duration `6m2s`, exit code `0`):

1. **`node qa-public-auth.mjs`** -> **PASSED**  
   `QA Public & Auth audit passed across all 14 public/fallback routes and 6 auth/identity routes`
   - Verified 11 marketing/legal routes, `/contact` inquiry submission, unknown wildcard fallback, invalid login (`401`), duplicate registration (`409`), guest redirect from `/app/*`, forgot/reset/verify/invite error states, responsive `390x844` mobile landing check, zero console/page/5xx errors.
2. **`node onboarding-audit.mjs`** -> **PASSED**  
   `Full 8-step Business Onboarding Wizard E2E audit passed`
   - Verified Steps 1–8 sequentially and via `.stepsBar`, draft persistence across logout/refresh/login, field-level email error feedback, `Save` vs `Save & Continue` vs `Back`, locked step communication, document attachment, and final verification submission.
3. **`node qa-full-e2e.mjs`** -> **PASSED**  
   `QA Full E2E audit passed across Admin, Factory, Supplier, Both, Dealer, RBAC, and all viewports`
   - Covered all 11 Admin routes (`overview`, `businesses`, `users`, `categories`, `routing`, `requests`, `reservations`, `jobs`, `support`, `content`->live `/pricing` verification, `audit`), Factory routes (`overview`, `machines/:id`, `inventory/:id`, CSV valid/invalid import, `network` map/list & tabs, `reports`), Shared routes (`/app/support` round-trip, `/app/notifications`, distinct `/app/settings` & `/app/messages`), Supplier routes (`overview`, `requests`, `offers`, `inventory`, `network`, `performance`), dual `both` and `dealer` org onboarding + verification + routing, viewports `1920x1080`, `1366x768`, `768x1024`, `390x844`.
4. **`node qa-roles-workflows.mjs`** -> **PASSED**  
   `QA Role & Workflow E2E (approvals, reservation, fulfillment, restoration, close, team, workspaces) passed`
   - Cross-organization UI flow: Factory breakdown -> Supplier alternative offer with PDF attachment -> paginated Technical Approval (`Approve` alternative on `/app/factory/approvals`) -> Compare & Reserve -> Supplier Reservation Accept -> Full Fulfillment chain (`Ready` -> `Collection arranged` -> `Handed over` -> `Received` -> `Inspection pending` -> `Accepted`) -> Restoration chain (`Installed` -> `Test passed` -> `Restored`) -> Close Breakdown -> `/app/team` & `/app/workspaces`.
5. **`node browser-audit.mjs`** -> **PASSED**  
   `{"views":88,"checks":440,"failures":[],"totalFailures":0}`
   - Verified `23` factory routes, `10` supplier routes, `11` admin routes across initial load + reload and all 5 widths (`360px`, `768px`, `1024px`, `1440px`, `1920px`) with zero horizontal overflow, zero `pageerror`, zero console errors, zero unexpected 4xx/5xx responses.
6. **`node actions-audit.mjs`** -> **PASSED**  
   `Validation, report, specifications, attachment, review, back, submit, compare, cancel, filter, sort, CSV, mobile menu/modal and admin denial passed`
7. **`node live-audit.mjs`** -> **PASSED**  
   `Both browser sessions saw messages without reload` / `Reconnect retrieved persisted message` / `Logout, registration, first sign in and onboarding passed`
8. **`node transaction-audit.mjs`** -> **PASSED**  
   `Offer and transactional reservation updates visible across sessions` / `Readiness, cancellation and stock release verified live`

### 3.2 Backend Integration, Identity, Concurrency & Delivery Tests

1. **Fresh Isolated Schema, Alembic, Flow & Worker Verification (`task-920`):**  
   Command: `.\backend\.venv\Scripts\python.exe -u backend\audit_stack.py --background-check`  
   Result: **PASSED** (exit code `0`)
   - `alembic upgrade head` & `alembic check` (`No new upgrade operations detected.`)
   - `audit_flow.py`: Rescue Ladder flows A–G, simultaneous acceptance `[409, 200]`, automatic expiry, fallback pools `['approved', 'internal', 'local', 'peer']`, `383`–`400` API assertions passed.
   - `audit_background.py`: `Jobs [('assess', 'done', None, 84), ('expire', 'done', None, 1)]`, `Unsent 0 queue depth 0`, `Registered tasks ['schedule', 'run', 'flush']`, `Recent task execution True True`.
2. **Extended Onboarding, Idempotent Email, Concurrency, Job Retry & 5-Role RBAC Audit (`task-859`):**  
   Command: `audit_more.py` (`extra()`) executed on isolated stack via `.audit-more` + `.audit-command = background`  
   Result: **PASSED** (exit code `0`)
   - Zero intermediate onboarding emails; concurrent final submit `[200, 200]` produces `1` `onboarding_mail` job (`onboarding_submitted:<bid>:1`) containing pending verification notice; mocked `SMTPException` triggers safe retry; staff RBAC checks (`maintenance`, `procurement`, `technical`, `inventory`, `supplier_staff`) all passed (`403`); abandoned upload cleanup retry passed.
3. **Identity & Token Security Audit (`task-865`):**  
   Command: `audit_identity.py` (`verify_identity()`) on isolated stack  
   Result: **PASSED** (exit code `0`)
   - `Verification, reset, invitation, switch, role checks, suspension, revocation and expiry passed`.
4. **Delivery Unit Tests (`task-925`):**  
   Command: `.\backend\.venv\Scripts\python.exe backend\test_delivery.py`  
   Result: **PASSED** (`Ran 4 tests in 0.007s — OK`)

### 3.3 Static Checks, Type Checking, Production Build & Live Native Verification

1. **Python Syntax Compilation (`task-925`):**  
   `.\backend\.venv\Scripts\python.exe -m py_compile ...` -> **PASSED** (exit code `0`)
2. **TypeScript Type Check (`task-925`):**  
   `npm.cmd run typecheck` (`tsc --noEmit`) -> **PASSED** (exit code `0`)
3. **Frontend Production Build (`task-925`):**  
   `npm.cmd run build` (`vite build`) -> **PASSED** (`dist/index.html 0.87 kB`, `dist/assets/index-HFVwsu4k.css 29.72 kB`, `dist/assets/index-DuzryrIg.js 1,107.78 kB`, built in `14.01s`)
4. **Live Native Stack Read-Only Verification (`task-944`):**  
   Restarted `python -u -m app.native` on `127.0.0.1:8000` (`API_PATHS: 70 OPS: 80`) alongside Vite `localhost:5173`; executed `node frontend/browser-audit.mjs --native` -> **PASSED** (`{"views":20,"checks":100,"failures":[],"totalFailures":0}`).

---

## 4. Browser Evidence Inventory (`docs/qa/screenshots/`)

- `public-home.png` — Public landing page (desktop `1920x1080`)
- `mobile-home.png` — Public landing page (mobile `390x844`)
- `auth-login.png` — Login view (`/login`)
- `admin-overview.png` — Platform admin dashboard (`/app/admin/overview`)
- `factory-overview.png` — Verified factory command center (`/app/factory/overview`)
- `factory-network.png` — Factory supplier network directory (`/app/factory/network`)
- `factory-breakdowns.png` — Factory breakdowns workspace (`/app/factory/breakdowns`)
- `breakdown-closed.png` — Completed breakdown restoration -> closed state (`/app/factory/breakdowns/:id`)
- `supplier-overview.png` — Verified supplier command center (`/app/supplier/overview`)
- `messages-verified.png` — Independent Messages workspace (`/app/messages`)
- `settings-verified.png` — Independent Settings workspace (`/app/settings`)

---

## 5. Limitations / Untested External Integrations

- **Live External Services Disabled in Isolated Stack:** `audit_stack.py` strips `SMTP_*`, `S3_*`, `GEOCODER_*`, and `PUSH_*` variables so automated suites verify local storage fallback, mocked SMTP retries, and graceful unconfigured warnings rather than dispatching live third-party SMTP/S3/geocoding HTTP traffic (verified separately via `test_delivery.py` unit tests and live `.env` SMTP setup noted in prior manual tests).
- **Live Native Data Mutations Skipped Intentionally:** Write suites were intentionally run against isolated `sparelink_audit` MySQL (`13386`) rather than live `sparelink` MySQL (`3306`) to protect existing user/business records; `--native` ran the non-destructive `browser-audit.mjs` navigation and viewport sweep.
