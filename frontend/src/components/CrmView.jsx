import React, { useEffect, useState } from 'react'
import { Users, Smartphone, Phone, MapPin, Flame, StickyNote } from 'lucide-react'
import { apiGet, formatFaNum, formatPhone, isHotProspect, LEAD_STATUS_META, scoreColor } from '../api'

export default function CrmView({ onSelectLead, refreshToken }) {
  const [statusFilter, setStatusFilter] = useState('all')
  const [search, setSearch] = useState('')
  const [data, setData] = useState({ counts: { total: 0, contacted: 0, followup: 0, won: 0, irrelevant: 0 }, leads: [] })
  const [loading, setLoading] = useState(true)

  const load = () => {
    setLoading(true)
    apiGet(`/crm/leads?status=${statusFilter}`)
      .then(setData)
      .catch(() => {})
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    load()
  }, [statusFilter, refreshToken])

  const filtered = (data.leads || []).filter((l) => {
    if (!search.trim()) return true
    const q = search.trim().toLowerCase()
    const hay = `${l.name} ${l.city} ${l.job_query || ''} ${l.notes || ''} ${(l.mobiles || []).join(' ')}`.toLowerCase()
    return hay.includes(q)
  })

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-extrabold flex items-center gap-2">
            <Users className="w-5 h-5 text-indigo-400" /> پیگیری مشتریان (CRM ساده)
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            همه‌ی لیدهایی که از اسکن‌های مختلف وضعیتشون رو تغییر دادی، یک‌جا اینجا مدیریت کن.
          </p>
        </div>
        <input
          type="text"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="جستجو در نام، یادداشت یا شماره..."
          className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 px-3.5 py-2 text-xs w-64"
        />
      </div>

      {/* Stage KPI Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
        {[
          { key: 'all', label: 'کل پیگیری‌ها', count: data.counts.total, color: 'text-indigo-400' },
          { key: 'contacted', label: 'تماس گرفته شد', count: data.counts.contacted, color: 'text-blue-400' },
          { key: 'followup', label: 'در حال پیگیری', count: data.counts.followup, color: 'text-amber-400' },
          { key: 'won', label: 'مشتری شده', count: data.counts.won, color: 'text-emerald-400' },
          { key: 'irrelevant', label: 'نامربوط', count: data.counts.irrelevant, color: 'text-rose-400' },
        ].map((card) => (
          <button
            key={card.key}
            onClick={() => setStatusFilter(card.key)}
            className={`text-right rounded-2xl border p-4 transition ${
              statusFilter === card.key
                ? 'bg-indigo-500/15 border-indigo-500/50 shadow-lg'
                : 'bg-white/80 dark:bg-slate-900/70 border-slate-200 dark:border-slate-800 hover:border-indigo-500/40'
            }`}
          >
            <div className="text-xs text-slate-400">{card.label}</div>
            <div className={`text-2xl font-extrabold mt-1 ${card.color}`}>
              {formatFaNum(card.count)}
            </div>
          </button>
        ))}
      </div>

      {/* Tracked leads grid */}
      {loading ? (
        <div className="p-12 text-center text-sm text-slate-400">در حال بارگذاری...</div>
      ) : filtered.length === 0 ? (
        <div className="rounded-3xl border border-dashed border-slate-300 dark:border-slate-800 bg-white/50 dark:bg-slate-900/40 p-14 text-center text-sm text-slate-400">
          هنوز هیچ لیدی توی این وضعیت ثبت نشده. روی هر لید کلیک کن و از کشوی جزئیات وضعیت تماس یا یادداشتش رو ذخیره کن!
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {filtered.map((lead) => (
            <div
              key={lead.id}
              onClick={() => onSelectLead(lead)}
              className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white/85 dark:bg-slate-900/75 glass-card p-4 space-y-3 hover:border-indigo-500/60 cursor-pointer transition"
            >
              <div className="flex items-start justify-between gap-2">
                <div className="space-y-1 min-w-0">
                  <div className="font-bold text-sm truncate">{lead.name}</div>
                  <div className="text-[11px] text-slate-400 flex items-center gap-1">
                    <MapPin className="w-3 h-3 text-indigo-400" />
                    {lead.job_query || lead.category} • {lead.city}
                  </div>
                </div>
                <span className={`text-xs font-bold px-2.5 py-0.5 rounded-full border shrink-0 ${scoreColor(lead.score)}`}>
                  {formatFaNum(lead.score)}
                </span>
              </div>

              <div className="flex items-center justify-between gap-2 flex-wrap">
                <span className={`text-[11px] px-2.5 py-0.5 rounded-full border ${LEAD_STATUS_META[lead.lead_status]?.badge || LEAD_STATUS_META.new.badge}`}>
                  {LEAD_STATUS_META[lead.lead_status]?.label || lead.lead_status}
                </span>
                {isHotProspect(lead) && (
                  <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-amber-500/15 text-amber-400 border border-amber-500/30 inline-flex items-center gap-1">
                    <Flame className="w-3 h-3" /> فرصت طلایی
                  </span>
                )}
              </div>

              {lead.mobiles?.[0] ? (
                <div className="text-xs font-bold text-emerald-400 inline-flex items-center gap-1.5 tabular-nums" dir="ltr">
                  <Smartphone className="w-3.5 h-3.5" /> {formatPhone(lead.mobiles[0])}
                </div>
              ) : lead.landlines?.[0] ? (
                <div className="text-xs font-bold text-blue-400 inline-flex items-center gap-1.5 tabular-nums" dir="ltr">
                  <Phone className="w-3.5 h-3.5" /> {formatPhone(lead.landlines[0])}
                </div>
              ) : null}

              {lead.notes && (
                <div className="text-[11px] text-slate-400 bg-slate-50 dark:bg-slate-950/70 border border-slate-200 dark:border-slate-800 rounded-xl p-2.5 flex items-start gap-1.5 line-clamp-2">
                  <StickyNote className="w-3.5 h-3.5 text-amber-400 shrink-0 mt-0.5" />
                  <span>{lead.notes}</span>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
