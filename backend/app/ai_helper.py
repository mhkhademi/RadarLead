"""Provider-agnostic LLM helper with smart Persian offline fallback."""
from __future__ import annotations

import asyncio
import json
import re
from typing import Any

import httpx

from .normalize import normalize_persian

# Rich offline synonym bank for popular Iranian local business queries
OFFLINE_SYNONYMS: dict[str, tuple[list[str], list[str]]] = {
    "وکیل": (
        ["دفتر وکالت", "موسسه حقوقی", "وکیل پایه یک دادگستری", "مشاور حقوقی"],
        ["استخدام", "آزمون", "مقاله", "نمونه رای", "ویکی‌پدیا", "دانشگاه"],
    ),
    "مزون": (
        ["لباس عروس", "طراحی دوخت", "گالری لباس", "مزون لباس مجلسی", "خیاطی تخصصی"],
        ["آموزش خیاطی", "الگو", "استخدام"],
    ),
    "دندانپزشک": (
        ["کلینیک دندانپزشکی", "دندانپزشکی", "ایمپلنت", "ارتودنسی", "زیبایی دندان"],
        ["مقاله", "استخدام", "دانشکده", "تعرفه دولتی"],
    ),
    "پزشک": (
        ["مطب پزشک", "دکتر", "کلینیک", "متخصص", "نوبت دهی"],
        ["مقاله", "ویکی‌پدیا", "استخدام"],
    ),
    "املاک": (
        ["مشاور املاک", "بنگاه املاک", "دفتر املاک", "مسکن", "خرید و فروش ملک"],
        ["استخدام", "قانون", "مقاله"],
    ),
    "آرایشگاه": (
        ["سالن زیبایی", "بیوتی سالن", "آرایشگاه زنانه", "خدمات زیبایی", "میکاپ"],
        ["آموزشگاه", "استخدام", "فروش لوازم"],
    ),
    "سالن زیبایی": (
        ["آرایشگاه", "بیوتی سالن", "خدمات ناخن و مو", "میکاپ عروس"],
        ["استخدام", "مقاله"],
    ),
    "رستوران": (
        ["کافه رستوران", "فست فود", "چلوکبابی", "کترینگ", "تهیه غذا"],
        ["طرز تهیه", "استخدام", "رسپی"],
    ),
    "کافه": (
        ["کافی شاپ", "کافه رستوران", "قهوه", "کافه قنادی"],
        ["طرز تهیه", "استخدام"],
    ),
    "تعمیرگاه": (
        ["مکانیکی", "تعمیر خودرو", "سرویس خودرو", "تنظیم موتور", "جلوبندی"],
        ["استخدام", "فروش ابزار", "آموزش"],
    ),
    "حسابدار": (
        ["شرکت حسابداری", "خدمات مالی و مالیاتی", "مشاور مالیاتی", "دفتر حسابرسی"],
        ["استخدام", "دوره آموزشی", "آزمون"],
    ),
    "باشگاه": (
        ["باشگاه بدنسازی", "باشگاه ورزشی", "باشگاه بانوان", "فیتنس", "پیلاتس"],
        ["برنامه تمرینی", "مقاله", "استخدام"],
    ),
    "داروخانه": (
        ["داروخانه شبانه روزی", "داروخانه آنلاین"],
        ["استخدام", "مقاله"],
    ),
    "معماری": (
        ["دفتر معماری", "طراحی داخلی", "دکوراسیون داخلی", "شرکت معماری و بازسازی"],
        ["استخدام", "دانلود نقشه", "پروژه دانشجویی"],
    ),
    "عکاسی": (
        ["آتلیه عکاسی", "استودیو عکاسی", "آتلیه عروس", "فیلمبرداری"],
        ["استخدام", "آموزش عکاسی"],
    ),
    "پت شاپ": (
        ["فروشگاه حیوانات خانگی", "لوازم حیوانات خانگی", "غذای سگ و گربه", "کلینیک دامپزشکی"],
        ["آموزش نگهداری", "مقاله", "استخدام"],
    ),
    "دامپزشکی": (
        ["کلینیک دامپزشکی", "بیمارستان دامپزشکی", "پت شاپ", "دامپزشک"],
        ["مقاله", "استخدام", "کنکور"],
    ),
    "هتل": (
        ["هتل آپارتمان", "اقامتگاه بومگردی", "مهمانسرا", "رزرو هتل"],
        ["استخدام", "مقاله", "تاریخی"],
    ),
    "آژانس مسافرتی": (
        ["دفتر خدمات مسافرتی", "آژانس هواپیمایی", "مجری تور", "بلیط هواپیما"],
        ["استخدام", "مقاله"],
    ),
    "موبایل": (
        ["فروشگاه موبایل", "گوشی فروشی", "تعمیرات موبایل", "لوازم جانبی موبایل"],
        ["مقایسه", "بررسی", "دانلود", "استخدام"],
    ),
    "لوازم خانگی": (
        ["فروشگاه لوازم خانگی", "نمایندگی لوازم خانگی", "لوازم آشپزخانه"],
        ["استخدام", "تعمیرات خانگی", "مقاله"],
    ),
    "مبلمان": (
        ["گالری مبل", "تولیدی مبل", "فروشگاه مبلمان", "صنایع چوب"],
        ["استخدام", "مقاله"],
    ),
    "چاپخانه": (
        ["خدمات چاپ", "چاپ افست", "چاپ دیجیتال", "کانون تبلیغاتی", "لیتوگرافی"],
        ["استخدام", "آموزش فتوشاپ", "دانلود"],
    ),
    "بیمه": (
        ["نمایندگی بیمه", "کارگزاری بیمه", "دفتر بیمه", "خدمات بیمه"],
        ["استخدام", "آزمون نمایندگی", "مقاله"],
    ),
    "باربری": (
        ["اتوبار", "حمل و نقل", "اسباب کشی", "شرکت باربری", "لجستیک"],
        ["استخدام راننده", "مقاله"],
    ),
    "طراحی سایت": (
        ["شرکت طراحی سایت", "آژانس دیجیتال مارکتینگ", "شرکت نرم افزاری", "خدمات سئو"],
        ["آموزش", "استخدام", "قالب رایگان", "مقاله"],
    ),
    "کارخانه": (
        ["تولیدی", "واحد تولیدی", "شرکت صنعتی", "تولیدکننده", "کارگاه تولیدی"],
        ["استخدام", "واگذاری", "اجاره سوله", "مقاله"],
    ),
    "عمده فروشی": (
        ["پخش عمده", "بنکداری", "شرکت پخش", "تامین کننده", "بازرگانی"],
        ["استخدام", "مقاله"],
    ),
    "پوشاک": (
        ["فروشگاه پوشاک", "بوتیک لباس", "مزون", "عمده فروشی پوشاک"],
        ["استخدام", "آموزش خیاطی", "مقاله"],
    ),
    "آموزشگاه": (
        ["آموزشگاه زبان", "آکادمی", "موسسه آموزشی", "کلاس خصوصی"],
        ["استخدام مدرس", "دانلود جزوه", "مقاله"],
    ),
    "گلفروشی": (
        ["گلسرا", "فروشگاه گل", "تشریفات گل", "سفارش گل"],
        ["استخدام", "آموزش گل آرایی", "مقاله"],
    ),
    "طلافروشی": (
        ["گالری طلا", "جواهری", "طلا و جواهر", "سکه و طلا"],
        ["قیمت روز", "تحلیل بازار", "مقاله", "استخدام"],
    ),
}


