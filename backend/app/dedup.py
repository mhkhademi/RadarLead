"""Lead scoring (0-100) and smart fuzzy deduplication / merging."""
from __future__ import annotations

import hashlib
import math
import re
import uuid
from typing import Any

from rapidfuzz import fuzz

from .normalize import clean_domain, normalize_name_for_match, normalize_persian

_GARBAGE_TITLE_RE = re.compile(
    r"(بهترین|برترین|لیست\s|فهرست\s|اسامی\s|معرفی\s|راهنمای\s|بانک اطلاعات|"
    r"جستجوی\s|صفحه جستجو|بیشتر در چه|فعالیت می\s?کند|فعالیت می\s*$|\?$|؟$|"
    r"تقدیم به|انجمن\s|تا از\s|^\d+\s+تا|^\d+\s+بهترین|^[۰-۹]+\s+بهترین|"
    r"نماد تجارت الکترونیک|اینماد|وب\s?سایت\s?های مرتبط|خدمات کاربردی|لینک\s?های مفید|"
    r"دسترسی سریع|منوی اصلی|تماس با ما|درباره ما|سیاست حریم خصوصی|"
    r"\bspan\b|\bdiv\b|\bclass=|\bi\s+span\b|"
    r"شماره تماس و آدرس|آدرس و شماره|مراکز برتر|کلینیک های برتر|"
    r"سوالات متداول|استخدام|آزمون|مقاله|دانلود|ویکی‌پدیا|ویکی پدیا)",
    re.I,
)

_CLEAN_SUFFIX_RE = re.compile(
    r"\s*(?:[:|–—»]\s*(?:خانه|صفحه اصلی|وبسایت رسمی|تماس با ما|درباره ما)|\+\s*شماره.*|\+\s*آدرس.*)$"
)


def _clean_display_name(raw: str, city: str = "", query: str = "") -> str:
    n = normalize_persian(raw or "").strip()
    n = re.sub(r"\.{2,}$", "", n).strip()
    # Strip SEO prefix like "<query> <city>- <Business Name>"
    if city and query:
        c = re.escape(normalize_persian(city))
        q = re.escape(normalize_persian(query))
        n = re.sub(rf"^{q}\s+{c}\s*[-–—:|]\s*", "", n, flags=re.I).strip()
    if city:
        c = re.escape(normalize_persian(city))
        n = re.sub(rf"^(?:وکیل|دکتر|دندانپزشک|مزون|املاک|کافه|رستوران)\s+{c}\s*[-–—:|]\s*", "", n).strip()
    n = _CLEAN_SUFFIX_RE.sub("", n).strip()
    n = re.sub(r"\s*[-–—:|+]\s*$", "", n).strip()
    n = re.sub(r"^[\d۰-۹]+[\.\-\)\s:–—]+", "", n).strip()
    return n[:120]


def _is_garbage_lead(name: str, city: str, query: str = "") -> bool:
    if not name or len(name) < 3:
        return True
    if _GARBAGE_TITLE_RE.search(name):
        return True
    low = normalize_persian(name).lower()
    # Drop association/guild homepages masquerading as a single lead (unless user searched for it)
    q_low = normalize_persian(query).lower() if query else ""
    if "اتحادیه" not in q_low and low.startswith("اتحادیه "):
        return True
    if "کانون" not in q_low and "سازمان" not in q_low:
        if any(
            bad in low
            for bad in (
                "کانون وکلای دادگستری",
                "مرکز وکلای قوه قضائیه",
                "سازمان نظام پزشکی",
                "اتاق اصناف",
            )
        ):
            return True
    # Drop literal "<query> <city>" or "<city>" titles for ANY profession
    c_low = normalize_persian(city).lower() if city else ""
    stripped = low
    if c_low:
        stripped = stripped.replace(c_low, "").strip(" -،:|/()")
    if not stripped or stripped in {"در", "شهر", "استان"}:
        return True
    if q_low and stripped.replace(q_low, "").strip(" -،:|/()") in {"", "در", "شهر", "استان"}:
        return True
    if stripped in {
        "وکیل",
        "وکالت",
        "دکتر",
        "پزشک",
        "دندانپزشک",
        "مزون",
        "املاک",
        "رستوران",
        "کافه",
        "تعمیرگاه",
        "آرایشگاه",
        "سالن زیبایی",
    }:
        return True
    return False


def compute_score(lead: dict[str, Any]) -> int:
    score = 0
    mobiles = lead.get("mobiles") or []
    landlines = lead.get("landlines") or []
    emails = lead.get("emails") or []
    sources = lead.get("sources") or []

    if mobiles:
        score += 28
    if landlines:
        score += 14
        if lead.get("valid_city_landline"):
            score += 4
    if lead.get("address"):
        score += 12
    if lead.get("lat") is not None and lead.get("lng") is not None:
        score += 8
    if lead.get("website"):
        score += 10
        if lead.get("website_alive") is True:
            score += 4
    if lead.get("instagram"):
        score += 8
    if any(lead.get(k) for k in ("telegram", "whatsapp", "eitaa", "rubika", "bale", "linkedin")):
        score += 5
    if emails:
        score += 4
    # Multi-source confirmation bonus
    if len(sources) >= 2:
        score += min(12, (len(sources) - 1) * 6)
    return min(100, score)


def make_fingerprint(lead: dict[str, Any]) -> str:
    mobiles = sorted(lead.get("mobiles") or [])
    if mobiles:
        key = f"m:{mobiles[0]}"
    else:
        dom = clean_domain(lead.get("website", ""))
        if dom:
            key = f"w:{dom}"
        else:
            landlines = sorted(lead.get("landlines") or [])
            if landlines:
                key = f"l:{landlines[0]}"
            else:
                nn = normalize_name_for_match(lead.get("name", ""), lead.get("city", ""))
                key = f"n:{normalize_persian(lead.get('city', ''))}:{nn}"
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:16]


