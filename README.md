<div align="center" dir="rtl">

# 🎯 رادار لید (Radar Lead)

**سامانه هوشمند کشف، پاکسازی و مدیریت لیدهای محلی در هر شهر و صنف**

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev)
[![TailwindCSS](https://img.shields.io/badge/Tailwind-3.4-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white)](https://tailwindcss.com)
[![SQLite](https://img.shields.io/badge/SQLite-WAL%20%2B%20DPAPI-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](https://sqlite.org)

<br />

فقط **حوزه شغلی** و **شهر** را وارد کنید؛ **رادار لید** به‌صورت خودکار منابع عمومی، نقشه‌ها، مراجع تخصصی هر صنف، دایرکتوری‌ها، آگهی‌ها و جستجوی هوشمند هوش مصنوعی را بررسی کرده و یک لیست **تمیز، ادغام‌شده، امتیازدهی‌شده و آماده بازاریابی** تحویل می‌دهد.

</div>

---

## ✨ ویژگی‌های کلیدی

* **🔍 اسکن نوبتی چندمنبعی (Ordered Pipeline):**
  1. **نقشه OpenStreetMap** (با پشتیبانی از ۳ سرور آینه و کش مختصات شهر)
  2. **نقشه نشان** (پشتیبانی از API رسمی + Fallback هوشمند ایندکس وب)
  3. **جستجوی گوگل / وب + Google Maps Places** (از طریق Serper API / Custom Search)
  4. **مراجع تخصصی هر صنف** (رجیستری هوشمند: مرکز وکلا، کانون وکلا، دکتردکتر، دکترتو، نوبت.آی‌آر، پذیرش۲۴، کلید، دلتا، چیدانه، فیدیلیو، باما و...)
  5. **دایرکتوری‌های عمومی مشاغل** (کتاب اول، بهترینو، رسمیو، بیزای)
  6. **دیوار و شیپور** (استخراج اطلاعات عمومی + امکان ثبت نشست محلی کاربر)
  7. **جستجوی هوشمند AI (۳ مرحله‌ای موازی):** لیست جامع وب + مراجع رسمی + کشف کسب‌وکارهای فعال **بدون وب‌سایت** (ایده‌آل برای فروش خدمات طراحی سایت!)
* **🧠 استخراج عمیق صفحات لیست (Deep Listicle Parser):**
  * به‌جای نمایش لینک صفحه‌های لیستی (مثل بهترینو)، وارد صفحه شده و از طریق `JSON-LD`، `__NEXT_DATA__` و بلوک‌های HTML، اطلاعات **تک‌تک افراد و کسب‌وکارها** را استخراج می‌کند.
* **🧹 داور هوشمند کیفیت (Universal AI Lead Curator):**
  * فیلتر عمومی و مستقل از صنف برای حذف تیترهای فوتر، مقالات آموزشی، عبارت‌های سئو، نام خالی شهر و اصناف نامرتبط.
* **🔗 ادغام فازی و امتیازدهی (0 تا 100):**
  * یکدست‌سازی حروف و ارقام فارسی/عربی، اعتبارسنجی پیش‌شماره تلفن ثابت هر شهر، استخراج **موبایل، تلفن ثابت، ایمیل، آدرس، وب‌سایت واقعی** (بدون ثبت سایت‌های دایرکتوری به‌جای سایت شخص) و شبکه‌های اجتماعی ایرانی و خارجی (اینستاگرام، تلگرام، واتساپ، ایتا، روبیکا، بله، لینکدین).
* **🎨 رابط کاربری مدرن فارسی (RTL):**
  * طراحی Glassmorphism با **فونت ایران‌سنس**، رادار متحرک زنده، حالت **تاریک و روشن**، ۳ نمای نمایش نتایج (**جدول هوشمند** / **کارت بصری** / **نقشه تعاملی Leaflet**)، فیلترهای یک‌کلیکی («فقط موبایل‌دار»، «بدون سایت»، «دارای اینستاگرام»، «فقط جدیدها») و کشوی جزئیات با پیگیری فروش (CRM ساده).
* **📊 خروجی آماده کمپین:**
  * فایل **Excel چندشیتی** (خلاصه آمار + لیست کامل + شیت فقط موبایل‌ها برای پیامک) و **CSV** (با UTF-8 BOM).
* **🔐 امنیت و بهینه‌سازی دیتابیس:**
  * SQLite در حالت `WAL` با ایندکس‌های ترکیبی و `UNIQUE(job_id, fingerprint)`.
  * رمزنگاری محلی کلیدهای API و نشست‌ها روی دیسک با **Windows DPAPI**.
  * محدودسازی CORS به آدرس‌های محلی و قیدهای `CHECK` در سطح دیتابیس.

---

## 🏗️ ساختار پروژه

```text
radar-lead/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI endpoints, SSE stream, SPA serving
│   │   ├── config.py            # Configuration & default settings
│   │   ├── database.py          # SQLite (WAL), DPAPI encryption, indexes, VACUUM
│   │   ├── runner.py            # Ordered multi-source discovery pipeline
│   │   ├── collectors.py        # OSM, Neshan, Google/Serper, Directories, Divar, Sheypoor
│   │   ├── ai_helper.py         # Keyword expansion, 3-round AI web search & universal curator
│   │   ├── list_parser.py       # Deep parser for Iranian directories & listicles
│   │   ├── vertical_registry.py # Smart vertical reference registry by profession
│   │   ├── normalize.py         # Persian/Arabic digits, text & Iran phone normalization
│   │   ├── extractor.py         # Contact & social media extractor
│   │   ├── dedup.py             # Fuzzy deduplication, quality gate & lead scoring
│   │   └── exporter.py          # Multi-sheet Excel & CSV exporter
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.jsx              # Main RTL dashboard (Table / Cards / Map / History)
│   │   ├── api.js               # API helpers, source metadata & phone formatting
│   │   └── components/
│   │       ├── RadarPulse.jsx   # Animated SVG radar sweep visual
│   │       ├── LeadMap.jsx      # Interactive Leaflet map
│   │       ├── LeadDrawer.jsx   # Slide-over lead details & CRM notes
│   │       └── SettingsView.jsx # API keys, local session & custom vertical sources
│   └── package.json
├── start.bat                    # One-click Windows launcher
└── .gitignore
```

---

## 🚀 راه‌اندازی سریع

### پیش‌نیازها
* Python `3.11+`
* Node.js `20+` (برای بیلد فرانت‌اند)

### ۱. نصب وابستگی‌های بک‌اند
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### ۲. نصب و بیلد فرانت‌اند
```bash
cd frontend
npm install
npm run build
```

### ۳. اجرای برنامه
در ویندوز کافی است روی **`start.bat`** دابل‌کلیک کنید یا دستور زیر را اجرا کنید:
```bash
cd backend
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```
سپس مرورگر را روی آدرس زیر باز کنید:
```text
http://127.0.0.1:8000
```

---

## ⚙️ تنظیم کلیدهای API (اختیاری از داخل پنل)

پس از اجرا، از تب **تنظیمات** داخل وب‌اپ می‌توانید کلیدهای زیر را به‌صورت امن و محلی وارد کنید:

| سرویس | کاربرد |
| :--- | :--- |
| **LLM Provider** (`Gemini` / `OpenAI` / `OpenAI-Compatible`) | جستجوی هوشمند ۳ مرحله‌ای وب، گسترش کلمات کلیدی و فیلتر نهایی کیفیت |
| **Serper API Key** | جستجوی واقعی گوگل، گوگل مپ (`Places`)، مراجع صنفی، دایرکتوری‌ها، دیوار و شیپور |
| **Neshan API Key** | جستجو و موقعیت‌یابی نقشه نشان |

> **نکته امنیتی:** هیچ کلید API، کوکی یا فایل دیتابیس (`*.db`) در مخزن گیت قرار نمی‌گیرد و در `.gitignore` مسدود شده است. کلیدهای واردشده در پنل به‌صورت محلی با **Windows DPAPI** رمزنگاری می‌شوند.

---

## 📸 نمای کلی جریان کار

```mermaid
flowchart LR
    A["ورودی: شغل + شهر"] --> B["گسترش کلمات کلیدی\nو تشخیص صنف"]
    B --> C["نقشه‌ها\n(OSM / نشان)"]
    C --> D["گوگل + مراجع صنفی\n+ دایرکتوری‌ها"]
    D --> E["دیوار و شیپور"]
    E --> F["جستجوی عمیق AI\n(۳ مرحله‌ای)"]
    F --> G["ادغام فازی +\nداور هوشمند کیفیت"]
    G --> H["امتیازدهی، نقشه\nو خروجی Excel / CSV"]
```

---

<div align="center" dir="rtl">

ساخته‌شده با ❤️ برای کشف سریع‌تر و دقیق‌تر مشتریان بالقوه محلی

</div>
