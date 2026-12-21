"""Registry of famous Iranian vertical authority sites & general business directories."""
from __future__ import annotations

from typing import Any

from .normalize import normalize_persian

# Built-in vertical reference registries mapped by Persian trigger words
VERTICAL_REGISTRY: list[dict[str, Any]] = [
    {
        "key": "legal",
        "label": "حقوقی و وکالت",
        "triggers": ["وکیل", "وکالت", "حقوقی", "دادگستری", "مشاور حقوقی", "دفترخانه", "ثبت"],
        "sites": [
            {"domain": "23055.ir", "name": "مرکز وکلای قوه قضائیه"},
            {"domain": "icbar.ir", "name": "اسکودا / کانون وکلا"},
            {"domain": "dadrah.ir", "name": "دادراه"},
            {"domain": "vakil.net", "name": "وکیل‌نت"},
            {"domain": "bonyadvokala.com", "name": "بنیاد وکلا"},
        ],
    },
    {
        "key": "medical",
        "label": "پزشکی و سلامت",
        "triggers": ["پزشک", "دکتر", "متخصص", "کلینیک", "درمانگاه", "مطب", "جراح", "روانشناس", "فیزیوتراپی", "داروخانه", "آزمایشگاه"],
        "sites": [
            {"domain": "drdr.ir", "name": "دکتردکتر"},
            {"domain": "doctoreto.com", "name": "دکترتو"},
            {"domain": "nobat.ir", "name": "نوبت.آی‌آر"},
            {"domain": "paziresh24.com", "name": "پذیرش۲۴"},
            {"domain": "membersearch.irimc.org", "name": "سازمان نظام پزشکی"},
        ],
    },
    {
        "key": "dental",
        "label": "دندانپزشکی",
        "triggers": ["دندانپزشک", "دندان", "ایمپلنت", "ارتودنسی", "لمینت"],
        "sites": [
            {"domain": "drdr.ir", "name": "دکتردکتر"},
            {"domain": "doctoreto.com", "name": "دکترتو"},
            {"domain": "nobat.ir", "name": "نوبت.آی‌آر"},
            {"domain": "paziresh24.com", "name": "پذیرش۲۴"},
            {"domain": "dandane.ir", "name": "دندانه"},
        ],
    },
    {
        "key": "realestate",
        "label": "املاک و مسکن",
        "triggers": ["املاک", "مسکن", "بنگاه", "مشاور املاک", "رهن", "اجاره"],
        "sites": [
            {"domain": "kilid.com", "name": "کلید"},
            {"domain": "delta.ir", "name": "دلتا"},
            {"domain": "shabesh.com", "name": "شابش"},
            {"domain": "amlak.ir", "name": "املاک.آی‌آر"},
        ],
    },
    {
        "key": "beauty_fashion",
        "label": "زیبایی، مزون و عروس",
        "triggers": ["مزون", "عروس", "لباس", "خیاطی", "آرایشگاه", "سالن زیبایی", "بیوتی", "میکاپ", "ناخن", "لیزر", "پوست"],
        "sites": [
            {"domain": "behtarino.com", "name": "بهترینو"},
            {"domain": "aroosi.com", "name": "عروسی"},
            {"domain": "noaroos.com", "name": "نوعروس"},
            {"domain": "avval.ir", "name": "کتاب اول"},
        ],
    },
    {
        "key": "food",
        "label": "رستوران و کافه",
        "triggers": ["رستوران", "کافه", "کافی شاپ", "فست فود", "کباب", "کترینگ", "قنادی", "شیرینی", "پیتزا"],
        "sites": [
            {"domain": "fidilio.com", "name": "فیدیلیو"},
            {"domain": "snappfood.ir", "name": "اسنپ‌فود"},
            {"domain": "behtarino.com", "name": "بهترینو"},
        ],
    },
    {
        "key": "auto",
        "label": "خودرو و تعمیرگاه",
        "triggers": ["تعمیرگاه", "مکانیک", "خودرو", "ماشین", "اتوگالری", "نمایشگاه ماشین", "کارواش", "لاستیک", "جلوبندی"],
        "sites": [
            {"domain": "bama.ir", "name": "باما"},
            {"domain": "behtarino.com", "name": "بهترینو"},
            {"domain": "avval.ir", "name": "کتاب اول"},
        ],
    },
    {
        "key": "architecture",
        "label": "معماری، دکوراسیون و ساختمان",
        "triggers": ["معمار", "معماری", "دکوراسیون", "طراحی داخلی", "بازسازی", "کابینت", "ساختمان", "مهندس"],
        "sites": [
            {"domain": "chidaneh.com", "name": "چیدانه"},
            {"domain": "behtarino.com", "name": "بهترینو"},
            {"domain": "avval.ir", "name": "کتاب اول"},
        ],
    },
    {
        "key": "accounting",
        "label": "حسابداری، مالی و آموزش",
        "triggers": ["حسابدار", "حسابداری", "مالیاتی", "حسابرسی", "آموزشگاه", "مدرسه", "کلاس", "زبان"],
        "sites": [
            {"domain": "rasmio.com", "name": "رسمیو"},
            {"domain": "linka.ir", "name": "لینکا"},
            {"domain": "avval.ir", "name": "کتاب اول"},
        ],
    },
]