def _extract_json_block(text: str) -> dict[str, Any] | None:
    if not text:
        return None
    text = text.strip()
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    raw = m.group(1) if m else text
    start = raw.find("{")
    end = raw.rfind("}")
    if start != -1 and end != -1 and end > start:
        try:
            return json.loads(raw[start : end + 1])
        except Exception:
            return None
    return None


async def _call_llm(prompt: str, settings: dict[str, Any], timeout: float = 20.0) -> str:
    provider = (settings.get("llm_provider") or "none").lower()
    api_key = (settings.get("llm_api_key") or "").strip()
    model = (settings.get("llm_model") or "").strip()
    base_url = (settings.get("llm_base_url") or "").strip().rstrip("/")

    if provider == "none" or not api_key:
        return ""

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            if provider == "gemini":
                m_name = model or "gemini-2.5-flash"
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{m_name}:generateContent?key={api_key}"
                payload = {
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {
                        "temperature": 0.2,
                        "responseMimeType": "application/json",
                    },
                }
                r = await client.post(url, json=payload)
                if r.status_code == 200:
                    data = r.json()
                    return data["candidates"][0]["content"]["parts"][0]["text"]
            else:
                # openai or openai_compatible (OpenRouter, AvalAI, GapGPT, etc.)
                endpoint = (
                    f"{base_url}/chat/completions"
                    if base_url
                    else "https://api.openai.com/v1/chat/completions"
                )
                m_name = model or "gpt-4o-mini"
                headers = {
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                }
                payload = {
                    "model": m_name,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.2,
                }
                r = await client.post(endpoint, headers=headers, json=payload)
                if r.status_code == 200:
                    data = r.json()
                    return data["choices"][0]["message"]["content"]
    except Exception:
        return ""
    return ""


