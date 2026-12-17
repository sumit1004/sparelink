# Environment variables

Configure secrets in Render service groups. Never add secrets to Netlify VITE variables.

| Variable | Required | Purpose |
| --- | --- | --- |
| ENVIRONMENT | production | Enables HTTPS and production storage validation. |
| SPARELINK_MODE | docker | Skips dotenv loading. |
| MYSQL_HOST, MYSQL_PORT, MYSQL_DATABASE, MYSQL_USER, MYSQL_PASSWORD | Yes | Railway MySQL connection. |
| REDIS_URL | Yes | Private Render Key Value TLS URL for Celery, cache and SSE. |
| SESSION_SECRET | Yes | Random 32+ character signing key. Generate independently per environment. |
| APP_URL | Yes | Public Netlify origin, HTTPS. |
| ALLOWED_ORIGINS | Yes | Exact comma-separated HTTPS origins. |
| TRUST_PROXY | Yes | Set 1 only behind trusted Render proxy. |
| STORAGE_PROVIDER | Yes | cloudinary in production. |
| CLOUDINARY_CLOUD_NAME, CLOUDINARY_API_KEY, CLOUDINARY_API_SECRET | Yes | Backend-only Cloudinary credentials. |
| CLOUDINARY_FOLDER | Yes | Production asset prefix. Demo must use a separate Cloudinary product environment or folder and credentials. |
| SIGNED_DOWNLOAD_SECONDS | Optional | Signed private download lifetime. Default 120 seconds. |
| MAX_UPLOAD_MB | Optional | Upload cap. Default 12 MB. |
| SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_FROM | For real identity mail | Existing transactional provider. Use TLS submission and a verified sender. |
| GEOCODER_URL, GEOCODER_* | Optional | Location lookup provider. |
| ROUTER_URL, ROUTER_* | Optional | Route calculation. |
| PUSH_WEBHOOK, PUSH_SECRET | Optional | Trusted push endpoint. |
| MAP_TILES, MAP_CREDIT | Optional | Publicly deliverable map tiles and attribution. |
| ORPHAN_HOURS | Optional | Pending upload cleanup horizon. |
| CELERY_CONCURRENCY | Optional | Worker concurrency. |

Netlify gets `VITE_PUBLIC_ORIGIN` (`https://sparelinkk.netlify.app`) and optionally `VITE_DEMO_ORIGIN` (`https://ACTUAL-DEMO-SERVICE.onrender.com`) only. Frontend API requests use same-origin `/api` through Netlify proxy. Never provide `CLOUDINARY_API_SECRET` or server secrets to Vite.

## Isolated Live Demo Gateway (`sparelink-demo`)

Configure on the standalone Render `sparelink-demo` web service only (never attach production DB, Upstash Redis, Cloudinary, SMTP, or `SESSION_SECRET`):

| Variable | Value / Purpose |
| --- | --- |
| `DEMO_ENABLED` | `1` (required to enable the gateway) |
| `DEMO_ORIGIN` | Assigned Render HTTPS origin (e.g., `https://ACTUAL-DEMO-SERVICE.onrender.com`, no trailing slash) |
| `DEMO_PUBLIC` | Exact Netlify origin (`https://sparelinkk.netlify.app`) |
| `DEMO_SECONDS` | Max sandbox session TTL in seconds (`3600`, max `10800`) |
| `DEMO_IDLE` | Inactivity expiration seconds (`1200`) |
| `DEMO_CAPACITY` | Max concurrent active sandboxes (`1` recommended on Render `1c-2gb`) |
| `DEMO_STARTS` | Max sandbox starts per IP per 10 minutes (`10`) |
| `DEMO_RESETS` | Max sandbox resets per session per 5 minutes (`3`) |
