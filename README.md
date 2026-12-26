<div align="center" dir="rtl">

# 🎯 رادار لید (Radar Lead)

**سامانه هوشمند کشف، پاکسازی و مدیریت لیدهای محلی در هر شهر و صنف**

[![Version](https://img.shields.io/badge/Version-1.9.0-6366F1?style=for-the-badge)](./CHANGELOG.md)
[![CI](https://github.com/mhkhademi/RadarLead/actions/workflows/ci.yml/badge.svg)](https://github.com/mhkhademi/RadarLead/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev)
[![TailwindCSS](https://img.shields.io/badge/Tailwind-3.4-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white)](https://tailwindcss.com)
[![SQLite](https://img.shields.io/badge/SQLite-WAL%20%2B%20DPAPI-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](https://sqlite.org)

<br />

فقط **حوزه شغلی** و **شهر** را وارد کنید؛ **رادار لید** به‌صورت خودکار منابع عمومی، نقشه‌ها، مراجع تخصصی هر صنف، دایرکتوری‌ها، آگهی‌ها و جستجوی هوشمند هوش مصنوعی را بررسی کرده و یک لیست **تمیز، ادغام‌شده، امتیازدهی‌شده و آماده بازاریابی** تحویل می‌دهد.

</div>

---

<div align="center">
  <img src="./docs/screenshots/dashboard-dark.png" alt="Radar Lead Dashboard" width="100%" />
</div>

---

## ✨ ویژگی‌های کلیدی

### کشف چندمنبعی و کیفیت داده
* **🔍 اسکن نوبتی ۱۱ منبع (Ordered Pipeline) + Retry خودکار:**
  1. **نقشه OpenStreetMap** (۳ سرور آینه، ۳۴ دسته تگ و کش مختصات شهر)
  2. **نقشه نشان** (API رسمی + Fallback هوشمند ایندکس وب)
  3. **نقشه بلد** (API رسمی v5 + Fallback ایندکس وب)
  4. **جستجوی گوگل / وب + Google Maps Places** (از طریق Serper API / Custom Search)
  5. **مراجع تخصصی هر صنف (۲۷ دسته صنفی):** حقوقی، پزشکی، دندانپزشکی، املاک، زیبایی، رستوران/کافه، خودرو، معماری، حسابداری، آموزش، پت‌شاپ/دامپزشکی، هتل/گردشگری، باشگاه، گلفروشی، عکاسی، موبایل/کامپیوتر، پوشاک، مبلمان/لوازم خانگی، چاپ/تبلیغات، بیمه، باربری، طلا/جواهر، **کارخانه/تولیدی (B2B)**، **عمده‌فروشی/پخش**، **IT/نرم‌افزار**، **پیمانکاری** و **آنلاین‌شاپ**
  6. **دایرکتوری‌های عمومی مشاغل** (کتاب اول، بهترینو، بیزای، رسمیو، ایران‌ترید، مشاغل)
  7. **فروشگاه‌های آنلاین** (ترب، ایمالز، باسلام)
  8. **شرکت‌های B2B و در حال رشد** (رسمیو، لینکدین، جابینجا، جاب‌ویژن)
  9. **دیوار و شیپور** (اطلاعات عمومی + ارسال کوکی نشست محلی کاربر هنگام بررسی عمیق آگهی)
  10. **جستجوی هوشمند AI (چندمرحله‌ای):** سازگار با **Google Gemini (`google_search`)** و **OpenAI / OpenAI-Compatible (`/v1/responses`)**
* **🌍 جستجوی چندشهری:** امکان وارد کردن چند شهر در یک اسکن (مثلاً `همدان، ملایر` یا `تهران، کرج`) و ادغام خودکار نتایج.
* **⚡ انتخاب عمق اسکن:** حالت‌های **`سریع`** (نتیجه فوری)، **`استاندارد`** و **`عمیق محله‌ای`** (حداکثر پوشش در شهرهای بزرگ).
* **🛑 توقف ایمن اسکن (`Cancel Job`):** امکان متوقف کردن اسکن در حال اجرا با حفظ نتایج جمع‌آوری‌شده تا همان لحظه.
* **🧠 پارسر عمیق صفحات لیست (`Deep Listicle Parser`):** استخراج اطلاعات تک‌تک کسب‌وکارها از `JSON-LD`، `__NEXT_DATA__` و بلوک‌های HTML دایرکتوری‌ها.
* **🧹 داور هوشمند کیفیت (`Batch AI Lead Curator`):** بررسی دسته‌ای همه‌ی لیدها (بدون محدودیت ۱۰۰تایی) برای حذف تیترهای فوتر، مقالات، عبارت‌های سئو و اصناف نامرتبط.
* **🔁 ادغام فازی و تشخیص سراسری بین اسکن‌ها (`Global Dedup`):** یکدست‌سازی فارسی/عربی، جلوگیری از تکرار بین اسکن‌های مختلف یک شهر و انتقال خودکار وضعیت CRM.
* **🌐 بررسی سلامت فنی و سیگنال‌های وب‌سایت:** چک زنده بودن سایت، وضعیت **`HTTPS` (SSL)**، **زمان پاسخ (`ms`)**، تشخیص **اینماد**، **درگاه پرداخت ایرانی** (زرین‌پال، شاپرک، زیبال و...) و **فناوری سایت** (`WordPress`، `WooCommerce`، `Next.js`، `React`، `Shopify`، `Laravel`، `Django`).

### فروش، پیگیری و بازاریابی (عمومی برای همه‌ی صنایع)
* **🔥 برچسب عمومی «لید داغ» و سیگنال‌های فروش (`Buying Signals`):** تشخیص خودکار لیدهای دارای موبایل + امتیاز ۶۰+ یا تأیید در حداقل ۲ منبع، به همراه فیلترهای `بدون سایت + موبایل/اینستا`، `بدون SSL`، `سایت کند`، `دارای اینماد`، `درگاه پرداخت`، `در حال استخدام (رشد)` و `فروشگاه آنلاین`.
* **🗓️ اسکن زمان‌بندی‌شده (روزانه / هفتگی / ماهانه):** اجرای خودکار اسکن‌های دوره‌ای و ارسال خلاصه لیدهای جدید به تلگرام یا وب‌هوک.
* **🤖 پیام‌ساز هوشمند (`AI Outreach Generator`):** تولید پیام معرفی و شروع همکاری فارسی مخصوص **واتساپ، پیامک و دایرکت اینستاگرام** (با قالب آماده آفلاین) + کپی و **ارسال مستقیم در واتساپ**.
* **📋 تب اختصاصی «پیگیری مشتریان (CRM ساده)»:** مدیریت متمرکز همه‌ی لیدهای پیگیری‌شده در سراسر اسکن‌ها (`تماس گرفته شد`، `در حال پیگیری`، `مشتری شده`، `نامربوط`).
* **🔄 اسکن مجدد یک‌کلیکی (`Diff View`):** شناسایی سریع لیدهای تازه‌اضافه‌شده نسبت به اسکن‌های قبلی.
* **📊 خروجی آماده کمپین:** فایل **Excel چندشیتی** (خلاصه آمار + لیست کامل با ستون سیگنال‌های فروش + شیت فقط موبایل‌ها) و **CSV (UTF-8 BOM)**.

### رابط کاربری و تجربه کاربری (UI/UX)
* **🎨 طراحی مدرن فارسی (RTL) با فونت ایران‌سنس:** حالت **تاریک و روشن**، Glassmorphism و رادار متحرک زنده.
* **🗂️ ۳ نمای نمایش نتایج:** **جدول هوشمند** / **کارت بصری** / **نقشه تعاملی Leaflet**.
* **☑️ انتخاب گروهی (`Bulk Actions`):** تغییر وضعیت دسته‌ای، کپی یک‌جای شماره‌های موبایل و خروجی CSV فقط از موارد انتخاب‌شده.
* **📈 نمودارهای تحلیلی مینی:** سهم هر منبع از لیدهای یکتا و نرخ تکمیل اطلاعات.
* **↕️ مرتب‌سازی ستون‌ها + نوتیفیکیشن Toast + فیلترهای سریع** (لید داغ، فقط موبایل‌دار، بدون سایت، دارای اینستاگرام، جدیدها، حداقل امتیاز).

### امنیت، سرعت و مدیریت دیتابیس
* **⚡ کش هوشمند ۲۴ ساعته (`search_cache`):** جلوگیری از مصرف دوباره اعتبار `Serper` و `AI` هنگام تکرار جستجو در همان روز.
* **🔐 رمزنگاری محلی کلیدها و کوکی‌ها روی دیسک** با **Windows DPAPI**.
* **🗄️ کارت مدیریت دیتابیس داخل تنظیمات:** نمایش سلامت (`integrity`)، حجم فایل، کش فعال، دکمه **`بهینه‌سازی (VACUUM)`**، **`پاک کردن کش`** و **بکاپ/بازیابی یک‌کلیکی (`.db`)**.

---

## 🏗️ ساختار پروژه

```text
radar-lead/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI endpoints, SSE stream, backup/restore, SPA
│   │   ├── config.py            # Configuration & default settings
│   │   ├── database.py          # SQLite (WAL), DPAPI, 24h cache, indexes, VACUUM
│   │   ├── runner.py            # Ordered pipeline, cancel flag & auto-retry
│   │   ├── collectors.py        # OSM (3 mirrors), Neshan, Google/Serper, Divar, Sheypoor
│   │   ├── ai_helper.py         # Keyword expansion, AI web search, curator & outreach
│   │   ├── list_parser.py       # Deep parser for directories & listicles
│   │   ├── vertical_registry.py # Smart vertical reference registry by profession
│   │   ├── normalize.py         # Persian/Arabic digits, text & Iran phone normalization
│   │   ├── extractor.py         # Contact & social media extractor
│   │   ├── dedup.py             # Fuzzy deduplication, quality gate & lead scoring
│   │   └── exporter.py          # Multi-sheet Excel & CSV exporter
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.jsx              # Main RTL dashboard, bulk actions, sorting & toasts
│   │   ├── api.js               # API helpers, metadata, Hot Lead & phone formatting
│   │   └── components/
│   │       ├── SearchHero.jsx     # Command-bar search hero & scan depth selector
│   │       ├── LiveProgress.jsx   # Live scan progress, cancel & per-source status
│   │       ├── HistoryView.jsx    # Scan history, import & diff triggers
│   │       ├── RadarPulse.jsx     # Animated SVG radar sweep visual
│   │       ├── AnalyticsPanel.jsx # Mini source-share & completeness charts
│   │       ├── Pagination.jsx     # Table & card grid pagination
│   │       ├── CrmView.jsx        # Global tracked-leads CRM tab
│   │       ├── LeadMap.jsx        # Interactive Leaflet map
│   │       ├── LeadDrawer.jsx     # Lead details, SSL/speed, tags, AI outreach & notes
│   │       └── SettingsView.jsx   # API keys, local session, DB health & backup/restore
│   └── package.json
├── CHANGELOG.md                 # Full version history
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
در ویندوز روی **`start.bat`** دابل‌کلیک کنید یا دستور زیر را اجرا کنید:
```bash
cd backend
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```
سپس مرورگر را روی آدرس زیر باز کنید:
```text
http://127.0.0.1:8000
```

### ۴. اجرای اختیاری با Docker (لینوکس / مک / سرور)
```bash
docker compose up -d --build
```
> روی ویندوز همچنان `start.bat` سریع‌ترین و ساده‌ترین روش است.

---

## ⚙️ تنظیم کلیدهای API (از تب تنظیمات پنل)

| سرویس | کاربرد |
| :--- | :--- |
| **LLM Provider** (`Gemini` / `OpenAI` / `OpenAI-Compatible`) | جستجوی هوشمند AI، گسترش کلمات کلیدی، داور کیفیت و پیام‌ساز فروش |
| **Serper API Key** | جستجوی واقعی گوگل، گوگل مپ (`Places`)، مراجع صنفی، دایرکتوری‌ها، دیوار و شیپور |
| **Neshan API Key** | جستجو و موقعیت‌یابی نقشه نشان |
| **Balad API Key** | جستجوی رسمی مکان‌ها و آدرس در نقشه بلد (API v5) |

> **نکته امنیتی:** هیچ کلید API، کوکی یا فایل دیتابیس (`*.db`) در مخزن گیت قرار نمی‌گیرد. کلیدهای واردشده در پنل به‌صورت محلی با **Windows DPAPI** رمزنگاری می‌شوند.

---

## 📜 تاریخچه نسخه‌ها

برای مشاهده جزئیات کامل تغییرات هر نسخه، فایل [CHANGELOG.md](./CHANGELOG.md) را ببینید.

---

<div align="center" dir="rtl">

ساخته‌شده با ❤️ برای کشف سریع‌تر و دقیق‌تر مشتریان بالقوه محلی

</div>
