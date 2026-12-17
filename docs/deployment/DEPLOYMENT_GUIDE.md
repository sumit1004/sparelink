# SpareLink deployment guide

Deployment has not been performed. Required accounts, service URLs and Cloudinary credentials are operator supplied. Start with GitHub, then Cloudinary, Railway MySQL, Render Key Value and services, finally Netlify.

1. Review `git status --short`, scan secrets and ensure no local .env files are staged. Connect GitHub and confirm the SpareLink CI workflow passes. Commit source changes only after review. Push only when authorized.
2. Create a Cloudinary product environment. Store credentials as Render secrets. See [Cloudinary](CLOUDINARY_SETUP.md).
3. Create a Railway MySQL 8 service with persistent storage and backups, database and restricted app account. Keep it in a region near Render. See [database](DATABASE_SETUP.md).
4. Create Render Key Value, paid plan with persistence and no-eviction policy. Copy its private TLS connection URL.
5. Create Render Blueprint from render.yaml. Set MYSQL_*, REDIS_URL, APP_URL, ALLOWED_ORIGINS, Cloudinary and SMTP values in Render. Apply migration as one-off `python -m alembic upgrade head` before traffic. Bootstrap the initial admin once with `python -m app.bootstrap` from a one-off shell.
6. Deploy Netlify site from this repository. Base `frontend`, build `npm run build`, publish `dist`. Set `VITE_PUBLIC_ORIGIN=https://sparelinkk.netlify.app` and `VITE_DEMO_ORIGIN` (after `sparelink-demo` is created on Render). [`netlify.toml`](../../netlify.toml) proxies `/api/*` to `https://sparelink-0eos.onrender.com/api/:splat`.
7. Verify API health, auth cookie through same-origin proxy, registration, onboarding, real verification mail, synthetic Cloudinary file upload/download, worker and Beat heartbeats, SSE and responsive pages.
8. Deploy the isolated Live Demo as a standalone single-instance (`numInstances: 1`) Docker web service (`sparelink-demo`) on Render using [`Dockerfile.demo`](../../Dockerfile.demo) from repo root (`healthCheckPath: /healthz`, `1c-2gb` minimum plan) with zero production DB, Redis, Cloudinary, or SMTP variables. See [DEMO_DEPLOYMENT_GUIDE.md](../demo/DEMO_DEPLOYMENT_GUIDE.md).

Before changing existing attachment delivery, run Alembic migration 003, make a database and source-file backup, and from `backend/` use `python migrate_assets.py` in dry-run then `python migrate_assets.py --apply` mode. It retains local/S3 originals and checks bytes before changing each record to Cloudinary. For old S3 rows, install `requirements-legacy-s3.txt`. Do not switch production traffic to Cloudinary until the migration and cross-business access smoke tests pass.

Exact resource prices change by region and plan. Consult current provider dashboards before purchase. See [costs](COST_ESTIMATE.md) and [remaining manual actions](READY_TO_DEPLOY_CHECKLIST.md).
