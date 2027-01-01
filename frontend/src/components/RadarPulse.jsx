import React from 'react'

const BLIPS = [
  { cx: 118, cy: 52, color: '#10b981', delay: '0s', label: 'نقشه' },
  { cx: 170, cy: 96, color: '#6366f1', delay: '0.5s', label: 'گوگل' },
  { cx: 146, cy: 158, color: '#f43f5e', delay: '1.1s', label: 'دیوار' },
  { cx: 68, cy: 144, color: '#38bdf8', delay: '1.6s', label: 'شیپور' },
  { cx: 62, cy: 76, color: '#a855f7', delay: '0.8s', label: 'مراجع' },
  { cx: 142, cy: 72, color: '#f59e0b', delay: '1.9s', label: 'دایرکتوری' },
]

export default function RadarPulse({ active = false, count = 0, sourcesCount = 11 }) {
  return (
    <div className="relative flex items-center justify-center w-[240px] h-[240px] mx-auto select-none">
      {/* Outer soft glow */}
      <div
        className={`absolute inset-4 rounded-full blur-2xl transition-opacity duration-700 ${
          active
            ? 'bg-gradient-to-tr from-emerald-500/35 via-indigo-500/35 to-purple-500/30 opacity-100'
            : 'bg-gradient-to-tr from-indigo-500/20 via-purple-500/15 to-emerald-500/15 opacity-80'
        }`}
      />

      <svg viewBox="0 0 220 220" className="relative w-full h-full">
        <defs>
          <radialGradient id="sweepGrad" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#6366f1" stopOpacity="0.02" />
            <stop offset="100%" stopColor={active ? '#10b981' : '#6366f1'} stopOpacity="0.32" />
          </radialGradient>
        </defs>

        {/* Concentric rings */}
        <circle cx="110" cy="110" r="98" fill="none" stroke="currentColor" className="text-slate-400/20 dark:text-slate-600/40" strokeWidth="1" />
        <circle cx="110" cy="110" r="72" fill="none" stroke="currentColor" className="text-slate-400/20 dark:text-slate-600/35" strokeWidth="1" strokeDasharray="3 4" />
        <circle cx="110" cy="110" r="46" fill="none" stroke="currentColor" className="text-slate-400/25 dark:text-slate-600/40" strokeWidth="1" />
        <line x1="110" y1="12" x2="110" y2="208" stroke="currentColor" className="text-slate-400/15 dark:text-slate-600/30" strokeWidth="1" />
        <line x1="12" y1="110" x2="208" y2="110" stroke="currentColor" className="text-slate-400/15 dark:text-slate-600/30" strokeWidth="1" />

        {/* Rotating sweep wedge */}
        <g className={active ? 'animate-radar-sweep-fast' : 'animate-radar-sweep'}>
          <path d="M110,110 L110,12 A98,98 0 0,1 196,62 Z" fill="url(#sweepGrad)" />
          <line
            x1="110"
            y1="110"
            x2="110"
            y2="12"
            stroke={active ? '#10b981' : '#818cf8'}
            strokeWidth="2"
            strokeLinecap="round"
          />
        </g>

        {/* Source blips */}
        {BLIPS.map((b) => (
          <g key={b.label}>
            <circle
              cx={b.cx}
              cy={b.cy}
              r="7"
              fill={b.color}
              opacity="0.22"
              className="animate-blip"
              style={{ animationDelay: b.delay }}
            />
            <circle cx={b.cx} cy={b.cy} r="3.5" fill={b.color} />
          </g>
        ))}

        {/* Center core */}
        <circle cx="110" cy="110" r="18" className="fill-white dark:fill-slate-900 stroke-indigo-500/60" strokeWidth="2" />
        <circle cx="110" cy="110" r="4.5" fill={active ? '#10b981' : '#6366f1'} />
      </svg>

      {/* Center metric */}
      <div className="absolute bottom-2 inset-x-0 flex justify-center">
        <span className="text-[11px] font-bold px-3 py-1 rounded-full bg-white/90 dark:bg-slate-900/90 border border-slate-200 dark:border-slate-700/80 text-slate-700 dark:text-slate-200 shadow-lg backdrop-blur">
          {active ? 'در حال اسکن زنده...' : count > 0 ? `${count.toLocaleString('fa-IR')} لید کشف‌شده` : `${Number(sourcesCount || 0).toLocaleString('fa-IR')} منبع آماده اسکن`}
        </span>
      </div>
    </div>
  )
}
