# SpareLink Controlled Load & Concurrency Test Report

**Audit Date:** 2026-12-17  
**Target Stack:** Isolated local environment (`http://127.0.0.1:18008/api/v1`, MySQL `8.0.46` port `13386`, Memurai `Redis API 8.2.13` port `16386`, Celery `5.7.0 --pool=solo`, Uvicorn single-process).  
**Host Hardware:** 13th Gen Intel(R) Core(TM) i5-1334U (10 cores / 12 logical processors), 15.7 GB RAM, Windows 11.

> **Scope Disclaimer:** These tests exercise concurrent Python HTTP request workers (`10`, `25`, `50` simultaneous threads re-using isolated authenticated Factory, Supplier, and Admin sessions) over short bursts (`80`–`200` requests). They validate connection pooling, row-locking consistency, and absence of `5xx` errors under local contention; they do **not** establish production cluster capacity or simultaneous multi-node throughput.

---

## 1. Mixed-Workload Concurrent Read/Search Tests (`task-1260.log`)

Exercised workflows per burst: Factory `/breakdowns`, `/assessments`, `/inventory`, `/reports?side=buyer`, `/conversations`; Supplier `/inventory` (`301+` items), `/sourcing-targets`, `/offers`; Admin `/admin/businesses`, `/admin/audit`.

| Concurrent Request Workers | Total Requests | Wall Clock Time | Throughput | Median Latency | P95 Latency | Max Latency | Error Rate / Failures |
|---|---|---|---|---|---|---|---|
| **10 workers** | `80` | `3.76 s` | `21.2 req/s` | `270.7 ms` | `1,054.6 ms` | `1,361.1 ms` | `0.00%` (`0` errors) |
| **25 workers** | `150` | `6.43 s` | `23.3 req/s` | `677.6 ms` | `1,338.1 ms` | `2,095.8 ms` | `0.00%` (`0` errors) |
| **50 workers** | `200` | `6.14 s` | `32.6 req/s` | `635.2 ms` | `1,301.0 ms` | `1,806.3 ms` | `0.00%` (`0` errors) |

### Observations

- Upgrading SQLAlchemy pool configuration in `core.py` (`pool_size=20, max_overflow=30, pool_timeout=30`) eliminated pool-exhaustion queuing timeouts up to `50` concurrent request threads.
- Zero `500`, `502`, `503`, `429`, or MySQL deadlock exceptions occurred across all `430` requests (`80 + 150 + 200`).
- Latency tail growth at `25`–`50` concurrent workers (`~1.3 s` P95) reflects single-process Python GIL + Uvicorn event-loop contention when serializing `301+`-row inventory JSON responses concurrently, rather than MySQL lock waits.

---

## 2. Concurrent Write & Transactional Inventory Consistency Tests

| Scenario | Concurrency | Verification Source | Observed Outcome |
|---|---|---|---|
| **Simultaneous breakdown creation (`POST /api/v1/breakdowns`)** | `10` concurrent writers | `task-1260.log` (`load_test`) | Median `138.0 ms`, Max `147.6 ms`, `0` errors; all 10 breakdown requests + Rescue Ladder sourcing targets committed cleanly. |
| **Simultaneous double-acceptance on single-unit stock (`POST /api/v1/reservations/{id}/accept`)** | `2` concurrent suppliers / requests | `audit_flow.py` (`task-1556` & `task-1416`) | Exact `[200, 409]` / `[409, 200]` serialization via MySQL row-locking (`SELECT ... FOR UPDATE`); zero negative or double-allocated `reserved` stock. |
| **UI + multi-session concurrent reservation conflict & release** | `2` Chromium contexts + live SSE | `transaction-audit.mjs` | First acceptance succeeds (`Offer and transactional reservation updates visible across sessions`); conflicting reservation cleanly rejected and stock released on cancellation. |
| **Idempotent outbox job insertion (`job()`)** | Concurrent workers | `access.py` + `audit_flow.py` + `test_delivery.py` | Nested savepoint (`begin_nested()` + `IntegrityError` handling) prevents duplicate-key crashes when simultaneous transitions enqueue the same job key. |

---

## 3. Background Worker & Fault-Recovery Tests (`task-1173.log`, `task-1556.log`)

- **Celery / Memurai Stack (`audit_stack.py --background-check`, `task-1556`):** Processed `92` `assess` jobs and `1` `expire` job (`Unsent 0`, `queue depth 0`, `Recent task execution True True`).
- **Worker Crash & Recovery (`resilience_test.py`, `task-1173.log`):**
  - Simulated transient SMTP `451` triggers backoff retry without duplicating finalized records.
  - Simulated ambiguous mid-transfer `DeliveryUncertain` transitions job state to `'failed'` with no automatic blind replay (`test_delivery.py`: `5 tests in 0.339s, OK`).
  - Memurai/Redis restart and Celery worker restart recovered queued jobs cleanly via MySQL `jobs`/`events` outbox (`flush` / `schedule` beat sweeps).
