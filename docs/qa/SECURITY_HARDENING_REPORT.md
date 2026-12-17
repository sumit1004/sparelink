# SpareLink Security Hardening & Authorization Audit Report

**Audit Date:** 2026-12-17  
**Scope:** Local non-destructive verification against the isolated stack (`127.0.0.1:18008` / `15173`) plus dependency vulnerability scan (`npm audit --omit=dev`).

---

## 1. Executive Summary & Automated Controls Verified

Six dedicated local security audit checks (`security_audit.py`, `task-1260.log`), static TypeScript/dependency checks, and browser RBAC tests (`qa-full-e2e.mjs`, `qa-roles-workflows.mjs`, `audit_flow.py`, `audit_identity.py`) verified:

| Control Area | Verification Evidence (`task-1260.log` & Regression Suites) | Status |
|---|---|---|
| **Session Cookie Security** | `HttpOnly` and `SameSite=lax` flags verified on `Set-Cookie: session=...` | **Passed** |
| **Security Headers** | Configured in `frontend/nginx.conf` (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, strict `CSP`) and checked locally (`Check 1 PASS`) | **Passed** |
| **Origin / CSRF / CORS** | Missing/untrusted `Origin` rejected (`403`); state-changing POST without matching `X-CSRF` rejected (`403`); cross-origin preflight blocked for unapproved origins (`Check 2 PASS`, `audit_flow.py`) | **Passed** |
| **Upload & Evidence Sandboxing** | Magic-byte validation (`PDF`, `PNG`, `JPEG`, `WebP`) rejects mismatched MIME/polyglot files (`422`); cross-org evidence downloads blocked with `403`; served with `Content-Security-Policy: sandbox` (`Check 3 PASS`) | **Passed** |
| **RBAC & Cross-Tenant Isolation** | Cross-organization breakdown/inventory/conversation/reservation/approval mutations return `403 Forbidden` **before** state/version checks (`BUG-06` verified in `sourcing.py`); non-admin requests to `/api/v1/admin/*` return `403` (`Check 4 PASS`, `qa-roles-workflows.mjs`) | **Passed** |
| **SQLi & Stored XSS Protection** | SQLAlchemy ORM parameterization + React JSX escaping (`audit` / breakdown inputs stored and rendered verbatim without script execution — `Check 5 PASS`) | **Passed** |
| **Health Endpoint & SSE Guard** | `GET /api/v1/health` reports MySQL `SELECT 1` + Redis `PING` readiness cleanly without leaking secrets; unauthenticated `GET /api/v1/events` returns `401` (`Check 6 PASS`) | **Passed** |
| **External HTTP SSRF / Redirects** | Disabled HTTP redirects (`follow_redirects=False`) and enforced timeouts on `PUSH_WEBHOOK` (`workers.py:107`) and `GEOCODER_URL`/`ROUTER_URL` (`business.py:158,257`) | **Hardened** |
| **Frontend Dependency Vulnerabilities** | Replaced `zod` email check cleanly and uninstalled `zod` (`GHSA-mrhx-c7xc-m3w5`); `npm audit --omit=dev` -> **`found 0 vulnerabilities`** | **Resolved** |

---

## 2. Authentication, Password & Session Guarantees

- Password hashing uses **Argon2id** (`argon2-cffi` via `backend/app/access.py`), minimum password length `12` characters enforced server-side.
- Email verification, password reset, and staff invitation tokens are stored hashed in MySQL (`tickets` table) with single-use state transitions (`redeemed`/`revoked`).
- Multi-device session revocation (`POST /api/v1/users/revoke`) invalidates all active tokens via server-side `session_epoch`.
- Business verification gate enforces that unverified (`draft`, `submitted`, `rejected`, `suspended`) workspaces cannot access `/app/factory/*` or `/app/supplier/*` routes or sourcing endpoints (`onboarding-audit.mjs` verified direct URL bypass redirects back to `/app/onboarding`).

---

## 3. Production Security Checklist / Remaining Operational Controls

The following transport and runtime protections apply to deployment configuration rather than application logic and **must** be configured before staging/production launch:

1. **TLS / HTTPS Termination (`TRUST_PROXY=1`, `APP_URL=https://...`):** Production session cookies must only transit over TLS; ensure reverse proxy sets `X-Forwarded-Proto: https` and HSTS (`Strict-Transport-Security`) at edge termination.
2. **Cookie `Secure` Flag Verification:** Confirm `Secure` attribute is enabled whenever `APP_URL` uses `https://`.
3. **Production Secret Hygiene:** Rotate `SESSION_SECRET` (`>=32` cryptographically random bytes) and never commit `.env` or SMTP credentials to source control.
4. **External Storage Access Control:** Configure private S3 bucket policies (no public-read ACL) when migrating away from local `STORAGE_PATH` volumes.
