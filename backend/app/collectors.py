"""Async multi-source collectors for Radar Lead.

All collectors respect timeouts and rate limits, and report clear status messages
(including auth/CAPTCHA limitations) without attempting to bypass access controls.
"""
from __future__ import annotations

import asyncio
import re
from typing import Any
from urllib.parse import parse_qs, quote_plus, unquote, urlparse

import httpx
from bs4 import BeautifulSoup

from .extractor import extract_address_snippet, extract_contacts
from .list_parser import is_list_or_directory_page, parse_businesses_from_html
from .normalize import clean_domain, normalize_persian
from .security import is_safe_public_url
from .vertical_registry import GENERAL_DIRECTORIES, match_osm_tags

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

COMMON_HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept-Language": "fa-IR,fa;q=0.9,en-US;q=0.7,en;q=0.5",
}


def _make_lead(
    *,
    name: str,
    city: str,
    source_id: str,
    source_label: str,
    url: str = "",
    address: str = "",
    category: str = "",
    description: str = "",
    lat: float | None = None,
    lng: float | None = None,
    extra_urls: list[str] | None = None,
    needs_login_for_contact: bool = False,
) -> dict[str, Any]:
    # IMPORTANT: NEVER pass the source/directory listing `url` as a candidate `website`!
    # The source page (e.g. vakilto.com, behtarino.com, drdr.ir, blog...) belongs ONLY in `source_urls`.
    # Only explicit business URLs (`extra_urls`, e.g. from OSM/Google Maps website field) count as `website`.
    extracted = extract_contacts(f"{name} {address} {description}", city=city, urls=extra_urls or [])
    if not address and description:
        address = extract_address_snippet(description, city=city)
    return {
        "name": normalize_persian(name)[:120],
        "category": normalize_persian(category)[:60],
        "city": normalize_persian(city),
        "mobiles": extracted["mobiles"],
        "landlines": extracted["landlines"],
        "valid_city_landline": extracted["valid_city_landline"],
        "emails": extracted["emails"],
        "address": normalize_persian(address)[:220],
        "lat": lat,
        "lng": lng,
        "website": extracted["website"],
        "website_alive": None,
        "instagram": extracted["instagram"],
        "telegram": extracted["telegram"],
        "whatsapp": extracted["whatsapp"],
        "eitaa": extracted["eitaa"],
        "rubika": extracted["rubika"],
        "bale": extracted["bale"],
        "linkedin": extracted["linkedin"],
        "description": normalize_persian(description)[:380],
        "sources": [source_id],
        "source_urls": [{"source": source_id, "label": source_label, "url": url}] if url else [],
        "primary_source": source_id,
        "needs_login_for_contact": needs_login_for_contact and not (extracted["mobiles"] or extracted["landlines"]),
    }


_CITY_BBOX_CACHE: dict[str, tuple[float, float, float, float]] = {}

OVERPASS_MIRRORS = (
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
)


async def _web_search_items(
    client: httpx.AsyncClient,
    query: str,
    settings: dict[str, Any],
    limit: int = 12,
) -> tuple[list[dict[str, str]], str]:
    """Search via Serper (with 24h SQLite cache & retry) -> Google CSE -> DuckDuckGo HTML fallback."""
    import hashlib
    from .database import get_cache, set_cache

    serper_key = (settings.get("serper_api_key") or "").strip()
    if serper_key:
        ck = "serper:" + hashlib.sha1(f"{query.strip().lower()}|{limit}".encode("utf-8")).hexdigest()[:24]
        cached = get_cache(ck, ttl_sec=86400)
        if isinstance(cached, list):
            return cached, "serper_cache"
        for attempt in range(2):
            try:
                r = await client.post(
                    "https://google.serper.dev/search",
                    headers={"X-API-KEY": serper_key, "Content-Type": "application/json"},
                    json={"q": query, "gl": "ir", "hl": "fa", "num": min(limit, 20)},
                    timeout=18.0,
                )
                if r.status_code == 200:
                    data = r.json()
                    out = []
                    for item in data.get("organic") or []:
                        out.append(
                            {
                                "title": item.get("title", ""),
                                "url": item.get("link", ""),
                                "snippet": item.get("snippet", ""),
                            }
                        )
                    for item in data.get("places") or []:
                        out.append(
                            {
                                "title": item.get("title", ""),
                                "url": item.get("website") or "",
                                "snippet": f"{item.get('address', '')} {item.get('phoneNumber', '')}",
                                "lat": item.get("latitude"),
                                "lng": item.get("longitude"),
                                "address": item.get("address", ""),
                                "is_place": True,
                            }
                        )
                    if out:
                        set_cache(ck, out)
                    return out, "serper"
                if r.status_code in (429, 500, 502, 503, 504) and attempt == 0:
                    await asyncio.sleep(1.0)
                    continue
                break
            except Exception:
                if attempt == 0:
                    await asyncio.sleep(0.8)
                    continue
        # Do NOT fall back to DuckDuckGo 202 when user explicitly has a Serper key
        return [], "serper_temp_error"

    cse_key = (settings.get("google_cse_api_key") or "").strip()
    cse_cx = (settings.get("google_cse_cx") or "").strip()
    if cse_key and cse_cx:
        try:
            r = await client.get(
                "https://www.googleapis.com/customsearch/v1",
                params={"key": cse_key, "cx": cse_cx, "q": query, "num": min(limit, 10), "hl": "fa"},
            )
            if r.status_code == 200:
                data = r.json()
                out = [
                    {
                        "title": item.get("title", ""),
                        "url": item.get("link", ""),
                        "snippet": item.get("snippet", ""),
                    }
                    for item in (data.get("items") or [])
                ]
                return out, "google_cse"
        except Exception:
            pass

    # Fallback: DuckDuckGo HTML (no API key needed)
    try:
        r = await client.get(
            f"https://html.duckduckgo.com/html/?q={quote_plus(query)}",
            headers=COMMON_HEADERS,
            follow_redirects=True,
        )
        if r.status_code == 200 and "captcha" not in r.text.lower():
            soup = BeautifulSoup(r.text, "lxml")
            out: list[dict[str, str]] = []
            for res in soup.select(".result")[:limit]:
                a = res.select_one(".result__a")
                sn = res.select_one(".result__snippet")
                if not a:
                    continue
                href = a.get("href", "")
                if "uddg=" in href:
                    qs = parse_qs(urlparse(href).query)
                    if "uddg" in qs:
                        href = unquote(qs["uddg"][0])
                out.append(
                    {
                        "title": a.get_text(" ", strip=True),
                        "url": href,
                        "snippet": sn.get_text(" ", strip=True) if sn else "",
                    }
                )
            return out, "ddg_html"
        return [], "blocked_or_captcha"
    except Exception:
        return [], "network_error"


