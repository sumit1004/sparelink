# SpareLink UI Design System Specification

**Identity:** Industrial precision, operational clarity, urgent accountability.  
**Stack:** Pure CSS design tokens (`frontend/src/styles.css`), React 19, TypeScript, Vite 7, Lucide icons, lazy Recharts (`TrendsChart.tsx`), lazy Leaflet (`GeoMap.tsx`). No Tailwind or external CSS framework introduced.

---

## 1. Color & Semantic Token Palette

Defined at `:root` in [`frontend/src/styles.css`](file:///c:/Users/sumit/Desktop/sparelink/frontend/src/styles.css#L2-L12):

| Token | Hex | Role |
|---|---|---|
| `--navy` | `#14283f` | Authenticated sidebar rail, dark accent band, `RescuePreview` header, `Auth` left panel |
| `--navy-2` / `--navy-muted` | `#1d3552` / `#2a4566` | Sidebar interactive container fills & borders |
| `--accent` / `--accent-hover` | `#2563eb` / `#1d4ed8` | Primary interactive CTA buttons, active chart bars, focus rings |
| `--accent-ink` / `--accent-soft` | `#1e40af` / `#eff6ff` | High-contrast link ink & active tier/tab fill |
| `--bg` / `--surface` | `#f5f7fa` / `#ffffff` | Application canvas & elevated operational cards/panels |
| `--surface-2` / `--surface-hover` | `#f8fafc` / `#f1f5f9` | Secondary surfaces, hero backdrop, table header, hover fills |
| `--ink` / `--ink-2` / `--muted` | `#0f172a` / `#334155` / `#475569` | Primary headings, prose body copy, secondary labels (`>= 4.5:1` contrast) |
| `--border` / `--border-strong` | `#e2e8f0` / `#cbd5e1` | Structural dividers & form control borders |
| `--success` / `--warning` / `--critical` | `#15803d` / `#b45309` / `#b91c1c` | Verification/availability/error semantic ink paired with tint `-bg` & `-bd` tokens |

---

## 2. Typography, Spacing & Elevation Scale

- **Sans Stack:** `"Inter", "Segoe UI", system-ui, -apple-system, sans-serif` (`15px` base / `1.55` line-height).
- **Monospace Numerals (`.mono`, `.num`):** `ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace` with `font-variant-numeric: tabular-nums` across table numeric columns, KPI metrics, tier codes (`00`..`03`), and timestamps.
- **4px Grid Tokens:** `--s1: 4px`, `--s2: 8px`, `--s3: 12px`, `--s4: 16px`, `--s5: 20px`, `--s6: 24px`, `--s8: 32px`, `--s10: 40px`, `--s12: 48px`.
- **Border Radius:** `--r-sm: 4px` (badges/inputs), `--r-md: 6px` (buttons/nav), `--r-lg: 8px` (cards/tables/panels), `--r-xl: 12px` (auth cards/modals).
- **Motion & Z-Index:** Respectful `prefers-reduced-motion` safety, fast state transitions (`140ms`/`220ms`), explicit stacking order (`--z-sticky: 10`, `--z-header: 1100`, `--z-backdrop: 1150`, `--z-sidebar: 1200`, `--z-modal: 1400`, `--z-toast: 2000`).

---

## 3. Core Reusable Primitives

1. **KPI Metric Cards (`.metric-card`):** Semantic left accent stripe (`urgent` crimson, `ok` emerald, `active` blue) + muted metric label + `1.55rem` tabular-numeral readout.
2. **Non-Color Redundant Status Badges (`.badge`):** Crisp 6px status indicator dot (`::before`) + text label + bordered subtle fill for all lifecycle states (`draft`, `submitted`, `verified`, `critical`, `eligible`, `available`, `accepted`, `restored`, `rejected`, `expired`, `failed`).
3. **Hero Product Moment (`RescuePreview.tsx`):** Replaced decorative vector bearing with an interactive-styled, clearly badged **Illustrative Rescue Ladder Sequence** card showing Tier `00` (Internal), Tier `01` (Approved), Tier `02` (Local), Tier `03` (Peer), evidence/spec checkpoints, and `"Illustrative workflow preview only, not live customer data"`.
4. **Authentication Split Shell (`.authShell`):** Desktop dark navy product context rail + right centered white card (`520px`); mobile collapses the rail so the focused credential form is immediately above the fold.
5. **Responsive Workspace Shell (`.workspace`):** Sticky top header + collapsible dark navy sidebar (`248px` desktop -> modal slide drawer `< 1050px` with scroll-lock, Escape dismissal, and dim backdrop).
6. **Split-Pane Messages (`.msg-layout`):** `minmax(360px, 54%)` searchable conversation table paired side-by-side with scrollable thread history and attachment-enabled composer (`< 1050px` stacks cleanly cleanly for tablet/mobile).