GENERAL_DIRECTORIES: list[dict[str, str]] = [
    {"domain": "avval.ir", "name": "کتاب اول"},
    {"domain": "behtarino.com", "name": "بهترینو"},
    {"domain": "bizai.ir", "name": "بیزای"},
    {"domain": "rasmio.com", "name": "رسمیو"},
    {"domain": "irantrade.info", "name": "ایران‌ترید"},
    {"domain": "mashaghel.ir", "name": "مشاغل"},
]

# Overpass OSM tag mapping for Persian business queries
OSM_TAG_MAP: list[tuple[list[str], list[str]]] = [
    (["وکیل", "حقوقی", "وکالت"], ['"office"="lawyer"', '"office"="notary"']),
    (["دندانپزشک", "دندان"], ['"amenity"="dentist"']),
    (["پزشک", "دکتر", "مطب", "کلینیک", "درمانگاه"], ['"amenity"="clinic"', '"amenity"="doctors"', '"healthcare"']),
    (["داروخانه"], ['"amenity"="pharmacy"']),
    (["املاک", "مسکن", "بنگاه"], ['"office"="estate_agent"']),
    (["رستوران", "کباب", "فست فود"], ['"amenity"="restaurant"', '"amenity"="fast_food"']),
    (["کافه", "کافی شاپ"], ['"amenity"="cafe"']),
    (["آرایشگاه", "سالن زیبایی", "بیوتی"], ['"shop"="beauty"', '"shop"="hairdresser"']),
    (["مزون", "لباس", "عروس", "خیاطی"], ['"shop"="clothes"', '"shop"="tailor"', '"shop"="boutique"']),
    (["تعمیرگاه", "مکانیک", "خودرو"], ['"shop"="car_repair"', '"shop"="car"']),
    (["حسابدار", "مالیاتی"], ['"office"="accountant"', '"office"="tax_advisor"']),
    (["باشگاه", "بدنسازی", "فیتنس", "ورزشی"], ['"leisure"="fitness_centre"', '"leisure"="sports_centre"']),
    (["معمار", "معماری"], ['"office"="architect"']),
    (["آموزشگاه", "زبان"], ['"amenity"="language_school"', '"amenity"="school"']),
    (["شیرینی", "قنادی"], ['"shop"="bakery"', '"shop"="pastry"']),
    (["گل", "گلفروشی"], ['"shop"="florist"']),
    (["عکاسی", "آتلیه"], ['"shop"="photo"', '"craft"="photographer"']),
]


def match_vertical_sites(
    query: str,
    custom_sources: list[dict[str, Any]] | None = None,
    ai_suggested: list[dict[str, str]] | None = None,
    extra_domains: list[str] | None = None,
) -> tuple[str, list[dict[str, str]]]:
    """Return (vertical_label, list of {domain, name})."""
    q_norm = normalize_persian(query).lower()
    matched_label = "سایر اصناف"
    sites: list[dict[str, str]] = []
    seen: set[str] = set()

    def _add(domain: str, name: str) -> None:
        d = domain.strip().lower().replace("https://", "").replace("http://", "").replace("www.", "").split("/")[0]
        if d and "." in d and d not in seen:
            seen.add(d)
            sites.append({"domain": d, "name": name.strip() or d})

    for entry in VERTICAL_REGISTRY:
        if any(normalize_persian(t).lower() in q_norm for t in entry["triggers"]):
            matched_label = entry["label"]
            for s in entry["sites"]:
                _add(s["domain"], s["name"])

    for cs in custom_sources or []:
        vk = normalize_persian(cs.get("vertical_key", "")).lower()
        vl = normalize_persian(cs.get("vertical_label", "")).lower()
        if not vk or vk in q_norm or vl in q_norm:
            _add(cs.get("domain", ""), cs.get("site_name", ""))

    for s in ai_suggested or []:
        _add(s.get("domain", ""), s.get("name", ""))

    for d in extra_domains or []:
        _add(d, d)

    # Always include at least one general directory if no vertical hit
    if not sites:
        _add("behtarino.com", "بهترینو")
        _add("avval.ir", "کتاب اول")

    return matched_label, sites


def match_osm_tags(query: str) -> list[str]:
    q_norm = normalize_persian(query).lower()
    tags: list[str] = []
    for triggers, osm_tags in OSM_TAG_MAP:
        if any(normalize_persian(t).lower() in q_norm for t in triggers):
            tags.extend(osm_tags)
    return list(dict.fromkeys(tags))