def _haversine_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _are_same_business(a: dict[str, Any], b: dict[str, Any]) -> tuple[bool, float]:
    # 1. Exact shared mobile number
    if set(a.get("mobiles") or []) & set(b.get("mobiles") or []):
        return True, 0.99

    # 2. Exact shared website domain
    da, db = clean_domain(a.get("website", "")), clean_domain(b.get("website", ""))
    if da and db and da == db:
        return True, 0.96

    # 3. Exact shared Instagram handle
    ia = (a.get("instagram") or "").rstrip("/").lower()
    ib = (b.get("instagram") or "").rstrip("/").lower()
    if ia and ib and ia == ib:
        return True, 0.95

    # 4. Exact shared landline + mild name similarity
    na = a.get("normalized_name") or normalize_name_for_match(a.get("name", ""), a.get("city", ""))
    nb = b.get("normalized_name") or normalize_name_for_match(b.get("name", ""), b.get("city", ""))
    sim = fuzz.token_set_ratio(na, nb) if (na and nb) else 0

    if set(a.get("landlines") or []) & set(b.get("landlines") or []):
        if sim >= 55 or not na or not nb:
            return True, 0.92

    # 5. Geographic proximity + strong name similarity
    if (
        a.get("lat") is not None
        and a.get("lng") is not None
        and b.get("lat") is not None
        and b.get("lng") is not None
    ):
        dist = _haversine_m(a["lat"], a["lng"], b["lat"], b["lng"])
        if dist <= 180 and sim >= 72:
            return True, 0.9

    # 6. Very strong name similarity in the same city
    if na and nb and len(na) >= 4 and len(nb) >= 4:
        ratio = fuzz.ratio(na, nb)
        if ratio >= 90:
            return True, 0.85

    return False, 0.0


def _merge_two(target: dict[str, Any], incoming: dict[str, Any], match_conf: float) -> None:
    # Keep cleaner/longer name if target name looks generic
    if len(incoming.get("name", "")) > len(target.get("name", "")) and len(incoming.get("name", "")) <= 70:
        if not target.get("name") or len(target.get("name", "")) < 5:
            target["name"] = incoming["name"]

    for list_field in ("mobiles", "landlines", "emails", "sources", "signals"):
        merged = list(dict.fromkeys([*(target.get(list_field) or []), *(incoming.get(list_field) or [])]))
        target[list_field] = merged

    # Merge source_urls uniquely by url
    seen_urls = {u.get("url") for u in (target.get("source_urls") or []) if isinstance(u, dict)}
    merged_urls = list(target.get("source_urls") or [])
    for item in incoming.get("source_urls") or []:
        if isinstance(item, dict) and item.get("url") and item["url"] not in seen_urls:
            merged_urls.append(item)
            seen_urls.add(item["url"])
    target["source_urls"] = merged_urls

    # Fill missing scalar fields preferring richer values
    for scalar in ("category", "website", "instagram", "telegram", "whatsapp", "eitaa", "rubika", "bale", "linkedin"):
        if not target.get(scalar) and incoming.get(scalar):
            target[scalar] = incoming[scalar]

    if len(incoming.get("address", "")) > len(target.get("address", "")):
        target["address"] = incoming["address"]
    if len(incoming.get("description", "")) > len(target.get("description", "")):
        target["description"] = incoming["description"][:400]

    if (target.get("lat") is None or target.get("lng") is None) and (
        incoming.get("lat") is not None and incoming.get("lng") is not None
    ):
        target["lat"] = incoming["lat"]
        target["lng"] = incoming["lng"]

    target["valid_city_landline"] = bool(target.get("valid_city_landline") or incoming.get("valid_city_landline"))
    # Only keep needs_login_for_contact True if we still have NO phone at all
    if target.get("mobiles") or target.get("landlines"):
        target["needs_login_for_contact"] = False
    else:
        target["needs_login_for_contact"] = bool(
            target.get("needs_login_for_contact") or incoming.get("needs_login_for_contact")
        )

    target["confidence"] = round(max(float(target.get("confidence", 0.7)), match_conf), 2)


def deduplicate_and_score(raw_leads: list[dict[str, Any]], city: str, query: str = "") -> list[dict[str, Any]]:
    merged: list[dict[str, Any]] = []

    for item in raw_leads:
        item_city = normalize_persian(item.get("city") or city)
        name = _clean_display_name(item.get("name") or "", city=item_city, query=query)
        if _is_garbage_lead(name, item_city, query=query):
            continue

        candidate = dict(item)
        candidate["name"] = name
        candidate["city"] = item_city
        candidate["normalized_name"] = normalize_name_for_match(candidate["name"], candidate["city"])
        candidate.setdefault("sources", [candidate.get("primary_source", "web")])
        candidate.setdefault("source_urls", [])
        candidate.setdefault("confidence", 0.75)

        matched_idx = None
        best_conf = 0.0
        for idx, existing in enumerate(merged):
            same, conf = _are_same_business(existing, candidate)
            if same and conf > best_conf:
                matched_idx = idx
                best_conf = conf

        if matched_idx is not None:
            _merge_two(merged[matched_idx], candidate, best_conf)
        else:
            candidate["id"] = str(uuid.uuid4())
            merged.append(candidate)

    for lead in merged:
        lead["fingerprint"] = make_fingerprint(lead)
        lead["score"] = compute_score(lead)

    merged.sort(key=lambda x: (x["score"], len(x.get("sources") or []), len(x.get("mobiles") or [])), reverse=True)
    return merged
