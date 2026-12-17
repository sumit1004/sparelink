// Presentation only. The gateway authenticates every sandbox operation independently.
function normalizeOrigin(value: unknown): string {
 if (typeof value !== 'string') return ''
 const raw = value.trim()
 if (!raw) return ''
 try {
  const parsed = new URL(raw)
  if ((parsed.protocol !== 'http:' && parsed.protocol !== 'https:')
   || parsed.username || parsed.password || parsed.search || parsed.hash
   || (parsed.pathname !== '' && parsed.pathname !== '/')) {
   return ''
  }
  return parsed.origin.toLowerCase()
 } catch {
  return ''
 }
}

export const sandbox = !!document.querySelector('meta[name="sparelink-sandbox"]')
const publicOrigin = normalizeOrigin(import.meta.env.VITE_PUBLIC_ORIGIN)
const origin = normalizeOrigin(import.meta.env.VITE_DEMO_ORIGIN)
const validDemoOrigin = origin === 'http://127.0.0.1:8787' || /^https:\/\/[a-z0-9.-]+$/.test(origin)
let distinctHost = false
if (validDemoOrigin) {
 try {
  distinctHost = new URL(origin).hostname !== location.hostname.toLowerCase()
 } catch {
  distinctHost = false
 }
}
export const demoURL = !sandbox && !!publicOrigin && location.origin.toLowerCase() === publicOrigin && validDemoOrigin && distinctHost
 ? origin + '/demo'
 : ''
