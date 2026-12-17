# Remaining manual deployment steps

- [x] Update [`netlify.toml`](../../netlify.toml) `/api/*` rewrite target to `https://sparelink-0eos.onrender.com/api/:splat` and harden `frontend/src/demoConfig.ts` + `frontend/package.json` (`preview` script).
- [x] Build production [`Dockerfile.demo`](../../Dockerfile.demo) + hosted Linux Render support in `backend/demo_server.py` and idempotent migration `003_cloudinary.py`.
- [ ] Review and commit source changes (`Dockerfile.demo`, `demo_server.py`, `demoConfig.ts`, `003_cloudinary.py`, docs). Push only after authorization.
- [ ] Create Cloudinary production product environment and private delivery permissions.
- [ ] Verify authenticated raw PDF support, upload/download/delete and SDK signed URL expiry.
- [ ] Inventory any historical S3 objects and plan a checksummed migration before storage cutover.
- [ ] Create persistent Railway MySQL database and restricted user. Configure backups and test restore.
- [ ] Create paid Render Key Value with persistence and noeviction.
- [ ] Deploy Render Blueprint. Set provider URLs, SMTP, public origins and secrets.
- [ ] Run Alembic and bootstrap administrator once.
- [ ] Configure Netlify `VITE_PUBLIC_ORIGIN=https://sparelinkk.netlify.app` and `VITE_DEMO_ORIGIN=https://ACTUAL-DEMO-SERVICE.onrender.com`, trigger clear-cache deploy, and verify same-origin `/api/*` proxy, cookies, CSRF, SSE, and **Explore Live Demo** entry.
- [ ] Create standalone `sparelink-demo` Render Docker web service (`1c-2gb`, `numInstances: 1`, health check `/healthz`, root directory `.`, Dockerfile `./Dockerfile.demo`) and set `DEMO_ORIGIN` to the Render-assigned `https://...onrender.com` URL.
- [ ] Run live end-to-end flows, file access tests, backups, restore and monitoring checks.
- [ ] Publish live URLs only after deployment succeeds.
