# Netlify frontend

Build base directory `frontend`, build command `npm run build`, preview command `npm run preview`, and publish directory `dist`.

- [`netlify.toml`](../../netlify.toml) proxies `/api/*` with status `200` (`force = true`) to the production Render backend (`https://sparelink-0eos.onrender.com/api/:splat`) and routes unmatched paths to `/index.html` for React Router SPA navigation.
- Set build-time environment variables in Netlify:
  - `VITE_PUBLIC_ORIGIN=https://sparelinkk.netlify.app`
  - `VITE_DEMO_ORIGIN=https://ACTUAL-DEMO-SERVICE.onrender.com` (set **after** creating the isolated Render demo service and observing its exact hostname; clear and redeploy to hide the Live Demo CTA cleanly).
- Verify cookie forwarding (`HttpOnly`, `Secure`, `SameSite`), CSRF header pass-through (`X-CSRF`, `X-Workspace`), and unbuffered SSE streaming against live Netlify after each deploy. Secret keys (MySQL, Upstash Redis, Cloudinary, SMTP, `SESSION_SECRET`) never belong in Netlify variables.
