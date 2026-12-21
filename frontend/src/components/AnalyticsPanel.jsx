import React, { useMemo } from 'react'
import { BarChart3 } from 'lucide-react'
import { formatFaNum, isHotProspect, SOURCE_META } from '../api'

const BAR_COLORS = {
  ai_search: 'from-indigo-500 to-purple-500',
  maps_osm: 'from-emerald-500 to-teal-400',
  maps_neshan: 'from-teal-500 to-cyan-400',
  google_serp: 'from-blue-500 to-indigo-400',
  vertical_sites: 'from-purple-500 to-fuchsia-400',
  directories: 'from-amber-500 to-orange-400',
  divar: 'from-rose-500 to-pink-400',
  sheypoor: 'from-sky-500 to-blue-400',
}

export default function AnalyticsPanel({ leads }) {
  const { sourceBreakdown, coverage } = useMemo(() => {
    const total = Math.max(1, leads.length)
    const counts = {}
    let withMobile = 0
    let withLandline = 0
    let withoutSite = 0
    let withIG = 0
    let hot = 0

    leads.forEach((l) => {
      if (l.mobiles?.length > 0) withMobile += 1
      if (l.landlines?.length > 0) withLandline += 1
      if (!l.website) withoutSite += 1
      if (l.instagram) withIG += 1
      if (isHotProspect(l)) hot += 1
      ;(l.sources || []).forEach((s) => {
        counts[s] = (counts[s] || 0) + 1
      })
    })

    const srcList = Object.entries(counts)
      .map(([id, cnt]) => ({
        id,
        label: SOURCE_META[id]?.label || id,
        count: cnt,
        pct: Math.round((cnt / total) * 100),
      }))
      .sort((a, b) => b.count - a.count)

    const cov = [
      { label: 'دارای موبایل', value: withMobile, pct: Math.round((withMobile / total) * 100), color: 'bg-emerald-500' },
      { label: 'دارای تلفن ثابت', value: withLandline, pct: Math.round((withLandline / total) * 100), color: 'bg-blue-500' },
      { label: 'بدون وب‌سایت', value: withoutSite, pct: Math.round((withoutSite / total) * 100), color: 'bg-amber-500' },
      { label: 'دارای اینستاگرام', value: withIG, pct: Math.round((withIG / total) * 100), color: 'bg-pink-500' },
      { label: 'لید داغ', value: hot, pct: Math.round((hot / total) * 100), color: 'bg-indigo-500' },
    ]
    return { sourceBreakdown: srcList, coverage: cov }
  }, [leads])

  if (!leads || leads.length === 0) return null

  return (
    <section className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white/85 dark:bg-slate-900/75 glass-card p-5 grid grid-cols-1 lg:grid-cols-2 gap-6">
      {/* Source share */}
      <div className="space-y-3">
        <h3 className="text-xs font-extrabold flex items-center gap-1.5 text-slate-700 dark:text-slate-200">
          <BarChart3 className="w-4 h-4 text-indigo-400" /> سهم هر منبع از لیدهای یکتا
        </h3>
        <div className="space-y-2.5">
          {sourceBreakdown.map((item) => (
            <div key={item.id} className="space-y-1">
              <div className="flex items-center justify-between text-[11px]">
                <span className="font-bold text-slate-700 dark:text-slate-200">{item.label}</span>
                <span className="text-slate-400 tabular-nums">
                  {formatFaNum(item.count)} مورد ({formatFaNum(item.pct)}٪)
                </span>
              </div>
              <div className="h-2 rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
                <div
                  className={`h-full rounded-full bg-gradient-to-l ${BAR_COLORS[item.id] || 'from-indigo-500 to-purple-500'} transition-all duration-500`}
                  style={{ width: `${Math.max(4, item.pct)}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Data completeness breakdown */}
      <div className="space-y-3">
        <h3 className="text-xs font-extrabold text-slate-700 dark:text-slate-200">
          نرخ تکمیل و کیفیت اطلاعات
        </h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {coverage.map((c) => (
            <div
              key={c.label}
              className="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-950/60 p-3 space-y-2"
            >
              <div className="flex items-center justify-between text-xs">
                <span className="text-slate-500 dark:text-slate-400">{c.label}</span>
                <span className="font-extrabold tabular-nums">{formatFaNum(c.pct)}٪</span>
              </div>
              <div className="h-1.5 rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
                <div
                  className={`h-full rounded-full ${c.color} transition-all duration-500`}
                  style={{ width: `${Math.max(2, c.pct)}%` }}
                />
              </div>
              <div className="text-[11px] text-slate-400">
                {formatFaNum(c.value)} از {formatFaNum(leads.length)} لید
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  )
}
