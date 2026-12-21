"""Smart regex/parser-based contact and social media extractor."""
from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlparse

from .normalize import (
    clean_domain,
    normalize_iran_landline,
    normalize_iran_mobile,
    normalize_persian,
    to_english_digits,
)

# Iranian mobile: 09xx... or +989xx... with optional spaces/dashes
MOBILE_RE = re.compile(
    r"(?:(?:\+|00)98[\s\-]?)?0?9\d{2}[\s\-]?\d{3}[\s\-]?\d{4}"
)

# Iranian landline with area code: 021-88881234, 081 3822 1234, +98 81 38221234
LANDLINE_RE = re.compile(
    r"(?:(?:\+|00)98[\s\-]?)?0?[1-8]\d[\s\-]?\d{3,4}[\s\-]?\d{4}"
)

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")

INSTAGRAM_RE = re.compile(
    r"(?:https?://)?(?:www\.)?instagram\.com/([a-zA-Z0-9_.]{2,30})", re.I
)
INSTAGRAM_AT_RE = re.compile(r"(?:insta(?:gram)?|اینستا(?:گرام)?|پیج)\s*[:：\-]?\s*@?([a-zA-Z0-9_.]{3,30})", re.I)

TELEGRAM_RE = re.compile(
    r"(?:https?://)?(?:www\.)?(?:t\.me|telegram\.me)/([a-zA-Z0-9_]{3,32})", re.I
)
WHATSAPP_RE = re.compile(
    r"(?:https?://)?(?:wa\.me|api\.whatsapp\.com/send\?phone=)/?(\+?\d{10,13})", re.I
)
EITAA_RE = re.compile(r"(?:https?://)?(?:www\.)?eitaa\.com/([a-zA-Z0-9_]{3,32})", re.I)
RUBIKA_RE = re.compile(r"(?:https?://)?(?:www\.)?rubika\.ir/([a-zA-Z0-9_]{3,32})", re.I)
BALE_RE = re.compile(r"(?:https?://)?(?:www\.)?ble\.ir/([a-zA-Z0-9_]{3,32})", re.I)
LINKEDIN_RE = re.compile(
    r"(?:https?://)?(?:www\.)?linkedin\.com/(?:company|in)/([a-zA-Z0-9_\-%]+)", re.I
)

IGNORED_EMAIL_DOMAINS = {
    "example.com",
    "sentry.io",
    "wixpress.com",
    "schema.org",
    "w3.org",
    "googleapis.com",
}

SOCIAL_HOSTS = {
    "instagram.com",
    "t.me",
    "telegram.me",
    "wa.me",
    "whatsapp.com",
    "api.whatsapp.com",
    "eitaa.com",
    "rubika.ir",
    "ble.ir",
    "linkedin.com",
    "facebook.com",
    "twitter.com",
    "x.com",
    "aparat.com",
    "youtube.com",
    "divar.ir",
    "sheypoor.com",
    "google.com",
    "neshan.org",
    "balad.ir",
    "openstreetmap.org",
    # Directory / aggregator / vertical authority sites are SOURCES, NOT the business's own website!
    "behtarino.com",
    "avval.ir",
    "bizai.ir",
    "rasmio.com",
    "linka.ir",
    "irantrade.info",
    "mashaghel.ir",
    "drdr.ir",
    "doctoreto.com",
    "nobat.ir",
    "paziresh24.com",
    "irimc.org",
    "dandane.ir",
    "dadrah.ir",
    "bonyadvokala.com",
    "vakil.net",
    "23055.ir",
    "icbar.ir",
    "wikivakil.com",
    "vakilto.com",
    "vakilbashi.ir",
    "dadman.ir",
    "kilid.com",
    "delta.ir",
    "shabesh.com",
    "amlak.ir",
    "aroosi.com",
    "noaroos.com",
    "fidilio.com",
    "snappfood.ir",
    "bama.ir",
    "chidaneh.com",
    "torob.com",
    "digikala.com",
    "wikipedia.org",
}

INVALID_IG_HANDLES = {
    "p",
    "reel",
    "reels",
    "stories",
    "explore",
    "accounts",
    "direct",
    "share",
}


