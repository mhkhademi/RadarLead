import React from 'react'
import {
  Radar,
  Search,
  MapPin,
  Loader2,
  AlertTriangle,
  Zap,
  Scale,
  Scissors,
  Stethoscope,
  Home,
  Utensils,
} from 'lucide-react'
import { formatFaNum } from '../api'
import RadarPulse from './RadarPulse'

const QUICK_PRESETS = [
  { query: 'وکیل', city: 'همدان', icon: Scale },
  { query: 'مزون', city: 'تهران', icon: Scissors },
  { query: 'دندانپزشک', city: 'شیراز', icon: Stethoscope },
  { query: 'املاک', city: 'اصفهان', icon: Home },
  { query: 'کافه', city: 'مشهد', icon: Utensils },
]

export default function SearchHero({
  query,
  city,
  scanDepth,
  selectedSourcesCount,
  starting,
  isScanning,
  leadsCount,
  errorMsg,
  onQueryChange,
  onCityChange,
  onDepthChange,
  onSubmit,
}) {
  return (
    <section className="relative overflow-hidden rounded-3xl border border-slate-200/80 dark:border-slate-800/90 bg-white/80 dark:bg-slate-900/65 glass-card p-6 sm:p-8 shadow-2xl shadow-slate-950/10 dark:shadow-black/40">
      <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-l from-transparent via-indigo-500/70 to-transparent" />

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
        <div className="lg:col-span-8 space-y-6">
          <div className="space-y-3">
            <div className="inline-flex items-center gap-2 text-xs font-bold px-3.5 py-1.5 rounded-full bg-indigo-500/10 text-indigo-500 dark:text-indigo-300 border border-indigo-500/25">
              <Zap className="w-3.5 h-3.5" /> موتور کشف هم‌زمان • {formatFaNum(selectedSourcesCount)} منبع فعال
            </div>
            <h2 className="text-3xl sm:text-4xl font-extrabold tracking-tight leading-tight">
              <span className="bg-gradient-to-l from-slate-900 via-indigo-700 to-purple-600 dark:from-white dark:via-indigo-200 dark:to-emerald-300 bg-clip-text text-transparent">
                بانک مشتریان بالقوه شهرت
              </span>
              <br />
              <span className="text-slate-700 dark:text-slate-200 text-2xl sm:text-3xl">
                دقیق، ادغام‌شده و آماده تماس
              </span>
            </h2>
            <p className="text-sm text-slate-500 dark:text-slate-400 max-w-2xl leading-relaxed">
              فقط صنف و شهر رو وارد کن؛ رادار لید هم‌زمان نقشه‌ها، گوگل، مراجع تخصصی هر صنف، دایرکتوری‌ها، دیوار و شیپور رو اسکن می‌کنه، تکراری‌ها رو ادغام می‌کنه و خروجی Excel حرفه‌ای می‌ده.
            </p>
          </div>

          <form onSubmit={onSubmit} className="space-y-4">
            <div className="p-2 rounded-2xl border border-slate-200 dark:border-slate-700/80 bg-slate-50/90 dark:bg-slate-950/90 shadow-inner grid grid-cols-1 md:grid-cols-12 gap-2">
              <div className="md:col-span-5 relative">
                <Search className="w-4 h-4 text-indigo-400 absolute right-3.5 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  value={query}
                  onChange={(e) => onQueryChange(e.target.value)}
                  placeholder="حوزه شغلی (مثلاً: وکیل، مزون، دکتر)"
                  className="w-full rounded-xl bg-transparent pr-10 pl-3 py-3 text-sm font-medium focus:outline-none placeholder:text-slate-400"
                />
              </div>
              <div className="md:col-span-4 relative md:border-r border-slate-200 dark:border-slate-800">
                <MapPin className="w-4 h-4 text-emerald-400 absolute right-3.5 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  value={city}
                  onChange={(e) => onCityChange(e.target.value)}
                  placeholder="شهر یا چند شهر (مثلاً: همدان، ملایر)"
                  className="w-full rounded-xl bg-transparent pr-10 pl-3 py-3 text-sm font-medium focus:outline-none placeholder:text-slate-400"
                />
              </div>
              <button
                type="submit"
                disabled={starting}
                className="md:col-span-3 flex items-center justify-center gap-2 rounded-xl bg-gradient-to-l from-indigo-600 via-purple-600 to-indigo-500 hover:brightness-110 text-white font-bold text-sm py-3 shadow-lg shadow-indigo-600/30 transition disabled:opacity-60"
              >
                {starting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Radar className="w-4 h-4" />}
                شروع اسکن
              </button>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-1.5 bg-slate-100/90 dark:bg-slate-950/90 p-1 rounded-full border border-slate-200 dark:border-slate-800">
                <span className="text-[11px] text-slate-400 px-2">عمق اسکن:</span>
                {[
                  ['fast', 'سریع'],
                  ['standard', 'استاندارد'],
                  ['deep', 'عمیق محله‌ای'],
                ].map(([id, lbl]) => (
                  <button
                    key={id}
                    type="button"
                    onClick={() => onDepthChange(id)}
                    className={`text-xs px-3 py-1 rounded-full font-bold transition ${
                      scanDepth === id
                        ? 'bg-indigo-600 text-white shadow'
                        : 'text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
                    }`}
                  >
                    {lbl}
                  </button>
                ))}
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <span className="text-[11px] text-slate-400 font-medium">پیشنهاد سریع:</span>
                {QUICK_PRESETS.map((p) => {
                  const Icon = p.icon
                  return (
                    <button
                      key={p.query}
                      type="button"
                      onClick={() => {
                        onQueryChange(p.query)
                        onCityChange(p.city)
                      }}
                      className="inline-flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-full bg-slate-100 dark:bg-slate-800/80 hover:bg-indigo-500/15 hover:text-indigo-400 border border-slate-200 dark:border-slate-700/80 transition"
                    >
                      <Icon className="w-3.5 h-3.5" />
                      {p.query} • {p.city}
                    </button>
                  )
                })}
              </div>
            </div>
          </form>

          {errorMsg && (
            <div className="text-xs text-rose-400 bg-rose-500/10 border border-rose-500/30 px-4 py-2.5 rounded-xl flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 shrink-0" /> {errorMsg}
            </div>
          )}
        </div>

        <div className="lg:col-span-4 flex flex-col items-center justify-center">
          <RadarPulse active={Boolean(isScanning)} count={leadsCount} sourcesCount={selectedSourcesCount} />
        </div>
      </div>
    </section>
  )
}
