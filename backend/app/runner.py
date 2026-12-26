"""Background job orchestrator running collectors concurrently with live status updates."""
from __future__ import annotations

import asyncio
import re
from datetime import datetime, timezone
from typing import Any

import httpx

from .ai_helper import collect_ai_web_search, curate_leads_with_llm, expand_query_and_domains
from .collectors import (
    COMMON_HEADERS,
    collect_b2b_hiring,
    collect_classifieds,
    collect_directories,
    collect_google_serp,
    collect_maps_balad,
    collect_maps_neshan,
    collect_maps_osm,
    collect_online_shops,
    collect_vertical_sites,
    enrich_leads_deep,
)
from .database import (
    get_previous_fingerprints,
    get_settings,
    get_tracked_crm_fingerprints,
    list_custom_vertical_sources,
    replace_job_leads,
    update_job,
)
from .dedup import compute_score, deduplicate_and_score
from .vertical_registry import match_vertical_sites

SOURCE_LABELS = {
    "ai_search": "جستجوی هوشمند AI",
    "maps_osm": "نقشه OpenStreetMap",
    "maps_neshan": "نقشه نشان",
    "maps_balad": "نقشه بلد",
    "google_serp": "جستجوی گوگل/وب",
    "vertical_sites": "مراجع تخصصی صنف",
    "directories": "دایرکتوری‌های عمومی",
    "online_shops": "فروشگاه‌های آنلاین (ترب/باسلام/ایمالز)",
    "b2b_hiring": "شرکت‌های B2B و در حال استخدام",
    "divar": "دیوار",
    "sheypoor": "شیپور",
}


def _parse_cities(city_input: str) -> list[str]:
    """Allow scanning multiple cities in one job separated by Persian/English comma, semicolon, or pipe."""
    parts = [p.strip() for p in re.split(r"[,،|؛;]+", city_input or "") if p.strip()]
    unique = list(dict.fromkeys(parts))
    return unique[:4] if unique else [city_input.strip()]

_cancelled_jobs: set[str] = set()


def request_cancel_job(job_id: str) -> None:
    _cancelled_jobs.add(job_id)


def _is_cancelled(job_id: str) -> bool:
    return job_id in _cancelled_jobs


