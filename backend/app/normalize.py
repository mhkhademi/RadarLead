"""Persian text and phone number normalization utilities."""
from __future__ import annotations

import re

PERSIAN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
ARABIC_LETTERS = str.maketrans(
    {
        "ي": "ی",
        "ى": "ی",
        "ك": "ک",
        "ة": "ه",
        "ؤ": "و",
        "إ": "ا",
        "أ": "ا",
        "ٱ": "ا",
        "\u200c": " ",  # ZWNJ -> space for matching
        "\u200f": "",
        "\u200e": "",
        "\ufeff": "",
    }
)

# Common Iranian province/city landline area codes
IRAN_CITY_AREA_CODES: dict[str, list[str]] = {
    "تهران": ["021"],
    "کرج": ["026"],
    "البرز": ["026"],
    "مشهد": ["051"],
    "اصفهان": ["031"],
    "شیراز": ["071"],
    "تبریز": ["041"],
    "قم": ["025"],
    "اهواز": ["061"],
    "کرمانشاه": ["083"],
    "ارومیه": ["044"],
    "رشت": ["013"],
    "زاهدان": ["054"],
    "همدان": ["081"],
    "کرمان": ["034"],
    "یزد": ["035"],
    "اردبیل": ["045"],
    "بندرعباس": ["076"],
    "اراک": ["086"],
    "زنجان": ["024"],
    "سنندج": ["087"],
    "قزوین": ["028"],
    "خرم آباد": ["066"],
    "خرم‌آباد": ["066"],
    "گرگان": ["017"],
    "ساری": ["011"],
    "بابل": ["011"],
    "بوشهر": ["077"],
    "بیرجند": ["056"],
    "بجنورد": ["058"],
    "شهرکرد": ["038"],
    "یاسوج": ["074"],
    "ایلام": ["084"],
    "سمنان": ["023"],
    "کاشان": ["031"],
    "نیشابور": ["051"],
    "قشم": ["076"],
    "کیش": ["076"],
    "دزفول": ["061"],
    "آبادان": ["061"],
    "سبزوار": ["051"],
    "ملایر": ["081"],
    "نهاوند": ["081"],
    "بروجرد": ["066"],
    "خوی": ["044"],
    "مراغه": ["041"],
}

STOP_WORDS_FOR_NAME = {
    "شرکت",
    "موسسه",
    "مؤسسه",
    "دفتر",
    "فروشگاه",
    "گالری",
    "مرکز",
    "مجموعه",
    "تخصصی",
    "رسمی",
    "در",
    "شهر",
    "و",
    "شعبه",
    "شماره",
    "آقای",
    "خانم",
    "مهندس",
    "دکتر",
}


def to_english_digits(text: str) -> str:
    if not text:
        return ""
    return text.translate(PERSIAN_DIGITS)


def normalize_persian(text: str) -> str:
    if not text:
        return ""
    text = text.translate(PERSIAN_DIGITS).translate(ARABIC_LETTERS)
    text = re.sub(r"[\r\n\t]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def normalize_name_for_match(name: str, city: str = "") -> str:
    n = normalize_persian(name).lower()
    if city:
        c = normalize_persian(city).lower()
        n = n.replace(c, " ")
    # Remove punctuation
    n = re.sub(r"[^\w\sآ-یa-z0-9]", " ", n)
    tokens = [t for t in n.split() if t and t not in STOP_WORDS_FOR_NAME]
    return " ".join(tokens).strip() or re.sub(r"\s+", " ", n).strip()


def normalize_iran_mobile(raw: str) -> str | None:
    d = re.sub(r"\D", "", to_english_digits(raw))
    if d.startswith("0098"):
        d = "0" + d[4:]
    elif d.startswith("98") and len(d) == 12:
        d = "0" + d[2:]
    elif d.startswith("9") and len(d) == 10:
        d = "0" + d
    if re.fullmatch(r"09\d{9}", d):
        return d
    return None


def get_city_area_codes(city: str) -> list[str]:
    norm_city = normalize_persian(city)
    for k, codes in IRAN_CITY_AREA_CODES.items():
        if normalize_persian(k) in norm_city or norm_city in normalize_persian(k):
            return codes
    return []


def normalize_iran_landline(raw: str, city: str = "") -> tuple[str | None, bool]:
    """Return (normalized_landline, matches_city_area_code)."""
    d = re.sub(r"\D", "", to_english_digits(raw))
    if d.startswith("0098"):
        d = "0" + d[4:]
    elif d.startswith("98") and len(d) in (11, 12):
        d = "0" + d[2:]

    city_codes = get_city_area_codes(city)

    # Full number with area code (e.g., 08138221234 or 02188881234)
    if re.fullmatch(r"0[1-8]\d{9}", d):
        if city_codes:
            return d, any(d.startswith(code) for code in city_codes)
        return d, False

    # 8-digit local number without area code
    if re.fullmatch(r"[2-9]\d{7}", d):
        if city_codes:
            return city_codes[0] + d, True
        return d, False

    return None, False


def clean_domain(url: str) -> str:
    if not url:
        return ""
    u = url.strip().lower()
    u = re.sub(r"^https?://", "", u)
    u = re.sub(r"^www\.", "", u)
    return u.split("/")[0].split("?")[0].strip()


def format_phone_display(phone: str) -> str:
    if not phone:
        return ""
    if len(phone) == 11 and phone.startswith("09"):
        return f"{phone[:4]}-{phone[4:7]}-{phone[7:]}"
    if len(phone) == 11 and phone.startswith("0"):
        return f"{phone[:3]}-{phone[3:]}"
    return phone