def _is_negative_result(title: str, snippet: str, negatives: list[str]) -> bool:
    blob = normalize_persian(f"{title} {snippet}").lower()
    for neg in negatives:
        n = normalize_persian(neg).lower()
        if n and len(n) >= 3 and n in blob:
            return True
    return False


async def collect_maps_osm(
    client: httpx.AsyncClient,
    query: str,
    city: str,
    settings: dict[str, Any],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Collect local businesses from OpenStreetMap Nominatim + Overpass (free, no key)."""
    leads: list[dict[str, Any]] = []
    limit = int(settings.get("max_results_per_source", 35))
    osm_headers = {"User-Agent": "RadarLeadLocalDiscovery/1.0"}
    try:
        # 1. Geocode city bounding box (cached in memory)
        city_key = normalize_persian(city).lower()
        bbox = _CITY_BBOX_CACHE.get(city_key)
        if not bbox:
            geo_r = await client.get(
                "https://nominatim.openstreetmap.org/search",
                params={"q": f"{city}, ایران", "format": "json", "limit": 1, "accept-language": "fa"},
                headers=osm_headers,
                timeout=12.0,
            )
            if geo_r.status_code == 200:
                geo_data = geo_r.json()
                if geo_data:
                    bb = geo_data[0].get("boundingbox")
                    if bb and len(bb) == 4:
                        bbox = (float(bb[0]), float(bb[2]), float(bb[1]), float(bb[3]))
                        _CITY_BBOX_CACHE[city_key] = bbox

        tags = match_osm_tags(query)
        if bbox:
            south, west, north, east = bbox
            clauses_list = [
                f'node[{t}]({south},{west},{north},{east});\nway[{t}]({south},{west},{north},{east});'
                for t in tags[:3]
            ]
            q_safe = normalize_persian(query).replace('"', "").replace("\\", "").strip()
            if len(q_safe) >= 2:
                clauses_list.append(
                    f'node["name"~"{q_safe}",i]({south},{west},{north},{east});\nway["name"~"{q_safe}",i]({south},{west},{north},{east});'
                )
            clauses = "\n".join(clauses_list)
            overpass_q = f"[out:json][timeout:18];({clauses});out center {limit};"
            elements = []
            for mirror_url in OVERPASS_MIRRORS:
                try:
                    cand_r = await client.post(
                        mirror_url,
                        data={"data": overpass_q},
                        headers=osm_headers,
                        timeout=16.0,
                    )
                    if cand_r.status_code == 200 and cand_r.text.strip().startswith("{"):
                        elements = cand_r.json().get("elements") or []
                        break
                except Exception:
                    continue
            if elements:
                for el in elements[:limit]:
                    tmap = el.get("tags") or {}
                    name = tmap.get("name:fa") or tmap.get("name") or ""
                    if not name:
                        continue
                    lat = el.get("lat") or (el.get("center") or {}).get("lat")
                    lng = el.get("lon") or (el.get("center") or {}).get("lon")
                    phone = tmap.get("phone") or tmap.get("contact:phone") or tmap.get("mobile") or ""
                    website = tmap.get("website") or tmap.get("contact:website") or ""
                    ig = tmap.get("contact:instagram") or ""
                    addr_parts = [
                        tmap.get("addr:street", ""),
                        tmap.get("addr:neighbourhood", ""),
                        tmap.get("addr:housenumber", ""),
                        tmap.get("addr:full", ""),
                    ]
                    address = "، ".join([p for p in addr_parts if p])
                    osm_url = f"https://www.openstreetmap.org/{el.get('type', 'node')}/{el.get('id')}"
                    leads.append(
                        _make_lead(
                            name=name,
                            city=city,
                            source_id="maps_osm",
                            source_label="نقشه OpenStreetMap",
                            url=osm_url,
                            address=address,
                            category=query,
                            description=f"{phone} {website} {ig} {tmap.get('opening_hours', '')}",
                            lat=float(lat) if lat is not None else None,
                            lng=float(lng) if lng is not None else None,
                            extra_urls=[u for u in [website, f"https://instagram.com/{ig}" if ig and "http" not in ig else ig] if u],
                        )
                    )

        # 2. Direct Nominatim keyword search fallback / complement
        if len(leads) < 5:
            nom_r = await client.get(
                "https://nominatim.openstreetmap.org/search",
                params={"q": f"{query} {city}", "format": "json", "limit": 15, "accept-language": "fa", "addressdetails": 1},
                headers=osm_headers,
            )
            if nom_r.status_code == 200:
                for item in nom_r.json():
                    dn = item.get("display_name", "")
                    name = item.get("name") or dn.split("،")[0].split(",")[0]
                    if not name or name.strip() == city.strip():
                        continue
                    leads.append(
                        _make_lead(
                            name=name,
                            city=city,
                            source_id="maps_osm",
                            source_label="نقشه OpenStreetMap",
                            url=f"https://www.openstreetmap.org/?mlat={item.get('lat')}&mlon={item.get('lon')}",
                            address=dn,
                            category=query,
                            lat=float(item["lat"]) if item.get("lat") else None,
                            lng=float(item["lon"]) if item.get("lon") else None,
                        )
                    )

        return leads, {"status": "done", "count": len(leads), "note": "نقشه رایگان OpenStreetMap"}
    except Exception as exc:
        return leads, {"status": "error", "count": len(leads), "note": f"خطا در اتصال به نقشه OSM: {str(exc)[:80]}"}


async def collect_maps_neshan(
    client: httpx.AsyncClient,
    query: str,
    city: str,
    settings: dict[str, Any],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Collect from official Neshan Search API (requires user's Neshan API Key)."""
    api_key = (settings.get("neshan_api_key") or "").strip()
    if not api_key:
        return [], {
            "status": "skipped",
            "count": 0,
            "note": "کلید API نشان در تنظیمات ثبت نشده است.",
        }
    leads: list[dict[str, Any]] = []
    try:
        # Geocode city center via Nominatim or default Tehran
        lat, lng = 35.6892, 51.3890
        geo_r = await client.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": f"{city}, ایران", "format": "json", "limit": 1},
            headers={"User-Agent": "RadarLeadLocalDiscovery/1.0"},
        )
        if geo_r.status_code == 200 and geo_r.json():
            lat = float(geo_r.json()[0]["lat"])
            lng = float(geo_r.json()[0]["lon"])

        r = await client.get(
            "https://api.neshan.org/v1/search",
            params={"term": f"{query} {city}", "lat": lat, "lng": lng},
            headers={"Api-Key": api_key},
        )
        if r.status_code != 200:
            # User's Neshan key often has Geocoding/Routing enabled without Search API (485).
            # Smart fallback: search indexed neshan.org places via Serper/Google, then AI!
            items, eng = await _web_search_items(client, f"site:neshan.org {query} {city}", settings, limit=12)
            for it in items:
                title = re.split(r"\s[-|–—]\s", it.get("title", ""))[0].strip()
                if not title:
                    continue
                leads.append(
                    _make_lead(
                        name=title,
                        city=city,
                        source_id="maps_neshan",
                        source_label="نقشه نشان (ایندکس وب)",
                        url=it.get("url", ""),
                        category=query,
                        description=it.get("snippet", ""),
                    )
                )
            if not leads:
                from .ai_helper import ai_targeted_source_search

                leads = await ai_targeted_source_search(
                    query=query,
                    city=city,
                    domains=["neshan.org"],
                    source_id="maps_neshan",
                    source_label="نقشه نشان",
                    settings=settings,
                    limit=12,
                )
            if leads:
                return leads, {
                    "status": "done",
                    "count": len(leads),
                    "note": "مکان‌های نقشه نشان (جایگزین خودکار خطای 485)",
                }
            return [], {
                "status": "limited",
                "count": 0,
                "note": "سرویس Search API روی کلید نشان فعال نیست (485).",
            }
        for item in r.json().get("items") or []:
            loc = item.get("location") or {}
            title = item.get("title") or ""
            addr = item.get("address") or ""
            if not title:
                continue
            leads.append(
                _make_lead(
                    name=title,
                    city=city,
                    source_id="maps_neshan",
                    source_label="نقشه نشان",
                    url=f"https://neshan.org/maps/@{loc.get('y', lat)},{loc.get('x', lng)},16z",
                    address=addr,
                    category=item.get("category") or query,
                    description=f"{item.get('neighbourhood', '')} {item.get('region', '')}",
                    lat=float(loc["y"]) if loc.get("y") is not None else None,
                    lng=float(loc["x"]) if loc.get("x") is not None else None,
                )
            )
        return leads, {"status": "done", "count": len(leads), "note": "استخراج موفق از API نشان"}
    except Exception as exc:
        return leads, {"status": "error", "count": len(leads), "note": f"خطا در نشان: {str(exc)[:80]}"}


