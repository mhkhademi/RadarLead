const BASE = '/api'

export async function apiGet(path) {
  const res = await fetch(`${BASE}${path}`)
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  return res.json()
}

export async function apiPost(path, body) {
  const res = await fetch(`${BASE}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  return res.json()
}

export async function apiPut(path, body) {
  const res = await fetch(`${BASE}${path}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  return res.json()
}

export async function apiPatch(path, body) {
  const res = await fetch(`${BASE}${path}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  return res.json()
}

export async function apiDelete(path) {
  const res = await fetch(`${BASE}${path}`, { method: 'DELETE' })
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  return res.json()
}

export const SOURCE_META = {
  ai_search: { label: 'جستجوی هوشمند AI', color: 'bg-indigo-500/20 text-indigo-300 border-indigo-500/40' },
  maps_osm: { label: 'نقشه OSM', color: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30' },
  maps_neshan: { label: 'نقشه نشان', color: 'bg-teal-500/15 text-teal-400 border-teal-500/30' },
  maps_balad: { label: 'نقشه بلد', color: 'bg-lime-500/15 text-lime-400 border-lime-500/30' },
  google_serp: { label: 'گوگل / وب', color: 'bg-blue-500/15 text-blue-400 border-blue-500/30' },
  vertical_sites: { label: 'مراجع صنفی', color: 'bg-purple-500/15 text-purple-400 border-purple-500/30' },
  directories: { label: 'دایرکتوری‌ها', color: 'bg-amber-500/15 text-amber-400 border-amber-500/30' },
  online_shops: { label: 'آنلاین‌شاپ‌ها', color: 'bg-fuchsia-500/15 text-fuchsia-400 border-fuchsia-500/30' },
  b2b_hiring: { label: 'B2B / استخدام', color: 'bg-violet-500/15 text-violet-400 border-violet-500/30' },
  divar: { label: 'دیوار', color: 'bg-rose-500/15 text-rose-400 border-rose-500/30' },
  sheypoor: { label: 'شیپور', color: 'bg-sky-500/15 text-sky-400 border-sky-500/30' },
  imported: { label: 'فایل ورودی', color: 'bg-cyan-500/15 text-cyan-400 border-cyan-500/30' },
}

export const SIGNAL_META = {
  no_site_has_mobile: { label: 'بدون سایت + موبایل', color: 'bg-amber-500/15 text-amber-300 border-amber-500/30' },
  no_site_has_ig: { label: 'بدون سایت + اینستا', color: 'bg-pink-500/15 text-pink-300 border-pink-500/30' },
  ssl_missing: { label: 'بدون SSL', color: 'bg-rose-500/15 text-rose-300 border-rose-500/30' },
  slow_site: { label: 'سایت کند', color: 'bg-orange-500/15 text-orange-300 border-orange-500/30' },
  has_enamad: { label: 'دارای اینماد', color: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30' },
  has_payment: { label: 'درگاه پرداخت', color: 'bg-teal-500/15 text-teal-300 border-teal-500/30' },
  hiring_growth: { label: 'در حال استخدام (رشد)', color: 'bg-violet-500/15 text-violet-300 border-violet-500/30' },
  online_shop: { label: 'فروشگاه آنلاین', color: 'bg-fuchsia-500/15 text-fuchsia-300 border-fuchsia-500/30' },
  multi_source_verified: { label: 'تأیید چندمنبعی', color: 'bg-sky-500/15 text-sky-300 border-sky-500/30' },
}

export function getSignalMeta(sig) {
  if (typeof sig === 'string' && sig.startsWith('tech:')) {
    return { label: `فناوری: ${sig.slice(5)}`, color: 'bg-indigo-500/15 text-indigo-300 border-indigo-500/30' }
  }
  return SIGNAL_META[sig] || { label: sig, color: 'bg-slate-500/15 text-slate-300 border-slate-500/30' }
}

export const LEAD_STATUS_META = {
  new: { label: 'جدید', badge: 'bg-slate-500/15 text-slate-300 border-slate-500/30' },
  contacted: { label: 'تماس گرفته شد', badge: 'bg-blue-500/15 text-blue-400 border-blue-500/30' },
  followup: { label: 'در حال پیگیری', badge: 'bg-amber-500/15 text-amber-400 border-amber-500/30' },
  won: { label: 'مشتری شده', badge: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30' },
  irrelevant: { label: 'نامربوط', badge: 'bg-rose-500/15 text-rose-400 border-rose-500/30' },
}

export function formatFaNum(val) {
  return Number(val || 0).toLocaleString('fa-IR')
}

export function formatPhone(phone) {
  if (!phone) return ''
  const d = String(phone).replace(/\D/g, '')
  if (d.length === 11 && d.startsWith('09')) {
    return `${d.slice(0, 4)}-${d.slice(4, 7)}-${d.slice(7)}`
  }
  if (d.length === 11 && d.startsWith('0')) {
    return `${d.slice(0, 3)}-${d.slice(3)}`
  }
  return phone
}

export function scoreColor(score) {
  if (score >= 70) return 'text-emerald-400 bg-emerald-500/15 border-emerald-500/30'
  if (score >= 45) return 'text-amber-400 bg-amber-500/15 border-amber-500/30'
  return 'text-slate-400 bg-slate-500/15 border-slate-500/30'
}

/**
 * Universal Hot Lead criteria (industry-agnostic):
 * Has direct mobile number + high completeness score (>= 60) OR confirmed across 2+ sources.
 */
export function isHotProspect(lead) {
  if (!lead) return false
  const hasMobile = Array.isArray(lead.mobiles) && lead.mobiles.length > 0
  const score = Number(lead.score || 0)
  const multiSource = Array.isArray(lead.sources) && lead.sources.length >= 2
  return hasMobile && (score >= 60 || multiSource)
}
