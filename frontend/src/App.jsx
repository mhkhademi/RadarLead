import React, { useEffect, useMemo, useRef, useState } from 'react'
import {
  Radar,
  Search,
  MapPin,
  Download,
  History,
  Settings,
  Sun,
  Moon,
  Sparkles,
  Table2,
  LayoutGrid,
  Map as MapIcon,
  Smartphone,
  Globe,
  ExternalLink,
  CheckCircle2,
  AlertTriangle,
  Loader2,
  Trash2,
  Lock,
  Filter,
  ArrowLeft,
  Layers,
  ShieldCheck,
  Building2,
  Zap,
  Phone,
  Flame,
  Users,
  RefreshCw,
  StopCircle,
  BarChart3,
  ArrowUpDown,
  Copy,
  CheckSquare,
  X,
  Upload,
  GitCompare,
  Tag,
  Stethoscope,
  Scale,
  Scissors,
  Utensils,
  Car,
  Home,
  LogOut,
} from 'lucide-react'
import {
  apiDelete,
  apiGet,
  apiPatch,
  apiPost,
  formatFaNum,
  formatPhone,
  isHotProspect,
  LEAD_STATUS_META,
  scoreColor,
  SOURCE_META,
} from './api'
import LeadMap from './components/LeadMap'
import LeadDrawer from './components/LeadDrawer'
import SettingsView from './components/SettingsView'
import RadarPulse from './components/RadarPulse'
import CrmView from './components/CrmView'
import AnalyticsPanel from './components/AnalyticsPanel'
import Pagination from './components/Pagination'
import SearchHero from './components/SearchHero'
import LiveProgress from './components/LiveProgress'
import HistoryView from './components/HistoryView'
import CustomSelect from './components/CustomSelect'

const DEFAULT_SOURCES = [
  'ai_search',
  'maps_osm',
  'maps_neshan',
  'maps_balad',
  'google_serp',
  'vertical_sites',
  'directories',
  'online_shops',
  'b2b_hiring',
  'divar',
  'sheypoor',
]

const QUICK_PRESETS = [
  { query: 'وکیل', city: 'همدان', icon: Scale },
  { query: 'مزون', city: 'تهران', icon: Scissors },
  { query: 'دندانپزشک', city: 'شیراز', icon: Stethoscope },
  { query: 'املاک', city: 'اصفهان', icon: Home },
  { query: 'کافه', city: 'مشهد', icon: Utensils },
]

const SOURCE_DETAILS = {
  ai_search: { title: 'جستجوی هوشمند AI', desc: 'لیست تمیز، واقعی و ساختاریافته با سرچ وب GPT', accent: 'from-indigo-500/25 to-purple-500/10 border-indigo-500/45 text-indigo-300' },
  maps_osm: { title: 'نقشه OpenStreetMap', desc: 'مختصات دقیق و نقاط محلی رایگان', accent: 'from-emerald-500/20 to-teal-500/5 border-emerald-500/30 text-emerald-400' },
  maps_neshan: { title: 'نقشه نشان', desc: 'دقیق‌ترین پایگاه کسب‌وکارهای ایران', accent: 'from-teal-500/20 to-cyan-500/5 border-teal-500/30 text-teal-400' },
  maps_balad: { title: 'نقشه بلد', desc: 'جستجوی مکان‌ها و آدرس با API رسمی بلد', accent: 'from-lime-500/20 to-emerald-500/5 border-lime-500/30 text-lime-400' },
  google_serp: { title: 'جستجوی گوگل / وب', desc: 'شماره‌ها، سایت‌ها و اینستاگرام', accent: 'from-blue-500/20 to-indigo-500/5 border-blue-500/30 text-blue-400' },
  vertical_sites: { title: 'مراجع تخصصی صنف', desc: 'مرکز وکلا، دکتردکتر، دکترتو و...', accent: 'from-purple-500/20 to-fuchsia-500/5 border-purple-500/30 text-purple-400' },
  directories: { title: 'دایرکتوری‌های عمومی', desc: 'کتاب اول، بهترینو، رسمیو و بیزای', accent: 'from-amber-500/20 to-orange-500/5 border-amber-500/30 text-amber-400' },
  online_shops: { title: 'فروشگاه‌های آنلاین', desc: 'کشف آنلاین‌شاپ‌ها از ترب، ایمالز و باسلام', accent: 'from-fuchsia-500/20 to-pink-500/5 border-fuchsia-500/30 text-fuchsia-400' },
  b2b_hiring: { title: 'شرکت‌های B2B / استخدام', desc: 'رسمیو، لینکدین، جابینجا و جاب‌ویژن (شرکت‌های در حال رشد)', accent: 'from-violet-500/20 to-indigo-500/5 border-violet-500/30 text-violet-400' },
  divar: { title: 'دیوار', desc: 'آگهی‌های خدمات و کسب‌وکارهای محلی', accent: 'from-rose-500/20 to-pink-500/5 border-rose-500/30 text-rose-400' },
  sheypoor: { title: 'شیپور', desc: 'آگهی‌های محلی و اطلاعات تماس', accent: 'from-sky-500/20 to-blue-500/5 border-sky-500/30 text-sky-400' },
}

const VERTICAL_SPOTLIGHT = [
  { label: 'حقوقی و وکالت', sites: 'مرکز وکلا • کانون وکلا • دادراه', icon: Scale, color: 'text-indigo-400' },
  { label: 'پزشکی و دندانپزشکی', sites: 'دکتردکتر • دکترتو • نوبت.آی‌آر', icon: Stethoscope, color: 'text-emerald-400' },
  { label: 'مزون و زیبایی', sites: 'بهترینو • عروسی • نوعروس', icon: Scissors, color: 'text-pink-400' },
  { label: 'املاک و ساختمان', sites: 'کلید • دلتا • چیدانه', icon: Home, color: 'text-amber-400' },
  { label: 'رستوران و کافه', sites: 'فیدیلیو • اسنپ‌فود • بهترینو', icon: Utensils, color: 'text-orange-400' },
  { label: 'خودرو و تعمیرگاه', sites: 'باما • کتاب اول • بهترینو', icon: Car, color: 'text-sky-400' },
]

