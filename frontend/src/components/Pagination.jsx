import React from 'react'
import { ChevronRight, ChevronLeft } from 'lucide-react'
import { formatFaNum } from '../api'

export default function Pagination({ page, pageSize, totalItems, onPageChange, onPageSizeChange }) {
  const totalPages = Math.max(1, Math.ceil(totalItems / pageSize))
  if (totalItems === 0) return null

  const start = (page - 1) * pageSize + 1
  const end = Math.min(totalItems, page * pageSize)

  return (
    <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white/80 dark:bg-slate-900/70 glass-card px-4 py-3 text-xs">
      <div className="text-slate-400">
        نمایش <b className="text-slate-900 dark:text-white">{formatFaNum(start)}</b> تا{' '}
        <b className="text-slate-900 dark:text-white">{formatFaNum(end)}</b> از{' '}
        <b className="text-slate-900 dark:text-white">{formatFaNum(totalItems)}</b> لید
      </div>

      <div className="flex items-center gap-2">
        <select
          value={pageSize}
          onChange={(e) => onPageSizeChange(Number(e.target.value))}
          className="rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-700 px-2.5 py-1.5 text-xs"
        >
          <option value={25}>۲۵ در صفحه</option>
          <option value={50}>۵۰ در صفحه</option>
          <option value={100}>۱۰۰ در صفحه</option>
        </select>

        <button
          type="button"
          disabled={page <= 1}
          onClick={() => onPageChange(page - 1)}
          className="p-1.5 rounded-xl border border-slate-200 dark:border-slate-700 hover:bg-indigo-500/15 disabled:opacity-40 transition"
          title="صفحه قبل"
        >
          <ChevronRight className="w-4 h-4" />
        </button>

        <span className="font-bold px-2 tabular-nums">
          {formatFaNum(page)} / {formatFaNum(totalPages)}
        </span>

        <button
          type="button"
          disabled={page >= totalPages}
          onClick={() => onPageChange(page + 1)}
          className="p-1.5 rounded-xl border border-slate-200 dark:border-slate-700 hover:bg-indigo-500/15 disabled:opacity-40 transition"
          title="صفحه بعد"
        >
          <ChevronLeft className="w-4 h-4" />
        </button>
      </div>
    </div>
  )
}
