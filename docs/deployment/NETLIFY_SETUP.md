# Netlify frontend

Build base directory frontend, build command npm run build and publish directory dist. Configure same-origin /api rewrite in netlify.toml to the actual Render HTTPS domain. Replace YOUR-RENDER-API with the deployed hostname and confirm Netlify accepts cookie forwarding for the selected plan. Never proxy SSE through a layer that buffers the event stream.

The browser then sees same-origin cookie requests while backend middleware accepts the exact Netlify APP_URL. Configure HTTPS and custom domain after site creation. SPA fallback routes to index.html. VITE_PUBLIC_ORIGIN is public. Cloudinary secrets never belong in Netlify.

Cookie and proxy behavior must be tested against actual Netlify before claiming cross-domain readiness. If Netlify proxy cannot preserve Set-Cookie and streaming, use a same-site custom domain gateway or serve frontend and API under one parent domain with Secure SameSite cookies.
