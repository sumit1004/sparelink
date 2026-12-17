# Render services

Blueprint defines one Docker web service, one Celery worker, one Beat worker and Key Value. MySQL is not a managed Render database product. Use Railway MySQL or operate a custom Render private service on a paid persistent disk with backups and a tested restore plan. Do not run MySQL on ephemeral storage. See [Render private services](https://render.com/docs/private-services), [disks](https://render.com/docs/disks), [Key Value](https://render.com/docs/key-value), [background workers](https://render.com/docs/background-workers).

Deploy the API on the paid 0.5 CPU/512 MB plan or higher. The container accepts PORT and listens on 0.0.0.0. Health is /api/v1/health. Deploy Worker and Beat as distinct always-on background services. Beat must be singleton. Configure the exact same SESSION_SECRET, MYSQL_*, REDIS_URL, SMTP_*, Cloudinary credentials and public-origin values on API, Worker and Beat. SESSION_SECRET must match because background email links are signed by the worker and validated by the API. Connect REDIS_URL using the private TLS URL. Prefer paid persistent Key Value with noeviction since jobs need durability.

Run Alembic as an explicit one-off shell job before deploying schema-dependent app code. Do not automatically run migrations concurrently from each API/worker process. Use a production backup before each migration.

## Isolated Live Demo Web Service (`sparelink-demo`)

- **Runtime & Build:** Root-context Docker service using `./Dockerfile.demo` (builds `frontend/dist` and bundles Python 3, Ubuntu `mysql-server`, and `redis-server`). Do **not** merge into `./backend/Dockerfile`.
- **Single-Instance Requirement (`numInstances: 1`):** Stateful in-memory session registry + local loopback ephemeral `mysqld` and `redis-server` processes require strict single-instance operation (`DEMO_CAPACITY=1` on minimum `1c-2gb` / Standard plan).
- **Port & Health:** Reads Render `PORT` dynamically, binds gateway on `0.0.0.0`, trusts Render forwarded headers when `DEMO_ORIGIN` uses `https://`, and exposes `GET`/`HEAD /healthz`.
- **Strict Isolation:** Never add production `MYSQL_*`, `REDIS_URL`, `CLOUDINARY_*`, `SMTP_*`, or `SESSION_SECRET` to the demo service. Set only `DEMO_ENABLED=1`, `DEMO_ORIGIN`, `DEMO_PUBLIC=https://sparelinkk.netlify.app`, `DEMO_SECONDS=3600`, `DEMO_IDLE=1200`, `DEMO_CAPACITY=1`, `DEMO_STARTS=10`, and `DEMO_RESETS=3`.
