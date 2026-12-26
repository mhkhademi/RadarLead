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
        "label": "حسابداری و مالی",
        "triggers": ["حسابدار", "حسابداری", "مالیاتی", "حسابرسی", "مالی", "بورس"],
        "sites": [
            {"domain": "rasmio.com", "name": "رسمیو"},
            {"domain": "linka.ir", "name": "لینکا"},
            {"domain": "avval.ir", "name": "کتاب اول"},
            {"domain": "behtarino.com", "name": "بهترینو"},
        ],
    },
    {
        "key": "education",
        "label": "آموزش، زبان و مدرسه",
        "triggers": ["آموزشگاه", "مدرسه", "کلاس", "زبان", "کنکور", "موسیقی", "دبستان", "دبیرستان", "مهدکودک", "آکادمی"],
        "sites": [
            {"domain": "behtarino.com", "name": "بهترینو"},
            {"domain": "avval.ir", "name": "کتاب اول"},
            {"domain": "ostadbank.com", "name": "استادبانک"},
            {"domain": "ostadsalam.ir", "name": "استادسلام"},
        ],
    },
    {
        "key": "pets_vet",
        "label": "پت‌شاپ و دامپزشکی",
        "triggers": ["پت شاپ", "پتشاپ", "دامپزشک", "دامپزشکی", "حیوانات خانگی", "پت"],
        "sites": [
            {"domain": "behtarino.com", "name": "بهترینو"},
            {"domain": "avval.ir", "name": "کتاب اول"},
            {"domain": "petpars.com", "name": "پت‌پارس"},
            {"domain": "nobat.ir", "name": "نوبت.آی‌آر"},
        ],
    },
    {
        "key": "travel_hotel",
        "label": "هتل، اقامتگاه و گردشگری",
        "triggers": ["هتل", "اقامتگاه", "بوم گردی", "بومگردی", "مسافرخانه", "آژانس مسافرتی", "تور", "گردشگری", "بلیط"],
        "sites": [
            {"domain": "jabama.com", "name": "جاباما"},
            {"domain": "jajiga.com", "name": "جاجیگا"},
            {"domain": "snapptrip.com", "name": "اسنپ‌تریپ"},
            {"domain": "alibaba.ir", "name": "علی‌بابا"},
            {"domain": "behtarino.com", "name": "بهترینو"},
        ],
    },
    {
        "key": "sports_fitness",
        "label": "باشگاه و ورزش",
        "triggers": ["باشگاه", "بدنسازی", "فیتنس", "پیلاتس", "یوگا", "استخر", "ورزشی", "کراسفیت"],
        "sites": [
            {"domain": "behtarino.com", "name": "بهترینو"},
            {"domain": "avval.ir", "name": "کتاب اول"},
            {"domain": "varzesh3.com", "name": "ورزش۳"},
            {"domain": "poolticket.org", "name": "پول‌تیکت"},
        ],
    },
    {
        "key": "flowers",
        "label": "گلفروشی و تشریفات",
        "triggers": ["گلفروشی", "گل فروشی", "گلسرا", "تشریفات", "تالار", "باغ تالار", "عروسی"],
        "sites": [
            {"domain": "behtarino.com", "name": "بهترینو"},
            {"domain": "aroosi.com", "name": "عروسی"},
            {"domain": "noaroos.com", "name": "نوعروس"},
            {"domain": "avval.ir", "name": "کتاب اول"},
        ],
    },
    {
        "key": "photography",
        "label": "آتلیه عکاسی و فیلمبرداری",
        "triggers": ["آتلیه", "عکاسی", "استودیو", "فیلمبرداری", "عکاس"],
        "sites": [
            {"domain": "behtarino.com", "name": "بهترینو"},
            {"domain": "aroosi.com", "name": "عروسی"},
            {"domain": "noaroos.com", "name": "نوعروس"},
            {"domain": "avval.ir", "name": "کتاب اول"},
        ],
    },
    {
        "key": "electronics_mobile",
        "label": "موبایل، لپ‌تاپ و الکترونیک",
        "triggers": ["موبایل", "گوشی", "لپ تاپ", "کامپیوتر", "الکترونیک", "تعمیر موبایل", "قطعات کامپیوتر", "دوربین مداربسته"],
        "sites": [
            {"domain": "torob.com", "name": "ترب"},
            {"domain": "emalls.ir", "name": "ایمالز"},
            {"domain": "behtarino.com", "name": "بهترینو"},
            {"domain": "avval.ir", "name": "کتاب اول"},
        ],
    },
    {
        "key": "apparel_shoes",
        "label": "پوشاک، کیف و کفش",
        "triggers": ["پوشاک", "بوتیک", "کت و شلوار", "مانتو", "کیف", "کفش", "چرم", "شال", "روسری", "لباس زیر"],
        "sites": [
            {"domain": "torob.com", "name": "ترب"},
            {"domain": "basalam.com", "name": "باسلام"},
            {"domain": "emalls.ir", "name": "ایمالز"},
            {"domain": "behtarino.com", "name": "بهترینو"},
        ],
    },
    {
        "key": "home_furniture",
        "label": "مبلمان و لوازم خانگی",
        "triggers": ["مبلمان", "مبل", "لوازم خانگی", "فرش", "پرده", "لوستر", "سرویس خواب", "آشپزخانه", "چوب"],
        "sites": [
            {"domain": "chidaneh.com", "name": "چیدانه"},
            {"domain": "torob.com", "name": "ترب"},
            {"domain": "emalls.ir", "name": "ایمالز"},
            {"domain": "behtarino.com", "name": "بهترینو"},
        ],
    },
    {
        "key": "printing_ads",
        "label": "چاپ، تبلیغات و بسته‌بندی",
        "triggers": ["چاپخانه", "چاپ", "تبلیغات", "کانون تبلیغاتی", "تابلو سازی", "تابلوسازی", "بسته بندی", "کارتن", "لیبل"],
        "sites": [
            {"domain": "behtarino.com", "name": "بهترینو"},
            {"domain": "avval.ir", "name": "کتاب اول"},
            {"domain": "rasmio.com", "name": "رسمیو"},
            {"domain": "chapagha.com", "name": "چاپ‌آقا"},
        ],
    },
    {
        "key": "insurance",
        "label": "بیمه و کارگزاری",
        "triggers": ["بیمه", "نمایندگی بیمه", "کارگزاری بیمه"],
        "sites": [
            {"domain": "behtarino.com", "name": "بهترینو"},
            {"domain": "avval.ir", "name": "کتاب اول"},
            {"domain": "bimito.com", "name": "بیمیتو"},
            {"domain": "azki.com", "name": "ازکی"},
        ],
    },
    {
        "key": "logistics",
        "label": "حمل‌ونقل، باربری و اتوبار",
        "triggers": ["باربری", "اتوبار", "حمل و نقل", "اسباب کشی", "پیک", "لجستیک", "ترخیص"],
        "sites": [
            {"domain": "behtarino.com", "name": "بهترینو"},
            {"domain": "avval.ir", "name": "کتاب اول"},
            {"domain": "rasmio.com", "name": "رسمیو"},
        ],
    },
    {
        "key": "b2b_industrial",
        "label": "صنعت، کارخانه و تولیدی (B2B)",
        "triggers": ["کارخانه", "تولیدی", "صنعتی", "شهرک صنعتی", "تولید کننده", "ماشین آلات", "تجهیزات صنعتی", "فولاد", "پلاستیک", "فلزات", "شیمیایی"],
        "sites": [
            {"domain": "rasmio.com", "name": "رسمیو"},
            {"domain": "irantrade.info", "name": "ایران‌ترید"},
            {"domain": "sanatbazar.com", "name": "صنعت‌بازار"},
            {"domain": "avval.ir", "name": "کتاب اول"},
            {"domain": "linkedin.com", "name": "لینکدین"},
        ],
    },
    {
        "key": "b2b_wholesale",
        "label": "عمده‌فروشی، پخش و بازرگانی (B2B)",
        "triggers": ["عمده فروشی", "عمده", "پخش", "توزیع", "بنکدار", "بازرگانی", "واردات", "صادرات", "تامین کننده"],
        "sites": [
            {"domain": "rasmio.com", "name": "رسمیو"},
            {"domain": "irantrade.info", "name": "ایران‌ترید"},
            {"domain": "baskool.com", "name": "باسکول"},
            {"domain": "torob.com", "name": "ترب"},
            {"domain": "basalam.com", "name": "باسلام"},
        ],
    },
    {
        "key": "b2b_tech",
        "label": "شرکت‌های IT، نرم‌افزار و آژانس دیجیتال",
        "triggers": ["نرم افزار", "برنامه نویسی", "طراحی سایت", "سئو", "دیجیتال مارکتینگ", "آژانس", "فناوری اطلاعات", "استارتاپ", "هاست", "امنیت سایبری"],
        "sites": [
            {"domain": "rasmio.com", "name": "رسمیو"},
            {"domain": "jobinja.ir", "name": "جابینجا"},
            {"domain": "jobvision.ir", "name": "جاب‌ویژن"},
            {"domain": "linkedin.com", "name": "لینکدین"},
            {"domain": "behtarino.com", "name": "بهترینو"},
        ],
    },
    {
        "key": "ecommerce_online",
        "label": "فروشگاه اینترنتی و آنلاین‌شاپ",
        "triggers": ["آنلاین شاپ", "فروشگاه اینترنتی", "اینستاگرامی", "اکسسوری", "آرایشی", "عطر", "ادکلن", "اسباب بازی", "لوازم تحریر"],
        "sites": [
            {"domain": "torob.com", "name": "ترب"},
            {"domain": "emalls.ir", "name": "ایمالز"},
            {"domain": "basalam.com", "name": "باسلام"},
            {"domain": "instagram.com", "name": "اینستاگرام"},
        ],
    },
    {
        "key": "construction_contractor",
        "label": "پیمانکاری، مصالح و تجهیزات ساختمانی",
        "triggers": ["پیمانکار", "پیمانکاری", "مصالح", "کاشی", "سرامیک", "سیمان", "تاسیسات", "آسانسور", "شیرآلات", "ابزارآلات", "یراق"],
        "sites": [
            {"domain": "rasmio.com", "name": "رسمیو"},
            {"domain": "chidaneh.com", "name": "چیدانه"},
            {"domain": "irantrade.info", "name": "ایران‌ترید"},
            {"domain": "avval.ir", "name": "کتاب اول"},
        ],
    },
    {
        "key": "jewelry",
        "label": "طلا، جواهر و ساعت",
        "triggers": ["طلا", "طلافروشی", "جواهر", "جواهرات", "نقره", "ساعت"],
        "sites": [
            {"domain": "behtarino.com", "name": "بهترینو"},
            {"domain": "avval.ir", "name": "کتاب اول"},
            {"domain": "torob.com", "name": "ترب"},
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
    (["گل", "گلفروشی", "گلسرا"], ['"shop"="florist"']),
    (["عکاسی", "آتلیه"], ['"shop"="photo"', '"craft"="photographer"']),
    (["پت شاپ", "پتشاپ", "حیوانات خانگی"], ['"shop"="pet"']),
    (["دامپزشک", "دامپزشکی"], ['"amenity"="veterinary"']),
    (["هتل", "اقامتگاه", "مسافرخانه"], ['"tourism"="hotel"', '"tourism"="guest_house"']),
    (["آژانس مسافرتی", "گردشگری", "تور"], ['"shop"="travel_agency"']),
    (["موبایل", "گوشی"], ['"shop"="mobile_phone"']),
    (["لپ تاپ", "کامپیوتر", "الکترونیک"], ['"shop"="computer"', '"shop"="electronics"']),
    (["مبل", "مبلمان", "سرویس خواب"], ['"shop"="furniture"']),
    (["لوازم خانگی"], ['"shop"="appliance"']),
    (["پوشاک", "بوتیک", "کیف", "کفش"], ['"shop"="clothes"', '"shop"="shoes"', '"shop"="bag"']),
    (["چاپخانه", "چاپ"], ['"shop"="copyshop"', '"shop"="printer"', '"craft"="printer"']),
    (["بیمه"], ['"office"="insurance"']),
    (["طلا", "جواهر", "ساعت"], ['"shop"="jewelry"', '"shop"="watches"']),
    (["آرایشی", "عطر", "ادکلن"], ['"shop"="cosmetics"', '"shop"="perfumery"']),
    (["ابزارآلات", "یراق", "مصالح"], ['"shop"="hardware"', '"shop"="doityourself"']),
    (["نرم افزار", "IT", "فناوری اطلاعات", "طراحی سایت"], ['"office"="it"', '"office"="company"']),
    (["باربری", "اتوبار", "لجستیک"], ['"office"="logistics"', '"office"="moving_company"']),
    (["کارخانه", "تولیدی", "صنعتی"], ['"industrial"', '"man_made"="works"']),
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