async def run_discovery_job(
    job_id: str,
    query: str,
    city: str,
    sources: list[str],
    custom_domains: list[str] | None = None,
    scan_depth: str = "standard",
) -> None:
    depth = scan_depth if scan_depth in ("fast", "standard", "deep") else "standard"
    cities = _parse_cities(city)
    primary_city = cities[0]
    if depth == "fast":
        sources = [s for s in sources if s in ("ai_search", "maps_osm", "maps_balad")] or ["ai_search", "maps_osm"]
    ai_limit = 15 if depth == "fast" else (30 if depth == "deep" else 25)
    settings = get_settings(mask_secrets=False)
    timeout_sec = float(settings.get("request_timeout_sec", 18))

    source_statuses: dict[str, dict[str, Any]] = {
        s: {"label": SOURCE_LABELS.get(s, s), "status": "pending", "count": 0, "note": "در صف انتظار..."}
        for s in sources
    }
    update_job(job_id, status="running", progress=5, source_statuses=source_statuses)

    try:
        # 1. Expand keywords & detect vertical reference sites
        expansion = await expand_query_and_domains(query, city, settings)
        keywords = expansion["keywords"]
        negatives = expansion["negative_keywords"]
        ai_domains = expansion["suggested_domains"]

        custom_v = list_custom_vertical_sources()
        vertical_label, vertical_sites = match_vertical_sites(
            query=query,
            custom_sources=custom_v,
            ai_suggested=ai_domains,
            extra_domains=custom_domains or [],
        )

        update_job(
            job_id,
            expanded_keywords=keywords,
            negative_keywords=negatives,
            progress=15,
        )

        # 2. Run selected collectors concurrently
        raw_leads: list[dict[str, Any]] = []
        completed_count = 0
        total_sources = max(1, len(sources))

        async with httpx.AsyncClient(
            headers=COMMON_HEADERS,
            timeout=httpx.Timeout(timeout_sec, connect=10.0),
            follow_redirects=True,
        ) as client:

            async def _run_source(src_id: str) -> None:
                nonlocal completed_count
                source_statuses[src_id]["status"] = "running"
                source_statuses[src_id]["note"] = "در حال جستجو..."
                update_job(job_id, source_statuses=source_statuses)

                try:
                    found: list[dict[str, Any]] = []
                    meta: dict[str, Any] = {"status": "done", "count": 0, "note": ""}
                    status_rank = {"done": 3, "limited": 2, "skipped": 1, "error": 0}
                    best_rank = -1
                    notes: list[str] = []

                    for target_city in cities:
                        if _is_cancelled(job_id):
                            break
                        if src_id == "ai_search":
                            c_found, c_meta = await collect_ai_web_search(
                                query, target_city, settings, limit=ai_limit, scan_depth=depth
                            )
                        elif src_id == "maps_osm":
                            c_found, c_meta = await collect_maps_osm(client, query, target_city, settings)
                        elif src_id == "maps_neshan":
                            c_found, c_meta = await collect_maps_neshan(client, query, target_city, settings)
                        elif src_id == "maps_balad":
                            c_found, c_meta = await collect_maps_balad(
                                client, query, target_city, settings, scan_depth=depth
                            )
                        elif src_id == "google_serp":
                            c_found, c_meta = await collect_google_serp(
                                client, keywords, negatives, target_city, settings, scan_depth=depth
                            )
                        elif src_id == "vertical_sites":
                            c_found, c_meta = await collect_vertical_sites(
                                client, query, target_city, vertical_label, vertical_sites, negatives, settings
                            )
                        elif src_id == "directories":
                            c_found, c_meta = await collect_directories(client, query, target_city, negatives, settings)
                        elif src_id == "online_shops":
                            c_found, c_meta = await collect_online_shops(client, query, target_city, negatives, settings)
                        elif src_id == "b2b_hiring":
                            c_found, c_meta = await collect_b2b_hiring(client, query, target_city, negatives, settings)
                        elif src_id == "divar":
                            c_found, c_meta = await collect_classifieds(
                                client, "divar", "divar.ir", "دیوار", query, target_city, negatives, settings
                            )
                        elif src_id == "sheypoor":
                            c_found, c_meta = await collect_classifieds(
                                client, "sheypoor", "sheypoor.com", "شیپور", query, target_city, negatives, settings
                            )
                        else:
                            c_found, c_meta = [], {"status": "skipped", "count": 0, "note": "منبع ناشناخته"}

                        found.extend(c_found)
                        r_val = status_rank.get(str(c_meta.get("status")), 0)
                        if r_val >= best_rank:
                            best_rank = r_val
                            meta["status"] = c_meta.get("status", "done")
                        if c_meta.get("note"):
                            notes.append(c_meta["note"])

                    meta["count"] = len(found)
                    meta["note"] = (
                        f"{len(cities)} شهر: " + (notes[0] if notes else "")
                        if len(cities) > 1
                        else (notes[0] if notes else "انجام شد")
                    )
                except Exception as exc:
                    found, meta = [], {"status": "error", "count": 0, "note": f"خطا: {str(exc)[:80]}"}

                raw_leads.extend(found)
                # Automatic 1-time retry for transient errors with 0 leads
                if meta.get("status") == "error" and not found and not _is_cancelled(job_id):
                    source_statuses[src_id] = {
                        "label": SOURCE_LABELS.get(src_id, src_id),
                        "status": "running",
                        "count": 0,
                        "note": "تلاش مجدد خودکار...",
                    }
                    update_job(job_id, source_statuses=source_statuses)
                    await asyncio.sleep(1.0)
                    try:
                        if src_id == "maps_osm":
                            found, meta = await collect_maps_osm(client, query, primary_city, settings)
                        elif src_id == "maps_balad":
                            found, meta = await collect_maps_balad(
                                client, query, primary_city, settings, scan_depth=depth
                            )
                        elif src_id == "google_serp":
                            found, meta = await collect_google_serp(
                                client, keywords, negatives, primary_city, settings, scan_depth=depth
                            )
                        elif src_id == "ai_search":
                            found, meta = await collect_ai_web_search(
                                query, primary_city, settings, limit=ai_limit, scan_depth=depth
                            )
                        raw_leads.extend(found)
                    except Exception:
                        pass

                source_statuses[src_id] = {
                    "label": SOURCE_LABELS.get(src_id, src_id),
                    **meta,
                }
                completed_count += 1
                prog = 15 + int((completed_count / total_sources) * 55)
                update_job(
                    job_id,
                    progress=prog,
                    raw_count=len(raw_leads),
                    source_statuses=source_statuses,
                )

            # Run collectors in an ORDERED, rate-limit-friendly pipeline:
            # 1) Maps -> 2) Google & Directories & Verticals -> 3) Divar & Sheypoor -> 4) Deep AI Search last
            ordered_priority = [
                "maps_osm",
                "maps_neshan",
                "maps_balad",
                "google_serp",
                "vertical_sites",
                "directories",
                "online_shops",
                "b2b_hiring",
                "divar",
                "sheypoor",
                "ai_search",
            ]
            ordered_sources = [s for s in ordered_priority if s in sources] + [
                s for s in sources if s not in ordered_priority
            ]
            for idx, s in enumerate(ordered_sources):
                if _is_cancelled(job_id):
                    break
                await _run_source(s)
                if idx < len(ordered_sources) - 1 and not _is_cancelled(job_id):
                    await asyncio.sleep(0.5)

            if _is_cancelled(job_id):
                partial = deduplicate_and_score(raw_leads, city=primary_city, query=query)
                for lead in partial:
                    lead["score"] = compute_score(lead)
                replace_job_leads(job_id, partial)
                _cancelled_jobs.discard(job_id)
                update_job(
                    job_id,
                    status="cancelled",
                    raw_count=len(raw_leads),
                    merged_count=len(partial),
                    source_statuses=source_statuses,
                    completed_at=datetime.now(timezone.utc).isoformat(),
                )
                return

            # 3. Deduplicate & merge
            update_job(job_id, progress=76, raw_count=len(raw_leads))
            merged = deduplicate_and_score(raw_leads, city=primary_city, query=query)

            # 4. Deep page enrichment (extract missing phones/socials & check website liveness)
            update_job(job_id, progress=85, merged_count=len(merged))
            await enrich_leads_deep(client, merged, city=primary_city, settings=settings, scan_depth=depth)

            # Recompute scores & universal buying signals after enrichment
            for lead in merged:
                sigs = list(lead.get("signals") or [])
                if not lead.get("website") and lead.get("mobiles") and "no_site_has_mobile" not in sigs:
                    sigs.append("no_site_has_mobile")
                if not lead.get("website") and lead.get("instagram") and "no_site_has_ig" not in sigs:
                    sigs.append("no_site_has_ig")
                if len(lead.get("sources") or []) >= 2 and "multi_source_verified" not in sigs:
                    sigs.append("multi_source_verified")
                lead["signals"] = list(dict.fromkeys(sigs))
                lead["score"] = compute_score(lead)

            # Universal AI Gatekeeper: filter out irrelevant/footer/article/wrong-industry noise for ANY query
            update_job(job_id, progress=92)
            merged = await curate_leads_with_llm(merged, query=query, city=city, settings=settings)

            merged.sort(key=lambda x: (x["score"], len(x.get("sources") or []), len(x.get("mobiles") or [])), reverse=True)

            # 5. Global Cross-Scan Diff & CRM Duplicate Awareness
            prev_fps = get_previous_fingerprints(query, city, exclude_job_id=job_id)
            tracked_map = get_tracked_crm_fingerprints()
            new_count = 0
            for lead in merged:
                fp = lead.get("fingerprint") or ""
                if prev_fps and fp and fp not in prev_fps:
                    lead["is_new_in_diff"] = True
                    new_count += 1
                # Carry over previous CRM tracking status so sales reps never call the same lead twice
                if fp and fp in tracked_map and lead.get("lead_status", "new") == "new":
                    lead["lead_status"] = tracked_map[fp]

            replace_job_leads(job_id, merged)

        # Optional Webhook / Telegram notification on completion
        wh_url = (settings.get("webhook_url") or "").strip()
        tg_token = (settings.get("telegram_bot_token") or "").strip()
        tg_chat = (settings.get("telegram_chat_id") or "").strip()
        if wh_url or (tg_token and tg_chat):
            from .security import is_safe_public_url

            hot_leads = [l for l in merged if l.get("mobiles") and (l.get("score", 0) >= 60 or len(l.get("sources") or []) >= 2)]
            summary_text = (
                f"🎯 اسکن رادار لید تکمیل شد\n"
                f"صنف: {query} | شهر: {city}\n"
                f"کل لید یکتا: {len(merged)} | لید داغ: {len(hot_leads)} | جدید: {new_count}"
            )
            async with httpx.AsyncClient(timeout=10.0) as notify_client:
                if wh_url and is_safe_public_url(wh_url):
                    try:
                        await notify_client.post(
                            wh_url,
                            json={
                                "event": "radar_lead.scan_completed",
                                "job_id": job_id,
                                "query": query,
                                "city": city,
                                "merged_count": len(merged),
                                "hot_count": len(hot_leads),
                                "new_count": new_count,
                                "summary": summary_text,
                            },
                        )
                    except Exception:
                        pass
                if tg_token and tg_chat:
                    try:
                        await notify_client.post(
                            f"https://api.telegram.org/bot{tg_token}/sendMessage",
                            json={"chat_id": tg_chat, "text": summary_text},
                        )
                    except Exception:
                        pass

        update_job(
            job_id,
            status="completed",
            progress=100,
            raw_count=len(raw_leads),
            merged_count=len(merged),
            new_since_last=new_count,
            source_statuses=source_statuses,
            completed_at=datetime.now(timezone.utc).isoformat(),
        )
    except Exception as exc:
        update_job(
            job_id,
            status="failed",
            error_message=str(exc)[:300],
            source_statuses=source_statuses,
        )
