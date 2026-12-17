# SpareLink External Integration Audit Report

**Audit Date:** 2026-12-17  
**Environment:** Local development + isolated `audit_stack.py` (`SMTP` tested via both localhost capture server and real Gmail TLS `noop()`, `test_delivery.py`).

---

## 1. Summary Matrix

| Integration | Required for Core Workflows? | Implementation Location | Timeouts / Redirect Safety | Failure Handling | Live Verification Status |
|---|---|---|---|---|---|
| **Transactional SMTP (`SMTP_*`)** | **Yes** (email verification, password reset, team invites, final onboarding confirmation, notification digests) | `backend/app/delivery.py`, `backend/app/workers.py`, `backend/.env` | Explicit SMTP timeout; `DeliveryUncertain` guard after TCP acceptance | Exponential backoff on transient `451` / `SMTPDataError`; ambiguous mid-send errors fail closed (`DeliveryUncertain`) to avoid blind duplicates | **Verified locally** (Gmail STARTTLS/PLAIN `connect().noop() -> 250`; localhost capture verified verify/reset/onboarding + `451` retry + `DeliveryUncertain` no-replay in `task-1173.log`) |
| **S3-Compatible Object Storage (`S3_*`)** | **No** for single-node local dev (falls back to `STORAGE_PATH`); **Yes** for horizontally scaled production | `backend/app/assets.py` (`_s3()`, lines `11-28`) | Botocore `connect_timeout` & `read_timeout` enforced; `ClientError` (`NoSuchKey`/`404`) normalized to `FileNotFoundError` | Returns `404` / clean error rather than raw AWS SDK tracebacks or leaking keys | **Config & exception handling inspected; live remote bucket not tested** (no S3 credentials provisioned locally) |
| **Geocoding & Distance Routing (`GEOCODER_URL`, `ROUTER_URL`)** | **No** (graceful degradation when unset: manual lat/lon & `"Distance unavailable"` UI fallback) | `backend/app/business.py` (lines `158`, `257`), `frontend/src/components/GeoMap.tsx` | Explicit HTTP timeout + **`follow_redirects=False`** (SSRF redirect mitigation) | Non-200 / timeout gracefully falls back cleanly without breaking location saves | **Graceful degradation & redirect protection verified locally; external URL unconfigured** |
| **Push Notifications / Webhook (`PUSH_WEBHOOK`)** | **No** (in-app notifications, SSE, and email remain active; UI marks push `unavailable` when unset) | `backend/app/workers.py` (line `107`), `frontend/src/pages/Workspace.tsx` | **`timeout=8`**, **`follow_redirects=False`** | Non-200 logged/failed safely in Celery worker without corrupting notification or sourcing state | **Timeout/redirect safety hardened; live external webhook not provisioned locally** |

---

## 2. SMTP Delivery Idempotency & Duplicate Mitigation Distinction

- **Database Outbox Idempotency:** Final onboarding confirmation (`onboarding_submitted:<business_id>:<cycle>`) and transactional emails create single-row entries in `jobs` (`key` unique constraint + nested savepoint guard in `access.py:job()`). Repeated clicks, concurrent requests, or intermediate onboarding step saves cannot enqueue multiple logical jobs for one submission cycle (`test_delivery.py`: `5 tests OK`).
- **SMTP Transport Reality:** Standard SMTP does **not** offer distributed exactly-once delivery guarantees after `DATA` transmission if a worker process crashes between SMTP server `250 OK` acceptance and MySQL commit (`state='done'`). To mitigate duplicate emails on ambiguous network failures, `delivery.py` raises `DeliveryUncertain` cleanly and marks the job `'failed'` rather than blindly re-sending on retry (`task-1173.log`: `PASS 1`, `test_delivery.py`).

---

## 3. Staging Checklist for Unconfigured External Providers

Before external staging or commercial cutover:

1. Verify production transactional SMTP domain authentication (**SPF**, **DKIM**, **DMARC**) for sender domain delivery.
2. Provision private S3-compatible bucket + IAM least-privilege key (`s3:PutObject`, `s3:GetObject`, `s3:DeleteObject`) and verify upload/download round-trip via `POST /api/v1/evidence` + `GET /api/v1/evidence/{id}`.
3. Configure `GEOCODER_URL` / `ROUTER_URL` (internal or allowed reverse-geocoding endpoint) and `PUSH_WEBHOOK` only if enterprise distance calculation / external webhook routing is enabled.
