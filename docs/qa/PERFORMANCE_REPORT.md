# SpareLink Performance Optimization Report

**Audit Date:** 2026-12-17  
**Environment (Local Benchmark Host):** 13th Gen Intel(R) Core(TM) i5-1334U (10 cores / 12 logical processors), 15.7 GB RAM, Windows 11, Python 3.12 / FastAPI / Uvicorn, MySQL 8.0.46, Memurai (Redis API 8.2.13), Celery 5.7.0 (`--pool=solo`), Node v24.15.0 / Vite 7.3.8.

---

## 1. Executive Summary

Both frontend bundle composition and backend MySQL execution paths were profiled and optimized on an isolated local stack (`audit_stack.py`, MySQL port `13386`, Memurai port `16386`, Uvicorn port `18008`):

- **Frontend Initial JS Entry Reduction:** Split `recharts` (`TrendsChart`) and `leaflet` (`GeoMap`) plus all portal modules (`Public`, `Workspace`, `Assets`, `Sourcing`, `Recovery`, `Admin`) into on-demand `React.lazy` chunks and removed `zod`. Main entry JS dropped from **1,107.78 kB** (`334.53 kB` gzip) to **432.69 kB** (`139.82 kB` gzip) post-redesign (**-60.9%** raw / **-58.2%** gzipped).
- **CSV Batch Import Scaling (`POST /api/v1/inventory/imports`):** Eliminated per-row `Location`/`Category` lookups and batched `Movement` / `Event` rows in 500-row chunks while preserving per-row validation errors and multi-tenant isolation. For `300` rows, SQL queries dropped from `2,705` (`1,325.5 ms`) to `609` (`455.6 ms` — `658 rows/s`); HTTP benchmark latency improved from `864.8 ms` / `2,483.8 ms` to **`483.9 ms`**. At `5,000` cumulative rows (`3,700`-row batch), latency improved from `22,497.9 ms` (`33,305` SQL) to **`6,092.7 ms`** (`7,423` SQL — `607 rows/s`).
- **Backend Index & Batch Query Hardening (`002_indexes.py` + `docs_map()` / `_load_offer_ctx()`):** Added 6 targeted composite indexes across `sourcing_targets`, `supplier_responses`, `evidence_attachments`, `messages`, and `events`, and removed N+1 query loops across inventory, breakdowns, assessments, offers, rankings, fulfillments, restorations, reports, conversations, network directory, and admin endpoints.

---

## 2. Frontend Bundle Composition & Load Performance

### 2.1 Before vs. After Optimization & Redesign

| Build Stage | Main JS Entry | Main Entry Gzip | Heavy Visualization / Route Chunks | Slow-4G Initial `/` Load (`1.6 Mbps`, `150ms`, `4x CPU`) |
|---|---|---|---|---|
| Baseline (Single Monolith) | `1,107.78 kB` | `334.53 kB` | Bundled inline (`recharts`, `leaflet`, all portals) | `334,532 B` transferred · `2,792 ms` DCL |
| Code-Split Pre-Redesign | `428.20 kB` | `138.50 kB` | `TrendsChart` `417.84 kB`, `GeoMap` `150.39 kB` | `143,892 B` gzipped · `1,940 ms` DCL |
| Post-Redesign (`vite build` + `vite preview`) | `432.69 kB` | `139.82 kB` | `TrendsChart-Wko0zKcc.js` (`428.78 kB` / `123.56 kB` gzip), `GeoMap-BCLa3kLt.js` (`150.39 kB` / `43.77 kB` gzip) | `456,051 B` uncompressed across 3 initial assets (`index.html`, CSS, main JS); `first-paint: 804 ms`, `dcl: 1,424 ms`, `loadMs: 1,434 ms` |

### 2.2 Production Asset Breakdown (`vite build`)

