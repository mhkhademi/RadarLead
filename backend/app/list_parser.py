"""Deep parser that opens Iranian directory & listicle pages and extracts INDIVIDUAL businesses.

Instead of returning one garbage row titled "وکیل همدان" pointing to behtarino.com,
this parser extracts each individual lawyer/business inside the page using:
  1. JSON-LD structured data (ItemList / LocalBusiness / Attorney / Physician / etc.)
  2. __NEXT_DATA__ embedded JSON objects (common in modern Iranian directories)
  3. Smart HTML card / heading block splitting (h2/h3/h4 numbered listicles & articles)
"""
from __future__ import annotations

import json
import re
from typing import Any

from bs4 import BeautifulSoup

from .extractor import extract_address_snippet, extract_contacts
from .normalize import clean_domain, normalize_persian

KNOWN_DIRECTORY_DOMAINS = (
    "behtarino.com",
    "avval.ir",
    "bizai.ir",
    "rasmio.com",
    "drdr.ir",
    "doctoreto.com",
    "nobat.ir",
    "paziresh24.com",
    "dadrah.ir",
    "bonyadvokala.com",
    "vakil.net",
    "23055.ir",
    "icbar.ir",
    "fidilio.com",
    "chidaneh.com",
    "kilid.com",
    "delta.ir",
    "bama.ir",
    "dandane.ir",
    "aroosi.com",
    "noaroos.com",
    "mashaghel.ir",
    "irantrade.info",
    "wikivakil.com",
    "vakilto.com",
    "vakilbashi.ir",
    "dadman.ir",
)

LISTICLE_TITLE_RE = re.compile(
    r"(بهترین|برترین|لیست|معرفی|فهرست|اسامی|راهنمای|بانک اطلاعات|"
    r"شماره تماس|آدرس و شماره|۱۰|10|۱۵|15|۲۰|20|۵|5|\d+\s+تا|"
    r"مراکز|کلینیک های|وکلای|پزشکان|مزون های)"
)

NOISE_HEADING_RE = re.compile(
    r"(سوالات متداول|پرسش|جمع بندی|نتیجه گیری|نظرات|دیدگاه|مقالات مرتبط|"
    r"تماس با ما|درباره ما|قوانین|حریم خصوصی|منابع|فهرست مطالب|"
    r"چرا|چگونه|ویژگی|هزینه|تعرفه|مدارک لازم|نکات مهم|راهنما|"
    r"دسته بندی|فیلتر|مرتب سازی|جستجو|ثبت نام|ورود|اپلیکیشن)"
)

NUMBER_PREFIX_RE = re.compile(r"^[\d۰-۹]+[\.\-\)\s:–—]+")


def is_list_or_directory_page(title: str, url: str, query: str, city: str) -> bool:
    dom = clean_domain(url)
    if any(dom == d or dom.endswith("." + d) for d in KNOWN_DIRECTORY_DOMAINS):
        return True
    t_norm = normalize_persian(title).lower()
    q_norm = normalize_persian(query).lower()
    c_norm = normalize_persian(city).lower()
    if LISTICLE_TITLE_RE.search(t_norm):
        return True
    # Title is basically just "query city" (generic SEO page title)
    stripped = t_norm.replace(q_norm, "").replace(c_norm, "").replace("در", "").replace("شهر", "").strip(" -|–—،:")
    if len(stripped) <= 6 and q_norm in t_norm:
        return True
    return False


def _clean_biz_name(raw: str) -> str:
    n = normalize_persian(raw or "")
    n = NUMBER_PREFIX_RE.sub("", n).strip(" -|–—:،.()[]")
    # Remove trailing SEO fluff
    n = re.split(r"\s[-|–—]\s", n)[0].strip()
    return n[:100]


def _is_valid_biz_name(name: str, query: str, city: str) -> bool:
    if not name or len(name) < 3 or len(name) > 95:
        return False
    if NOISE_HEADING_RE.search(name):
        return False
    low = normalize_persian(name).lower()
    q_low = normalize_persian(query).lower()
    c_low = normalize_persian(city).lower()
    # Reject headings that are literally just the query/city or "بهترین ..."
    if low in {q_low, c_low, f"{q_low} {c_low}", f"{q_low} در {c_low}"}:
        return False
    if low.startswith(("بهترین ", "برترین ", "لیست ", "معرفی ", "اسامی ", "چطور ", "چرا ")):
        return False
    # Must contain at least some letters
    if not re.search(r"[آ-یa-zA-Z]{2,}", name):
        return False
    return True