async def expand_query_and_domains(
    query: str, city: str, settings: dict[str, Any]
) -> dict[str, Any]:
    """Expand Persian business query into synonyms, negative keywords, and suggested Iranian vertical domains."""
    q_norm = normalize_persian(query)
    keywords = [q_norm]
    negatives = ["استخدام", "ویکی‌پدیا", "مقاله", "دانلود"]
    suggested_domains: list[dict[str, str]] = []

    for key, (syns, negs) in OFFLINE_SYNONYMS.items():
        if normalize_persian(key) in q_norm or q_norm in normalize_persian(key):
            keywords.extend(syns)
            negatives.extend(negs)
            break

    # If LLM API key is configured, enrich dynamically
    if (settings.get("llm_api_key") or "").strip() and (settings.get("llm_provider") or "none") != "none":
        prompt = f"""تو یک متخصص بازاریابی محلی (Local Lead Generation) در ایران هستی.
برای صنف «{query}» در شهر «{city}»، فقط یک JSON معتبر با ساختار زیر برگردان:
{{
  "keywords": ["۵ تا ۷ عبارت هم‌معنی و مرتبط فارسی برای جستجوی کسب‌وکارهای این صنف"],
  "negative_keywords": ["۴ تا ۶ کلمه منفی برای حذف اخبار و آگهی استخدام"],
  "vertical_domains": [
    {{"domain": "example.ir", "name": "نام مرجع تخصصی ایرانی این صنف"}}
  ]
}}
نکته: در vertical_domains حداکثر ۴ سایت مرجع و دایرکتوری واقعی و معروف ایرانی برای همین صنف پیشنهاد بده (بدون https:// و بدون www)."""
        raw = await _call_llm(prompt, settings)
        parsed = _extract_json_block(raw)
        if parsed:
            for kw in parsed.get("keywords") or []:
                if isinstance(kw, str) and kw.strip():
                    keywords.append(normalize_persian(kw.strip()))
            for ng in parsed.get("negative_keywords") or []:
                if isinstance(ng, str) and ng.strip():
                    negatives.append(normalize_persian(ng.strip()))
            for dom in parsed.get("vertical_domains") or []:
                if isinstance(dom, dict) and dom.get("domain"):
                    d = dom["domain"].strip().lower().replace("https://", "").replace("http://", "").replace("www.", "").split("/")[0]
                    if d and "." in d:
                        suggested_domains.append(
                            {"domain": d, "name": (dom.get("name") or d).strip()}
                        )

    # Deduplicate preserving order
    keywords = list(dict.fromkeys([k for k in keywords if k]))[:8]
    negatives = list(dict.fromkeys([n for n in negatives if n]))[:10]
    return {
        "keywords": keywords,
        "negative_keywords": negatives,
        "suggested_domains": suggested_domains,
    }


def _extract_json_array(text: str) -> list[dict[str, Any]]:
    if not text:
        return []
    raw = text.strip()
    m = re.search(r"```(?:json)?\s*(\[.*\])\s*```", raw, re.S)
    if m:
        raw = m.group(1)
    else:
        s = raw.find("[")
        e = raw.rfind("]")
        if s != -1 and e != -1 and e > s:
            raw = raw[s : e + 1]
    try:
        data = json.loads(raw)
        if isinstance(data, list):
            return [x for x in data if isinstance(x, dict)]
    except Exception:
        pass
    # Fallback: object wrapping a list
    obj = _extract_json_block(text)
    if obj:
        for v in obj.values():
            if isinstance(v, list):
                return [x for x in v if isinstance(x, dict)]
    return []


