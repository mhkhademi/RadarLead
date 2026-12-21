"""Excel / CSV lead importer using the same Persian normalization, dedup & scoring pipeline."""
from __future__ import annotations

import csv
import io
from typing import Any

from openpyxl import load_workbook

from .dedup import deduplicate_and_score
from .extractor import extract_contacts
from .normalize import normalize_persian

# Column header aliases (Persian & English)
_COL_ALIASES: dict[str, tuple[str, ...]] = {
    "name": ("name", "title", "نام", "نام کسب‌وکار", "نام کسب و کار", "کسب‌وکار", "عنوان", "شرکت"),
    "mobiles": ("mobile", "mobiles", "موبایل", "موبایل‌ها", "شماره موبایل", "همراه"),
    "landlines": ("phone", "phones", "landline", "landlines", "tel", "تلفن", "تلفن ثابت", "تلفن‌های ثابت", "شماره تماس"),
    "address": ("address", "آدرس", "نشانی"),
    "website": ("website", "site", "url", "وب‌سایت", "وبسایت", "سایت"),
    "instagram": ("instagram", "ig", "اینستاگرام", "اینستا"),
    "telegram": ("telegram", "تلگرام"),
    "emails": ("email", "emails", "ایمیل"),
    "city": ("city", "شهر"),
    "notes": ("note", "notes", "یادداشت", "توضیحات"),
}


def _map_headers(headers: list[str]) -> dict[str, int]:
    mapping: dict[str, int] = {}
    norm_headers = [normalize_persian(str(h or "")).lower().strip() for h in headers]
    for field, aliases in _COL_ALIASES.items():
        for idx, nh in enumerate(norm_headers):
            if any(nh == normalize_persian(a).lower() or normalize_persian(a).lower() in nh for a in aliases):
                if field not in mapping:
                    mapping[field] = idx
                    break
    return mapping


def _parse_raw_rows(filename: str, raw_bytes: bytes) -> list[dict[str, str]]:
    fname = (filename or "").lower()
    matrix: list[list[str]] = []

    if fname.endswith((".xlsx", ".xlsm")):
        wb = load_workbook(io.BytesIO(raw_bytes), read_only=True, data_only=True)
        ws = wb.active
        for row in ws.iter_rows(values_only=True):
            matrix.append([str(c).strip() if c is not None else "" for c in row])
        wb.close()
    else:
        text = raw_bytes.decode("utf-8-sig", errors="replace")
        reader = csv.reader(io.StringIO(text))
        for row in reader:
            matrix.append([str(c).strip() for c in row])

    # Drop completely empty rows
    matrix = [r for r in matrix if any(cell for cell in r)]
    if len(matrix) < 2:
        return []

    col_map = _map_headers(matrix[0])
    if "name" not in col_map:
        # Fallback: assume column 0 is name
        col_map["name"] = 0

    out: list[dict[str, str]] = []
    for row in matrix[1:2001]:
        item: dict[str, str] = {}
        for field, idx in col_map.items():
            if idx < len(row):
                item[field] = row[idx]
        if item.get("name"):
            out.append(item)
    return out


def import_leads_from_file(
    *,
    filename: str,
    raw_bytes: bytes,
    default_city: str,
    category: str,
) -> tuple[int, list[dict[str, Any]]]:
    parsed = _parse_raw_rows(filename, raw_bytes)
    if not parsed:
        return 0, []

    raw_leads: list[dict[str, Any]] = []
    for r in parsed:
        city = normalize_persian(r.get("city") or default_city or "نامشخص")
        blob = " ".join(
            [
                r.get("mobiles", ""),
                r.get("landlines", ""),
                r.get("emails", ""),
                r.get("instagram", ""),
                r.get("telegram", ""),
                r.get("notes", ""),
            ]
        )
        urls = [u for u in (r.get("website", ""), r.get("instagram", ""), r.get("telegram", "")) if u.startswith("http")]
        extracted = extract_contacts(blob, city=city, urls=urls)
        raw_leads.append(
            {
                "name": normalize_persian(r.get("name", ""))[:120],
                "category": normalize_persian(category or "فایل ورودی"),
                "city": city,
                "mobiles": extracted["mobiles"],
                "landlines": extracted["landlines"],
                "valid_city_landline": extracted["valid_city_landline"],
                "emails": extracted["emails"],
                "address": normalize_persian(r.get("address", ""))[:220],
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
                "description": normalize_persian(r.get("notes", ""))[:350],
                "sources": ["imported"],
                "source_urls": [],
                "primary_source": "imported",
                "needs_login_for_contact": False,
                "notes": normalize_persian(r.get("notes", ""))[:500],
            }
        )

    merged = deduplicate_and_score(raw_leads, city=default_city or "نامشخص")
    return len(raw_leads), merged