def _extract_from_json_obj(
    obj: Any,
    city: str,
    query: str,
    source_id: str,
    source_label: str,
    page_url: str,
    out: list[dict[str, Any]],
    depth: int = 0,
) -> None:
    if depth > 7 or len(out) >= 60:
        return
    if isinstance(obj, list):
        for item in obj[:80]:
            _extract_from_json_obj(item, city, query, source_id, source_label, page_url, out, depth + 1)
        return
    if not isinstance(obj, dict):
        return

    # Check if this dict looks like a real local business / person item
    raw_name = obj.get("name") or obj.get("title") or obj.get("full_name") or obj.get("displayName")
    raw_type = str(obj.get("@type") or "").lower()
    has_contact_hint = any(
        k in obj
        for k in (
            "telephone",
            "phone",
            "phoneNumber",
            "phone_number",
            "mobile",
            "address",
            "full_address",
            "location",
            "geo",
            "latitude",
            "lat",
        )
    )
    is_schema_biz = any(
        t in raw_type
        for t in ("localbusiness", "attorney", "legalservice", "physician", "dentist", "person", "restaurant", "store", "organization", "medicalclinic")
    )

    if isinstance(raw_name, str) and (is_schema_biz or has_contact_hint):
        name = _clean_biz_name(raw_name)
        if _is_valid_biz_name(name, query, city):
            phone_parts = []
            for pk in ("telephone", "phone", "phoneNumber", "phone_number", "mobile", "phones"):
                pv = obj.get(pk)
                if isinstance(pv, str):
                    phone_parts.append(pv)
                elif isinstance(pv, list):
                    phone_parts.extend([str(x) for x in pv])

            addr = ""
            av = obj.get("address") or obj.get("full_address")
            if isinstance(av, str):
                addr = av
            elif isinstance(av, dict):
                addr = "، ".join(
                    [
                        str(av.get(k) or "")
                        for k in ("streetAddress", "addressLocality", "addressRegion")
                        if av.get(k)
                    ]
                )

            lat = obj.get("lat") or obj.get("latitude")
            lng = obj.get("lng") or obj.get("lon") or obj.get("longitude")
            geo = obj.get("geo") or obj.get("location")
            if isinstance(geo, dict):
                lat = lat or geo.get("latitude") or geo.get("lat")
                lng = lng or geo.get("longitude") or geo.get("lng") or geo.get("lon")

            try:
                lat_f = float(lat) if lat is not None else None
                lng_f = float(lng) if lng is not None else None
            except Exception:
                lat_f, lng_f = None, None

            urls: list[str] = []
            for uk in ("url", "website", "sameAs", "link", "instagram"):
                uv = obj.get(uk)
                if isinstance(uv, str) and uv.startswith("http"):
                    if uk in ("sameAs", "instagram") or clean_domain(uv) != clean_domain(page_url):
                        urls.append(uv)
                elif isinstance(uv, list):
                    urls.extend(
                        [
                            str(x)
                            for x in uv
                            if isinstance(x, str)
                            and x.startswith("http")
                            and (uk in ("sameAs", "instagram") or clean_domain(x) != clean_domain(page_url))
                        ]
                    )

            desc = str(obj.get("description") or obj.get("specialty") or obj.get("about") or "")
            blob = f"{' '.join(phone_parts)} {addr} {desc}"
            extracted = extract_contacts(blob, city=city, urls=urls)

            # Avoid adding empty generic navigation objects without phone/address/geo
            if extracted["mobiles"] or extracted["landlines"] or addr or (lat_f and lng_f):
                item_url = urls[0] if urls else page_url
                out.append(
                    {
                        "name": name,
                        "category": query,
                        "city": normalize_persian(city),
                        "mobiles": extracted["mobiles"],
                        "landlines": extracted["landlines"],
                        "valid_city_landline": extracted["valid_city_landline"],
                        "emails": extracted["emails"],
                        "address": normalize_persian(addr)[:220],
                        "lat": lat_f,
                        "lng": lng_f,
                        "website": extracted["website"],
                        "website_alive": None,
                        "instagram": extracted["instagram"],
                        "telegram": extracted["telegram"],
                        "whatsapp": extracted["whatsapp"],
                        "eitaa": extracted["eitaa"],
                        "rubika": extracted["rubika"],
                        "bale": extracted["bale"],
                        "linkedin": extracted["linkedin"],
                        "description": normalize_persian(desc)[:350],
                        "sources": [source_id],
                        "source_urls": [{"source": source_id, "label": source_label, "url": item_url}],
                        "primary_source": source_id,
                        "needs_login_for_contact": False,
                    }
                )

    for v in obj.values():
        if isinstance(v, (dict, list)):
            _extract_from_json_obj(v, city, query, source_id, source_label, page_url, out, depth + 1)


