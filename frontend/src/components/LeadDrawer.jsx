import React, { useState, useEffect } from 'react'
import {
  X,
  Phone,
  Smartphone,
  MapPin,
  Globe,
  ExternalLink,
  Copy,
  Check,
  MessageCircle,
  Lock,
  Sparkles,
  Mail,
  Flame,
  Wand2,
  Loader2,
  Send,
  Tag,
  Plus,
} from 'lucide-react'
import { apiPost, formatPhone, getSignalMeta, isHotProspect, LEAD_STATUS_META, SOURCE_META, scoreColor } from '../api'

const TAG_PRESETS = ['VIP', 'پاسخ نداد', 'تماس مجدد', 'تأمین‌کننده']

export default function LeadDrawer({ lead, onClose, onSave }) {
  const [status, setStatus] = useState(lead?.lead_status || 'new')
  const [notes, setNotes] = useState(lead?.notes || '')
  const [tags, setTags] = useState(lead?.tags || [])
  const [newTag, setNewTag] = useState('')
  const [copied, setCopied] = useState('')
  const [saving, setSaving] = useState(false)

  // AI Outreach state
  const [channel, setChannel] = useState('whatsapp')
  const [offer, setOffer] = useState('')
  const [outreachText, setOutreachText] = useState('')
  const [outreachSource, setOutreachSource] = useState('')
  const [generating, setGenerating] = useState(false)

  useEffect(() => {
    setStatus(lead?.lead_status || 'new')
    setNotes(lead?.notes || '')
    setTags(Array.isArray(lead?.tags) ? lead.tags : [])
    setNewTag('')
    setOutreachText('')
    setOutreachSource('')
  }, [lead?.id])

  if (!lead) return null

  const hot = isHotProspect(lead)

  const copyText = (val, key) => {
    navigator.clipboard.writeText(val)
    setCopied(key)
    setTimeout(() => setCopied(''), 1500)
  }

  const handleSave = async () => {
    setSaving(true)
    try {
      await onSave(lead.id, { lead_status: status, notes, tags })
    } finally {
      setSaving(false)
    }
  }

  const addTag = (t) => {
    const clean = (t || '').trim()
    if (!clean || tags.includes(clean)) return
    setTags((prev) => [...prev, clean].slice(0, 15))
    setNewTag('')
  }

  const removeTag = (t) => setTags((prev) => prev.filter((x) => x !== t))

  const handleGenerateOutreach = async () => {
    setGenerating(true)
    try {
      const res = await apiPost(`/leads/${lead.id}/outreach`, { channel, offer })
      setOutreachText(res.message || '')
      setOutreachSource(res.source || '')
    } catch {
      setOutreachText('خطا در ساخت پیام. دوباره تلاش کنید.')
    } finally {
      setGenerating(false)
    }
  }

  const firstMobile = lead.mobiles?.[0]
  const baseWa = lead.whatsapp || (firstMobile ? `https://wa.me/98${firstMobile.slice(1)}` : '')
  const waHrefWithText =
    baseWa && outreachText
      ? `${baseWa}${baseWa.includes('?') ? '&' : '?'}text=${encodeURIComponent(outreachText)}`
      : baseWa

  return (
    <div className="fixed inset-0 z-50 flex justify-start">
      <div
        className="absolute inset-0 bg-slate-950/60 backdrop-blur-sm"
        onClick={onClose}
      />
      <aside className="relative z-10 w-full max-w-lg h-full bg-white dark:bg-slate-900 border-l border-slate-200 dark:border-slate-800 shadow-2xl overflow-y-auto p-6 flex flex-col gap-5">
        {/* Header */}
        <div className="flex items-start justify-between gap-3">
          <div className="space-y-2">
            <div className="flex items-center gap-2 flex-wrap">
              <span
                className={`text-xs font-bold px-2.5 py-1 rounded-full border ${scoreColor(lead.score)}`}
              >
                امتیاز: {lead.score} / ۱۰۰
              </span>
              {hot && (
                <span className="text-xs font-bold px-2.5 py-1 rounded-full bg-gradient-to-l from-amber-500/25 to-rose-500/20 text-amber-300 border border-amber-500/40 flex items-center gap-1">
                  <Flame className="w-3.5 h-3.5 text-amber-400" /> لید داغ
                </span>
              )}
              {lead.is_new_in_diff && (
                <span className="text-xs px-2.5 py-1 rounded-full bg-indigo-500/20 text-indigo-300 border border-indigo-500/30 flex items-center gap-1">
                  <Sparkles className="w-3 h-3" /> لید جدید
                </span>
              )}
              {lead.needs_login_for_contact && (
                <span className="text-xs px-2.5 py-1 rounded-full bg-amber-500/15 text-amber-400 border border-amber-500/30 flex items-center gap-1">
                  <Lock className="w-3 h-3" /> شماره مخفی در آگهی
                </span>
              )}
              {(lead.signals || []).map((sig) => {
                const sm = getSignalMeta(sig)
                return (
                  <span
                    key={sig}
                    className={`text-[11px] font-medium px-2 py-0.5 rounded-full border ${sm.color}`}
                  >
                    {sm.label}
                  </span>
                )
              })}
            </div>
            <h2 className="text-xl font-bold text-slate-900 dark:text-white leading-snug">
              {lead.name}
            </h2>
            {lead.category && (
              <p className="text-xs text-slate-500 dark:text-slate-400">
                دسته: {lead.category} • {lead.city}
              </p>
            )}
          </div>
          <button
            onClick={onClose}
            className="p-2 rounded-xl hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Quick Actions */}
        {(firstMobile || lead.landlines?.[0] || baseWa || lead.instagram || lead.telegram) && (
          <div className="flex flex-wrap gap-2">
            {firstMobile && (
              <a
                href={`tel:${firstMobile}`}
                className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-medium transition"
              >
                <Phone className="w-3.5 h-3.5" /> تماس با موبایل
              </a>
            )}
            {baseWa && (
              <a
                href={baseWa}
                target="_blank"
                rel="noreferrer"
                className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-green-600/20 hover:bg-green-600/30 text-green-400 border border-green-500/30 text-xs font-medium transition"
              >
                <MessageCircle className="w-3.5 h-3.5" /> واتساپ
              </a>
            )}
            {lead.instagram && (
              <a
                href={lead.instagram}
                target="_blank"
                rel="noreferrer"
                className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-pink-500/15 hover:bg-pink-500/25 text-pink-400 border border-pink-500/30 text-xs font-medium transition"
              >
                اینستاگرام <ExternalLink className="w-3 h-3" />
              </a>
            )}
            {lead.telegram && (
              <a
                href={lead.telegram}
                target="_blank"
                rel="noreferrer"
                className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-sky-500/15 hover:bg-sky-500/25 text-sky-400 border border-sky-500/30 text-xs font-medium transition"
              >
                تلگرام <ExternalLink className="w-3 h-3" />
              </a>
            )}
          </div>
        )}

        {/* Phones */}
        <section className="rounded-2xl border border-slate-200 dark:border-slate-800 p-4 space-y-3 bg-slate-50/70 dark:bg-slate-950/40">
          <h3 className="text-xs font-bold text-slate-500 dark:text-slate-400">شماره‌های تماس</h3>

          {lead.mobiles?.length > 0 && (
            <div className="space-y-1.5">
              {lead.mobiles.map((m) => (
                <div
                  key={m}
                  className="flex items-center justify-between px-3 py-2 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800"
                >
                  <div className="flex items-center gap-2 text-sm font-bold text-emerald-400 tabular-nums" dir="ltr">
                    <Smartphone className="w-4 h-4 shrink-0" /> {formatPhone(m)}
                  </div>
                  <button
                    onClick={() => copyText(m, m)}
                    className="text-xs text-slate-400 hover:text-indigo-400 flex items-center gap-1"
                  >
                    {copied === m ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                    کپی
                  </button>
                </div>
              ))}
            </div>
          )}

          {lead.landlines?.length > 0 && (
            <div className="space-y-1.5">
              {lead.landlines.map((l) => (
                <div
                  key={l}
                  className="flex items-center justify-between px-3 py-2 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800"
                >
                  <div className="flex items-center gap-2 text-sm font-bold text-blue-400 tabular-nums" dir="ltr">
                    <Phone className="w-4 h-4 shrink-0" /> {formatPhone(l)}
                    {lead.valid_city_landline && (
                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-emerald-500/15 text-emerald-400 font-normal">
                        پیش‌شماره معتبر
                      </span>
                    )}
                  </div>
                  <button
                    onClick={() => copyText(l, l)}
                    className="text-xs text-slate-400 hover:text-indigo-400 flex items-center gap-1"
                  >
                    {copied === l ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                    کپی
                  </button>
                </div>
              ))}
            </div>
          )}

          {(!lead.mobiles || lead.mobiles.length === 0) &&
            (!lead.landlines || lead.landlines.length === 0) && (
              <div className="text-xs text-slate-400 leading-relaxed">
                شماره عمومی ثبت نشده است.
                {lead.needs_login_for_contact && (
                  <span className="block mt-1 text-amber-400">
                    برای مشاهده شماره مخفی آگهی در دیوار/شیپور، لینک منبع را در مرورگر خودتان باز کرده و وارد شوید.
                  </span>
                )}
              </div>
            )}
        </section>

        {/* AI Outreach Message Generator */}
        <section className="rounded-2xl border border-indigo-500/30 bg-indigo-500/5 p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-bold text-indigo-400 flex items-center gap-1.5">
              <Wand2 className="w-4 h-4" /> پیام‌ساز هوشمند فروش
            </h3>
            {outreachSource && (
              <span className="text-[10px] px-2 py-0.5 rounded-full bg-indigo-500/15 text-indigo-300">
                {outreachSource === 'ai' ? 'تولیدشده با AI' : 'قالب آماده'}
              </span>
            )}
          </div>
          <div className="flex flex-wrap gap-1.5">
            {[
              ['whatsapp', 'واتساپ'],
              ['sms', 'پیامک'],
              ['instagram', 'دایرکت اینستاگرام'],
            ].map(([k, lbl]) => (
              <button
                key={k}
                type="button"
                onClick={() => setChannel(k)}
                className={`text-xs px-3 py-1.5 rounded-full border transition ${
                  channel === k
                    ? 'bg-indigo-600 text-white border-indigo-500 font-bold'
                    : 'bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-700 text-slate-500 dark:text-slate-300'
                }`}
              >
                {lbl}
              </button>
            ))}
          </div>
          <input
            type="text"
            value={offer}
            onChange={(e) => setOffer(e.target.value)}
            placeholder="موضوع پیشنهاد یا محصول شما (مثلاً: همکاری B2B، نرم‌افزار، مشاوره، طراحی سایت...)"
            className="w-full rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 px-3 py-2 text-xs focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />
          <button
            type="button"
            onClick={handleGenerateOutreach}
            disabled={generating}
            className="w-full py-2.5 rounded-xl bg-gradient-to-l from-indigo-600 to-purple-600 hover:brightness-110 disabled:opacity-60 text-white text-xs font-bold flex items-center justify-center gap-1.5 transition"
          >
            {generating ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Sparkles className="w-3.5 h-3.5" />}
            {generating ? 'در حال نوشتن پیام اختصاصی...' : 'ساخت پیام اختصاصی'}
          </button>

          {outreachText && (
            <div className="space-y-2 pt-1">
              <textarea
                value={outreachText}
                onChange={(e) => setOutreachText(e.target.value)}
                rows={5}
                className="w-full rounded-xl bg-white dark:bg-slate-900 border border-indigo-500/30 p-3 text-xs leading-relaxed focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => copyText(outreachText, 'outreach')}
                  className="flex-1 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-xs font-bold flex items-center justify-center gap-1.5 transition"
                >
                  {copied === 'outreach' ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                  {copied === 'outreach' ? 'کپی شد' : 'کپی متن پیام'}
                </button>
                {waHrefWithText && channel === 'whatsapp' && (
                  <a
                    href={waHrefWithText}
                    target="_blank"
                    rel="noreferrer"
                    className="flex-1 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold flex items-center justify-center gap-1.5 transition"
                  >
                    <Send className="w-3.5 h-3.5" /> ارسال در واتساپ
                  </a>
                )}
              </div>
            </div>
          )}
        </section>

        {/* Address, Website, Emails, Iranian Messengers */}
        <section className="rounded-2xl border border-slate-200 dark:border-slate-800 p-4 space-y-3 bg-slate-50/70 dark:bg-slate-950/40 text-sm">
          {lead.address && (
            <div className="flex items-start gap-2 text-slate-700 dark:text-slate-300">
              <MapPin className="w-4 h-4 mt-0.5 text-indigo-400 shrink-0" />
              <span>{lead.address}</span>
            </div>
          )}
          {lead.website && (
            <div className="space-y-1.5">
              <div className="flex items-center justify-between gap-2">
                <a
                  href={lead.website}
                  target="_blank"
                  rel="noreferrer"
                  className="flex items-center gap-2 text-indigo-400 hover:underline truncate"
                  dir="ltr"
                >
                  <Globe className="w-4 h-4 shrink-0" />
                  {lead.website}
                </a>
                {lead.website_alive !== null && lead.website_alive !== undefined && (
                  <span
                    className={`text-[10px] px-2 py-0.5 rounded-full shrink-0 ${
                      lead.website_alive
                        ? 'bg-emerald-500/15 text-emerald-400'
                        : 'bg-rose-500/15 text-rose-400'
                    }`}
                  >
                    {lead.website_alive ? 'سایت فعال' : 'پاسخ‌گو نیست'}
                  </span>
                )}
              </div>
              {lead.description && lead.description.includes('وضعیت سایت:') && (
                <div className="text-[11px] text-slate-400 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg px-2.5 py-1.5 inline-block" dir="ltr">
                  {lead.description.split('|').find((s) => s.includes('وضعیت سایت:'))?.replace('وضعیت سایت:', '').trim()}
                </div>
              )}
            </div>
          )}
          {lead.emails?.length > 0 && (
            <div className="flex items-start gap-2 text-slate-300">
              <Mail className="w-4 h-4 mt-0.5 text-amber-400 shrink-0" />
              <div className="flex flex-wrap gap-1.5" dir="ltr">
                {lead.emails.map((em) => (
                  <span key={em} className="text-xs px-2 py-0.5 rounded bg-slate-800">
                    {em}
                  </span>
                ))}
              </div>
            </div>
          )}
          {(lead.eitaa || lead.rubika || lead.bale || lead.linkedin) && (
            <div className="flex flex-wrap gap-2 pt-1">
              {lead.eitaa && (
                <a href={lead.eitaa} target="_blank" rel="noreferrer" className="text-xs px-2.5 py-1 rounded-lg bg-orange-500/15 text-orange-400 border border-orange-500/30">
                  ایتا
                </a>
              )}
              {lead.rubika && (
                <a href={lead.rubika} target="_blank" rel="noreferrer" className="text-xs px-2.5 py-1 rounded-lg bg-purple-500/15 text-purple-400 border border-purple-500/30">
                  روبیکا
                </a>
              )}
              {lead.bale && (
                <a href={lead.bale} target="_blank" rel="noreferrer" className="text-xs px-2.5 py-1 rounded-lg bg-teal-500/15 text-teal-400 border border-teal-500/30">
                  بله
                </a>
              )}
              {lead.linkedin && (
                <a href={lead.linkedin} target="_blank" rel="noreferrer" className="text-xs px-2.5 py-1 rounded-lg bg-blue-500/15 text-blue-400 border border-blue-500/30">
                  لینکدین
                </a>
              )}
            </div>
          )}
        </section>

        {/* Sources */}
        <section className="space-y-2">
          <h3 className="text-xs font-bold text-slate-500 dark:text-slate-400">
            منابع ادغام‌شده ({lead.sources?.length || 0})
          </h3>
          <div className="flex flex-wrap gap-1.5">
            {(lead.sources || []).map((s) => (
              <span
                key={s}
                className={`text-xs px-2.5 py-1 rounded-full border ${
                  SOURCE_META[s]?.color || 'bg-slate-800 text-slate-300 border-slate-700'
                }`}
              >
                {SOURCE_META[s]?.label || s}
              </span>
            ))}
          </div>
          {lead.source_urls?.length > 0 && (
            <div className="space-y-1.5 pt-1">
              {lead.source_urls.map((su, idx) => (
                <a
                  key={idx}
                  href={su.url}
                  target="_blank"
                  rel="noreferrer"
                  className="flex items-center justify-between gap-2 px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-800/70 hover:bg-slate-200 dark:hover:bg-slate-800 text-xs transition"
                >
                  <span className="truncate font-medium">{su.label || su.source}</span>
                  <ExternalLink className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                </a>
              ))}
            </div>
          )}
        </section>

        {/* CRM-lite status & notes */}
        <section className="mt-auto rounded-2xl border border-slate-200 dark:border-slate-800 p-4 space-y-3 bg-slate-50/70 dark:bg-slate-950/40">
          <h3 className="text-xs font-bold text-slate-500 dark:text-slate-400">پیگیری فروش</h3>
          <div className="flex flex-wrap gap-1.5">
            {Object.entries(LEAD_STATUS_META).map(([k, v]) => (
              <button
                key={k}
                onClick={() => setStatus(k)}
                className={`text-xs px-3 py-1.5 rounded-full border transition ${
                  status === k
                    ? 'bg-indigo-600 text-white border-indigo-500 font-bold'
                    : 'bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:border-indigo-400'
                }`}
              >
                {v.label}
              </button>
            ))}
          </div>
          <textarea
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            rows={3}
            placeholder="یادداشت تماس یا نتیجه پیگیری..."
            className="w-full rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 p-3 text-xs focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />

          {/* Custom Tags */}
          <div className="space-y-2 pt-1">
            <div className="text-[11px] font-bold text-slate-500 dark:text-slate-400 flex items-center gap-1">
              <Tag className="w-3.5 h-3.5 text-indigo-400" /> برچسب‌ها
            </div>
            <div className="flex flex-wrap gap-1.5">
              {tags.map((t) => (
                <span
                  key={t}
                  className="text-[11px] px-2.5 py-0.5 rounded-full bg-indigo-500/20 text-indigo-300 border border-indigo-500/35 inline-flex items-center gap-1"
                >
                  {t}
                  <button type="button" onClick={() => removeTag(t)} className="hover:text-rose-400">
                    ×
                  </button>
                </span>
              ))}
            </div>
            <div className="flex flex-wrap gap-1">
              {TAG_PRESETS.filter((p) => !tags.includes(p)).map((p) => (
                <button
                  key={p}
                  type="button"
                  onClick={() => addTag(p)}
                  className="text-[10px] px-2 py-0.5 rounded-full border border-dashed border-slate-400/50 text-slate-400 hover:border-indigo-400 hover:text-indigo-400 transition"
                >
                  + {p}
                </button>
              ))}
            </div>
            <div className="flex gap-1.5">
              <input
                type="text"
                value={newTag}
                onChange={(e) => setNewTag(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') {
                    e.preventDefault()
                    addTag(newTag)
                  }
                }}
                placeholder="برچسب دلخواه..."
                className="flex-1 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 px-3 py-1.5 text-xs"
              />
              <button
                type="button"
                onClick={() => addTag(newTag)}
                className="px-3 rounded-xl bg-slate-200 dark:bg-slate-800 hover:bg-indigo-600 hover:text-white text-xs transition"
              >
                <Plus className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>

          <button
            onClick={handleSave}
            disabled={saving}
            className="w-full py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white text-sm font-medium transition"
          >
            {saving ? 'در حال ذخیره...' : 'ذخیره وضعیت، برچسب و یادداشت'}
          </button>
        </section>
      </aside>
    </div>
  )
}