async def _call_web_search_llm(prompt: str, settings: dict[str, Any], timeout: float = 90.0) -> tuple[str, str]:
    """Run a web-grounded search prompt across Gemini (`google_search`) OR OpenAI/Compatible (`/v1/responses`).
    Returns (response_text, engine_or_error_tag).
    """
    api_key = (settings.get("llm_api_key") or "").strip()
    base_url = (settings.get("llm_base_url") or "").strip().rstrip("/")
    model = (settings.get("llm_model") or "").strip()
    provider = (settings.get("llm_provider") or "none").lower()

    if not api_key or provider == "none":
        return "", "missing_key"

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            if provider == "gemini":
                m_name = model or "gemini-2.5-flash"
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{m_name}:generateContent?key={api_key}"
                payload = {
                    "contents": [{"parts": [{"text": prompt}]}],
                    "tools": [{"google_search": {}}],
                    "generationConfig": {"temperature": 0.2},
                }
                r = await client.post(url, json=payload)
                if r.status_code == 200:
                    data = r.json()
                    parts = (
                        data.get("candidates", [{}])[0]
                        .get("content", {})
                        .get("parts", [])
                    )
                    text = "\n".join(p.get("text", "") for p in parts if p.get("text"))
                    return text, f"gemini:{m_name}"
                return "", f"gemini_http_{r.status_code}"

            # OpenAI or OpenAI-compatible (/v1/responses with web_search_preview)
            effective_base = base_url or "https://api.openai.com/v1"
            m_name = model or "gpt-4o-mini"
            responses_url = f"{effective_base}/responses"
            r = await client.post(
                responses_url,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": m_name,
                    "tools": [{"type": "web_search_preview"}],
                    "input": prompt,
                },
            )
            if r.status_code != 200:
                return "", f"responses_http_{r.status_code}"
            data = r.json()
            text_parts: list[str] = []
            for o in data.get("output") or []:
                if o.get("type") == "message":
                    for c in o.get("content") or []:
                        if c.get("type") == "output_text" and c.get("text"):
                            text_parts.append(c["text"])
            return "\n".join(text_parts), f"responses:{m_name}"
    except Exception as exc:
        return "", f"error:{str(exc)[:60]}"