export default function App() {
  const [dark, setDark] = useState(true)
  const [tab, setTab] = useState('discover')
  const [query, setQuery] = useState('')
  const [city, setCity] = useState('')
  const [selectedSources, setSelectedSources] = useState(DEFAULT_SOURCES)
  const [activeJob, setActiveJob] = useState(null)
  const [leads, setLeads] = useState([])
  const [jobs, setJobs] = useState([])
  const [selectedLead, setSelectedLead] = useState(null)
  const [viewMode, setViewMode] = useState('table') // table | cards | map
  const [starting, setStarting] = useState(false)
  const [errorMsg, setErrorMsg] = useState('')
  const [scanDepth, setScanDepth] = useState('standard') // fast | standard | deep

  const [filterText, setFilterText] = useState('')
  const [onlyMobile, setOnlyMobile] = useState(false)
  const [onlyNoSite, setOnlyNoSite] = useState(false)
  const [onlyIG, setOnlyIG] = useState(false)
  const [onlyHot, setOnlyHot] = useState(false)
  const [onlyNew, setOnlyNew] = useState(false)
  const [minScore, setMinScore] = useState(0)
  const [sourceFilter, setSourceFilter] = useState('all')
  const [tagFilter, setTagFilter] = useState('all')
  const [signalFilter, setSignalFilter] = useState('all')
  const [crmCount, setCrmCount] = useState(0)
  const [crmRefresh, setCrmRefresh] = useState(0)
  const [authEnabled, setAuthEnabled] = useState(false)

  // Import & Diff Inspector modals
  const [showImport, setShowImport] = useState(false)
  const [importCity, setImportCity] = useState('')
  const [importCat, setImportCat] = useState('لیست ورودی')
  const [importBusy, setImportBusy] = useState(false)
  const importFileRef = useRef(null)

  const [showDiff, setShowDiff] = useState(false)
  const [diffBase, setDiffBase] = useState('')
  const [diffTarget, setDiffTarget] = useState('')
  const [diffResult, setDiffResult] = useState(null)
  const [diffBusy, setDiffBusy] = useState(false)

  // Phase 4 UI/UX state: Analytics, Sorting, Bulk Actions, Toasts
  const [showAnalytics, setShowAnalytics] = useState(true)
  const [sortBy, setSortBy] = useState('hot_score') // hot_score | score | name | sources | mobile
  const [sortDir, setSortDir] = useState('desc')
  const [selectedIds, setSelectedIds] = useState(() => new Set())
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(25)
  const [toast, setToast] = useState(null) // { msg, type: 'success' | 'error' }

  const showToast = (msg, type = 'success') => {
    setToast({ msg, type })
    setTimeout(() => setToast(null), 2600)
  }

  const esRef = useRef(null)

  useEffect(() => {
    document.documentElement.classList.toggle('dark', dark)
  }, [dark])

  const loadJobs = () => {
    apiGet('/jobs').then(setJobs).catch(() => {})
    apiGet('/crm/leads?status=all')
      .then((d) => setCrmCount(d?.counts?.total || 0))
      .catch(() => {})
  }

  useEffect(() => {
    loadJobs()
    apiGet('/meta')
      .then((m) => setAuthEnabled(Boolean(m?.auth_enabled)))
      .catch(() => {})
    return () => {
      if (esRef.current) esRef.current.close()
    }
  }, [])

  const openJob = async (jobId) => {
    setTab('discover')
    setErrorMsg('')
    try {
      const data = await apiGet(`/jobs/${jobId}/leads`)
      setActiveJob(data.job)
      setLeads(data.leads || [])
      if (data.job.status === 'running' || data.job.status === 'queued') {
        subscribeJob(jobId)
      }
    } catch {
      setErrorMsg('خطا در دریافت اطلاعات جستجو.')
    }
  }

  const subscribeJob = (jobId) => {
    if (esRef.current) esRef.current.close()
    const es = new EventSource(`/api/jobs/${jobId}/stream`)
    esRef.current = es
    es.onmessage = async (ev) => {
      try {
        const job = JSON.parse(ev.data)
        setActiveJob(job)
        if (job.status === 'completed' || job.status === 'failed' || job.status === 'cancelled') {
          es.close()
          loadJobs()
          if (job.status === 'completed' || job.status === 'cancelled') {
            const data = await apiGet(`/jobs/${jobId}/leads`)
            setLeads(data.leads || [])
          }
        }
      } catch {}
    }
    es.onerror = () => {
      es.close()
      // Fallback polling so UI never freezes if SSE stream drops during long scans
      const poll = async () => {
        try {
          const job = await apiGet(`/jobs/${jobId}`)
          setActiveJob(job)
          if (job.status === 'completed' || job.status === 'failed' || job.status === 'cancelled') {
            loadJobs()
            if (job.status === 'completed' || job.status === 'cancelled') {
              const data = await apiGet(`/jobs/${jobId}/leads`)
              setLeads(data.leads || [])
            }
          } else {
            setTimeout(poll, 2000)
          }
        } catch {
          setTimeout(poll, 3000)
        }
      }
      setTimeout(poll, 1500)
    }
  }

  const toggleSource = (id) => {
    setSelectedSources((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
    )
  }

  const handleStart = async (e) => {
    if (e) e.preventDefault()
    if (!query.trim() || !city.trim()) {
      setErrorMsg('لطفاً هم حوزه شغلی و هم نام شهر را وارد کن.')
      return
    }
    setErrorMsg('')
    setStarting(true)
    setLeads([])
    try {
      const job = await apiPost('/jobs', {
        query: query.trim(),
        city: city.trim(),
        sources: selectedSources,
        scan_depth: scanDepth,
      })
      setActiveJob(job)
      subscribeJob(job.id)
      loadJobs()
    } catch {
      setErrorMsg('اتصال به سرور برقرار نشد. مطمئن شو Backend در حال اجراست.')
    } finally {
      setStarting(false)
    }
  }

  const handleSaveLead = async (leadId, payload) => {
    const updated = await apiPatch(`/leads/${leadId}`, payload)
    setLeads((prev) => prev.map((l) => (l.id === leadId ? updated : l)))
    setSelectedLead(updated)
    setCrmRefresh((x) => x + 1)
    apiGet('/crm/leads?status=all')
      .then((d) => setCrmCount(d?.counts?.total || 0))
      .catch(() => {})
    showToast('وضعیت و یادداشت ذخیره شد.')
  }

  const toggleSort = (col) => {
    if (sortBy === col) {
      setSortDir((d) => (d === 'desc' ? 'asc' : 'desc'))
    } else {
      setSortBy(col)
      setSortDir(col === 'name' ? 'asc' : 'desc')
    }
  }

  const toggleSelectOne = (id, e) => {
    e.stopPropagation()
    setSelectedIds((prev) => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }

  const toggleSelectAll = () => {
    const visibleIds = filteredLeads.map((l) => l.id)
    const allSelected = visibleIds.length > 0 && visibleIds.every((id) => selectedIds.has(id))
    setSelectedIds(allSelected ? new Set() : new Set(visibleIds))
  }

  const handleBulkStatus = async (status) => {
    const ids = Array.from(selectedIds)
    if (ids.length === 0) return
    try {
      await apiPost('/leads/bulk-status', { lead_ids: ids, lead_status: status })
      setLeads((prev) =>
        prev.map((l) => (selectedIds.has(l.id) ? { ...l, lead_status: status } : l))
      )
      setSelectedIds(new Set())
      setCrmRefresh((x) => x + 1)
      apiGet('/crm/leads?status=all')
        .then((d) => setCrmCount(d?.counts?.total || 0))
        .catch(() => {})
      showToast(`وضعیت ${formatFaNum(ids.length)} لید به‌روزرسانی شد.`)
    } catch {
      showToast('خطا در تغییر وضعیت گروهی.', 'error')
    }
  }

  const handleCopySelectedMobiles = () => {
    const mobiles = []
    leads.forEach((l) => {
      if (selectedIds.has(l.id) && l.mobiles?.length) {
        l.mobiles.forEach((m) => mobiles.push(m))
      }
    })
    const uniq = Array.from(new Set(mobiles))
    if (uniq.length === 0) {
      showToast('هیچ شماره موبایلی در موارد انتخاب‌شده نیست.', 'error')
      return
    }
    navigator.clipboard.writeText(uniq.join('\n'))
    showToast(`${formatFaNum(uniq.length)} شماره موبایل کپی شد (آماده پیامک).`)
  }

  const handleExportSelectedCsv = () => {
    const chosen = leads.filter((l) => selectedIds.has(l.id))
    if (chosen.length === 0) return
    const header = ['name', 'score', 'status', 'mobiles', 'landlines', 'address', 'website', 'instagram']
    const rows = chosen.map((l) =>
      [
        l.name,
        l.score,
        l.lead_status,
        (l.mobiles || []).join('|'),
        (l.landlines || []).join('|'),
        l.address || '',
        l.website || '',
        l.instagram || '',
      ]
        .map((v) => `"${String(v ?? '').replace(/"/g, '""')}"`)
        .join(',')
    )
    const blob = new Blob(['\ufeff' + [header.join(','), ...rows].join('\n')], {
      type: 'text/csv;charset=utf-8;',
    })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `radar-lead-selected-${chosen.length}.csv`
    a.click()
    URL.revokeObjectURL(url)
    showToast(`فایل CSV برای ${formatFaNum(chosen.length)} لید دانلود شد.`)
  }

  const handleRescan = async (jobId) => {
    setErrorMsg('')
    setTab('discover')
    setLeads([])
    try {
      const job = await apiPost(`/jobs/${jobId}/rescan`, {})
      setActiveJob(job)
      subscribeJob(job.id)
      loadJobs()
    } catch {
      setErrorMsg('خطا در شروع اسکن مجدد.')
    }
  }

  const handleCancelJob = async (jobId) => {
    try {
      await apiPost(`/jobs/${jobId}/cancel`, {})
    } catch {}
  }

  const handleDeleteJob = async (jobId) => {
    await apiDelete(`/jobs/${jobId}`)
    loadJobs()
    if (activeJob?.id === jobId) {
      setActiveJob(null)
      setLeads([])
    }
  }

  const handleImportFile = async (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    setImportBusy(true)
    try {
      const buf = await file.arrayBuffer()
      const qs = new URLSearchParams({
        filename: file.name,
        city: importCity.trim() || 'نامشخص',
        category: importCat.trim() || 'لیست ورودی',
      })
      const res = await fetch(`/api/jobs/import?${qs.toString()}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/octet-stream' },
        body: buf,
      })
      const json = await res.json()
      if (!res.ok) throw new Error(json.detail || 'خطا در ایمپورت')
      setShowImport(false)
      loadJobs()
      showToast(`${formatFaNum(json.merged_count)} لید یکتا از ${formatFaNum(json.raw_count)} ردیف وارد شد.`)
      openJob(json.job.id)
    } catch (err) {
      showToast(err.message || 'خطا در پردازش فایل.', 'error')
    } finally {
      setImportBusy(false)
      if (importFileRef.current) importFileRef.current.value = ''
    }
  }

  const handleRunDiff = async () => {
    if (!diffBase || !diffTarget || diffBase === diffTarget) {
      showToast('دو اسکن متفاوت انتخاب کن.', 'error')
      return
    }
    setDiffBusy(true)
    try {
      const res = await apiGet(`/jobs/diff?base_id=${diffBase}&target_id=${diffTarget}`)
      setDiffResult(res)
    } catch {
      showToast('خطا در مقایسه اسکن‌ها.', 'error')
    } finally {
      setDiffBusy(false)
    }
  }

  const allTags = useMemo(() => {
    const s = new Set()
    leads.forEach((l) => (l.tags || []).forEach((t) => s.add(t)))
    return Array.from(s)
  }, [leads])

  const filteredLeads = useMemo(() => {
    const list = leads.filter((l) => {
      if (onlyHot && !isHotProspect(l)) return false
      if (onlyMobile && (!l.mobiles || l.mobiles.length === 0)) return false
      if (onlyNoSite && l.website) return false
      if (onlyIG && !l.instagram) return false
      if (onlyNew && !l.is_new_in_diff) return false
      if (minScore > 0 && Number(l.score || 0) < minScore) return false
      if (sourceFilter !== 'all' && !(l.sources || []).includes(sourceFilter)) return false
      if (tagFilter !== 'all' && !(l.tags || []).includes(tagFilter)) return false
      if (signalFilter !== 'all' && !(l.signals || []).includes(signalFilter)) return false
      if (filterText.trim()) {
        const q = filterText.trim().toLowerCase()
        const hay = `${l.name} ${l.address} ${(l.mobiles || []).join(' ')} ${(l.landlines || []).join(' ')}`.toLowerCase()
        if (!hay.includes(q)) return false
      }
      return true
    })
    const dir = sortDir === 'asc' ? 1 : -1
    return [...list].sort((a, b) => {
      if (sortBy === 'name') {
        return a.name.localeCompare(b.name, 'fa') * dir
      }
      if (sortBy === 'score') {
        return (Number(a.score || 0) - Number(b.score || 0)) * dir
      }
      if (sortBy === 'sources') {
        return ((a.sources?.length || 0) - (b.sources?.length || 0)) * dir
      }
      if (sortBy === 'mobile') {
        return ((a.mobiles?.length || 0) - (b.mobiles?.length || 0)) * dir
      }
      // Default: float Hot Leads to top, then score desc
      const ha = isHotProspect(a) ? 1 : 0
      const hb = isHotProspect(b) ? 1 : 0
      if (hb !== ha) return hb - ha
      return Number(b.score || 0) - Number(a.score || 0)
    })
  }, [leads, onlyHot, onlyMobile, onlyNoSite, onlyIG, onlyNew, minScore, sourceFilter, tagFilter, filterText, sortBy, sortDir])

  useEffect(() => {
    setPage(1)
  }, [onlyHot, onlyMobile, onlyNoSite, onlyIG, onlyNew, minScore, sourceFilter, tagFilter, filterText, pageSize, activeJob?.id])

  const pagedLeads = useMemo(() => {
    const start = (page - 1) * pageSize
    return filteredLeads.slice(start, start + pageSize)
  }, [filteredLeads, page, pageSize])

  const stats = useMemo(() => {
    const withMobile = leads.filter((l) => l.mobiles?.length > 0).length
    const withoutSite = leads.filter((l) => !l.website).length
    const hotCount = leads.filter((l) => isHotProspect(l)).length
    const withIG = leads.filter((l) => l.instagram).length
    const highScore = leads.filter((l) => l.score >= 70).length
    return { withMobile, withoutSite, hotCount, withIG, highScore }
  }, [leads])

  const isScanning = activeJob && (activeJob.status === 'running' || activeJob.status === 'queued')

  return (
    <div
      className={`min-h-screen transition-colors duration-300 ${
        dark ? 'radar-bg-dark text-slate-100' : 'radar-bg-light text-slate-900'
      }`}
    >
      {/* Floating Glass Navbar */}
      <header className="sticky top-0 z-30 border-b border-slate-200/70 dark:border-slate-800/70 bg-white/75 dark:bg-slate-950/65 glass-card">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
          <div
            onClick={() => setTab('discover')}
            className="flex items-center gap-3 cursor-pointer group"
          >
            <div className="relative w-10 h-10 rounded-2xl bg-gradient-to-br from-indigo-500 via-purple-600 to-emerald-500 flex items-center justify-center shadow-lg shadow-indigo-500/30 group-hover:scale-105 transition">
              <Radar className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="font-extrabold text-base tracking-tight leading-none">
                رادار لید
              </h1>
              <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-1">
                مرکز فرماندهی کشف مشتری
              </p>
            </div>
          </div>

          <nav className="flex items-center gap-1 bg-slate-100/90 dark:bg-slate-900/90 p-1 rounded-2xl border border-slate-200 dark:border-slate-800">
            <button
              onClick={() => setTab('discover')}
              className={`flex items-center gap-1.5 px-4 py-1.5 rounded-xl text-xs font-bold transition ${
                tab === 'discover'
                  ? 'bg-gradient-to-l from-indigo-600 to-purple-600 text-white shadow-md shadow-indigo-500/25'
                  : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
              }`}
            >
              <Search className="w-3.5 h-3.5" /> کشف لید
            </button>
            <button
              onClick={() => setTab('history')}
              className={`flex items-center gap-1.5 px-4 py-1.5 rounded-xl text-xs font-bold transition ${
                tab === 'history'
                  ? 'bg-gradient-to-l from-indigo-600 to-purple-600 text-white shadow-md shadow-indigo-500/25'
                  : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
              }`}
            >
              <History className="w-3.5 h-3.5" /> تاریخچه ({formatFaNum(jobs.length)})
            </button>
            <button
              onClick={() => setTab('crm')}
              className={`flex items-center gap-1.5 px-4 py-1.5 rounded-xl text-xs font-bold transition ${
                tab === 'crm'
                  ? 'bg-gradient-to-l from-indigo-600 to-purple-600 text-white shadow-md shadow-indigo-500/25'
                  : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
              }`}
            >
              <Users className="w-3.5 h-3.5" /> پیگیری ({formatFaNum(crmCount)})
            </button>
            <button
              onClick={() => setTab('settings')}
              className={`flex items-center gap-1.5 px-4 py-1.5 rounded-xl text-xs font-bold transition ${
                tab === 'settings'
                  ? 'bg-gradient-to-l from-indigo-600 to-purple-600 text-white shadow-md shadow-indigo-500/25'
                  : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
              }`}
            >
              <Settings className="w-3.5 h-3.5" /> تنظیمات
            </button>
          </nav>

          <div className="flex items-center gap-2">
            <button
              onClick={() => setDark((d) => !d)}
              className="p-2.5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white/70 dark:bg-slate-900/70 hover:border-indigo-500/50 transition"
              title="تغییر تم"
            >
              {dark ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4 text-slate-700" />}
            </button>
            {authEnabled && (
              <form method="post" action="/api/auth/logout">
                <button
                  type="submit"
                  className="p-2.5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white/70 dark:bg-slate-900/70 hover:border-rose-500/50 hover:text-rose-400 text-slate-500 dark:text-slate-400 transition"
                  title="خروج از سامانه"
                >
                  <LogOut className="w-4 h-4" />
                </button>
              </form>
            )}
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 py-7 space-y-6">
        {tab === 'settings' && <SettingsView />}

        {tab === 'crm' && (
          <CrmView onSelectLead={setSelectedLead} refreshToken={crmRefresh} />
        )}

        {tab === 'history' && (
          <HistoryView
            jobs={jobs}
            onOpenJob={openJob}
            onDeleteJob={handleDeleteJob}
            onRescan={handleRescan}
            onOpenImport={() => setShowImport(true)}
            onOpenDiff={() => {
              setDiffBase(jobs[1]?.id || '')
              setDiffTarget(jobs[0]?.id || '')
              setDiffResult(null)
              setShowDiff(true)
            }}
          />
        )}

        {tab === 'discover' && (
          <>
            <SearchHero
              query={query}
              city={city}
              scanDepth={scanDepth}
              selectedSourcesCount={selectedSources.length}
              starting={starting}
              isScanning={isScanning}
              leadsCount={leads.length}
              errorMsg={errorMsg}
              onQueryChange={setQuery}
              onCityChange={setCity}
              onDepthChange={setScanDepth}
              onSubmit={handleStart}
            />

            <LiveProgress
              activeJob={activeJob}
              isScanning={isScanning}
              leadsCount={leads.length}
              onCancel={handleCancelJob}
              onRescan={handleRescan}
            />

            {/* BENTO GRID (Visible when idle so dashboard always looks rich & alive!) */}
            {!activeJob && (
              <section className="space-y-6">
                {/* Interactive Source Selector Cards */}
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <h3 className="text-sm font-extrabold flex items-center gap-2">
                      <Layers className="w-4 h-4 text-indigo-400" /> منابع اسکن (برای فعال/غیرفعال کردن کلیک کن)
                    </h3>
                    <button
                      onClick={() =>
                        setSelectedSources(
                          selectedSources.length === DEFAULT_SOURCES.length ? [] : DEFAULT_SOURCES
                        )
                      }
                      className="text-xs text-indigo-400 hover:underline font-medium"
                    >
                      {selectedSources.length === DEFAULT_SOURCES.length ? 'لغو انتخاب همه' : 'انتخاب همه'}
                    </button>
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                    {Object.entries(SOURCE_DETAILS).map(([id, info]) => {
                      const active = selectedSources.includes(id)
                      return (
                        <button
                          key={id}
                          type="button"
                          onClick={() => toggleSource(id)}
                          className={`text-right rounded-2xl p-4 border transition-all duration-200 ${
                            active
                              ? `bg-gradient-to-br ${info.accent} shadow-lg -translate-y-0.5`
                              : 'bg-white/60 dark:bg-slate-900/50 border-slate-200 dark:border-slate-800 opacity-55 hover:opacity-85'
                          }`}
                        >
                          <div className="flex items-center justify-between mb-1.5">
                            <span className="font-bold text-sm text-slate-900 dark:text-white">
                              {info.title}
                            </span>
                            <span
                              className={`w-2.5 h-2.5 rounded-full ${
                                active ? 'bg-emerald-400 shadow-[0_0_8px_#34d399]' : 'bg-slate-500'
                              }`}
                            />
                          </div>
                          <p className="text-[11px] text-slate-500 dark:text-slate-300/80 leading-relaxed">
                            {info.desc}
                          </p>
                        </button>
                      )
                    })}
                    {/* Smart AI Engine Card */}
                    <div
                      onClick={() => setTab('settings')}
                      className="cursor-pointer rounded-2xl p-4 border border-dashed border-indigo-500/40 bg-indigo-500/5 hover:bg-indigo-500/10 transition flex flex-col justify-between"
                    >
                      <div className="flex items-center justify-between mb-1.5">
                        <span className="font-bold text-sm text-indigo-400 flex items-center gap-1.5">
                          <Sparkles className="w-4 h-4" /> تنظیم کلیدها
                        </span>
                        <ArrowLeft className="w-3.5 h-3.5 text-indigo-400" />
                      </div>
                      <p className="text-[11px] text-slate-500 dark:text-slate-400 leading-relaxed">
                        Gemini، نشان، Serper و کوکی نشست محلی خودت رو اینجا مدیریت کن.
                      </p>
                    </div>
                  </div>
                </div>

                {/* Vertical Authority Spotlight + Smart Pipeline */}
                <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
                  <div className="lg:col-span-7 rounded-3xl border border-slate-200 dark:border-slate-800 bg-white/80 dark:bg-slate-900/65 glass-card p-6 space-y-4">
                    <h3 className="text-sm font-extrabold flex items-center gap-2">
                      <Building2 className="w-4 h-4 text-purple-400" /> رجیستری هوشمند مراجع تخصصی ایران
                    </h3>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                      {VERTICAL_SPOTLIGHT.map((v) => {
                        const Icon = v.icon
                        return (
                          <div
                            key={v.label}
                            className="rounded-2xl bg-slate-50 dark:bg-slate-950/70 border border-slate-200 dark:border-slate-800/80 p-3.5 flex items-start gap-3"
                          >
                            <div className="p-2 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
                              <Icon className={`w-4 h-4 ${v.color}`} />
                            </div>
                            <div className="min-w-0">
                              <div className="text-xs font-bold">{v.label}</div>
                              <div className="text-[11px] text-slate-400 mt-0.5 truncate">{v.sites}</div>
                            </div>
                          </div>
                        )
                      })}
                    </div>
                  </div>

                  <div className="lg:col-span-5 rounded-3xl border border-slate-200 dark:border-slate-800 bg-white/80 dark:bg-slate-900/65 glass-card p-6 space-y-4">
                    <h3 className="text-sm font-extrabold flex items-center gap-2">
                      <ShieldCheck className="w-4 h-4 text-emerald-400" /> خط پردازش هوشمند رادار لید
                    </h3>
                    <ol className="space-y-3 text-xs">
                      {[
                        ['۱', 'گسترش خودکار کلمات کلیدی', 'تولید هم‌معنی‌ها و فیلتر اخبار و استخدام'],
                        ['۲', 'اسکن هم‌زمان همه منابع', 'دریافت موازی و بدون معطلی از نقشه‌ها و وب'],
                        ['۳', 'پاکسازی و ادغام فازی', 'یکدست‌سازی شماره‌های فارسی و ادغام تکراری‌ها'],
                        ['۴', 'امتیازدهی و خروجی آماده کمپین', 'فایل Excel چندشیتی + نقشه تعاملی'],
                      ].map(([num, t, d]) => (
                        <li key={num} className="flex items-start gap-3">
                          <span className="w-6 h-6 rounded-lg bg-indigo-500/15 text-indigo-400 border border-indigo-500/30 flex items-center justify-center font-bold shrink-0">
                            {num}
                          </span>
                          <div>
                            <div className="font-bold text-slate-800 dark:text-slate-100">{t}</div>
                            <div className="text-slate-400 text-[11px] mt-0.5">{d}</div>
                          </div>
                        </li>
                      ))}
                    </ol>
                  </div>
                </div>
              </section>
            )}

            {/* KPI Summary + Collapsible Mini Analytics */}
            {leads.length > 0 && (
              <section className="space-y-3">
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                  {[
                    { label: 'کل لیدهای یکتا', value: leads.length, color: 'text-slate-900 dark:text-white' },
                    { label: 'دارای شماره موبایل', value: stats.withMobile, color: 'text-emerald-400' },
                    { label: '🔥 لیدهای داغ (آماده تماس)', value: stats.hotCount, color: 'text-amber-400' },
                    { label: 'بدون وب‌سایت', value: stats.withoutSite, color: 'text-indigo-400' },
                  ].map((k) => (
                    <div
                      key={k.label}
                      className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white/85 dark:bg-slate-900/75 glass-card p-5"
                    >
                      <div className="text-xs text-slate-400">{k.label}</div>
                      <div className={`text-3xl font-extrabold mt-1.5 ${k.color}`}>
                        {formatFaNum(k.value)}
                      </div>
                    </div>
                  ))}
                </div>
                <div className="flex justify-end">
                  <button
                    type="button"
                    onClick={() => setShowAnalytics((v) => !v)}
                    className="inline-flex items-center gap-1.5 text-xs text-indigo-400 hover:underline font-bold"
                  >
                    <BarChart3 className="w-3.5 h-3.5" />
                    {showAnalytics ? 'مخفی کردن نمودارهای تحلیلی' : 'نمایش نمودارهای تحلیلی'}
                  </button>
                </div>
                {showAnalytics && <AnalyticsPanel leads={leads} />}
              </section>
            )}

            {/* Filters + View Switcher (Table / Cards / Map) */}
            {leads.length > 0 && (
              <section className="space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white/85 dark:bg-slate-900/75 glass-card p-3">
                  <div className="flex flex-wrap items-center gap-2">
                    <div className="relative">
                      <Filter className="w-3.5 h-3.5 text-slate-400 absolute right-3 top-1/2 -translate-y-1/2" />
                      <input
                        type="text"
                        value={filterText}
                        onChange={(e) => setFilterText(e.target.value)}
                        placeholder="فیلتر سریع نام، آدرس یا شماره..."
                        className="rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-700 pr-8 pl-3 py-1.5 text-xs w-52"
                      />
                    </div>
                    <button
                      onClick={() => setOnlyHot((v) => !v)}
                      className={`text-xs px-3 py-1.5 rounded-full border font-bold transition inline-flex items-center gap-1 ${
                        onlyHot
                          ? 'bg-gradient-to-l from-amber-500 to-rose-500 text-white border-amber-400 shadow'
                          : 'border-amber-500/40 text-amber-400 hover:bg-amber-500/10'
                      }`}
                    >
                      <Flame className="w-3.5 h-3.5" /> لید داغ ({formatFaNum(stats.hotCount)})
                    </button>
                    <button
                      onClick={() => setOnlyMobile((v) => !v)}
                      className={`text-xs px-3 py-1.5 rounded-full border font-medium transition ${
                        onlyMobile ? 'bg-emerald-600 text-white border-emerald-500' : 'border-slate-200 dark:border-slate-700 text-slate-500 dark:text-slate-300'
                      }`}
                    >
                      فقط موبایل‌دار
                    </button>
                    <button
                      onClick={() => setOnlyNoSite((v) => !v)}
                      className={`text-xs px-3 py-1.5 rounded-full border font-medium transition ${
                        onlyNoSite ? 'bg-amber-600 text-white border-amber-500' : 'border-slate-200 dark:border-slate-700 text-slate-500 dark:text-slate-300'
                      }`}
                    >
                      بدون سایت
                    </button>
                    <button
                      onClick={() => setOnlyIG((v) => !v)}
                      className={`text-xs px-3 py-1.5 rounded-full border font-medium transition ${
                        onlyIG ? 'bg-pink-600 text-white border-pink-500' : 'border-slate-200 dark:border-slate-700 text-slate-500 dark:text-slate-300'
                      }`}
                    >
                      دارای اینستاگرام
                    </button>
                    {activeJob?.new_since_last > 0 && (
                      <button
                        onClick={() => setOnlyNew((v) => !v)}
                        className={`text-xs px-3 py-1.5 rounded-full border font-medium transition ${
                          onlyNew ? 'bg-indigo-600 text-white border-indigo-500' : 'border-slate-200 dark:border-slate-700 text-slate-500 dark:text-slate-300'
                        }`}
                      >
                        فقط جدیدها
                      </button>
                    )}
                    <CustomSelect
                      value={sourceFilter}
                      onChange={setSourceFilter}
                      options={[
                        { value: 'all', label: 'همه منابع' },
                        ...Object.entries(SOURCE_META).map(([k, v]) => ({ value: k, label: v.label })),
                      ]}
                      className="min-w-[130px]"
                    />
                    <CustomSelect
                      value={signalFilter}
                      onChange={setSignalFilter}
                      options={[
                        { value: 'all', label: 'همه سیگنال‌ها' },
                        { value: 'no_site_has_mobile', label: 'بدون سایت + موبایل' },
                        { value: 'no_site_has_ig', label: 'بدون سایت + اینستا' },
                        { value: 'ssl_missing', label: 'سایت بدون SSL' },
                        { value: 'slow_site', label: 'سایت کند' },
                        { value: 'has_enamad', label: 'دارای اینماد' },
                        { value: 'has_payment', label: 'درگاه پرداخت' },
                        { value: 'hiring_growth', label: 'در حال استخدام (رشد)' },
                        { value: 'online_shop', label: 'فروشگاه آنلاین' },
                      ]}
                      className="min-w-[140px]"
                    />
                    <CustomSelect
                      value={minScore}
                      onChange={(v) => setMinScore(Number(v))}
                      options={[
                        { value: 0, label: 'هر امتیازی' },
                        { value: 40, label: 'امتیاز ۴۰+' },
                        { value: 70, label: 'امتیاز ۷۰+' },
                      ]}
                      className="min-w-[115px]"
                    />
                    {allTags.length > 0 && (
                      <CustomSelect
                        value={tagFilter}
                        onChange={setTagFilter}
                        options={[
                          { value: 'all', label: 'همه برچسب‌ها' },
                          ...allTags.map((t) => ({ value: t, label: t })),
                        ]}
                        className="min-w-[130px]"
                        buttonClassName="border-indigo-500/40 text-indigo-300"
                      />
                    )}
                  </div>

                  <div className="flex items-center gap-1 bg-slate-100 dark:bg-slate-950 p-1 rounded-xl border border-slate-200 dark:border-slate-800">
                    <button
                      onClick={() => setViewMode('table')}
                      className={`flex items-center gap-1 px-3 py-1 rounded-lg text-xs font-bold transition ${
                        viewMode === 'table' ? 'bg-indigo-600 text-white' : 'text-slate-400'
                      }`}
                    >
                      <Table2 className="w-3.5 h-3.5" /> جدول
                    </button>
                    <button
                      onClick={() => setViewMode('cards')}
                      className={`flex items-center gap-1 px-3 py-1 rounded-lg text-xs font-bold transition ${
                        viewMode === 'cards' ? 'bg-indigo-600 text-white' : 'text-slate-400'
                      }`}
                    >
                      <LayoutGrid className="w-3.5 h-3.5" /> کارت
                    </button>
                    <button
                      onClick={() => setViewMode('map')}
                      className={`flex items-center gap-1 px-3 py-1 rounded-lg text-xs font-bold transition ${
                        viewMode === 'map' ? 'bg-indigo-600 text-white' : 'text-slate-400'
                      }`}
                    >
                      <MapIcon className="w-3.5 h-3.5" /> نقشه
                    </button>
                  </div>
                </div>

                {viewMode === 'map' ? (
                  <LeadMap leads={filteredLeads} onSelectLead={setSelectedLead} />
                ) : viewMode === 'cards' ? (
                  <>
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                      {pagedLeads.map((lead) => (
                      <div
                        key={lead.id}
                        onClick={() => setSelectedLead(lead)}
                        className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white/85 dark:bg-slate-900/75 glass-card p-5 space-y-3 hover:border-indigo-500/60 hover:-translate-y-0.5 cursor-pointer transition"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div className="min-w-0 space-y-1">
                            <h4 className="font-bold text-sm leading-snug line-clamp-2">{lead.name}</h4>
                            {isHotProspect(lead) && (
                              <span className="inline-flex items-center gap-1 text-[10px] font-bold px-2 py-0.5 rounded-full bg-amber-500/15 text-amber-400 border border-amber-500/30">
                                <Flame className="w-3 h-3" /> لید داغ
                              </span>
                            )}
                          </div>
                          <span className={`text-xs font-bold px-2.5 py-1 rounded-full border shrink-0 ${scoreColor(lead.score)}`}>
                            {formatFaNum(lead.score)}
                          </span>
                        </div>
                        <div className="text-xs text-slate-400 line-clamp-2 min-h-[32px]">
                          {lead.address || 'آدرس ثبت نشده'}
                        </div>
                        <div className="flex items-center justify-between pt-2 border-t border-slate-100 dark:border-slate-800">
                          {lead.mobiles?.[0] ? (
                            <span className="text-xs font-bold text-emerald-400 inline-flex items-center gap-1.5 tabular-nums" dir="ltr">
                              <Smartphone className="w-3.5 h-3.5 shrink-0" /> {formatPhone(lead.mobiles[0])}
                            </span>
                          ) : lead.landlines?.[0] ? (
                            <span className="text-xs font-bold text-blue-400 inline-flex items-center gap-1.5 tabular-nums" dir="ltr">
                              <Phone className="w-3.5 h-3.5 shrink-0" /> {formatPhone(lead.landlines[0])}
                            </span>
                          ) : (
                            <span className="text-[11px] text-amber-400 flex items-center gap-1">
                              <Lock className="w-3 h-3" /> بررسی لینک
                            </span>
                          )}
                          <div className="flex gap-1">
                            {(lead.sources || []).slice(0, 2).map((s) => (
                              <span
                                key={s}
                                className={`text-[10px] px-2 py-0.5 rounded-full border ${
                                  SOURCE_META[s]?.color || 'border-slate-700 text-slate-300'
                                }`}
                              >
                                {SOURCE_META[s]?.label || s}
                              </span>
                            ))}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                    <Pagination
                      page={page}
                      pageSize={pageSize}
                      totalItems={filteredLeads.length}
                      onPageChange={setPage}
                      onPageSizeChange={setPageSize}
                    />
                  </>
                ) : (
                  <>
                  <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white/85 dark:bg-slate-900/75 glass-card overflow-x-auto">
                    <table className="w-full text-right text-sm">
                      <thead className="bg-slate-50/80 dark:bg-slate-950/70 border-b border-slate-200 dark:border-slate-800 text-xs text-slate-500 dark:text-slate-400">
                        <tr>
                          <th className="py-3.5 px-3 w-10">
                            <input
                              type="checkbox"
                              checked={filteredLeads.length > 0 && filteredLeads.every((l) => selectedIds.has(l.id))}
                              onChange={toggleSelectAll}
                              className="w-4 h-4 rounded accent-indigo-600 cursor-pointer"
                            />
                          </th>
                          <th onClick={() => toggleSort('name')} className="py-3.5 px-4 font-bold cursor-pointer select-none hover:text-indigo-400">
                            <span className="inline-flex items-center gap-1">کسب‌وکار <ArrowUpDown className="w-3 h-3" /></span>
                          </th>
                          <th onClick={() => toggleSort('score')} className="py-3.5 px-3 font-bold text-center cursor-pointer select-none hover:text-indigo-400">
                            <span className="inline-flex items-center gap-1">امتیاز <ArrowUpDown className="w-3 h-3" /></span>
                          </th>
                          <th onClick={() => toggleSort('mobile')} className="py-3.5 px-3 font-bold cursor-pointer select-none hover:text-indigo-400">
                            <span className="inline-flex items-center gap-1">تماس <ArrowUpDown className="w-3 h-3" /></span>
                          </th>
                          <th className="py-3.5 px-3 font-bold">آدرس</th>
                          <th className="py-3.5 px-3 font-bold">آنلاین</th>
                          <th onClick={() => toggleSort('sources')} className="py-3.5 px-3 font-bold cursor-pointer select-none hover:text-indigo-400">
                            <span className="inline-flex items-center gap-1">منابع <ArrowUpDown className="w-3 h-3" /></span>
                          </th>
                          <th className="py-3.5 px-3 font-bold">وضعیت</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                        {pagedLeads.map((lead) => (
                          <tr
                            key={lead.id}
                            onClick={() => setSelectedLead(lead)}
                            className={`hover:bg-indigo-500/5 cursor-pointer transition ${
                              selectedIds.has(lead.id) ? 'bg-indigo-500/10' : ''
                            }`}
                          >
                            <td className="py-3.5 px-3" onClick={(e) => toggleSelectOne(lead.id, e)}>
                              <input
                                type="checkbox"
                                checked={selectedIds.has(lead.id)}
                                onChange={() => {}}
                                className="w-4 h-4 rounded accent-indigo-600 cursor-pointer"
                              />
                            </td>
                            <td className="py-3.5 px-4 max-w-[320px]">
                              <div className="flex items-center gap-2 flex-nowrap">
                                <span className="font-bold text-slate-900 dark:text-white truncate">
                                  {lead.name}
                                </span>
                                {isHotProspect(lead) && (
                                  <span className="inline-flex items-center gap-0.5 text-[10px] font-bold px-2 py-0.5 rounded-full bg-gradient-to-l from-amber-500/20 to-rose-500/15 text-amber-400 border border-amber-500/35 shrink-0 whitespace-nowrap">
                                    <Flame className="w-3 h-3" /> لید داغ
                                  </span>
                                )}
                                {lead.is_new_in_diff && (
                                  <span className="inline-block text-[10px] px-2 py-0.5 rounded-full bg-indigo-500/20 text-indigo-400 shrink-0 whitespace-nowrap">
                                    جدید
                                  </span>
                                )}
                              </div>
                              {(lead.tags || []).length > 0 && (
                                <div className="flex items-center gap-1 flex-wrap mt-1">
                                  {(lead.tags || []).slice(0, 3).map((t) => (
                                    <span
                                      key={t}
                                      className="inline-flex items-center gap-0.5 text-[10px] px-2 py-0.5 rounded-full bg-cyan-500/15 text-cyan-300 border border-cyan-500/30"
                                    >
                                      <Tag className="w-2.5 h-2.5" /> {t}
                                    </span>
                                  ))}
                                </div>
                              )}
                            </td>
                            <td className="py-3.5 px-3 text-center">
                              <span
                                className={`inline-block text-xs font-bold px-2.5 py-1 rounded-full border ${scoreColor(lead.score)}`}
                              >
                                {formatFaNum(lead.score)}
                              </span>
                            </td>
                            <td className="py-3.5 px-3 whitespace-nowrap">
                              {lead.mobiles?.[0] ? (
                                <div className="text-xs font-bold text-emerald-400 flex items-center gap-1.5 tabular-nums" dir="ltr">
                                  <Smartphone className="w-3.5 h-3.5 shrink-0" /> {formatPhone(lead.mobiles[0])}
                                </div>
                              ) : lead.landlines?.[0] ? (
                                <div className="text-xs font-bold text-blue-400 flex items-center gap-1.5 tabular-nums" dir="ltr">
                                  <Phone className="w-3.5 h-3.5 shrink-0" /> {formatPhone(lead.landlines[0])}
                                </div>
                              ) : lead.needs_login_for_contact ? (
                                <span className="inline-flex items-center gap-1 text-[11px] text-amber-400">
                                  <Lock className="w-3 h-3" /> ورود در مرورگر
                                </span>
                              ) : (
                                <span className="text-xs text-slate-500">—</span>
                              )}
                            </td>
                            <td className="py-3.5 px-3 max-w-[220px]">
                              <div className="text-xs text-slate-500 dark:text-slate-400 truncate">
                                {lead.address || '—'}
                              </div>
                            </td>
                            <td className="py-3.5 px-3">
                              <div className="flex items-center gap-1.5" onClick={(e) => e.stopPropagation()}>
                                {lead.website && (
                                  <a
                                    href={lead.website}
                                    target="_blank"
                                    rel="noreferrer"
                                    className="p-1.5 rounded-lg bg-indigo-500/10 text-indigo-400 hover:bg-indigo-500/20"
                                  >
                                    <Globe className="w-3.5 h-3.5" />
                                  </a>
                                )}
                                {lead.instagram && (
                                  <a
                                    href={lead.instagram}
                                    target="_blank"
                                    rel="noreferrer"
                                    className="text-[10px] px-2 py-1 rounded-lg bg-pink-500/15 text-pink-400"
                                  >
                                    IG
                                  </a>
                                )}
                                {lead.source_urls?.[0]?.url && (
                                  <a
                                    href={lead.source_urls[0].url}
                                    target="_blank"
                                    rel="noreferrer"
                                    className="p-1.5 rounded-lg bg-slate-500/10 text-slate-400 hover:text-white"
                                  >
                                    <ExternalLink className="w-3.5 h-3.5" />
                                  </a>
                                )}
                              </div>
                            </td>
                            <td className="py-3.5 px-3">
                              <div className="flex flex-wrap gap-1">
                                {(lead.sources || []).slice(0, 2).map((s) => (
                                  <span
                                    key={s}
                                    className={`text-[10px] px-2 py-0.5 rounded-full border ${
                                      SOURCE_META[s]?.color || 'border-slate-700 text-slate-300'
                                    }`}
                                  >
                                    {SOURCE_META[s]?.label || s}
                                  </span>
                                ))}
                                {(lead.sources || []).length > 2 && (
                                  <span className="text-[10px] text-slate-400">
                                    +{lead.sources.length - 2}
                                  </span>
                                )}
                              </div>
                            </td>
                            <td className="py-3.5 px-3 whitespace-nowrap">
                              <span
                                className={`text-[11px] px-2.5 py-1 rounded-full border ${
                                  LEAD_STATUS_META[lead.lead_status]?.badge || LEAD_STATUS_META.new.badge
                                }`}
                              >
                                {LEAD_STATUS_META[lead.lead_status]?.label || 'جدید'}
                              </span>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                    {filteredLeads.length === 0 && (
                      <div className="p-10 text-center text-sm text-slate-400">
                        هیچ رکوردی با فیلترهای انتخاب‌شده مطابقت ندارد.
                      </div>
                    )}
                    </div>
                    <Pagination
                      page={page}
                      pageSize={pageSize}
                      totalItems={filteredLeads.length}
                      onPageChange={setPage}
                      onPageSizeChange={setPageSize}
                    />
                  </>
                )}
              </section>
            )}
          </>
        )}
      </main>

      <LeadDrawer
        lead={selectedLead}
        onClose={() => setSelectedLead(null)}
        onSave={handleSaveLead}
      />

      {/* Floating Bulk Action Bar */}
      {selectedIds.size > 0 && (
        <div className="fixed bottom-5 left-1/2 -translate-x-1/2 z-40 rounded-2xl border border-indigo-500/40 bg-slate-900/95 text-slate-100 glass-card shadow-2xl px-4 py-3 flex flex-wrap items-center gap-2.5 max-w-[95vw]">
          <span className="text-xs font-bold text-indigo-300 inline-flex items-center gap-1.5 pl-2 border-l border-slate-700">
            <CheckSquare className="w-4 h-4" />
            {formatFaNum(selectedIds.size)} انتخاب‌شده
          </span>
          <button
            onClick={handleCopySelectedMobiles}
            className="text-xs px-3 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white font-bold inline-flex items-center gap-1"
          >
            <Copy className="w-3.5 h-3.5" /> کپی موبایل‌ها
          </button>
          <button
            onClick={handleExportSelectedCsv}
            className="text-xs px-3 py-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-bold inline-flex items-center gap-1"
          >
            <Download className="w-3.5 h-3.5" /> CSV انتخاب‌شده
          </button>
          <CustomSelect
            value=""
            placeholder="تغییر وضعیت دسته‌ای..."
            onChange={(val) => {
              if (val) handleBulkStatus(val)
            }}
            options={Object.entries(LEAD_STATUS_META).map(([k, v]) => ({ value: k, label: v.label }))}
            dropUp
            className="min-w-[165px]"
            buttonClassName="bg-slate-800 border-slate-700 text-slate-100"
          />
          <button
            onClick={() => setSelectedIds(new Set())}
            className="p-1.5 rounded-lg hover:bg-slate-800 text-slate-400"
            title="لغو انتخاب"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* Import Excel / CSV Modal */}
      {showImport && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <div className="absolute inset-0 bg-slate-950/70 backdrop-blur-sm" onClick={() => setShowImport(false)} />
          <div className="relative z-10 w-full max-w-md rounded-3xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-4 shadow-2xl">
            <div className="flex items-center justify-between">
              <h3 className="font-extrabold text-base flex items-center gap-2 text-cyan-400">
                <Upload className="w-4 h-4" /> ایمپورت Excel / CSV
              </h3>
              <button onClick={() => setShowImport(false)} className="p-1 text-slate-400 hover:text-white"><X className="w-5 h-5" /></button>
            </div>
            <p className="text-xs text-slate-400 leading-relaxed">
              فایل `.xlsx` یا `.csv` خودت رو انتخاب کن. سامانه خودکار شماره‌ها و نام‌ها رو یکدست می‌کنه، تکراری‌ها رو ادغام می‌کنه و امتیازدهی انجام می‌ده!
            </p>
            <div className="grid grid-cols-2 gap-2.5">
              <input
                type="text"
                value={importCat}
                onChange={(e) => setImportCat(e.target.value)}
                placeholder="عنوان/صنف (مثلاً: مشتریان قدیم)"
                className="rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-700 px-3 py-2 text-xs"
              />
              <input
                type="text"
                value={importCity}
                onChange={(e) => setImportCity(e.target.value)}
                placeholder="شهر پیش‌فرض"
                className="rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-700 px-3 py-2 text-xs"
              />
            </div>
            <button
              type="button"
              disabled={importBusy}
              onClick={() => importFileRef.current?.click()}
              className="w-full py-3 rounded-xl bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 text-white text-sm font-bold flex items-center justify-center gap-2 transition"
            >
              {importBusy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Upload className="w-4 h-4" />}
              {importBusy ? 'در حال پاکسازی و ادغام...' : 'انتخاب فایل (.xlsx / .csv)'}
            </button>
            <input ref={importFileRef} type="file" accept=".csv,.xlsx,.xlsm" onChange={handleImportFile} className="hidden" />
          </div>
        </div>
      )}

      {/* Diff Inspector Modal */}
      {showDiff && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <div className="absolute inset-0 bg-slate-950/70 backdrop-blur-sm" onClick={() => setShowDiff(false)} />
          <div className="relative z-10 w-full max-w-2xl max-h-[85vh] overflow-y-auto rounded-3xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-4 shadow-2xl">
            <div className="flex items-center justify-between">
              <h3 className="font-extrabold text-base flex items-center gap-2 text-purple-400">
                <GitCompare className="w-4 h-4" /> مقایسه‌گر دو اسکن (Diff Inspector)
              </h3>
              <button onClick={() => setShowDiff(false)} className="p-1 text-slate-400 hover:text-white"><X className="w-5 h-5" /></button>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <label className="space-y-1">
                <span className="text-[11px] text-slate-400">اسکن مبنا (قدیمی‌تر)</span>
                <CustomSelect
                  value={diffBase}
                  onChange={setDiffBase}
                  options={jobs.map((j) => ({
                    value: j.id,
                    label: `${j.query} • ${j.city} (${formatFaNum(j.merged_count)})`,
                  }))}
                  className="w-full"
                />
              </label>
              <label className="space-y-1">
                <span className="text-[11px] text-slate-400">اسکن جدید</span>
                <CustomSelect
                  value={diffTarget}
                  onChange={setDiffTarget}
                  options={jobs.map((j) => ({
                    value: j.id,
                    label: `${j.query} • ${j.city} (${formatFaNum(j.merged_count)})`,
                  }))}
                  className="w-full"
                />
              </label>
            </div>
            <button onClick={handleRunDiff} disabled={diffBusy} className="w-full py-2.5 rounded-xl bg-purple-600 hover:bg-purple-500 text-white text-xs font-bold transition">
              {diffBusy ? 'در حال مقایسه...' : 'مقایسه کن'}
            </button>
            {diffResult && (
              <div className="space-y-4 pt-2">
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-center">
                  <div className="rounded-xl bg-emerald-500/10 border border-emerald-500/30 p-3">
                    <div className="text-[10px] text-emerald-400">جدید اضافه‌شده</div>
                    <div className="text-xl font-extrabold text-emerald-400">{formatFaNum(diffResult.added.length)}</div>
                  </div>
                  <div className="rounded-xl bg-amber-500/10 border border-amber-500/30 p-3">
                    <div className="text-[10px] text-amber-400">تغییر شماره</div>
                    <div className="text-xl font-extrabold text-amber-400">{formatFaNum(diffResult.phone_changed.length)}</div>
                  </div>
                  <div className="rounded-xl bg-rose-500/10 border border-rose-500/30 p-3">
                    <div className="text-[10px] text-rose-400">حذف‌شده</div>
                    <div className="text-xl font-extrabold text-rose-400">{formatFaNum(diffResult.removed.length)}</div>
                  </div>
                  <div className="rounded-xl bg-slate-500/10 border border-slate-500/30 p-3">
                    <div className="text-[10px] text-slate-400">بدون تغییر</div>
                    <div className="text-xl font-extrabold">{formatFaNum(diffResult.unchanged_count)}</div>
                  </div>
                </div>
                {diffResult.added.length > 0 && (
                  <div className="space-y-1.5">
                    <div className="text-xs font-bold text-emerald-400">لیدهای جدید ({formatFaNum(diffResult.added.length)})</div>
                    <div className="max-h-40 overflow-y-auto space-y-1">
                      {diffResult.added.map((l) => (
                        <div key={l.id} className="text-xs px-3 py-1.5 rounded-lg bg-emerald-500/5 border border-emerald-500/20 flex justify-between">
                          <span>{l.name}</span>
                          <span dir="ltr" className="text-emerald-400">{l.mobiles?.[0] || l.landlines?.[0] || '—'}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
                {diffResult.phone_changed.length > 0 && (
                  <div className="space-y-1.5">
                    <div className="text-xs font-bold text-amber-400">تغییر شماره ({formatFaNum(diffResult.phone_changed.length)})</div>
                    <div className="max-h-40 overflow-y-auto space-y-1">
                      {diffResult.phone_changed.map((c, idx) => (
                        <div key={idx} className="text-xs px-3 py-1.5 rounded-lg bg-amber-500/5 border border-amber-500/20">
                          <b>{c.name}</b> — <span dir="ltr">{c.old_mobiles.join(', ') || '—'}</span> → <span dir="ltr" className="text-amber-300">{c.new_mobiles.join(', ') || '—'}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Sleek Toast Notification */}
      {toast && (
        <div
          className={`fixed bottom-5 left-5 z-50 px-4 py-2.5 rounded-xl border text-xs font-bold shadow-2xl glass-card flex items-center gap-2 transition ${
            toast.type === 'error'
              ? 'bg-rose-950/90 border-rose-500/40 text-rose-200'
              : 'bg-emerald-950/90 border-emerald-500/40 text-emerald-200'
          }`}
        >
          {toast.type === 'error' ? <AlertTriangle className="w-4 h-4" /> : <CheckCircle2 className="w-4 h-4" />}
          {toast.msg}
        </div>
      )}
    </div>
  )
}
