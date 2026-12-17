// Presentation only. The gateway authenticates every sandbox operation independently.
export const sandbox=!!document.querySelector('meta[name="sparelink-sandbox"]')
const origin=import.meta.env.VITE_DEMO_ORIGIN || ''
export const demoURL=!sandbox && location.origin===import.meta.env.VITE_PUBLIC_ORIGIN &&
 (origin==='http://127.0.0.1:8787' || /^https:\/\/[a-z0-9.-]+$/.test(origin)) &&
 new URL(origin).hostname!==location.hostname ? origin+'/demo' : ''