async def collect_ai_web_search(
    query: str,
    city: str,
    settings: dict[str, Any],
    limit: int = 20,
    scan_depth: str = "standard",
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Run web-grounded AI search via Gemini (`google_search`) or OpenAI-compatible `/v1/responses`."""
    from .extractor import extract_contacts
    from .normalize import clean_domain
    from .database import get_cache, set_cache
    import hashlib

    api_key = (settings.get("llm_api_key") or "").strip()
    base_url = (settings.get("llm_base_url") or "").strip().rstrip("/")
    provider = (settings.get("llm_provider") or "none").lower()
    model = (settings.get("llm_model") or ("gemini-2.5-flash" if provider == "gemini" else "gpt-4o-mini")).strip()

    if not api_key or provider == "none":
        return [], {
            "status": "skipped",
            "count": 0,
            "note": "کلید هوش مصنوعی در تنظیمات ثبت نشده است.",
        }
    if provider == "openai_compatible" and not base_url:
        return [], {
            "status": "skipped",
            "count": 0,
            "note": "Base URL برای سرویس‌دهنده سازگار با OpenAI ثبت نشده است.",
        }

    ai_ck = "ai_search:" + hashlib.sha1(
        f"{provider}|{normalize_persian(query).lower()}|{normalize_persian(city).lower()}|{scan_depth}|{model}".encode("utf-8")
    ).hexdigest()[:24]
    cached_ai = get_cache(ai_ck, ttl_sec=86400)
    if isinstance(cached_ai, list) and cached_ai:
        return cached_ai, {
            "status": "done",
            "count": len(cached_ai),
            "note": f"جستجوی AI ({model}) — از کش ۲۴ ساعته (بدون مصرف اعتبار)",
        }

    base_rules = f"""قوانین بسیار مهم:
1. فقط نام **شخص یا کسب‌وکار واقعی** (مثلاً نام و نام خانوادگی وکیل، پزشک، مزون، کلینیک یا دفتر). هیچ عنوان صفحه‌ی لیستی، مقاله، انجمن، «بهترین‌ها» یا «لیست وکیل همدان» برنگردان.
2. اطلاعات تماس (موبایل، تلفن ثابت) و آدرس دقیق را فقط از منابع واقعی وب استخراج کن؛ هیچ شماره‌ای را از خودت نساز.
3. فیلد `website` را **فقط و فقط** برای وب‌سایت شخصی/رسمی خودِ آن کسب‌وکار پر کن (اگر ندارد خالی `""` بگذار). آدرس دایرکتوری‌ها و سایت‌های مرجع/واسط را **هرگز** در `website` نگذار — فقط در `source_url` بگذار!
4. خروجی فقط و فقط یک آرایه JSON معتبر با کلیدهای دقیق زیر باشد (بدون توضیح اضافه):
[
  {{
    "name": "نام دقیق کسب‌وکار یا فرد",
    "mobiles": ["0918..."],
    "landlines": ["081..."],
    "address": "آدرس دقیق",
    "website": "",
    "instagram": "",
    "source_name": "نام سایت منبع",
    "source_url": "لینک واقعی منبع"
  }}
]"""

    prompts = [
        (
            "لیست جامع وب",
            f"با جستجوی عمیق در وب، **حداکثر تعداد ممکن (تا {limit} مورد)** از افراد یا کسب‌وکارهای **واقعی و مجزا** در حوزه «{query}» در شهر «{city}» پیدا کن که شماره تماس یا آدرس دارند.\n{base_rules}",
        ),
        (
            "مراجع و دایرکتوری‌های رسمی صنفی",
            f"با جستجو در **سایت‌های مرجع رسمی و دایرکتوری‌های تخصصی ایرانی** مربوط به صنف «{query}» در شهر «{city}» (مثل مرکز وکلا، کانون وکلا، نظام پزشکی، دکتردکتر، دکترتو، نوبت.آی‌آر، بهترینو، کتاب اول و مراجع تخصصی همین حوزه)، **حداکثر تعداد ممکن (تا {limit} مورد)** از اعضای واقعی و ثبت‌شده (حتی افراد کمتر شناخته‌شده که اطلاعات تماس یا آدرس دارند) را استخراج کن.\n{base_rules}",
        ),
        (
            "کسب‌وکارهای فعال بدون وب‌سایت (اینستاگرام و نقشه‌ها)",
            f"با جستجو در صفحات اینستاگرام، گوگل مپ، نشان، بلد و دایرکتوری‌های محلی، **تا {limit} مورد دیگر** (ترجیحاً کسب‌وکارها و متخصصانی که **وب‌سایت شخصی ندارند** ولی شماره تماس یا پیج اینستاگرام فعال دارند) در حوزه «{query}» در شهر «{city}» پیدا کن.\n{base_rules}",
        ),
    ]

    if scan_depth == "fast":
        prompts = [prompts[0]]
    elif scan_depth == "deep":
        prompts.append(
            (
                "اسکن محله‌ای عمیق",
                f"با جستجو بر اساس **مناطق، محله‌ها و خیابان‌های مختلف شهر «{city}»** (شمال، جنوب، شرق، غرب، مرکز)، **تا {limit} مورد جدید و تکراری‌نشده** در حوزه «{query}» پیدا کن که شماره تماس یا آدرس دقیق دارند.\n{base_rules}",
            )
        )

    last_err_tag = ""

    async def _run_round(round_label: str, prompt: str) -> list[dict[str, Any]]:
        nonlocal last_err_tag
        text, tag = await _call_web_search_llm(prompt, settings, timeout=90.0)
        if not text:
            last_err_tag = tag
            return []
        rows = _extract_json_array(text)

        out: list[dict[str, Any]] = []
        for row in rows:
            name = normalize_persian(str(row.get("name") or "")).strip()
            if not name or len(name) < 3:
                continue

            phones_blob = " ".join(
                [
                    *(row.get("mobiles") if isinstance(row.get("mobiles"), list) else [str(row.get("mobiles") or "")]),
                    *(row.get("landlines") if isinstance(row.get("landlines"), list) else [str(row.get("landlines") or "")]),
                    str(row.get("phone") or ""),
                ]
            )
            raw_site = str(row.get("website") or "").strip()
            raw_ig = str(row.get("instagram") or "").strip()
            source_url = str(row.get("source_url") or "").strip()
            source_name = str(row.get("source_name") or round_label).strip()

            cand_urls = [u for u in (raw_site, raw_ig) if u.startswith("http")]
            extracted = extract_contacts(phones_blob, city=city, urls=cand_urls)

            # Never treat a source/directory URL as the business's own website
            clean_web = extracted["website"]
            if clean_web and source_url and clean_domain(clean_web) == clean_domain(source_url):
                clean_web = ""

            out.append(
                {
                    "name": name[:120],
                    "category": normalize_persian(query),
                    "city": normalize_persian(city),
                    "mobiles": extracted["mobiles"],
                    "landlines": extracted["landlines"],
                    "valid_city_landline": extracted["valid_city_landline"],
                    "emails": extracted["emails"],
                    "address": normalize_persian(str(row.get("address") or ""))[:220],
                    "lat": None,
                    "lng": None,
                    "website": clean_web,
                    "website_alive": None,
                    "instagram": extracted["instagram"],
                    "telegram": extracted["telegram"],
                    "whatsapp": extracted["whatsapp"],
                    "eitaa": extracted["eitaa"],
                    "rubika": extracted["rubika"],
                    "bale": extracted["bale"],
                    "linkedin": extracted["linkedin"],
                    "description": f"منبع: {source_name}",
                    "sources": ["ai_search"],
                    "source_urls": [{"source": "ai_search", "label": source_name, "url": source_url}] if source_url else [],
                    "primary_source": "ai_search",
                    "needs_login_for_contact": False,
                }
            )
        return out

    try:
        round_results = await asyncio.gather(
            *[_run_round(lbl, pr) for lbl, pr in prompts],
            return_exceptions=True,
        )
        leads: list[dict[str, Any]] = []
        for res in round_results:
            if isinstance(res, list):
                leads.extend(res)

        if leads:
            set_cache(ai_ck, leads)
        elif last_err_tag:
            return [], {
                "status": "limited",
                "count": 0,
                "note": f"جستجوی AI ({model}) پاسخی برنگرداند ({last_err_tag}).",
            }

        depth_labels = {"fast": "سریع (۱ مرحله)", "standard": "استاندارد (۳ مرحله)", "deep": "عمیق محله‌ای (۴ مرحله)"}
        return leads, {
            "status": "done",
            "count": len(leads),
            "note": f"جستجوی AI ({provider} / {model}) — {depth_labels.get(scan_depth, 'استاندارد')}",
        }
    except Exception as exc:
        return [], {
            "status": "error",
            "count": 0,
            "note": f"خطا در جستجوی هوشمند AI: {str(exc)[:80]}",
        }


async def curate_leads_with_llm(
    leads: list[dict[str, Any]],
    query: str,
    city: str,
    settings: dict[str, Any],
) -> list[dict[str, Any]]:
    """Universal, industry-agnostic AI Gatekeeper that filters out ALL irrelevant entries:
    footer headings, SEO keyword pages, blog articles, unrelated industries, and generic titles.
    Works for ANY profession/city using one fast chat completion call (no web search needed).
    """
    if not leads:
        return []
    api_key = (settings.get("llm_api_key") or "").strip()
    provider = (settings.get("llm_provider") or "none").lower()
    if provider == "none" or not api_key:
        return leads

    # Process ALL leads in batches so nothing past #100 is ever dropped silently.
    batch_size = 80
    curated: list[dict[str, Any]] = []

    for start_idx in range(0, len(leads), batch_size):
        batch = leads[start_idx : start_idx + batch_size]
        compact = [
            {
                "id": i,
                "name": l.get("name", ""),
                "has_phone": bool(l.get("mobiles") or l.get("landlines")),
                "address": (l.get("address") or "")[:60],
                "source": l.get("primary_source", ""),
            }
            for i, l in enumerate(batch)
        ]

        prompt = f"""تو یک فیلتر کیفیت بسیار سخت‌گیر برای دیتابیس مشتریان بالقوه (Lead Generation) هستی.
کاربر دنبال لیست واقعی و تمیزِ **افراد یا کسب‌وکارهای مستقل** در صنف «{query}» در شهر «{city}» است.

از لیست کاندیداهای زیر، **فقط** مواردی را نگه دار که یک **شخص واقعی یا کسب‌وکار/دفتر/کلینیک/فروشگاه/شرکت واقعی مرتبط با صنف «{query}»** هستند.
این موارد را بدون هیچ رحمی **حذف کن**:
- تیترهای فوتر/منوی سایت‌ها (مثل خدمات کاربردی، نماد تجارت الکترونیک، وب‌سایت‌های مرتبط، اتوماسیون، تماس با ما)
- نام خالی شهر یا کشور (مثل شهر همدان)
- مقالات آموزشی، سوالات، عبارت‌های سئو (مثل راهی برای...، بهترین...، لیست...)
- اصناف نامرتبط (مثل کارگزاری بیمه، بانک، سازمان دولتی وقتی کاربر صنف دیگری خواسته)
- نهادهای صنفی یا کانون‌ها (مگر اینکه خود کاربر خواسته باشد)

برای هر موردی که نگه می‌داری، اگر نامش پسوند یا پیشوند اضافه دارد، نام تمیز و کوتاه خودش را برگردان.
فقط یک JSON معتبر برگردان:
{{
  "keep": [
    {{"id": 0, "clean_name": "نام تمیز کسب‌وکار یا فرد"}}
  ]
}}

کاندیداها:
{json.dumps(compact, ensure_ascii=False)}"""

        raw = await _call_llm(prompt, settings, timeout=35.0)
        parsed = _extract_json_block(raw)
        if not parsed or not isinstance(parsed.get("keep"), list):
            # Fail-safe: keep batch unmodified if LLM call failed for this chunk
            curated.extend(batch)
            continue

        keep_map: dict[int, str] = {}
        for item in parsed["keep"]:
            if isinstance(item, dict) and isinstance(item.get("id"), int):
                cn = normalize_persian(str(item.get("clean_name") or "")).strip()
                keep_map[item["id"]] = cn

        if not keep_map and len(batch) > 0:
            curated.extend(batch)
            continue

        for i, lead in enumerate(batch):
            if i in keep_map:
                cleaned = keep_map[i]
                if cleaned and len(cleaned) >= 3:
                    lead["name"] = cleaned[:120]
                curated.append(lead)

    return curated


async def ai_targeted_source_search(
    *,
    query: str,
    city: str,
    domains: list[str],
    source_id: str,
    source_label: str,
    settings: dict[str, Any],
    limit: int = 12,
) -> list[dict[str, Any]]:
    """Use Tooken Club /v1/responses web_search_preview to pull real listings from specific domains
    (e.g. divar.ir, sheypoor.com, behtarino.com, avval.ir) when Serper/DDG is unavailable.
    """
    from .extractor import extract_contacts
    from .normalize import clean_domain

    api_key = (settings.get("llm_api_key") or "").strip()
    base_url = (settings.get("llm_base_url") or "").strip().rstrip("/")
    provider = (settings.get("llm_provider") or "none").lower()
    if not api_key or provider == "none":
        return []
    if provider == "openai_compatible" and not base_url:
        return []

    dom_list = " ، ".join(domains)
    prompt = f"""با جستجوی واقعی در وب، فقط داخل دامنه‌های ({dom_list}) بگرد و تا {limit} کسب‌وکار یا آگهی **واقعی و مجزا** در حوزه «{query}» در شهر «{city}» پیدا کن.
فقط موارد واقعی و مرتبط را برگردان (هیچ تیتر لیستی، مقاله یا فوتر برنگردان).
اگر شماره تماس عمومی در صفحه بود استخراج کن؛ شماره‌ای نساز.
فقط یک آرایه JSON معتبر برگردان:
[
  {{
    "name": "نام کسب‌وکار یا عنوان کوتاه آگهی",
    "mobiles": ["09..."],
    "landlines": ["0..."],
    "address": "آدرس در صورت وجود",
    "source_url": "لینک واقعی صفحه در همان دامنه"
  }}
]"""

    text, _tag = await _call_web_search_llm(prompt, settings, timeout=65.0)
    if not text:
        return []
    rows = _extract_json_array(text)

    out: list[dict[str, Any]] = []
    allowed = {d.lower().replace("www.", "") for d in domains}
    for row in rows:
        name = normalize_persian(str(row.get("name") or "")).strip()
        if not name or len(name) < 3:
            continue
        source_url = str(row.get("source_url") or "").strip()
        if source_url and allowed:
            sd = clean_domain(source_url)
            if sd and not any(sd == a or sd.endswith("." + a) for a in allowed):
                continue
        phones_blob = " ".join(
            [
                *(row.get("mobiles") if isinstance(row.get("mobiles"), list) else [str(row.get("mobiles") or "")]),
                *(row.get("landlines") if isinstance(row.get("landlines"), list) else [str(row.get("landlines") or "")]),
            ]
        )
        extracted = extract_contacts(phones_blob, city=city, urls=[])
        needs_login = source_id in ("divar", "sheypoor") and not (extracted["mobiles"] or extracted["landlines"])
        out.append(
            {
                "name": name[:120],
                "category": normalize_persian(query),
                "city": normalize_persian(city),
                "mobiles": extracted["mobiles"],
                "landlines": extracted["landlines"],
                "valid_city_landline": extracted["valid_city_landline"],
                "emails": extracted["emails"],
                "address": normalize_persian(str(row.get("address") or ""))[:220],
                "lat": None,
                "lng": None,
                "website": "",
                "website_alive": None,
                "instagram": "",
                "telegram": "",
                "whatsapp": "",
                "eitaa": "",
                "rubika": "",
                "bale": "",
                "linkedin": "",
                "description": f"منبع: {source_label}",
                "sources": [source_id],
                "source_urls": [{"source": source_id, "label": source_label, "url": source_url}] if source_url else [],
                "primary_source": source_id,
                "needs_login_for_contact": needs_login,
            }
        )
    return out


async def generate_outreach_message(
    lead: dict[str, Any],
    channel: str,
    offer: str,
    settings: dict[str, Any],
) -> dict[str, str]:
    """Generate a natural, persuasive Persian outreach message tailored to the lead and channel."""
    name = (lead.get("name") or "دوست عزیز").strip()
    city = (lead.get("city") or "").strip()
    category = (lead.get("category") or "کسب‌وکار شما").strip()
    has_ig = bool(lead.get("instagram"))
    has_site = bool(lead.get("website"))

    offer_text = (offer or "معرفی خدمات و همکاری حرفه‌ای").strip()
    ch = (channel or "whatsapp").lower()
    if ch not in ("whatsapp", "sms", "instagram"):
        ch = "whatsapp"

    if has_ig:
        hook = f"صفحه اینستاگرام و فعالیت {name} در {city} رو دیدم؛ کارتون خیلی منظم و حرفه‌ایه."
    elif has_site:
        hook = f"اطلاعات و وب‌سایت {name} در {city} رو بررسی کردم و به نظرم می‌تونیم همکاری خیلی خوبی داشته باشیم."
    else:
        hook = f"اطلاعات {name} رو در حوزه {category} در {city} دیدم و خوشحال می‌شم یک پیشنهاد کوتاه براتون ارسال کنم."

    if ch == "sms":
        fallback = (
            f"سلام وقت بخیر، {name} عزیز.\n"
            f"در حوزه {category} ({city}) در زمینه {offer_text} فعال هستیم.\n"
            f"اگر مایلید جزئیات کوتاه یا شرایط همکاری بفرستیم، همین‌جا اطلاع بدید."
        )
    elif ch == "instagram":
        fallback = (
            f"سلام {name} عزیز ✨\n"
            f"{hook}\n"
            f"ما در زمینه «{offer_text}» فعالیت می‌کنیم؛ اگر مایلید جزئیاتش رو همین‌جا بفرستم!"
        )
    else:
        fallback = (
            f"سلام وقتتون بخیر، {name} عزیز 👋\n"
            f"{hook}\n"
            f"ما در زمینه «{offer_text}» مخصوص کسب‌وکارهای {category} در {city} فعالیت می‌کنیم.\n"
            f"اگر مایل باشید جزئیات کوتاه و شرایط همکاری رو براتون ارسال کنم؟"
        )

    api_key = (settings.get("llm_api_key") or "").strip()
    provider = (settings.get("llm_provider") or "none").lower()
    if provider == "none" or not api_key:
        return {"message": fallback, "source": "template"}

    channel_rules = {
        "whatsapp": "متن صمیمی، حرفه‌ای، کوتاه (حداکثر ۴ خط)، مناسب واتساپ، بدون اغراق تبلیغاتی.",
        "sms": "متن بسیار کوتاه و مستقیم (حداکثر ۲۲۰ کاراکتر) مناسب پیامک، بدون ایموجی.",
        "instagram": "متن دوستانه و کوتاه (۳ خط) مناسب دایرکت اینستاگرام.",
    }[ch]

    prompt = f"""یک پیام معرفی و شروع همکاری (Outreach) بسیار طبیعی، محترمانه و حرفه‌ای به زبان فارسی بنویس.
مشخصات لید:
- نام: {name}
- صنف: {category}
- شهر: {city}
- پیج اینستاگرام دارد؟ {"بله" if has_ig else "خیر"}
- وب‌سایت دارد؟ {"بله" if has_site else "خیر"}
- پیشنهاد / موضوع پیام ما: {offer_text}

قوانین کانال ({ch}):
{channel_rules}
هیچ فرضی درباره طراحی سایت نگذار مگر اینکه خود کاربر در «پیشنهاد» نوشته باشد.
فقط JSON معتبر برگردان:
{{"message": "متن نهایی پیام"}}"""

    raw = await _call_llm(prompt, settings, timeout=22.0)
    parsed = _extract_json_block(raw)
    if parsed and isinstance(parsed.get("message"), str) and len(parsed["message"].strip()) >= 20:
        return {"message": parsed["message"].strip(), "source": "ai"}
    return {"message": fallback, "source": "template"}