- `dist/index.html`: `0.87 kB` (gzip `0.55 kB`)
- `dist/assets/index-XySFIqy_.css`: `22.50 kB` (gzip `5.59 kB`)
- `dist/assets/index-CO6wgVZv.js`: `432.69 kB` (gzip `139.82 kB`)
- Lazy route chunks loaded on navigation: `Public` (`14.24 kB`), `Workspace` (`21.89 kB`), `Sourcing` (`14.56 kB`), `Assets` (`8.31 kB`), `Admin` (`4.54 kB`), `Recovery` (`2.95 kB`)
- Lazy heavy visualization chunks: `TrendsChart` (`428.78 kB` JS), `GeoMap` (`150.39 kB` JS + `15.61 kB` CSS)
- Static caching & compression (`frontend/nginx.conf`): `gzip on`, `Cache-Control: public, immutable` on `/assets/`, `Cache-Control: no-cache` on `/index.html`.

---

## 3. CSV Import & Inventory Scaling Investigation

### 3.1 Root Cause of Earlier `2,483.8 ms` Regression

1. The initial CSV import loop executed per-row database queries for active `Location`, `Category`, `Part`, `Stock`, `Movement`, and `Event`, issuing `~9` SQL statements per imported row (`2,705` SQL statements for `300` rows, `33,305` SQL statements at `3,700` rows).
2. During benchmarking with multiple un-batched background runs and un-indexed secondary filters, lock contention and synchronous `session.flush()` per entity amplified commit latency.

### 3.2 Implemented CSV Import Optimization ([`backend/app/assets.py`](file:///c:/Users/sumit/Desktop/sparelink/backend/app/assets.py#L237-L284))

- Preloads all active business `Location` and platform `Category` definitions once at import start (`2` queries instead of `2N`).
- Validates every row upfront (location, category rules, unit conversions, visibility, non-negative quantities) and isolates invalid rows with exact row numbers.
- Processes valid rows in `500`-row chunks: `Part` and `Stock` rows require individual primary-key retrieval (`innodb_autoinc_lock_mode=2` safety with PyMySQL), while `Movement` and `Event` records batch via `sql_insert()` into 2 `executemany` calls per chunk.
- **SQL reduction:** From `9N + 5` queries (`~2,705` per 300 rows) down to `2N + ~9` queries (`609` per 300 rows, `-77.5%` SQL round-trips).

### 3.3 Measured CSV & Inventory Scaling (`task-1250.log`, Cold vs. Warm ×20)

| Dataset / Benchmark | SQL Count (Before -> After) | Cold / Single Latency | Warm Median | Warm P95 / Max | Throughput |
|---|---|---|---|---|---|
| `CSV import 300 (+1 invalid)` | `2,705 -> 609` | `455.6 ms` (HTTP: `483.9 ms`) | — | — | `658 rows/s` |
| `sup GET /inventory (300)` | `~305 -> 5` | `59.9 ms` | `59.2 ms` (HTTP: `56.4 ms`) | `78.3 ms` | `17.1 rps` |
| `CSV import 1,000 rows` | `9,005 -> 2,011` | `1,385.6 ms` | — | — | `722 rows/s` |
| `sup GET /inventory (1,300)` | `~1,305 -> 5` | `175.8 ms` | `193.5 ms` | `318.0 ms` | `5.0 rps` |
| `CSV import 3,700 (5,000 total)` | `33,305 -> 7,423` | `6,092.7 ms` | — | — | `607 rows/s` |
| `sup GET /inventory (5,000)` | `~5,005 -> 5` | `715.1 ms` | `705.3 ms` | `877.3 ms` | `1.4 rps` |

> **Architectural Trade-off Note:** At `5,000` unpaginated rows in `GET /inventory`, query execution stays at `5` SQL statements (`705.3 ms` warm median) because of result serialization payload size across 5,000 JSON items (`available`, `reserved`, `specs`, `part`). Existing API contracts return full list payloads for client-side filtering; adding optional cursor/offset server pagination should be scheduled before multi-tenancy exceeds ~2,000 parts per business.

---

## 4. Database Schema Indexes (`002_indexes.py`) & Endpoint Benchmarks

### 4.1 Migration Verification

