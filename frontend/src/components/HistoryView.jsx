import React from 'react'
import { Upload, GitCompare, MapPin, Trash2, ArrowLeft, RefreshCw } from 'lucide-react'
import { formatFaNum } from '../api'

export default function HistoryView({
  jobs,
  onOpenJob,
  onDeleteJob,
  onRescan,
  onOpenImport,
  onOpenDiff,
}) {
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-xl font-extrabold">تاریخچه اسکن‌ها</h2>
        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={onOpenImport}
            className="flex items-center gap-1.5 px-4 py-2 rounded-xl bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-bold transition shadow-lg shadow-cyan-600/20"
          >
            <Upload className="w-3.5 h-3.5" /> ایمپورت Excel / CSV
          </button>
          {jobs.length >= 2 && (
            <button
              onClick={onOpenDiff}
              className="flex items-center gap-1.5 px-4 py-2 rounded-xl bg-purple-600 hover:bg-purple-500 text-white text-xs font-bold transition shadow-lg shadow-purple-600/20"
            >
              <GitCompare className="w-3.5 h-3.5" /> مقایسه دو اسکن
            </button>
          )}
        </div>
      </div>

      {jobs.length === 0 ? (
        <div className="rounded-3xl border border-dashed border-slate-300 dark:border-slate-800 bg-white/50 dark:bg-slate-900/40 p-14 text-center text-sm text-slate-400">
          هنوز هیچ جستجویی انجام نداده‌ای. از تب «کشف لید» اولین اسکن رو شروع کن!
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {jobs.map((j) => (
            <div
              key={j.id}
              className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white/85 dark:bg-slate-900/75 glass-card p-5 space-y-3 hover:border-indigo-500/60 transition"
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="font-bold text-base">{j.query}</div>
                  <div className="text-xs text-slate-400 flex items-center gap-1 mt-1">
                    <MapPin className="w-3.5 h-3.5 text-indigo-400" /> {j.city}
                  </div>
                </div>
                <button
                  onClick={() => onDeleteJob(j.id)}
                  className="text-slate-400 hover:text-rose-400 p-1"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
              <div className="flex items-center gap-2 text-xs">
                <span className="px-2.5 py-1 rounded-full bg-indigo-500/15 text-indigo-400 font-bold border border-indigo-500/20">
                  {formatFaNum(j.merged_count)} لید یکتا
                </span>
                {j.new_since_last > 0 && (
                  <span className="px-2.5 py-1 rounded-full bg-emerald-500/15 text-emerald-400 border border-emerald-500/20">
                    +{formatFaNum(j.new_since_last)} جدید
                  </span>
                )}
              </div>
              <div className="flex gap-2">
                <button
                  onClick={() => onOpenJob(j.id)}
                  className="flex-1 py-2.5 rounded-xl bg-slate-100 dark:bg-slate-800 hover:bg-indigo-600 hover:text-white text-xs font-bold transition flex items-center justify-center gap-1.5"
                >
                  مشاهده نتایج <ArrowLeft className="w-3.5 h-3.5" />
                </button>
                <button
                  onClick={() => onRescan(j.id)}
                  className="px-3 py-2.5 rounded-xl bg-emerald-500/15 hover:bg-emerald-600 text-emerald-400 hover:text-white border border-emerald-500/30 text-xs font-bold transition flex items-center justify-center gap-1"
                  title="اسکن مجدد برای کشف لیدهای جدید"
                >
                  <RefreshCw className="w-3.5 h-3.5" /> مجدد
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
