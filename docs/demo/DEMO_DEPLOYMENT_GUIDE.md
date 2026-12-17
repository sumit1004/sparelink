# Live Demo Render & Netlify Deployment Guide

## 1. Architecture & Isolation Summary

Each live demo deployment runs as a single, unprivileged Linux Docker container (`Dockerfile.demo`) on Render, completely isolated from production MilesWeb MySQL, production Upstash Redis, production Cloudinary, and production SMTP.

- The **Demo Gateway** (`backend/demo_server.py`) binds to `0.0.0.0:$PORT` in hosted mode (`DEMO_ORIGIN` + `DEMO_PUBLIC` HTTPS origins) and `127.0.0.1:8787` in local development.
- Inside the container, the gateway spawns an ephemeral loopback MySQL 8 instance (`127.0.0.1:13387`) under `/tmp/demo` and allocates per-session ephemeral MySQL schemas/users, loopback Redis 7+ servers, and loopback `demo_instance` FastAPI/Celery processes (`host='127.0.0.1'`).
- Render probes `GET /healthz` / `HEAD /healthz`; all control/API endpoints strictly enforce exact `Host` and `Origin` header validation, `HttpOnly; Secure; SameSite=Strict` cookies, per-sandbox CSRF tokens, IP creation quotas, and hard TTL/idle sweeping.

---

## 2. Exact Manual Render Web Service Configuration

Create a **new standalone Render Web Service** (do **not** modify or scale existing production API/worker services):

- **Service Name:** `sparelink-demo` (or chosen unique name; wait for Render to assign the exact `https://<service>.onrender.com` URL)
- **Repository & Branch:** Connect this SpareLink repository and your release branch
- **Runtime / Language:** Docker
- **Root Directory:** Leave blank / repository root (`.`) — **must** be repo root so `Dockerfile.demo` can build both `frontend/` and `backend/`
- **Dockerfile Path:** `./Dockerfile.demo`
- **Docker Command:** Default from `Dockerfile.demo` (`["/opt/venv/bin/python", "-u", "demo_server.py"]`)
- **Instances:** **`1` (Strict Singleton)** — session state (`sessions`, `allocated`, child processes, and ephemeral loopback MySQL/Redis) lives in process memory; horizontal scaling breaks session affinity unless redesigned with distributed state.
- **Health Check Path:** `/healthz`
- **Minimum Practical Instance Plan:** **Standard (`1 CPU / 2 GB RAM` — `1c-2gb`)** for `DEMO_CAPACITY=1`.
  - Footprint breakdown: Base ephemeral `mysqld` (`--performance-schema=0`, `--innodb-buffer-pool-size=32M`) ~90–130 MB + gateway process ~65 MB + active sandbox (`demo_instance` Uvicorn + in-process Celery worker + `redis-server` capped at `64mb` data memory) ~150–200 MB + seed temp files (`~6 MB`).
  - Increasing `DEMO_CAPACITY` to `2`–`3` concurrent evaluators is only recommended on `2 CPU / 4 GB+` plans after observing peak RAM/CPU under real traffic.

### Demo Service Environment Variables (Render Dashboard)

Do **not** add `MYSQL_*`, `DATABASE_URL`, `REDIS_URL`, `CLOUDINARY_*`, `SMTP_*`, or production `SESSION_SECRET` to the demo service.

```env
DEMO_ENABLED=1
DEMO_ORIGIN=https://ACTUAL-DEMO-SERVICE.onrender.com
DEMO_PUBLIC=https://sparelinkk.netlify.app
DEMO_SECONDS=3600
DEMO_IDLE=1200
DEMO_CAPACITY=1
DEMO_STARTS=10
DEMO_RESETS=3
```

> **Note:** Leave `PORT` unset on Render (Render injects `PORT` automatically; `demo_server.py` reads `PORT` dynamically and defaults to `8787` locally). Set `DEMO_ORIGIN` **only after** Render creates the service and assigns its exact HTTPS URL (no trailing slash).

---

## 3. Exact Netlify Production Frontend Configuration

Under **Netlify Site Configuration → Environment variables** for `https://sparelinkk.netlify.app` (Build & Runtime scopes):

```env
VITE_PUBLIC_ORIGIN=https://sparelinkk.netlify.app
VITE_DEMO_ORIGIN=https://ACTUAL-DEMO-SERVICE.onrender.com
```

1. Ensure [`netlify.toml`](../../netlify.toml) points `/api/*` to the real production backend (`https://sparelink-0eos.onrender.com/api/:splat`) and retains the SPA `/* -> /index.html` `200` fallback.
2. Trigger a **Clear cache and deploy site** on Netlify *after* setting both `VITE_PUBLIC_ORIGIN` and `VITE_DEMO_ORIGIN` (Vite bakes `VITE_*` variables into the bundle at `npm run build` time).
3. Verify on `https://sparelinkk.netlify.app/`:
   - **Explore Live Demo** renders in the hero CTA and top nav, linking to `https://ACTUAL-DEMO-SERVICE.onrender.com/demo`.
   - Clicking **Explore Live Demo** opens the isolated Render demo gateway (`sparelink-sandbox` meta tag present -> `demoURL` evaluates empty on the demo host to block recursive demo links).

---

## 4. Operational Rollback

To disable the public demo entry cleanly without affecting the production API/DB:
1. Clear or remove `VITE_DEMO_ORIGIN` in Netlify and trigger a redeploy (hides all **Explore Live Demo** links immediately).
2. Suspend or stop the `sparelink-demo` service on Render (terminates gateway and wipes `/tmp/demo` ephemeral sandbox schemas).