async def _expand_search_item(
    client: httpx.AsyncClient,
    it: dict[str, Any],
    *,
    query: str,
    city: str,
    source_id: str,
    source_label: str,
) -> list[dict[str, Any]]:
    """If a search hit is a directory/listicle page (e.g. behtarino.com), open it and extract INDIVIDUAL businesses."""
    title = re.split(r"\s[-|–—]\s", it.get("title", ""))[0].strip()
    url = it.get("url", "")
    snippet = it.get("snippet", "")
    if not title:
        return []

    # Direct Google Maps Place hit (from Serper /places) — already an individual business!
    if it.get("is_place"):
        return [
            _make_lead(
                name=title,
                city=city,
                source_id=source_id,
                source_label=source_label,
                url=url,
                address=it.get("address", ""),
                category=query,
                description=snippet,
                lat=it.get("lat"),
                lng=it.get("lng"),
                extra_urls=[url] if url else [],
            )
        ]

    if url.startswith(("http://", "https://")) and is_safe_public_url(url) and is_list_or_directory_page(title, url, query, city):
        try:
            r = await client.get(url, headers=COMMON_HEADERS, follow_redirects=False, timeout=14.0)
            if r.is_redirect and r.headers.get("location"):
                from urllib.parse import urljoin

                redir = urljoin(url, r.headers["location"])
                if is_safe_public_url(redir):
                    r = await client.get(redir, headers=COMMON_HEADERS, follow_redirects=False, timeout=14.0)
            if r.status_code == 200 and "text/html" in r.headers.get("content-type", ""):
                children = parse_businesses_from_html(
                    r.text,
                    page_url=url,
                    city=city,
                    query=query,
                    source_id=source_id,
                    source_label=source_label,
                )
                if children:
                    return children
        except Exception:
            pass
        # If it was a generic SEO listicle title like "وکیل همدان" and couldn't extract individual items,
        # avoid polluting results with a useless container link row.
        t_clean = normalize_persian(title).lower().replace(normalize_persian(query).lower(), "").replace(normalize_persian(city).lower(), "").replace("در", "").strip(" -|–—،:")
        if len(t_clean) <= 5:
            return []

    return [
        _make_lead(
            name=title,
            city=city,
            source_id=source_id,
            source_label=source_label,
            url=url,
            address=it.get("address", ""),
            category=query,
            description=snippet,
            lat=it.get("lat"),
            lng=it.get("lng"),
        )
    ]