def _extract_from_html_sections(
    soup: BeautifulSoup,
    city: str,
    query: str,
    source_id: str,
    source_label: str,
    page_url: str,
) -> list[dict[str, Any]]:
    """Split article/listicle HTML by h2/h3/h4 headings and parse each business block separately."""
    results: list[dict[str, Any]] = []
    seen_names: set[str] = set()

    for heading in soup.find_all(["h2", "h3", "h4"]):
        raw_name = heading.get_text(" ", strip=True)
        name = _clean_biz_name(raw_name)
        if not _is_valid_biz_name(name, query, city):
            continue
        low_key = name.lower()
        if low_key in seen_names:
            continue

        # Collect sibling content until the next heading of same/higher level
        texts: list[str] = []
        urls: list[str] = []
        for sib in heading.find_all_next():
            if sib.name in ("h2", "h3", "h4") and sib is not heading:
                # Stop at next item heading if it looks like a new heading section
                break
            if sib.name in ("p", "li", "div", "span", "address") and not sib.find(["p", "div", "ul"]):
                t = sib.get_text(" ", strip=True)
                if t and len(t) > 2:
                    texts.append(t)
            if sib.name == "a" and sib.get("href"):
                href = str(sib["href"])
                if href.startswith(("http://", "https://", "tel:")):
                    if clean_domain(href) != clean_domain(page_url):
                        urls.append(href)
            if len(" ".join(texts)) > 1200:
                break

        # Also check parent card container if sibling walk found nothing (common in CSS Grid cards)
        if len(" ".join(texts)) < 25 and heading.parent:
            card = heading.parent
            if card.name in ("div", "article", "li", "section"):
                card_text = card.get_text(" ", strip=True)[:1200]
                if len(card_text) < 2500:
                    texts.append(card_text)
                    for a in card.select("a[href]")[:20]:
                        href = str(a.get("href", ""))
                        if href.startswith(("http://", "https://", "tel:")):
                            if clean_domain(href) != clean_domain(page_url):
                                urls.append(href)

        block_text = " ".join(texts)
        if not block_text:
            continue
        extracted = extract_contacts(block_text, city=city, urls=urls)
        addr = extract_address_snippet(block_text, city=city)

        # Keep the item only if it has real contact info, address, or looks like a numbered/explicit business card
        has_signal = bool(
            extracted["mobiles"]
            or extracted["landlines"]
            or addr
            or extracted["instagram"]
            or extracted["website"]
            or NUMBER_PREFIX_RE.match(raw_name.strip())
        )
        if not has_signal:
            continue

        seen_names.add(low_key)
        item_url = next((u for u in urls if u.startswith("http")), page_url)
        results.append(
            {
                "name": name,
                "category": query,
                "city": normalize_persian(city),
                "mobiles": extracted["mobiles"],
                "landlines": extracted["landlines"],
                "valid_city_landline": extracted["valid_city_landline"],
                "emails": extracted["emails"],
                "address": normalize_persian(addr)[:220],
                "lat": None,
                "lng": None,
                "website": extracted["website"],
                "website_alive": None,
                "instagram": extracted["instagram"],
                "telegram": extracted["telegram"],
                "whatsapp": extracted["whatsapp"],
                "eitaa": extracted["eitaa"],
                "rubika": extracted["rubika"],
                "bale": extracted["bale"],
                "linkedin": extracted["linkedin"],
                "description": normalize_persian(block_text)[:320],
                "sources": [source_id],
                "source_urls": [{"source": source_id, "label": source_label, "url": item_url}],
                "primary_source": source_id,
                "needs_login_for_contact": False,
            }
        )
        if len(results) >= 40:
            break

    return results


def parse_businesses_from_html(
    html: str,
    *,
    page_url: str,
    city: str,
    query: str,
    source_id: str,
    source_label: str,
) -> list[dict[str, Any]]:
    """Extract individual business leads from a directory/listicle HTML page."""
    if not html:
        return []
    soup = BeautifulSoup(html[:600_000], "lxml")
    extracted: list[dict[str, Any]] = []

    # 1. JSON-LD structured data
    for script in soup.select('script[type="application/ld+json"]'):
        raw = script.string or script.get_text()
        if not raw:
            continue
        try:
            data = json.loads(raw)
            _extract_from_json_obj(data, city, query, source_id, source_label, page_url, extracted)
        except Exception:
            continue

    # 2. __NEXT_DATA__ (Next.js Iranian directories like behtarino, drdr, etc.)
    if len(extracted) < 3:
        nd = soup.select_one("script#__NEXT_DATA__")
        if nd and (nd.string or nd.get_text()):
            try:
                data = json.loads(nd.string or nd.get_text())
                _extract_from_json_obj(data, city, query, source_id, source_label, page_url, extracted)
            except Exception:
                pass

    # 3. HTML Heading / Card block parser (listicle articles, blogs, directories)
    if len(extracted) < 3:
        html_items = _extract_from_html_sections(soup, city, query, source_id, source_label, page_url)
        extracted.extend(html_items)

    # Deduplicate by normalized name inside this single page
    uniq: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in extracted:
        k = normalize_persian(item.get("name", "")).lower()
        if k and k not in seen:
            seen.add(k)
            uniq.append(item)
    return uniq
