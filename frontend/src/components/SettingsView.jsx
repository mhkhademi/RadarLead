import React, { useEffect, useRef, useState } from 'react'
import { Save, KeyRound, Globe, ShieldCheck, Plus, Trash2, CheckCircle2, Database, Download, Upload, Sparkles, Eraser, Send, CalendarClock } from 'lucide-react'
import { apiDelete, apiGet, apiPost, apiPut, formatFaNum } from '../api'
import CustomSelect from './CustomSelect'

const LLM_PROVIDER_OPTIONS = [
  { value: 'gemini', label: 'Google Gemini (پیشنهادی: gemini-2.5-flash)' },
  { value: 'openai', label: 'OpenAI (gpt-4o-mini)' },
  { value: 'openai_compatible', label: 'سازگار با OpenAI (Tooken Club / AvalAI / OpenRouter)' },
  { value: 'none', label: 'غیرفعال (فقط منطق داخلی بدون API)' },
]

export default function SettingsView() {
  const [settings, setSettings] = useState(null)
  const [customVerticals, setCustomVerticals] = useState([])
  const [dbHealth, setDbHealth] = useState(null)
  const [dbMsg, setDbMsg] = useState('')
  const [dbBusy, setDbBusy] = useState(false)
  const [testMsg, setTestMsg] = useState('')
  const [saved, setSaved] = useState(false)
  const [newV, setNewV] = useState({ vertical_key: '', vertical_label: '', domain: '', site_name: '' })
  const [schedules, setSchedules] = useState([])
  const [newSch, setNewSch] = useState({ query: '', city: '', interval_days: 7, scan_depth: 'standard' })
  const restoreInputRef = useRef(null)

  const loadDbHealth = () => {
    apiGet('/db/health').then(setDbHealth).catch(() => {})
  }

  useEffect(() => {
    apiGet('/settings').then(setSettings).catch(() => {})
    apiGet('/meta').then((m) => setCustomVerticals(m.custom_vertical_sources || [])).catch(() => {})
    apiGet('/schedules').then(setSchedules).catch(() => {})
    loadDbHealth()
  }, [])

  const handleOptimizeDb = async () => {
    setDbBusy(true)
    setDbMsg('')
    try {
      const res = await apiPost('/db/optimize', {})
      setDbHealth((prev) => ({ ...(prev || {}), ...res }))
      setDbMsg(`بهینه‌سازی انجام شد! حجم فعلی: ${formatFaNum(res.size_kb)} KB`)
    } catch {
      setDbMsg('خطا در بهینه‌سازی دیتابیس.')
    } finally {
      setDbBusy(false)
    }
  }

  const handleClearCache = async () => {
    setDbBusy(true)
    setDbMsg('')
    try {
      const res = await apiPost('/db/cache/clear', {})
      setDbMsg(`${formatFaNum(res.cleared || 0)} رکورد کش پاک شد.`)
      loadDbHealth()
    } catch {
      setDbMsg('خطا در پاک کردن کش.')
    } finally {
      setDbBusy(false)
    }
  }

  const handleRestoreFile = async (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    setDbBusy(true)
    setDbMsg('')
    try {
      const buf = await file.arrayBuffer()
      const res = await fetch('/api/db/restore', {
        method: 'POST',
        headers: { 'Content-Type': 'application/octet-stream' },
        body: buf,
      })
      const json = await res.json()
      if (!res.ok) throw new Error(json.detail || 'Restore failed')
      setDbHealth(json.health)
      setDbMsg('بکاپ با موفقیت بازیابی شد! صفحه را رفرش کنید.')
    } catch (err) {
      setDbMsg(`خطا در بازیابی: ${err.message}`)
    } finally {
      setDbBusy(false)
      if (restoreInputRef.current) restoreInputRef.current.value = ''
    }
  }

  if (!settings) {
    return <div className="p-8 text-center text-slate-400 text-sm">در حال بارگذاری تنظیمات...</div>
  }

  const updateField = (k, v) => setSettings((prev) => ({ ...prev, [k]: v }))

  const handleSave = async () => {
    const res = await apiPut('/settings', settings)
    setSettings(res)
    setSaved(true)
    setTimeout(() => setSaved(false), 2500)
  }

  const handleAddVertical = async (e) => {
    e.preventDefault()
    if (!newV.domain || !newV.site_name) return
    const added = await apiPost('/vertical-sources', {
      vertical_key: newV.vertical_key || newV.vertical_label || 'عمومی',
      vertical_label: newV.vertical_label || newV.vertical_key || 'سایر',
      domain: newV.domain,
      site_name: newV.site_name,
    })
    setCustomVerticals((prev) => [added, ...prev])
    setNewV({ vertical_key: '', vertical_label: '', domain: '', site_name: '' })
  }

  const handleDeleteVertical = async (id) => {
    await apiDelete(`/vertical-sources/${id}`)
    setCustomVerticals((prev) => prev.filter((x) => x.id !== id))
  }

  const handleAddSchedule = async (e) => {
    e.preventDefault()
    if (!newSch.query.trim() || !newSch.city.trim()) return
    const added = await apiPost('/schedules', {
      query: newSch.query.trim(),
      city: newSch.city.trim(),
      interval_days: Number(newSch.interval_days) || 7,
      scan_depth: newSch.scan_depth || 'standard',
    })
    setSchedules((prev) => [added, ...prev])
    setNewSch({ query: '', city: '', interval_days: 7, scan_depth: 'standard' })
  }

  const handleDeleteSchedule = async (id) => {
    await apiDelete(`/schedules/${id}`)
    setSchedules((prev) => prev.filter((x) => x.id !== id))
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6 pb-16">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-slate-900 dark:text-white">تنظیمات کلیدهای API و منابع</h2>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
            کلیدها فقط به‌صورت محلی روی سیستم خودت ذخیره می‌شوند. حتی بدون کلید هم بخش‌های رایگان کار می‌کنند.
          </p>
        </div>
        <button
          onClick={handleSave}
          className="flex items-center gap-2 px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium transition shadow-lg shadow-indigo-600/20"
        >
          {saved ? <CheckCircle2 className="w-4 h-4" /> : <Save className="w-4 h-4" />}
          {saved ? 'ذخیره شد' : 'ذخیره تنظیمات'}
        </button>
      </div>

      {/* AI Settings */}
      <section className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-4">
        <div className="flex items-center gap-2 text-indigo-400 font-bold text-sm">
          <KeyRound className="w-4 h-4" /> هوش مصنوعی (گسترش کلمات کلیدی و تشخیص مراجع صنفی)
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
          <label className="space-y-1.5">
            <span className="text-xs text-slate-500 dark:text-slate-400">سرویس‌دهنده</span>
            <CustomSelect
              value={settings.llm_provider || 'gemini'}
              onChange={(v) => updateField('llm_provider', v)}
              options={LLM_PROVIDER_OPTIONS}
              size="md"
              className="w-full"
            />
          </label>
          <label className="space-y-1.5">
            <span className="text-xs text-slate-500 dark:text-slate-400">نام مدل</span>
            <input
              type="text"
              dir="ltr"
              value={settings.llm_model || ''}
              onChange={(e) => updateField('llm_model', e.target.value)}
              placeholder="gemini-2.5-flash"
              className="w-full rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-700 px-3 py-2.5 text-sm"
            />
          </label>
          <label className="space-y-1.5">
            <span className="text-xs text-slate-500 dark:text-slate-400">
              API Key {settings.llm_api_key_set && <span className="text-emerald-400">(ثبت شده)</span>}
            </span>
            <input
              type="password"
              dir="ltr"
              value={settings.llm_api_key || ''}
              onChange={(e) => updateField('llm_api_key', e.target.value)}
              placeholder="AIza... یا sk-..."
              className="w-full rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-700 px-3 py-2.5 text-sm"
            />
          </label>
          <label className="space-y-1.5">
            <span className="text-xs text-slate-500 dark:text-slate-400">Base URL (فقط برای OpenRouter / AvalAI)</span>
            <input
              type="text"
              dir="ltr"
              value={settings.llm_base_url || ''}
              onChange={(e) => updateField('llm_base_url', e.target.value)}
              placeholder="https://api.avalai.ir/v1"
              className="w-full rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-700 px-3 py-2.5 text-sm"
            />
          </label>
        </div>
      </section>

      {/* Search & Maps Keys */}
      <section className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-4">
        <div className="flex items-center gap-2 text-emerald-400 font-bold text-sm">
          <Globe className="w-4 h-4" /> جستجوی گوگل و نقشه‌ها (اختیاری برای پایداری و سرعت بالاتر)
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
          <label className="space-y-1.5">
            <span className="text-xs text-slate-500 dark:text-slate-400">
              Serper API Key (گوگل) {settings.serper_api_key_set && <span className="text-emerald-400">(ثبت شده)</span>}
            </span>
            <input
              type="password"
              dir="ltr"
              value={settings.serper_api_key || ''}
              onChange={(e) => updateField('serper_api_key', e.target.value)}
              placeholder="کلید serper.dev"
              className="w-full rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-700 px-3 py-2.5 text-sm"
            />
          </label>
          <label className="space-y-1.5">
            <span className="text-xs text-slate-500 dark:text-slate-400">
              Neshan API Key (نقشه نشان) {settings.neshan_api_key_set && <span className="text-emerald-400">(ثبت شده)</span>}
            </span>
            <input
              type="password"
              dir="ltr"
              value={settings.neshan_api_key || ''}
              onChange={(e) => updateField('neshan_api_key', e.target.value)}
              placeholder="کلید platform.neshan.org"
              className="w-full rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-700 px-3 py-2.5 text-sm"
            />
          </label>
          <label className="space-y-1.5">
            <span className="text-xs text-slate-500 dark:text-slate-400">
              Balad API Key (نقشه بلد) {settings.balad_api_key_set && <span className="text-emerald-400">(ثبت شده)</span>}
            </span>
            <input
              type="password"
              dir="ltr"
              value={settings.balad_api_key || ''}
              onChange={(e) => updateField('balad_api_key', e.target.value)}
              placeholder="کلید services.balad.ir"
              className="w-full rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-700 px-3 py-2.5 text-sm"
            />
          </label>
        </div>
      </section>

      {/* Divar / Sheypoor local session */}
      <section className="rounded-2xl border border-amber-500/30 bg-amber-500/5 p-5 space-y-4">
        <div className="flex items-center gap-2 text-amber-400 font-bold text-sm">
          <ShieldCheck className="w-4 h-4" /> نشست محلی دیوار و شیپور (استفاده از سشن مرورگر خودت)
        </div>
        <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">
          برای اینکه برنامه موقع بررسی صفحات دیوار و شیپور از حساب خودت استفاده کنه، فقط یک‌بار داخل مرورگر خودت وارد شو، کلید{' '}
          <span dir="ltr" className="px-1.5 py-0.5 rounded bg-slate-200 dark:bg-slate-800 font-mono">F12 → Network</span>{' '}
          رو بزن، روی یکی از درخواست‌ها کلیک کن و مقدار هدر{' '}
          <span dir="ltr" className="px-1.5 py-0.5 rounded bg-slate-200 dark:bg-slate-800 font-mono">Cookie</span>{' '}
          رو اینجا جایگذاری کن. این مقدار فقط روی کامپیوتر خودت ذخیره می‌شه.
        </p>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
          <label className="space-y-1.5">
            <span className="text-xs text-slate-500 dark:text-slate-400">
              Cookie دیوار {settings.divar_cookie_set && <span className="text-emerald-400">(ثبت شده)</span>}
            </span>
            <input
              type="password"
              dir="ltr"
              value={settings.divar_cookie || ''}
              onChange={(e) => updateField('divar_cookie', e.target.value)}
              placeholder="token=...; city=..."
              className="w-full rounded-xl bg-white dark:bg-slate-950 border border-slate-200 dark:border-slate-700 px-3 py-2.5 text-xs"
            />
          </label>
          <label className="space-y-1.5">
            <span className="text-xs text-slate-500 dark:text-slate-400">
              Cookie شیپور {settings.sheypoor_cookie_set && <span className="text-emerald-400">(ثبت شده)</span>}
            </span>
            <input
              type="password"
              dir="ltr"
              value={settings.sheypoor_cookie || ''}
              onChange={(e) => updateField('sheypoor_cookie', e.target.value)}
              placeholder="session=...; ..."
              className="w-full rounded-xl bg-white dark:bg-slate-950 border border-slate-200 dark:border-slate-700 px-3 py-2.5 text-xs"
            />
          </label>
        </div>
      </section>

      {/* Webhook & Telegram Notifications */}
      <section className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 text-sky-400 font-bold text-sm">
            <Send className="w-4 h-4" /> وب‌هوک و بات تلگرام (اختیاری)
          </div>
          <button
            type="button"
            onClick={async () => {
              setTestMsg('در حال ارسال پیام تست...')
              try {
                const res = await apiPost('/integrations/test', {})
                setTestMsg(Object.entries(res).map(([k, v]) => `${k}: ${v}`).join(' | '))
              } catch {
                setTestMsg('خطا در تست اتصال.')
              }
            }}
            className="text-xs px-3 py-1.5 rounded-xl bg-sky-500/15 hover:bg-sky-500/25 text-sky-400 border border-sky-500/30 font-bold transition"
          >
            ارسال تست
          </button>
        </div>
        <p className="text-xs text-slate-400 leading-relaxed">
          پس از اتمام هر اسکن، خلاصه نتایج (تعداد کل، لیدهای داغ و جدیدها) به‌صورت خودکار به وب‌هوک (n8n، Zapier، CRM) یا کانال/بات تلگرام ارسال می‌شود.
        </p>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-sm">
          <label className="space-y-1.5 md:col-span-1">
            <span className="text-xs text-slate-500 dark:text-slate-400">Webhook URL</span>
            <input
              type="text"
              dir="ltr"
              value={settings.webhook_url || ''}
              onChange={(e) => updateField('webhook_url', e.target.value)}
              placeholder="https://example.com/webhook"
              className="w-full rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-700 px-3 py-2 text-xs"
            />
          </label>
          <label className="space-y-1.5">
            <span className="text-xs text-slate-500 dark:text-slate-400">
              Telegram Bot Token {settings.telegram_bot_token_set && <span className="text-emerald-400">(ثبت شده)</span>}
            </span>
            <input
              type="password"
              dir="ltr"
              value={settings.telegram_bot_token || ''}
              onChange={(e) => updateField('telegram_bot_token', e.target.value)}
              placeholder="123456:ABC-..."
              className="w-full rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-700 px-3 py-2 text-xs"
            />
          </label>
          <label className="space-y-1.5">
            <span className="text-xs text-slate-500 dark:text-slate-400">Telegram Chat ID</span>
            <input
              type="text"
              dir="ltr"
              value={settings.telegram_chat_id || ''}
              onChange={(e) => updateField('telegram_chat_id', e.target.value)}
              placeholder="-1001234567890"
              className="w-full rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-700 px-3 py-2 text-xs"
            />
          </label>
        </div>
        {testMsg && (
          <div className="text-xs text-sky-300 bg-sky-500/10 border border-sky-500/25 px-3 py-2 rounded-xl">
            {testMsg}
          </div>
        )}
      </section>

      {/* Database Management Card */}
      <section className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 text-cyan-400 font-bold text-sm">
            <Database className="w-4 h-4" /> مدیریت، کش ۲۴ ساعته و بکاپ دیتابیس
          </div>
          {dbHealth && (
            <span className={`text-[11px] font-bold px-2.5 py-0.5 rounded-full border ${
              dbHealth.integrity === 'ok'
                ? 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30'
                : 'bg-rose-500/15 text-rose-400 border-rose-500/30'
            }`}>
              سلامت: {dbHealth.integrity} • {dbHealth.journal_mode?.toUpperCase()}
            </span>
          )}
        </div>

        {dbHealth && (
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-2.5 text-center">
            {[
              ['حجم فایل', `${formatFaNum(dbHealth.size_kb)} KB`],
              ['اسکن‌ها', formatFaNum(dbHealth.counts?.jobs || 0)],
              ['کل لیدها', formatFaNum(dbHealth.counts?.leads || 0)],
              ['کش فعال', formatFaNum(dbHealth.counts?.search_cache || 0)],
              ['صفحات آزاد', formatFaNum(dbHealth.freelist_count || 0)],
            ].map(([lbl, val]) => (
              <div key={lbl} className="rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 p-3">
                <div className="text-[11px] text-slate-400">{lbl}</div>
                <div className="text-sm font-extrabold mt-1">{val}</div>
              </div>
            ))}
          </div>
        )}

        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            disabled={dbBusy}
            onClick={handleOptimizeDb}
            className="flex items-center gap-1.5 px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white text-xs font-bold transition"
          >
            <Sparkles className="w-3.5 h-3.5" /> بهینه‌سازی (VACUUM)
          </button>
          <button
            type="button"
            disabled={dbBusy}
            onClick={handleClearCache}
            className="flex items-center gap-1.5 px-4 py-2 rounded-xl bg-amber-500/15 hover:bg-amber-500/25 text-amber-400 border border-amber-500/30 disabled:opacity-50 text-xs font-bold transition"
          >
            <Eraser className="w-3.5 h-3.5" /> پاک کردن کش
          </button>
          <a
            href="/api/db/backup?portable=false"
            className="flex items-center gap-1.5 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold transition"
          >
            <Download className="w-3.5 h-3.5" /> بکاپ کامل (همین سیستم)
          </a>
          <a
            href="/api/db/backup?portable=true"
            className="flex items-center gap-1.5 px-4 py-2 rounded-xl bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-bold transition"
            title="بدون کلیدهای API و کوکی‌ها — مناسب انتقال به کامپیوتر دیگر"
          >
            <Download className="w-3.5 h-3.5" /> بکاپ قابل انتقال (بدون کلیدها)
          </a>
          <button
            type="button"
            disabled={dbBusy}
            onClick={() => restoreInputRef.current?.click()}
            className="flex items-center gap-1.5 px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 disabled:opacity-50 text-xs font-bold transition"
          >
            <Upload className="w-3.5 h-3.5" /> بازیابی بکاپ
          </button>
          <input
            ref={restoreInputRef}
            type="file"
            accept=".db,.sqlite,.sqlite3"
            onChange={handleRestoreFile}
            className="hidden"
          />
        </div>

        <p className="text-[11px] text-slate-400 leading-relaxed">
          کلیدهای API و کوکی‌ها با Windows DPAPI رمزنگاری می‌شوند و فقط روی همین حساب ویندوز باز می‌شوند؛
          برای انتقال تاریخچه و لیدها به سیستم دیگر از گزینه <strong>«بکاپ قابل انتقال»</strong> استفاده کنید.
        </p>

        {dbMsg && (
          <div className="text-xs text-emerald-400 bg-emerald-500/10 border border-emerald-500/25 px-3 py-2 rounded-xl">
            {dbMsg}
          </div>
        )}
      </section>

      {/* Scheduled Recurring Scans */}
      <section className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-4">
        <div className="flex items-center gap-2 text-indigo-400 font-bold text-sm">
          <CalendarClock className="w-4 h-4" /> اسکن زمان‌بندی‌شده (هفتگی / ماهانه)
        </div>
        <p className="text-xs text-slate-400 leading-relaxed">
          تا زمانی که برنامه روی سیستم یا سرور باز است، این اسکن‌ها به‌صورت خودکار در بازه مشخص اجرا شده و اگر بات تلگرام یا وب‌هوک فعال باشد، خلاصه لیدهای جدید ارسال می‌شود.
        </p>
        <form onSubmit={handleAddSchedule} className="grid grid-cols-1 md:grid-cols-4 gap-2.5">
          <input
            type="text"
            value={newSch.query}
            onChange={(e) => setNewSch((p) => ({ ...p, query: e.target.value }))}
            placeholder="صنف (مثلاً: دندانپزشک)"
            className="rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-700 px-3 py-2 text-xs"
          />
          <input
            type="text"
            value={newSch.city}
            onChange={(e) => setNewSch((p) => ({ ...p, city: e.target.value }))}
            placeholder="شهر (مثلاً: همدان، تهران)"
            className="rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-700 px-3 py-2 text-xs"
          />
          <select
            value={newSch.interval_days}
            onChange={(e) => setNewSch((p) => ({ ...p, interval_days: Number(e.target.value) }))}
            className="rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-700 px-3 py-2 text-xs"
          >
            <option value={1}>روزانه</option>
            <option value={7}>هفتگی (هر ۷ روز)</option>
            <option value={30}>ماهانه (هر ۳۰ روز)</option>
          </select>
          <button
            type="submit"
            className="flex items-center justify-center gap-1 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-medium py-2 transition"
          >
            <Plus className="w-3.5 h-3.5" /> ثبت زمان‌بندی
          </button>
        </form>
        {schedules.length > 0 && (
          <div className="space-y-1.5 pt-2">
            {schedules.map((sc) => (
              <div
                key={sc.id}
                className="flex items-center justify-between px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-xs"
              >
                <div>
                  <span className="font-bold text-slate-800 dark:text-slate-100">{sc.query}</span>
                  <span className="mx-2 text-slate-400">•</span>
                  <span className="text-emerald-400">{sc.city}</span>
                  <span className="mx-2 text-slate-400">•</span>
                  <span className="text-indigo-400">هر {formatFaNum(sc.interval_days)} روز</span>
                </div>
                <button
                  onClick={() => handleDeleteSchedule(sc.id)}
                  className="text-rose-400 hover:text-rose-300 p-1"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Custom Vertical Sources */}
      <section className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-4">
        <h3 className="text-sm font-bold text-purple-400">افزودن سایت مرجع صنفی دلخواه</h3>
        <form onSubmit={handleAddVertical} className="grid grid-cols-1 md:grid-cols-4 gap-2.5">
          <input
            type="text"
            value={newV.vertical_key}
            onChange={(e) => setNewV((p) => ({ ...p, vertical_key: e.target.value, vertical_label: e.target.value }))}
            placeholder="صنف (مثلاً: وکیل)"
            className="rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-700 px-3 py-2 text-xs"
          />
          <input
            type="text"
            value={newV.site_name}
            onChange={(e) => setNewV((p) => ({ ...p, site_name: e.target.value }))}
            placeholder="نام سایت (مثلاً: وکیل‌آنلاین)"
            className="rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-700 px-3 py-2 text-xs"
          />
          <input
            type="text"
            dir="ltr"
            value={newV.domain}
            onChange={(e) => setNewV((p) => ({ ...p, domain: e.target.value }))}
            placeholder="example.ir"
            className="rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-700 px-3 py-2 text-xs"
          />
          <button
            type="submit"
            className="flex items-center justify-center gap-1 rounded-xl bg-purple-600 hover:bg-purple-500 text-white text-xs font-medium py-2 transition"
          >
            <Plus className="w-3.5 h-3.5" /> افزودن مرجع
          </button>
        </form>
        {customVerticals.length > 0 && (
          <div className="space-y-1.5 pt-2">
            {customVerticals.map((cv) => (
              <div
                key={cv.id}
                className="flex items-center justify-between px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-xs"
              >
                <div>
                  <span className="font-bold text-slate-800 dark:text-slate-100">{cv.site_name}</span>
                  <span className="mx-2 text-slate-400">•</span>
                  <span className="text-purple-400">{cv.vertical_label}</span>
                  <span className="mx-2 text-slate-400">•</span>
                  <span dir="ltr" className="text-slate-400">{cv.domain}</span>
                </div>
                <button
                  onClick={() => handleDeleteVertical(cv.id)}
                  className="text-rose-400 hover:text-rose-300 p-1"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}
