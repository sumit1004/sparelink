# SpareLink Page & Redesign Coverage Matrix

**Audit Date:** 2026-12-17  
**Total Unique Discovered Route Patterns:** `66` (`16` Public/Error + `6` Auth + `8` Workspace + `15` Factory + `10` Supplier/Dealer + `11` Admin)

---

| Area | Route Pattern | Functional Verification | Visual Verification | Redesign Scope |
|---|---|---|---|---|
| Public | `/` | `qa-public-auth.mjs` | `landing-desktop.png`, `landing-mobile.png` | Replaced `Bearing.tsx` with `RescuePreview.tsx`, redesigned hero, trust band, interactive ladder |
| Public | `/how-it-works` | `qa-public-auth.mjs`, `qa-responsive-visual.mjs` | `qa-responsive-visual.mjs` | Structured editorial walkthrough + single `<h1>` |
| Public | `/for-factories`, `/for-buyers` | `qa-public-auth.mjs`, `qa-responsive-visual.mjs` | `qa-responsive-visual.mjs` | Dedicated buyer copy + CTA linking cleanly to `/register` |
| Public | `/for-suppliers` | `qa-public-auth.mjs` | Rendered & checked | Pre-selects `?kind=supplier` registration workflow |
| Public | `/pricing`, `/terms`, `/privacy` | `qa-public-auth.mjs`, `qa-full-e2e.mjs` | Rendered & checked | Dynamic admin-published public content cards (`prose`) |
| Public | `/security`, `/faq`, `/about` | `qa-public-auth.mjs`, `qa-responsive-visual.mjs` | Rendered & checked | Dedicated FAQ accordion (`details/summary`) + architecture disclosures |
| Public | `/contact` | `qa-public-auth.mjs` | Rendered & checked | Validated persistent contact form |
| Public | `/denied`, `/error`, `/maintenance`, `*` (`/404`) | `qa-public-auth.mjs` | Rendered & checked | Consistent constrained recovery page + Home action |
| Auth | `/login`, `/register`, `/forgot`, `/reset`, `/verify`, `/invite` | `qa-public-auth.mjs`, `onboarding-audit.mjs` | `login.png`, `register.png` | Split `.authShell` (dark navy context panel + 520px form card; mobile compact) |
| Workspace | `/app`, `/app/workspaces` | `qa-roles-workflows.mjs`, `onboarding-audit.mjs` | Rendered & checked | Role-aware home routing & multi-workspace switch |
| Workspace | `/app/onboarding` | `onboarding-audit.mjs`, `qa-full-e2e.mjs` | `onboarding.png` | Step progress bar (`X of 8`), clean step states (`active`, `done`, `locked`) |
| Workspace | `/app/messages` | `qa-full-e2e.mjs`, `live-audit.mjs` | `messages.png` | Side-by-side `.msg-layout` conversation table + thread & SSE live updates |
| Workspace | `/app/notifications`, `/app/team`, `/app/support` | `qa-full-e2e.mjs`, `qa-roles-workflows.mjs` | `browser-audit.mjs` | Standardized `.panel-head`, tables, timeline feeds |
| Workspace | `/app/settings` | `qa-full-e2e.mjs`, `onboarding-audit.mjs` | `settings.png` | Distinct 2-column Account + Preferences/Security grid + Organization section |
| Factory | `/app/factory/overview` | `qa-full-e2e.mjs`, `browser-audit.mjs` | `factory-overview.png`, `tablet-factory-overview.png`, `mobile-factory-overview.png` | Accent-striped `.metric-card`, lazy Recharts monthly volume, Rescue Ladder bars |
| Factory | `/app/factory/breakdowns`, `.../new`, `.../:id`, `.../:id/compare` | `actions-audit.mjs`, `qa-roles-workflows.mjs` | `factory-breakdown-detail.png`, `factory-compare.png` | Structured header badges, timeline, shortlist compare & reserve actions |
| Factory | `/app/factory/machines`, `.../:id`, `inventory`, `.../:id` | `qa-full-e2e.mjs`, `actions-audit.mjs` | `factory-inventory.png` | `.panel-head` sections, tabular counts, CSV batch uploader + rules helper |
| Factory | `/app/factory/network`, `reservations`, `fulfillment`, `approvals`, `restoration`, `reports` | `qa-roles-workflows.mjs`, `transaction-audit.mjs`, `browser-audit.mjs` | `browser-audit.mjs` (`440` checks) | Tabbed network view + lazy `GeoMap`, workflow tables, export/filters |
| Supplier | `/app/supplier/overview`, `requests`, `.../:id`, `offers`, `inventory`, `.../:id`, `network`, `reservations`, `fulfillment`, `performance` | `qa-full-e2e.mjs`, `qa-roles-workflows.mjs`, `transaction-audit.mjs` | `supplier-overview.png`, `supplier-request-detail.png`, `dealer-dashboard.png` | Unified industrial design system tailored for incoming enquiries & offers |
| Admin | `/app/admin/overview`, `businesses`, `users`, `categories`, `routing`, `requests`, `reservations`, `jobs`, `support`, `content`, `audit` | `qa-full-e2e.mjs`, `browser-audit.mjs` (`11` routes) | `admin-overview.png`, `admin-businesses.png` | Governance console sidebar pill, administrative timeline, searchable tables |