- Reversible Alembic migration [`backend/migrations/versions/002_indexes.py`](file:///c:/Users/sumit/Desktop/sparelink/backend/migrations/versions/002_indexes.py) verified in isolated MySQL via `alembic upgrade head -> downgrade 001 -> upgrade head -> check` (`No new upgrade operations detected`) and applied cleanly to live MySQL (`3306`).
- Indexes added:
  1. `target_supplier_state` (`sourcing_targets`: `supplier, state`)
  2. `offer_request_avail` (`supplier_responses`: `request, availability, submitted`)
  3. `attachment_lookup` (`evidence_attachments`: `entity, entity_id`)
  4. `message_target_id` (`messages`: `target, id`)
  5. `event_business_notify` (`events`: `business, notify, id`)
  6. `event_business_request` (`events`: `business, request`)

### 4.2 Cold vs. Warm Endpoint Measurements & Final HTTP Benchmarks (`task-1250.log` & `task-1260.log`)

| Endpoint | Rows | SQL Queries | Cold (TestClient) | Warm Median (TestClient) | Warm P95 | HTTP Median (Uvicorn) | HTTP Max |
|---|---|---|---|---|---|---|---|
| `fac GET /inventory` | `2` | `5` | `15.4 ms` | `15.6 ms` | `32.7 ms` | `16.3 ms` | `17.1 ms` |
| `sup GET /inventory` | `300+` | `5` | `59.9 ms` | `59.2 ms` | `78.3 ms` | `56.4 ms` | `84.1 ms` |
| `fac GET /breakdowns` | `10–12` | `8` | `25.5 ms` | `24.5 ms` | `33.0 ms` | `25.5 ms` | `29.3 ms` |
| `fac GET /assessments` | `10–20` | `12` | `37.7 ms` | `33.9 ms` | `48.6 ms` | `30.9 ms` | `34.5 ms` |
| `sup GET /offers` | `10–17` | `13` | `39.5 ms` | `34.5 ms` | `51.9 ms` | `33.7 ms` | `43.2 ms` |
| `sup GET /sourcing-targets` | `9–10` | `16` | `29.3 ms` | `44.3 ms` | `66.1 ms` | `42.2 ms` | `46.3 ms` |
| `fac GET /reports?side=buyer` | `9` | `10` | `31.2 ms` | `25.8 ms` | `49.0 ms` | `21.2 ms` | `29.8 ms` |
| `sup GET /reports?side=supplier` | `9` | `11` | `47.4 ms` | `29.4 ms` | `43.1 ms` | — | — |
| `fac GET /conversations` | `10–17` | `9` | `24.4 ms` | `25.5 ms` | `55.1 ms` | `22.4 ms` | `25.1 ms` |
| `fac GET /network` | `3` | — | — | — | — | `12.7 ms` | `19.4 ms` |
| `fac GET /reservations` | `7` | — | — | — | — | `33.3 ms` | `35.3 ms` |
| `adm GET /admin/businesses` | `2–4` | `6` | `29.4 ms` | `21.0 ms` | `27.7 ms` | `13.8 ms` | `16.1 ms` |
| `adm GET /admin/audit` | `30` | `5` | `23.2 ms` | `23.2 ms` | `49.8 ms` | `15.1 ms` | `17.8 ms` |

- **Connection Pool Tuning ([`backend/app/core.py`](file:///c:/Users/sumit/Desktop/sparelink/backend/app/core.py)):** Increased SQLAlchemy queue pool from defaults (`5/10`) to `pool_size=20, max_overflow=30, pool_timeout=30`.

---

## 5. Measurement Limitations & Trade-Offs

- All timings above reflect a single Windows 11 developer laptop (`i5-1334U`, `15.7 GB` RAM) running Uvicorn single-worker with local loopback TCP to MySQL `8.0.46` and Memurai (`Redis API 8.2.13`), not multi-node cloud deployment capacity.
- The `10–25 ms` floor on authenticated read endpoints includes Argon2id/session validation and JSON response serialization over single-process Uvicorn (`--no-access-log`).
- Recharts (`TrendsChart`: `428.78 kB`) and Leaflet (`GeoMap`: `150.39 kB`) remain substantial when opened on Dashboard / Reports / Network routes, though zero bytes of either library load on public, auth, onboarding, or non-chart workspace routes.
