# Cloud Live Demo Architecture & Operations

SpareLink hosts the interactive evaluator sandbox (`backend/demo_server.py` + `backend/demo_instance.py`) as an independent Linux container image defined in [`Dockerfile.demo`](../../Dockerfile.demo).

## Isolation Guarantees

1. **Zero Production Footprint:** `demo_server.py` constructs a stripped environment (`SAFE`) without `.env`, `DATABASE_URL`, `MYSQL_*`, `REDIS_URL`, `CLOUDINARY_*`, `SMTP_*`, or `SESSION_SECRET`. `demo_instance.py` / `app/core.py` fail closed on startup if any forbidden provider prefix (`SMTP_`, `S3_`, `AWS_`, `CLOUDINARY_`, `PUSH_`, `GEOCODER_`, `ROUTER_`, `CELERY_`) is present.
2. **Process & Network Boundaries:** Only the FastAPI gateway listens on `0.0.0.0:$PORT` in hosted mode. Ephemeral MySQL (`127.0.0.1:13387`), per-session Redis 7+ (`127.0.0.1:<ephemeral>`), and per-session `demo_instance` workers (`127.0.0.1:<ephemeral>`) bind strictly to loopback.
3. **Frontend Presentation Gate (`frontend/src/demoConfig.ts`):** Normalizes `VITE_PUBLIC_ORIGIN` and `VITE_DEMO_ORIGIN`, strips trailing slashes safely, rejects malformed URLs / credentials / paths, enforces exact origin match with `location.origin`, requires distinct hostnames, requires `https://` in hosted builds (or `http://127.0.0.1:8787` locally), and disables entry when `<meta name="sparelink-sandbox">` is present.
4. **Render Deployment Target:** Deployed manually as a single-instance (`numInstances: 1`) Docker Web Service on Render (`1c-2gb` minimum for `DEMO_CAPACITY=1`) with health probe `/healthz`. See [DEMO_DEPLOYMENT_GUIDE.md](../demo/DEMO_DEPLOYMENT_GUIDE.md) and [RENDER_SETUP.md](RENDER_SETUP.md).