def _parse_balad_point(cp: Any, geom: Any = None) -> tuple[float | None, float | None]:
    """Parse Balad `center_point` which may be `[lng, lat]` list or `{"lat": ..., "lng": ...}` dict."""
    if isinstance(cp, dict):
        if cp.get("lat") is not None and cp.get("lng") is not None:
            return float(cp["lat"]), float(cp["lng"])
    elif isinstance(cp, (list, tuple)) and len(cp) >= 2:
        try:
            return float(cp[1]), float(cp[0])
        except (TypeError, ValueError):
            pass
    if isinstance(geom, dict):
        coords = geom.get("coordinates")
        if isinstance(coords, list) and coords:
            first = coords[0]
            if isinstance(first, (list, tuple)) and len(first) >= 2:
                try:
                    return float(first[1]), float(first[0])
                except (TypeError, ValueError):
                    pass
    return None, None


async def collect_maps_balad(
    client: httpx.AsyncClient,
    query: str,
    city: str,
    settings: dict[str, Any],
    scan_depth: str = "standard",
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Collect local businesses from official Balad Place Search API v5 (with web-index fallback).

    Docs: https://services.balad.ir/dashboard/docs/llms/search.md
    NOTE: Balad API `camera` expects `longitude,latitude` order.
    """
    api_key = (settings.get("balad_api_key") or "").strip()
    leads: list[dict[str, Any]] = []
    limit = 30 if scan_depth == "deep" else 20

    if not api_key:
        # Web index fallback even when user hasn't entered a Balad API key
        items, _eng = await _web_search_items(client, f"site:balad.ir {query} {city}", settings, limit=12)
        for it in items:
            title = re.split(r"\s[-|–—]\s", it.get("title", ""))[0].strip()
            if not title:
                continue
            leads.append(
                _make_lead(
                    name=title,
                    city=city,
                    source_id="maps_balad",
                    source_label="نقشه بلد (ایندکس وب)",
                    url=it.get("url", ""),
                    category=query,
                    description=it.get("snippet", ""),
                )
            )
        if leads:
            return leads, {"status": "done", "count": len(leads), "note": "نقشه بلد (از ایندکس وب)"}
        return [], {
            "status": "skipped",
            "count": 0,
            "note": "کلید API بلد در تنظیمات ثبت نشده است.",
        }

    headers = {"Authorization": f"Bearer {api_key}"}
    try:
        # 1. Geocode city center via Balad v5 geocoding (fallback to Nominatim, then Tehran)
        lat, lng = 35.6892, 51.3890
        try:
            g_r = await client.get(
                "https://search.services.balad.ir/v5/geocoding/",
                params={"text": city, "camera": f"{lng},{lat}"},
                headers=headers,
                timeout=10.0,
            )
            if g_r.status_code == 200:
                g_results = (g_r.json() or {}).get("results") or []
                if g_results:
                    glat, glng = _parse_balad_point(g_results[0].get("center_point"), g_results[0].get("geometry"))
                    if glat is not None and glng is not None:
                        lat, lng = glat, glng
        except Exception:
            pass

        # If geocoding didn't move off Tehran for a non-Tehran city, try Nominatim bbox center
        if (lat, lng) == (35.6892, 51.3890) and "تهران" not in normalize_persian(city):
            try:
                nom_r = await client.get(
                    "https://nominatim.openstreetmap.org/search",
                    params={"q": f"{city}, ایران", "format": "json", "limit": 1},
                    headers={"User-Agent": "RadarLeadLocalDiscovery/1.0"},
                    timeout=10.0,
                )
                if nom_r.status_code == 200 and nom_r.json():
                    lat = float(nom_r.json()[0]["lat"])
                    lng = float(nom_r.json()[0]["lon"])
            except Exception:
                pass

        # 2. Query Balad Place Search API v5 (camera = lng,lat)
        search_terms = [f"{query} {city}"]
        if scan_depth == "deep":
            search_terms.extend([f"{query} {city} مرکز", f"{query} {city} شمال", f"{query} {city} غرب"])

        seen_ids: set[str] = set()
        api_error = ""
        for term in search_terms:
            r = await client.get(
                "https://search.services.balad.ir/v5/service/",
                params={
                    "text": term,
                    "camera": f"{lng},{lat}",
                    "limit": limit,
                },
                headers=headers,
                timeout=14.0,
            )
            if r.status_code != 200:
                api_error = f"HTTP {r.status_code}"
                continue
            payload = r.json() or {}
            for item in payload.get("results") or []:
                item_id = str(item.get("id") or "")
                if item_id and item_id in seen_ids:
                    continue
                item_type = str(item.get("type") or "").lower()
                # Skip pure geographic regions (city/county/neighborhood/road) so we only keep real businesses/POIs
                if item_type in ("city", "county", "neighborhood", "road", "road_intersection", "roundabout"):
                    continue
                title = (item.get("maintext") or item.get("title") or "").strip()
                if not title:
                    continue
                if item_id:
                    seen_ids.add(item_id)
                subtitle = (item.get("subtitle") or "").strip()
                hood = (item.get("neighborhood_name") or "").strip()
                address = subtitle or hood
                if hood and hood not in address:
                    address = f"{address}، {hood}" if address else hood
                ilat, ilng = _parse_balad_point(item.get("center_point"), item.get("geometry"))
                balad_url = (
                    f"https://balad.ir/p/{item_id}"
                    if item_id
                    else (f"https://balad.ir/location?latitude={ilat}&longitude={ilng}" if ilat and ilng else "https://balad.ir")
                )
                leads.append(
                    _make_lead(
                        name=title,
                        city=city,
                        source_id="maps_balad",
                        source_label="نقشه بلد",
                        url=balad_url,
                        address=address,
                        category=query,
                        description=f"{subtitle} {hood}".strip(),
                        lat=ilat,
                        lng=ilng,
                    )
                )

        if leads:
            return leads, {
                "status": "done",
                "count": len(leads),
                "note": "استخراج موفق از API رسمی نقشه بلد (v5)",
            }

        # Fallback to web index if API returned 0 or error
        items, _eng = await _web_search_items(client, f"site:balad.ir {query} {city}", settings, limit=12)
        for it in items:
            title = re.split(r"\s[-|–—]\s", it.get("title", ""))[0].strip()
            if not title:
                continue
            leads.append(
                _make_lead(
                    name=title,
                    city=city,
                    source_id="maps_balad",
                    source_label="نقشه بلد (ایندکس وب)",
                    url=it.get("url", ""),
                    category=query,
                    description=it.get("snippet", ""),
                )
            )
        if leads:
            return leads, {"status": "done", "count": len(leads), "note": "نقشه بلد (جایگزین ایندکس وب)"}
        if api_error:
            return [], {"status": "limited", "count": 0, "note": f"پاسخ API بلد: {api_error}"}
        return [], {"status": "done", "count": 0, "note": "موردی در نقشه بلد یافت نشد."}
    except Exception as exc:
        return leads, {"status": "error", "count": len(leads), "note": f"خطا در بلد: {str(exc)[:80]}"}


async def collect_google_serp(
    client: httpx.AsyncClient,
    keywords: list[str],
    negatives: list[str],
    city: str,
    settings: dict[str, Any],
    scan_depth: str = "standard",
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Collect from Google (Serper/CSE if configured, else DuckDuckGo HTML public fallback)."""
    leads: list[dict[str, Any]] = []
    engine_used = ""
    blocked = False
    serper_key = (settings.get("serper_api_key") or "").strip()

    # Bonus: Serper Google Maps Places returns exact individual businesses with phones & coordinates!
    if serper_key:
        try:
            pr = await client.post(
                "https://google.serper.dev/places",
                headers={"X-API-KEY": serper_key, "Content-Type": "application/json"},
                json={"q": f"{keywords[0]} {city}", "gl": "ir", "hl": "fa"},
            )
            if pr.status_code == 200:
                engine_used = "serper"
                for pl in pr.json().get("places") or []:
                    leads.append(
                        _make_lead(
                            name=pl.get("title", ""),
                            city=city,
                            source_id="google_serp",
                            source_label="گوگل مپ (Places)",
                            url=pl.get("website") or "",
                            address=pl.get("address", ""),
                            category=pl.get("category") or keywords[0],
                            description=f"{pl.get('phoneNumber', '')} {pl.get('address', '')}",
                            lat=pl.get("latitude"),
                            lng=pl.get("longitude"),
                            extra_urls=[pl["website"]] if pl.get("website") else [],
                        )
                    )
        except Exception:
            pass

    kw_limit = 5 if scan_depth == "deep" else 4
    res_limit = 15 if scan_depth == "deep" else 10
    for kw in keywords[:kw_limit]:
        q = f"{kw} {city} تلفن OR شماره OR آدرس"
        items, eng = await _web_search_items(client, q, settings, limit=res_limit)
        engine_used = engine_used or eng
        if eng == "blocked_or_captcha":
            blocked = True
            break
        expand_tasks = [
            _expand_search_item(
                client,
                it,
                query=keywords[0],
                city=city,
                source_id="google_serp",
                source_label="جستجوی گوگل/وب",
            )
            for it in items
            if not _is_negative_result(it.get("title", ""), it.get("snippet", ""), negatives)
        ]
        if expand_tasks:
            expanded_groups = await asyncio.gather(*expand_tasks, return_exceptions=True)
            for grp in expanded_groups:
                if isinstance(grp, list):
                    leads.extend(grp)
        await asyncio.sleep(0.3)

    if blocked and not leads:
        return [], {
            "status": "limited",
            "count": 0,
            "note": "موتور جستجوی عمومی موقتاً محدود/کپچا شد؛ برای نتایج پایدار کلید Serper را در تنظیمات وارد کنید.",
        }
    note_map = {
        "serper": "گوگل + استخراج تکی از صفحات لیست (Serper API)",
        "serper_cache": "گوگل + استخراج تکی (از کش ۲۴ ساعته — بدون مصرف اعتبار)",
        "google_cse": "گوگل + استخراج تکی (Custom Search API)",
        "ddg_html": "جستجوی وب عمومی + استخراج تکی از صفحات لیست",
    }
    return leads, {"status": "done", "count": len(leads), "note": note_map.get(engine_used, "انجام شد")}


async def collect_vertical_sites(
    client: httpx.AsyncClient,
    query: str,
    city: str,
    vertical_label: str,
    sites: list[dict[str, str]],
    negatives: list[str],
    settings: dict[str, Any],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Query famous vertical authority sites & parse INDIVIDUAL listings from them."""
    leads: list[dict[str, Any]] = []
    blocked = False
    for site in sites[:6]:
        dom = site["domain"]
        sname = site["name"]
        items, eng = await _web_search_items(client, f"site:{dom} {query} {city}", settings, limit=8)
        if eng == "blocked_or_captcha":
            blocked = True
            break
        expand_tasks = [
            _expand_search_item(
                client,
                it,
                query=query,
                city=city,
                source_id="vertical_sites",
                source_label=sname,
            )
            for it in items
            if not _is_negative_result(it.get("title", ""), it.get("snippet", ""), negatives)
        ]
        if expand_tasks:
            groups = await asyncio.gather(*expand_tasks, return_exceptions=True)
            for grp in groups:
                if isinstance(grp, list):
                    leads.extend(grp)
        await asyncio.sleep(0.3)

    if blocked and not leads:
        return [], {
            "status": "limited",
            "count": 0,
            "note": f"جستجو در مراجع «{vertical_label}» محدود شد (کلید Serper پیشنهاد می‌شود).",
        }
    return leads, {
        "status": "done",
        "count": len(leads),
        "note": f"صنف شناسایی‌شده: {vertical_label} ({len(sites)} مرجع — استخراج تکی)",
    }


async def collect_directories(
    client: httpx.AsyncClient,
    query: str,
    city: str,
    negatives: list[str],
    settings: dict[str, Any],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Open general Iranian directory pages (avval.ir, behtarino.com, rasmio.com...) and extract INDIVIDUAL businesses."""
    leads: list[dict[str, Any]] = []
    blocked = False
    for d in GENERAL_DIRECTORIES[:6]:
        items, eng = await _web_search_items(client, f"site:{d['domain']} {query} {city}", settings, limit=6)
        if eng == "blocked_or_captcha":
            blocked = True
            break
        expand_tasks = [
            _expand_search_item(
                client,
                it,
                query=query,
                city=city,
                source_id="directories",
                source_label=d["name"],
            )
            for it in items
            if not _is_negative_result(it.get("title", ""), it.get("snippet", ""), negatives)
        ]
        if expand_tasks:
            groups = await asyncio.gather(*expand_tasks, return_exceptions=True)
            for grp in groups:
                if isinstance(grp, list):
                    leads.extend(grp)
        await asyncio.sleep(0.3)

    if blocked and not leads:
        from .ai_helper import ai_targeted_source_search

        ai_leads = await ai_targeted_source_search(
            query=query,
            city=city,
            domains=[d["domain"] for d in GENERAL_DIRECTORIES[:4]],
            source_id="directories",
            source_label="دایرکتوری‌ها (AI)",
            settings=settings,
            limit=15,
        )
        if ai_leads:
            return ai_leads, {
                "status": "done",
                "count": len(ai_leads),
                "note": "استخراج تکی از کتاب اول، بهترینو، رسمیو و... (با جستجوی AI)",
            }
        return [], {
            "status": "limited",
            "count": 0,
            "note": "دایرکتوری‌های عمومی از طریق جستجو موقتاً محدود شدند.",
        }
    return leads, {"status": "done", "count": len(leads), "note": "استخراج تکی از کتاب اول، بهترینو، رسمیو و..."}


async def collect_classifieds(
    client: httpx.AsyncClient,
    source_id: str,
    domain: str,
    label: str,
    query: str,
    city: str,
    negatives: list[str],
    settings: dict[str, Any],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Collect public listings from Divar or Sheypoor via search index.

    NOTE: Divar and Sheypoor require user authentication to view hidden contact buttons.
    We never automate OTP logins or bypass CAPTCHAs. Any phone written publicly in the
    listing snippet/page is extracted; otherwise the lead is clearly flagged with
    `needs_login_for_contact=True` so the user can open it directly in their browser.
    """
    leads: list[dict[str, Any]] = []
    cookie = (settings.get("divar_cookie") if source_id == "divar" else settings.get("sheypoor_cookie")) or ""

    items, eng = await _web_search_items(client, f"site:{domain} {query} {city}", settings, limit=12)
    if (eng in ("blocked_or_captcha", "serper_temp_error") or not items) and not leads:
        from .ai_helper import ai_targeted_source_search

        ai_leads = await ai_targeted_source_search(
            query=query,
            city=city,
            domains=[domain],
            source_id=source_id,
            source_label=label,
            settings=settings,
            limit=12,
        )
        if ai_leads:
            return ai_leads, {
                "status": "done",
                "count": len(ai_leads),
                "note": f"استخراج آگهی‌های عمومی {label} (با جستجوی AI)",
            }
        return [], {
            "status": "limited",
            "count": 0,
            "note": f"جستجو در {label} نتیجه جدیدی برنگرداند یا موقتاً محدود شد.",
        }

    for it in items:
        if _is_negative_result(it.get("title", ""), it.get("snippet", ""), negatives):
            continue
        raw_title = it.get("title", "")
        title = re.split(r"\s[-|–—]\s", raw_title)[0].strip()
        if not title:
            continue
        leads.append(
            _make_lead(
                name=title,
                city=city,
                source_id=source_id,
                source_label=label,
                url=it.get("url", ""),
                category=query,
                description=it.get("snippet", ""),
                needs_login_for_contact=True,
            )
        )

    note = (
        f"نتایج عمومی {label} (برای شماره مخفی آگهی، در مرورگر خودتان وارد شوید)"
        if not cookie
        else f"نتایج {label} با نشست محلی ثبت‌شده کاربر"
    )
    return leads, {"status": "done", "count": len(leads), "note": note}


ONLINE_SHOP_SITES = (
    ("torob.com", "ترب"),
    ("emalls.ir", "ایمالز"),
    ("basalam.com", "باسلام"),
)

B2B_HIRING_SITES = (
    ("rasmio.com", "رسمیو"),
    ("jobinja.ir", "جابینجا"),
    ("jobvision.ir", "جاب‌ویژن"),
    ("linkedin.com", "لینکدین"),
)


async def collect_online_shops(
    client: httpx.AsyncClient,
    query: str,
    city: str,
    negatives: list[str],
    settings: dict[str, Any],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Discover online shops & sellers from Torob, Emalls, and Basalam."""
    leads: list[dict[str, Any]] = []
    blocked = False
    for dom, sname in ONLINE_SHOP_SITES:
        items, eng = await _web_search_items(client, f"site:{dom} {query} {city}", settings, limit=8)
        if eng == "blocked_or_captcha":
            blocked = True
            break
        for it in items:
            if _is_negative_result(it.get("title", ""), it.get("snippet", ""), negatives):
                continue
            title = re.split(r"\s[-|–—]\s", it.get("title", ""))[0].strip()
            if not title:
                continue
            lead = _make_lead(
                name=title,
                city=city,
                source_id="online_shops",
                source_label=sname,
                url=it.get("url", ""),
                category=query,
                description=it.get("snippet", ""),
            )
            lead["signals"] = ["online_shop"]
            leads.append(lead)
        await asyncio.sleep(0.25)

    if blocked and not leads:
        from .ai_helper import ai_targeted_source_search

        ai_leads = await ai_targeted_source_search(
            query=query,
            city=city,
            domains=[d for d, _ in ONLINE_SHOP_SITES],
            source_id="online_shops",
            source_label="فروشگاه‌های آنلاین (AI)",
            settings=settings,
            limit=12,
        )
        for al in ai_leads:
            al["signals"] = list(dict.fromkeys([*(al.get("signals") or []), "online_shop"]))
        if ai_leads:
            return ai_leads, {"status": "done", "count": len(ai_leads), "note": "ترب، ایمالز و باسلام (AI)"}
        return [], {"status": "limited", "count": 0, "note": "جستجو در فروشگاه‌های آنلاین موقتاً محدود شد."}

    return leads, {"status": "done", "count": len(leads), "note": "کشف آنلاین‌شاپ‌ها از ترب، ایمالز و باسلام"}


async def collect_b2b_hiring(
    client: httpx.AsyncClient,
    query: str,
    city: str,
    negatives: list[str],
    settings: dict[str, Any],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Discover B2B companies & actively hiring (growing) firms from Rasmio, Jobinja, JobVision, and LinkedIn."""
    leads: list[dict[str, Any]] = []
    blocked = False
    for dom, sname in B2B_HIRING_SITES:
        # Don't filter out hiring keywords when explicitly searching job boards!
        eff_neg = [n for n in negatives if n not in ("استخدام", "شغل", "همکاری")] if dom in ("jobinja.ir", "jobvision.ir") else negatives
        items, eng = await _web_search_items(client, f"site:{dom} {query} {city}", settings, limit=8)
        if eng == "blocked_or_captcha":
            blocked = True
            break
        for it in items:
            if _is_negative_result(it.get("title", ""), it.get("snippet", ""), eff_neg):
                continue
            title = re.split(r"\s[-|–—]\s", it.get("title", ""))[0].strip()
            if not title:
                continue
            lead = _make_lead(
                name=title,
                city=city,
                source_id="b2b_hiring",
                source_label=sname,
                url=it.get("url", ""),
                category=query,
                description=it.get("snippet", ""),
            )
            if dom in ("jobinja.ir", "jobvision.ir"):
                lead["signals"] = ["hiring_growth"]
            leads.append(lead)
        await asyncio.sleep(0.25)

    if blocked and not leads:
        from .ai_helper import ai_targeted_source_search

        ai_leads = await ai_targeted_source_search(
            query=query,
            city=city,
            domains=[d for d, _ in B2B_HIRING_SITES],
            source_id="b2b_hiring",
            source_label="شرکت‌های B2B (AI)",
            settings=settings,
            limit=12,
        )
        if ai_leads:
            return ai_leads, {"status": "done", "count": len(ai_leads), "note": "رسمیو، جابینجا، جاب‌ویژن و لینکدین (AI)"}
        return [], {"status": "limited", "count": 0, "note": "جستجوی B2B/استخدام موقتاً محدود شد."}

    return leads, {"status": "done", "count": len(leads), "note": "شرکت‌های B2B و در حال رشد (رسمیو، جابینجا، جاب‌ویژن، لینکدین)"}


def _detect_site_signals(html_lower: str, headers_lower: dict[str, str]) -> list[str]:
    """Detect Enamad, Iranian payment gateways, and CMS/framework tech stack from HTML & headers."""
    sigs: list[str] = []
    # Enamad trust seal
    if "enamad.ir" in html_lower or "اینماد" in html_lower or "نماد اعتماد الکترونیک" in html_lower:
        sigs.append("has_enamad")
    # Iranian payment gateways
    if any(
        gw in html_lower
        for gw in (
            "zarinpal",
            "زرین‌پال",
            "زرین پال",
            "shaparak",
            "شاپرک",
            "idpay",
            "zibal",
            "vandar",
            "nextpay",
            "behpardakht",
            "saman",
            "pay.ir",
            "snapppay",
            "torobpay",
        )
    ):
        sigs.append("has_payment")
    # CMS / Frontend tech detection
    if "wp-content" in html_lower or "wp-includes" in html_lower:
        sigs.append("tech:WordPress")
    if "woocommerce" in html_lower:
        sigs.append("tech:WooCommerce")
    if "__next_data__" in html_lower or "/_next/" in html_lower:
        sigs.append("tech:Next.js")
    elif "data-reactroot" in html_lower or "__react" in html_lower:
        sigs.append("tech:React")
    if "cdn.shopify.com" in html_lower:
        sigs.append("tech:Shopify")
    if "laravel" in headers_lower.get("set-cookie", "") or "csrf-token" in html_lower:
        sigs.append("tech:Laravel")
    if "csrftoken" in headers_lower.get("set-cookie", "") or "django" in headers_lower.get("x-powered-by", ""):
        sigs.append("tech:Django")
    return sigs


async def enrich_leads_deep(
    client: httpx.AsyncClient,
    leads: list[dict[str, Any]],
    city: str,
    settings: dict[str, Any],
    scan_depth: str = "standard",
) -> None:
    """Concurrently fetch top lead websites / listing pages to extract missing contacts, liveness & buying signals."""
    if not settings.get("enable_deep_page_fetch", True):
        return
    base_limit = max(int(settings.get("deep_fetch_limit", 20)), 35)
    limit = max(base_limit, 60) if scan_depth == "deep" else base_limit
    sem = asyncio.Semaphore(int(settings.get("max_concurrency", 4)))

    # Prefer leads that have a website or source_url and are missing mobile/email
    targets = [
        l for l in leads
        if (l.get("website") or l.get("source_urls"))
        and (not l.get("mobiles") or not l.get("instagram") or l.get("website"))
    ][:limit]

    async def _enrich_one(lead: dict[str, Any]) -> None:
        target_url = lead.get("website") or (
            lead["source_urls"][0]["url"] if lead.get("source_urls") else ""
        )
        if not target_url or not is_safe_public_url(target_url):
            return
        # Skip heavy anti-bot hosts during automated enrichment
        dom = clean_domain(target_url)
        if any(dom.endswith(h) for h in ("instagram.com", "openstreetmap.org", "neshan.org", "balad.ir", "google.com")):
            return

        headers = dict(COMMON_HEADERS)
        if "divar.ir" in dom and settings.get("divar_cookie"):
            headers["Cookie"] = str(settings["divar_cookie"])
        elif "sheypoor.com" in dom and settings.get("sheypoor_cookie"):
            headers["Cookie"] = str(settings["sheypoor_cookie"])

        async with sem:
            try:
                import time

                t0 = time.perf_counter()
                r = await client.get(target_url, headers=headers, follow_redirects=False, timeout=10.0)
                if r.is_redirect and r.headers.get("location"):
                    from urllib.parse import urljoin

                    redir = urljoin(target_url, r.headers["location"])
                    if not is_safe_public_url(redir):
                        return
                    r = await client.get(redir, headers=headers, follow_redirects=False, timeout=10.0)
                elapsed_ms = int((time.perf_counter() - t0) * 1000)
                if lead.get("website") and clean_domain(lead["website"]) == dom:
                    lead["website_alive"] = 200 <= r.status_code < 400
                    final_url = str(r.url)
                    has_ssl = final_url.startswith("https://")
                    existing_sigs = list(lead.get("signals") or [])
                    if not has_ssl and "ssl_missing" not in existing_sigs:
                        existing_sigs.append("ssl_missing")
                    if elapsed_ms >= 2500 and "slow_site" not in existing_sigs:
                        existing_sigs.append("slow_site")
                    if r.status_code == 200 and "text/html" in r.headers.get("content-type", ""):
                        low_headers = {k.lower(): v.lower() for k, v in r.headers.items()}
                        detected = _detect_site_signals(r.text[:250_000].lower(), low_headers)
                        for ds in detected:
                            if ds not in existing_sigs:
                                existing_sigs.append(ds)
                    lead["signals"] = existing_sigs
                    ssl_tag = "HTTPS" if has_ssl else "بدون HTTPS"
                    extras = []
                    if "has_enamad" in existing_sigs:
                        extras.append("اینماد")
                    if "has_payment" in existing_sigs:
                        extras.append("درگاه")
                    techs = [s[5:] for s in existing_sigs if s.startswith("tech:")]
                    if techs:
                        extras.append(techs[0])
                    extra_str = f" • {' / '.join(extras)}" if extras else ""
                    health_note = f"وضعیت سایت: {ssl_tag} • {elapsed_ms}ms{extra_str}"
                    existing_desc = (lead.get("description") or "").strip()
                    if "وضعیت سایت:" not in existing_desc:
                        lead["description"] = (f"{existing_desc} | {health_note}" if existing_desc else health_note)[:380]
                if r.status_code == 200 and "text/html" in r.headers.get("content-type", ""):
                    soup = BeautifulSoup(r.text[:250_000], "lxml")
                    # Remove scripts/styles
                    for tag in soup(["script", "style", "noscript"]):
                        tag.decompose()
                    text = soup.get_text(" ", strip=True)[:15000]
                    hrefs = [a.get("href", "") for a in soup.select("a[href]")[:120]]
                    found = extract_contacts(text, city=city, urls=hrefs)

                    lead["mobiles"] = list(dict.fromkeys([*(lead.get("mobiles") or []), *found["mobiles"]]))
                    lead["landlines"] = list(dict.fromkeys([*(lead.get("landlines") or []), *found["landlines"]]))
                    lead["emails"] = list(dict.fromkeys([*(lead.get("emails") or []), *found["emails"]]))
                    if found["valid_city_landline"]:
                        lead["valid_city_landline"] = True
                    for sf in ("instagram", "telegram", "whatsapp", "eitaa", "rubika", "bale", "linkedin"):
                        if not lead.get(sf) and found.get(sf):
                            lead[sf] = found[sf]
                    if not lead.get("address"):
                        addr = extract_address_snippet(text, city=city)
                        if addr:
                            lead["address"] = addr
                    if lead.get("mobiles") or lead.get("landlines"):
                        lead["needs_login_for_contact"] = False
            except Exception:
                if lead.get("website") and clean_domain(lead["website"]) == dom:
                    lead["website_alive"] = False

    await asyncio.gather(*[_enrich_one(t) for t in targets], return_exceptions=True)
