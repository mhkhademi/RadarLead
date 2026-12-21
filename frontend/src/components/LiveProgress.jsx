import React from 'react'
import { Loader2, CheckCircle2, AlertTriangle, StopCircle, RefreshCw, Download } from 'lucide-react'
import { formatFaNum, SOURCE_META } from '../api'

export default function LiveProgress({ activeJob, isScanning, leadsCount, onCancel, onRescan }) {
  if (!activeJob) return null

  return (
    <section className="rounded-3xl border border-slate-200 dark:border-slate-800 bg-white/85 dark:bg-slate-900/75 glass-card p-6 space-y-4 shadow-xl">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          {isScanning ? (
            <div className="w-10 h-10 rounded-2xl bg-indigo-500/15 flex items-center justify-center">
              <Loader2 className="w-5 h-5 text-indigo-400 animate-spin" />
            </div>
          ) : (
            <div className="w-10 h-10 rounded-2xl bg-emerald-500/15 flex items-center justify-center">
              <CheckCircle2 className="w-5 h-5 text-emerald-400" />
            </div>
          )}
          <div>
            <div className="font-extrabold text-base">
              {activeJob.query} در {activeJob.city}
            </div>
            <div className="text-xs text-slate-400 mt-0.5">
              خام: {formatFaNum(activeJob.raw_count)} • یکتا و ادغام‌شده:{' '}
              {formatFaNum(activeJob.merged_count || leadsCount)}
              {activeJob.new_since_last > 0 && ` • جدید نسبت به قبل: ${formatFaNum(activeJob.new_since_last)}`}
            </div>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-sm font-extrabold text-indigo-400 ml-1">
            {formatFaNum(activeJob.progress)}٪
          </span>
          {isScanning ? (
            <button
              onClick={() => onCancel(activeJob.id)}
              className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-rose-600/20 hover:bg-rose-600 text-rose-400 hover:text-white border border-rose-500/40 text-xs font-bold transition"
            >
              <StopCircle className="w-3.5 h-3.5" /> توقف اسکن
            </button>
          ) : (
            <button
              onClick={() => onRescan(activeJob.id)}
              className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-indigo-500/15 hover:bg-indigo-600 text-indigo-300 hover:text-white border border-indigo-500/30 text-xs font-bold transition"
              title="اسکن مجدد این شهر برای کشف لیدهای جدید"
            >
              <RefreshCw className="w-3.5 h-3.5" /> اسکن مجدد
            </button>
          )}
          {leadsCount > 0 && (
            <>
              <a
                href={`/api/jobs/${activeJob.id}/export/excel`}
                className="flex items-center gap-1.5 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold shadow-lg shadow-emerald-600/20 transition"
              >
                <Download className="w-3.5 h-3.5" /> دانلود Excel
              </a>
              <a
                href={`/api/jobs/${activeJob.id}/export/csv`}
                className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-xs font-bold transition"
              >
                CSV
              </a>
            </>
          )}
        </div>
      </div>

      <div className="w-full h-2.5 rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
        <div
          className="h-full bg-gradient-to-l from-indigo-500 via-purple-500 to-emerald-400 transition-all duration-500"
          style={{ width: `${activeJob.progress || 0}%` }}
        />
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
        {Object.entries(activeJob.source_statuses || {}).map(([id, st]) => (
          <div
            key={id}
            className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-50/80 dark:bg-slate-950/70 p-3.5 flex flex-col gap-1.5"
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold">{st.label || SOURCE_META[id]?.label || id}</span>
              {st.status === 'running' && <Loader2 className="w-3.5 h-3.5 animate-spin text-indigo-400" />}
              {st.status === 'done' && <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />}
              {(st.status === 'limited' || st.status === 'error') && (
                <AlertTriangle className="w-3.5 h-3.5 text-amber-400" />
              )}
            </div>
            <div className="text-[11px] text-slate-400 truncate" title={st.note}>
              {formatFaNum(st.count)} مورد • {st.note}
            </div>
          </div>
        ))}
      </div>
    </section>
  )
}
