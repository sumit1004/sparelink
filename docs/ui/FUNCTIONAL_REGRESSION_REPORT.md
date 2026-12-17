# SpareLink Functional Regression Report (Post-UI Redesign)

**Execution Date:** 2026-12-17  
**Target Environment:** Isolated full stack (`backend/audit_stack.py` on `127.0.0.1:15173` / `18008` / MySQL `13386` / Memurai `16386`) plus live native supervisor (`127.0.0.1:8000` / `localhost:5173`).  
**Outcome:** **All 9 Playwright regression suites (`9/9`), all backend suites, static checks, and live native checks passed with zero failures after the final edits.**

---

## 1. Frontend Build, Static & Security Checks

| Check Command | Scope | Result |
|---|---|---|
| `npm.cmd run typecheck` | Full React 19 / TypeScript codebase | **Passed** (`0` TS errors) |
| `npm.cmd run build` | Production Vite bundle + lazy chunks | **Passed** (`14.42s`; `index-CO6wgVZv.js` `432.69 kB` / `139.82 kB` gzip) |
| `npm.cmd audit --omit=dev` | Production frontend dependency tree | **Passed** (`found 0 vulnerabilities`) |
| `python -m compileall -q app migrations` | Backend Python & Alembic modules | **Passed** (`exit 0`) |
| `alembic upgrade head; alembic check` (live DB) | Live MySQL (`3306`) migration to `002_indexes` | **Passed** (`No new upgrade operations detected`) |

---

## 2. Playwright Browser Regression Suite Results (`9 / 9` Passed)

| # | Script | Scope Covered | Result |
|---|---|---|---|
| 1 | `qa-public-auth.mjs` | All public marketing, legal, `/for-buyers`, `/faq`, `/security`, error routes, `/login`, `/register`, `/forgot`, `/reset`, `/verify`, `/invite` | **Passed** (`25s`, exit `0`) |
| 2 | `onboarding-audit.mjs` | Full 8-step Business Onboarding Wizard, Contact email save, step lock/unlock, logout/relogin MySQL persistence, submit gate | **Passed** (`49s`, exit `0`) |
| 3 | `qa-full-e2e.mjs` | Admin, Factory, Supplier, Both, Dealer roles, RBAC denials, Settings vs Messages isolation, public content publish, desktop & mobile smoke | **Passed** (`1m28s`, exit `0`) |
| 4 | `qa-roles-workflows.mjs` | Multi-org invitation/team roles, breakdown -> sourcing -> alternative technical approval -> reservation -> fulfillment -> restoration -> close | **Passed** (`49s`, exit `0`) |
| 5 | `browser-audit.mjs` | `23` factory + `10` supplier + `11` admin URLs × `2` passes = `88` views × `5` widths = `440` layout/console/API checks | **Passed** (`totalFailures: 0`) |
| 6 | `qa-responsive-visual.mjs` | `11` viewport widths (`320px`..`1920px`), `unlabeled inputs = 0`, `h1 = 1`, chart tooltip bounds, mobile drawer lock + Escape, modal focus restore | **Passed** (exit `0`) |
| 7 | `actions-audit.mjs` | Breakdown 4-step wizard validation/Back/Submit, spec/PDF attachment, compare, cancel, filter, sort, CSV export, machine modal, admin denial | **Passed** (`32s`, exit `0`) |
| 8 | `live-audit.mjs` | Real-time multi-session SSE message propagation without reload, reconnect retrieval, logout/registration/onboarding persistence | **Passed** (`44s`, exit `0`) |
| 9 | `transaction-audit.mjs` | Cross-session offer visibility, MySQL reservation lock safety, cancellation & stock release via UI | **Passed** (`42s`, exit `0`) |
| Live | `browser-audit.mjs --native` | Live `http://localhost:5173` <-> `127.0.0.1:8000` health (`{"status":"ok","mysql":"ok","redis":"ok"}`), back/forward/guest redirect | **Passed** (`38` views, `190` checks, `0` failures) |

---

## 3. Backend Automated Test Suites

| Suite | Assertions / Coverage | Result |
|---|---|---|
| `python test_delivery.py` | Transactional SMTP delivery unit tests, `DeliveryUncertain` guard, job idempotency | **Passed** (`Ran 5 tests in 0.339s, OK`) |
| `audit_stack.py --background-check` (`task-1556`) | `alembic check` (`002_indexes`), `audit_flow.py` (`392` API assertions across Flows A–G, timed Rescue Ladder, reservation expiry, race locks), `audit_background.py` | **Passed** (`4m3s`, `Jobs: 92 assess done, 1 expire done`, `Unsent 0`) |
| `audit_stack.py --background-check` + `.audit-more` (`task-1600`) | `audit_flow.py` (`400` API assertions) + `audit_more.py` (onboarding draft/email idempotency, negative provider states, invitations, manual retry, orphan upload cleanup) | **Passed** (`5m49s`, `onboarding_mail done: 1`, `cleanup done: 1`) |
| `.audit-identity` (`task-1568` partial log) | `audit_identity.py` verification, reset, invitation, workspace switch, suspension, revocation & expiry | **Passed** (`Verification, reset, invitation, switch, role checks, suspension, revocation and expiry passed` — note running `.audit-identity` in the same process before `.audit-more` dirtied `SMTP_HOST` env in that shared run, so `.audit-more` was re-executed cleanly in isolation in `task-1600`) |