def extract_contacts(text: str, city: str = "", urls: list[str] | None = None) -> dict[str, Any]:
    """Extract phones, emails, socials, and candidate website from free text & URLs."""
    combined = normalize_persian(text or "")
    url_blob = " ".join(urls or [])
    full_blob = f"{combined} {url_blob}"
    digits_text = to_english_digits(full_blob)

    mobiles: set[str] = set()
    landlines: set[str] = set()
    valid_city_landline = False

    for m in MOBILE_RE.findall(digits_text):
        nm = normalize_iran_mobile(m)
        if nm:
            mobiles.add(nm)

    for l in LANDLINE_RE.findall(digits_text):
        # Skip if already matched as mobile
        raw_d = l.replace(" ", "").replace("-", "")
        if raw_d.startswith("09") or raw_d.startswith("9") or raw_d.startswith("+989"):
            continue
        nl, matches_city = normalize_iran_landline(l, city)
        if nl and nl not in mobiles:
            # Avoid fake repeated numbers or years
            if len(set(nl)) <= 2:
                continue
            landlines.add(nl)
            if matches_city:
                valid_city_landline = True

    emails: set[str] = set()
    for em in EMAIL_RE.findall(full_blob):
        em_l = em.lower()
        dom = em_l.split("@")[-1]
        if dom not in IGNORED_EMAIL_DOMAINS and not em_l.endswith((".png", ".jpg", ".svg")):
            emails.add(em_l)

    instagram = ""
    for m in INSTAGRAM_RE.findall(full_blob):
        if m.lower() not in INVALID_IG_HANDLES:
            instagram = f"https://instagram.com/{m}"
            break
    if not instagram:
        for m in INSTAGRAM_AT_RE.findall(combined):
            if m.lower() not in INVALID_IG_HANDLES and not m.isdigit():
                instagram = f"https://instagram.com/{m}"
                break

    telegram = ""
    for m in TELEGRAM_RE.findall(full_blob):
        if m.lower() not in {"share", "joinchat", "addstickers"}:
            telegram = f"https://t.me/{m}"
            break

    whatsapp = ""
    for m in WHATSAPP_RE.findall(full_blob):
        nm = normalize_iran_mobile(m)
        whatsapp = f"https://wa.me/98{nm[1:]}" if nm else f"https://wa.me/{m.lstrip('+')}"
        break
    if not whatsapp and mobiles:
        # Offer primary mobile as potential WhatsApp link separately on frontend
        whatsapp = ""

    eitaa = ""
    for m in EITAA_RE.findall(full_blob):
        eitaa = f"https://eitaa.com/{m}"
        break

    rubika = ""
    for m in RUBIKA_RE.findall(full_blob):
        rubika = f"https://rubika.ir/{m}"
        break

    bale = ""
    for m in BALE_RE.findall(full_blob):
        bale = f"https://ble.ir/{m}"
        break

    linkedin = ""
    for m in LINKEDIN_RE.findall(full_blob):
        linkedin = f"https://linkedin.com/in/{m}"
        break

    website = ""
    for u in urls or []:
        if not u or not u.startswith(("http://", "https://")):
            continue
        dom = clean_domain(u)
        if dom and not any(dom == sh or dom.endswith("." + sh) for sh in SOCIAL_HOSTS):
            parsed = urlparse(u)
            website = f"{parsed.scheme}://{parsed.netloc}"
            break

    return {
        "mobiles": sorted(mobiles),
        "landlines": sorted(landlines),
        "valid_city_landline": valid_city_landline,
        "emails": sorted(emails),
        "instagram": instagram,
        "telegram": telegram,
        "whatsapp": whatsapp,
        "eitaa": eitaa,
        "rubika": rubika,
        "bale": bale,
        "linkedin": linkedin,
        "website": website,
    }


def extract_address_snippet(text: str, city: str = "") -> str:
    """Heuristic extraction of Persian address lines from unstructured text."""
    if not text:
        return ""
    norm = normalize_persian(text)
    patterns = [
        r"(?:آدرس|نشانی|محل)\s*[:：\-]?\s*([^|\n•]{10,140})",
        rf"({re.escape(normalize_persian(city))}[،,\s\-]+(?:خیابان|خ\.|بلوار|میدان|کوچه|چهارراه)[^|\n•]{{8,120}})"
        if city
        else r"((?:خیابان|بلوار|میدان|چهارراه)\s+[^|\n•]{10,120})",
    ]
    for pat in patterns:
        m = re.search(pat, norm)
        if m:
            addr = m.group(1).strip(" .،,-")
            if len(addr) >= 10:
                return addr[:160]
    return ""
