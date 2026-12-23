import React, { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { ChevronDown, Check } from 'lucide-react'

/**
 * Custom glassmorphic RTL dropdown rendered via Portal so it is NEVER clipped
 * behind tables, overflow containers, or backdrop-filter stacking contexts.
 */
export default function CustomSelect({
  value,
  onChange,
  options = [],
  placeholder = 'انتخاب کنید...',
  className = '',
  buttonClassName = '',
  dropUp = false,
  size = 'sm',
}) {
  const [open, setOpen] = useState(false)
  const [pos, setPos] = useState({ top: 0, right: 0, minWidth: 120, openUp: dropUp })
  const rootRef = useRef(null)
  const menuRef = useRef(null)

  const selected = options.find((opt) => String(opt.value) === String(value))

  const updatePosition = () => {
    if (!rootRef.current) return
    const rect = rootRef.current.getBoundingClientRect()
    const spaceBelow = window.innerHeight - rect.bottom
    const openUp = dropUp || (spaceBelow < 220 && rect.top > spaceBelow)
    setPos({
      top: openUp ? rect.top - 8 : rect.bottom + 8,
      right: window.innerWidth - rect.right,
      minWidth: Math.max(rect.width, 130),
      openUp,
    })
  }

  useLayoutEffect(() => {
    if (open) updatePosition()
  }, [open, dropUp])

  useEffect(() => {
    if (!open) return
    const onDocClick = (e) => {
      if (
        rootRef.current &&
        !rootRef.current.contains(e.target) &&
        menuRef.current &&
        !menuRef.current.contains(e.target)
      ) {
        setOpen(false)
      }
    }
    const onKey = (e) => {
      if (e.key === 'Escape') setOpen(false)
    }
    const onScrollOrResize = () => updatePosition()
    document.addEventListener('mousedown', onDocClick)
    document.addEventListener('keydown', onKey)
    window.addEventListener('scroll', onScrollOrResize, true)
    window.addEventListener('resize', onScrollOrResize)
    return () => {
      document.removeEventListener('mousedown', onDocClick)
      document.removeEventListener('keydown', onKey)
      window.removeEventListener('scroll', onScrollOrResize, true)
      window.removeEventListener('resize', onScrollOrResize)
    }
  }, [open])

  const padClass = size === 'md' ? 'px-3.5 py-2.5 text-sm' : 'px-3 py-1.5 text-xs'

  return (
    <div ref={rootRef} className={`relative inline-block ${className}`}>
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        className={`w-full flex items-center justify-between gap-2 rounded-xl border bg-slate-50/95 dark:bg-slate-950/90 text-slate-800 dark:text-slate-100 border-slate-200 dark:border-slate-700/80 hover:border-indigo-500/60 focus:outline-none focus:ring-2 focus:ring-indigo-500/35 transition ${padClass} ${buttonClassName}`}
      >
        <span className={`truncate font-medium ${!selected ? 'text-slate-400' : ''}`}>
          {selected ? selected.label : placeholder}
        </span>
        <ChevronDown
          className={`w-3.5 h-3.5 text-slate-400 shrink-0 transition-transform duration-200 ${
            open ? 'rotate-180 text-indigo-400' : ''
          }`}
        />
      </button>

      {open &&
        createPortal(
          <div
            ref={menuRef}
            dir="rtl"
            style={{
              position: 'fixed',
              top: `${pos.top}px`,
              right: `${pos.right}px`,
              minWidth: `${pos.minWidth}px`,
              transform: pos.openUp ? 'translateY(-100%)' : 'none',
            }}
            className="z-[9999] max-w-[300px] rounded-2xl border border-slate-200/90 dark:border-slate-700/80 bg-white/95 dark:bg-slate-900/95 shadow-2xl shadow-black/40 p-1.5 glass-card animate-pop-in"
          >
            <div className="max-h-60 overflow-y-auto space-y-0.5">
              {options.map((opt) => {
                const active = String(opt.value) === String(value)
                return (
                  <button
                    key={String(opt.value)}
                    type="button"
                    onClick={() => {
                      onChange(opt.value)
                      setOpen(false)
                    }}
                    className={`w-full text-right flex items-center justify-between gap-3 px-3 py-2 rounded-xl text-xs transition ${
                      active
                        ? 'bg-gradient-to-l from-indigo-600 to-purple-600 text-white font-bold shadow-sm'
                        : 'text-slate-700 dark:text-slate-200 hover:bg-indigo-500/10 hover:text-indigo-500 dark:hover:text-indigo-300'
                    }`}
                  >
                    <span className="truncate">{opt.label}</span>
                    {active && <Check className="w-3.5 h-3.5 shrink-0" />}
                  </button>
                )
              })}
            </div>
          </div>,
          document.body
        )}
    </div>
  )
}
