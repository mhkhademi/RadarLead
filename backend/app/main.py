"""FastAPI entry point for Radar Lead."""
from __future__ import annotations

import asyncio
import json
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .ai_helper import generate_outreach_message
from .auth import (
    PUBLIC_PATHS,
    clear_session_cookie,
    is_auth_enabled,
    is_request_authenticated,
    render_login_page,
    set_session_cookie,
    unauthorized_response,
    verify_password,
)
from .database import (
    add_custom_vertical_source,
    bulk_update_lead_status,
    clear_search_cache,
    create_db_backup_bytes,
    create_job,
    create_schedule,
    delete_custom_vertical_source,
    delete_job,
    delete_schedule,
    get_crm_leads,
    get_db_health,
    get_job,
    get_job_leads,
    get_lead_by_id,
    get_settings,
    init_db,
    list_custom_vertical_sources,
    list_jobs,
    list_schedules,
    mark_schedule_run,
    optimize_db,
    restore_db_from_bytes,
    update_lead,
    update_settings,
)
from .exporter import build_csv_bytes, build_excel_bytes
from .importer import import_leads_from_file
from .runner import SOURCE_LABELS, request_cancel_job, run_discovery_job
from .security import is_safe_public_url, rate_limiter
from .vertical_registry import GENERAL_DIRECTORIES, VERTICAL_REGISTRY

init_db()

async def _scheduler_loop() -> None:
    """Lightweight in-process scheduler checking due recurring scans every 60s."""
    while True:
        await asyncio.sleep(60)
        try:
            now = datetime.now(timezone.utc)
            for sch in list_schedules():
                if not sch.get("enabled"):
                    continue
                last_raw = sch.get("last_run_at")
                due = True
                if last_raw:
                    try:
                        last_dt = datetime.fromisoformat(last_raw)
                        if last_dt.tzinfo is None:
                            last_dt = last_dt.replace(tzinfo=timezone.utc)
                        elapsed_days = (now - last_dt).total_seconds() / 86400.0
                        due = elapsed_days >= float(sch.get("interval_days", 7))
                    except Exception:
                        due = True
                if not due:
                    continue
                job_id = str(uuid.uuid4())
                default_sources = list(SOURCE_LABELS.keys())
                create_job(
                    {
                        "id": job_id,
                        "query": sch["query"],
                        "city": sch["city"],
                        "sources": default_sources,
                        "status": "queued",
                        "progress": 0,
                    }
                )
                mark_schedule_run(sch["id"])
                asyncio.create_task(
                    run_discovery_job(
                        job_id=job_id,
                        query=sch["query"],
                        city=sch["city"],
                        sources=default_sources,
                        scan_depth=sch.get("scan_depth", "standard"),
                    )
                )
        except Exception:
            pass


@asynccontextmanager
async def lifespan(_app: FastAPI):
    task = asyncio.create_task(_scheduler_loop())
    try:
        yield
    finally:
        task.cancel()


app = FastAPI(title="Radar Lead API", version="1.9.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:8000",
        "http://localhost:8000",
        "http://127.0.0.1:5173",
        "http://localhost:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_headers_and_rate_limit(request: Request, call_next):
    client_ip = request.client.host if request.client else "local"
    path = request.url.path
    method = request.method

    # Server-side password gate: blocks ALL pages, assets, and /api/* unless authenticated
    if is_auth_enabled() and path not in PUBLIC_PATHS and not is_request_authenticated(request):
        return unauthorized_response(request)

    # Lightweight sliding-window rate limiting on heavy/sensitive endpoints
    if method == "POST":
        if path == "/api/jobs" or path.endswith("/rescan"):
            if not rate_limiter.allow(f"jobs:{client_ip}", max_requests=10, window_sec=60.0):
                return Response(
                    content='{"detail":"تعداد درخواست‌های اسکن زیاد است؛ کمی صبر کنید."}',
                    status_code=429,
                    media_type="application/json",
                )
        elif path == "/api/db/restore":
            if not rate_limiter.allow(f"restore:{client_ip}", max_requests=5, window_sec=60.0):
                return Response(
                    content='{"detail":"تعداد درخواست‌های بازیابی زیاد است؛ کمی صبر کنید."}',
                    status_code=429,
                    media_type="application/json",
                )
        elif path.endswith("/outreach"):
            if not rate_limiter.allow(f"outreach:{client_ip}", max_requests=20, window_sec=60.0):
                return Response(
                    content='{"detail":"تعداد درخواست‌های پیام‌ساز زیاد است؛ کمی صبر کنید."}',
                    status_code=429,
                    media_type="application/json",
                )

    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    return response


class CreateJobRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=120)
    city: str = Field(..., min_length=2, max_length=80)
    scan_depth: str = Field(default="standard")  # fast | standard | deep
    sources: list[str] = Field(
        default_factory=lambda: [
            "ai_search",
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
        ]
    )
    custom_domains: list[str] = Field(default_factory=list)


class UpdateLeadRequest(BaseModel):
    lead_status: str | None = None
    notes: str | None = None
    tags: list[str] | None = None


class BulkUpdateLeadsRequest(BaseModel):
    lead_ids: list[str] = Field(..., min_length=1, max_length=500)
    lead_status: str


class OutreachRequest(BaseModel):
    channel: str = Field(default="whatsapp")  # whatsapp | sms | instagram
    offer: str = Field(default="معرفی خدمات و همکاری حرفه‌ای")


class AddVerticalSourceRequest(BaseModel):
    vertical_key: str = Field(..., min_length=1, max_length=60)
    vertical_label: str = Field(..., min_length=1, max_length=60)
    domain: str = Field(..., min_length=3, max_length=120)
    site_name: str = Field(..., min_length=1, max_length=80)


class CreateScheduleRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=120)
    city: str = Field(..., min_length=2, max_length=80)
    scan_depth: str = Field(default="standard")
    interval_days: int = Field(default=7, ge=1, le=90)


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"ok": True, "service": "radar-lead"}


@app.get("/login")
def login_page(request: Request):
    if not is_auth_enabled() or is_request_authenticated(request):
        return RedirectResponse(url="/", status_code=303)
    return render_login_page()


@app.post("/api/auth/login")
async def api_login(request: Request):
    from urllib.parse import parse_qs

    client_ip = request.client.host if request.client else "local"
    if not rate_limiter.allow(f"login:{client_ip}", max_requests=5, window_sec=60.0):
        return render_login_page("تعداد تلاش‌ها زیاد است؛ یک دقیقه صبر کنید.")
    if not is_auth_enabled():
        return RedirectResponse(url="/", status_code=303)
    raw = (await request.body()).decode("utf-8", errors="ignore")
    password = ""
    if "application/json" in (request.headers.get("content-type") or ""):
        try:
            password = str(json.loads(raw).get("password") or "")
        except Exception:
            password = ""
    else:
        parsed = parse_qs(raw, keep_blank_values=True)
        password = (parsed.get("password") or [""])[0]
    if not verify_password(password):
        return render_login_page("رمز عبور اشتباه است.")
    resp = RedirectResponse(url="/", status_code=303)
    set_session_cookie(resp, request)
    return resp


@app.post("/api/auth/logout")
def api_logout():
    resp = RedirectResponse(url="/login", status_code=303)
    clear_session_cookie(resp)
    return resp


@app.get("/api/db/health")
def db_health() -> dict[str, Any]:
    return get_db_health()


@app.post("/api/db/optimize")
def db_optimize() -> dict[str, Any]:
    return optimize_db()


@app.post("/api/db/cache/clear")
def db_clear_cache() -> dict[str, Any]:
    deleted = clear_search_cache()
    return {"cleared": deleted}


@app.get("/api/db/backup")
def db_backup(portable: bool = False):
    from datetime import datetime

    content = create_db_backup_bytes(include_secrets=not portable)
    suffix = "portable" if portable else "full"
    fname = f"radar-lead-{suffix}-{datetime.now().strftime('%Y%m%d-%H%M')}.db"
    return Response(
        content=content,
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{fname}"'},
    )


@app.post("/api/db/restore")
async def db_restore(request: Request) -> dict[str, Any]:
    raw = await request.body()
    if len(raw) > 50 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large (max 50MB)")
    try:
        health_info = restore_db_from_bytes(raw)
        return {"ok": True, "health": health_info}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/jobs/{job_id}/cancel")
def api_cancel_job(job_id: str) -> dict[str, Any]:
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    request_cancel_job(job_id)
    return {"cancelling": True}


@app.get("/api/meta")
def meta() -> dict[str, Any]:
    return {
        "sources": [
            {"id": k, "label": v}
            for k, v in SOURCE_LABELS.items()
        ],
        "vertical_registry": VERTICAL_REGISTRY,
        "general_directories": GENERAL_DIRECTORIES,
        "custom_vertical_sources": list_custom_vertical_sources(),
        "auth_enabled": is_auth_enabled(),
    }


@app.post("/api/jobs")
def create_and_start_job(req: CreateJobRequest, bg: BackgroundTasks) -> dict[str, Any]:
    job_id = str(uuid.uuid4())
    valid_sources = [s for s in req.sources if s in SOURCE_LABELS]
    if not valid_sources:
        valid_sources = ["maps_osm", "google_serp", "vertical_sites"]

    create_job(
        {
            "id": job_id,
            "query": req.query.strip(),
            "city": req.city.strip(),
            "sources": valid_sources,
            "custom_domains": [d.strip() for d in req.custom_domains if d.strip()],
            "status": "queued",
            "progress": 0,
        }
    )

    bg.add_task(
        asyncio.run,
        run_discovery_job(
            job_id=job_id,
            query=req.query.strip(),
            city=req.city.strip(),
            sources=valid_sources,
            custom_domains=[d.strip() for d in req.custom_domains if d.strip()],
            scan_depth=req.scan_depth,
        ),
    )
    return get_job(job_id) or {"id": job_id}


@app.get("/api/jobs")
def api_list_jobs() -> list[dict[str, Any]]:
    return list_jobs(limit=60)


@app.get("/api/jobs/{job_id}")
def api_get_job(job_id: str) -> dict[str, Any]:
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@app.delete("/api/jobs/{job_id}")
def api_delete_job(job_id: str) -> dict[str, Any]:
    ok = delete_job(job_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"deleted": True}


@app.get("/api/jobs/{job_id}/stream")
async def stream_job_progress(job_id: str):
    async def event_gen():
        last_payload = ""
        for _ in range(900):  # up to ~12 minutes for deep multi-source scans
            job = get_job(job_id)
            if not job:
                yield f"data: {json.dumps({'error': 'not_found'}, ensure_ascii=False)}\n\n"
                break
            payload = json.dumps(job, ensure_ascii=False)
            if payload != last_payload:
                yield f"data: {payload}\n\n"
                last_payload = payload
            if job.get("status") in ("completed", "failed", "cancelled"):
                break
            await asyncio.sleep(0.8)

    return StreamingResponse(
        event_gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/api/jobs/{job_id}/leads")
def api_get_leads(job_id: str) -> dict[str, Any]:
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    leads = get_job_leads(job_id)
    return {"job": job, "leads": leads}


@app.patch("/api/leads/{lead_id}")
def api_update_lead(lead_id: str, req: UpdateLeadRequest) -> dict[str, Any]:
    updated = update_lead(lead_id, lead_status=req.lead_status, notes=req.notes, tags=req.tags)
    if not updated:
        raise HTTPException(status_code=404, detail="Lead not found")
    return updated


@app.post("/api/jobs/import")
async def api_import_leads(
    request: Request,
    filename: str = "leads.csv",
    city: str = "نامشخص",
    category: str = "لیست ورودی",
) -> dict[str, Any]:
    from .database import replace_job_leads, update_job

    raw = await request.body()
    if not raw or len(raw) > 15 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="حجم فایل نامعتبر است (حداکثر ۱۵ مگابایت).")
    raw_count, merged = import_leads_from_file(
        filename=filename, raw_bytes=raw, default_city=city, category=category
    )
    if raw_count == 0:
        raise HTTPException(status_code=400, detail="هیچ رکورد معتبری در فایل پیدا نشد.")

    job_id = str(uuid.uuid4())
    create_job(
        {
            "id": job_id,
            "query": category.strip() or "لیست ورودی",
            "city": city.strip() or "نامشخص",
            "sources": ["imported"],
            "status": "completed",
            "progress": 100,
            "source_statuses": {
                "imported": {
                    "label": "فایل ورودی (Excel/CSV)",
                    "status": "done",
                    "count": len(merged),
                    "note": f"از {raw_count} ردیف خام ← {len(merged)} لید یکتا و تمیز",
                }
            },
        }
    )
    replace_job_leads(job_id, merged)
    update_job(job_id, raw_count=raw_count, merged_count=len(merged), progress=100, status="completed")
    return {"job": get_job(job_id), "raw_count": raw_count, "merged_count": len(merged)}


@app.get("/api/jobs/diff")
def api_diff_jobs(base_id: str, target_id: str) -> dict[str, Any]:
    base_job = get_job(base_id)
    target_job = get_job(target_id)
    if not base_job or not target_job:
        raise HTTPException(status_code=404, detail="یکی از اسکن‌های انتخاب‌شده پیدا نشد.")

    base_leads = get_job_leads(base_id)
    target_leads = get_job_leads(target_id)

    def _key(l: dict[str, Any]) -> str:
        return (l.get("fingerprint") or l.get("normalized_name") or l.get("name") or "").strip().lower()

    base_map = {_key(l): l for l in base_leads if _key(l)}
    target_map = {_key(l): l for l in target_leads if _key(l)}

    added = [l for k, l in target_map.items() if k not in base_map]
    removed = [l for k, l in base_map.items() if k not in target_map]
    phone_changed = []
    unchanged = 0
    for k, tl in target_map.items():
        if k in base_map:
            bl = base_map[k]
            bp = (sorted(bl.get("mobiles") or []), sorted(bl.get("landlines") or []))
            tp = (sorted(tl.get("mobiles") or []), sorted(tl.get("landlines") or []))
            if bp != tp:
                phone_changed.append(
                    {
                        "name": tl.get("name"),
                        "old_mobiles": bp[0],
                        "new_mobiles": tp[0],
                        "old_landlines": bp[1],
                        "new_landlines": tp[1],
                    }
                )
            else:
                unchanged += 1

    return {
        "base": {"id": base_id, "query": base_job["query"], "city": base_job["city"], "count": len(base_leads)},
        "target": {"id": target_id, "query": target_job["query"], "city": target_job["city"], "count": len(target_leads)},
        "added": added[:100],
        "removed": removed[:100],
        "phone_changed": phone_changed[:100],
        "unchanged_count": unchanged,
    }


@app.post("/api/integrations/test")
async def api_test_integrations() -> dict[str, Any]:
    import httpx

    settings = get_settings(mask_secrets=False)
    results: dict[str, Any] = {}
    wh = (settings.get("webhook_url") or "").strip()
    tg_token = (settings.get("telegram_bot_token") or "").strip()
    tg_chat = (settings.get("telegram_chat_id") or "").strip()

    async with httpx.AsyncClient(timeout=12.0) as client:
        if wh:
            if not is_safe_public_url(wh):
                results["webhook"] = "آدرس وب‌هوک نامعتبر یا داخلی است (SSRF مسدود شد)."
            else:
                try:
                    r = await client.post(wh, json={"event": "radar_lead.test", "message": "تست اتصال موفق از رادار لید ✅"})
                    results["webhook"] = f"پاسخ: HTTP {r.status_code}"
                except Exception as exc:
                    results["webhook"] = f"خطا: {str(exc)[:60]}"
        if tg_token and tg_chat:
            try:
                r = await client.post(
                    f"https://api.telegram.org/bot{tg_token}/sendMessage",
                    json={"chat_id": tg_chat, "text": "✅ تست اتصال موفق از سامانه رادار لید (Radar Lead)"},
                )
                results["telegram"] = "پیام تست ارسال شد ✅" if r.status_code == 200 else f"خطا: HTTP {r.status_code}"
            except Exception as exc:
                results["telegram"] = f"خطا: {str(exc)[:60]}"
    if not results:
        results["info"] = "هیچ وب‌هوک یا بات تلگرامی ثبت نشده است."
    return results


@app.post("/api/leads/bulk-status")
def api_bulk_update_leads(req: BulkUpdateLeadsRequest) -> dict[str, Any]:
    count = bulk_update_lead_status(req.lead_ids, req.lead_status)
    return {"updated": count, "lead_status": req.lead_status}


@app.post("/api/leads/{lead_id}/outreach")
async def api_generate_outreach(lead_id: str, req: OutreachRequest) -> dict[str, Any]:
    lead = get_lead_by_id(lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    settings = get_settings(mask_secrets=False)
    return await generate_outreach_message(lead, req.channel, req.offer, settings)


@app.get("/api/crm/leads")
def api_crm_leads(status: str = "all") -> dict[str, Any]:
    return get_crm_leads(status_filter=status)


@app.post("/api/jobs/{job_id}/rescan")
def api_rescan_job(job_id: str, bg: BackgroundTasks) -> dict[str, Any]:
    old_job = get_job(job_id)
    if not old_job:
        raise HTTPException(status_code=404, detail="Job not found")
    new_job_id = str(uuid.uuid4())
    valid_sources = [s for s in (old_job.get("sources") or []) if s in SOURCE_LABELS]
    if not valid_sources:
        valid_sources = ["ai_search", "maps_osm", "google_serp", "vertical_sites"]
    custom_domains = old_job.get("custom_domains") or []

    create_job(
        {
            "id": new_job_id,
            "query": old_job["query"],
            "city": old_job["city"],
            "sources": valid_sources,
            "custom_domains": custom_domains,
            "status": "queued",
            "progress": 0,
        }
    )
    bg.add_task(
        asyncio.run,
        run_discovery_job(
            job_id=new_job_id,
            query=old_job["query"],
            city=old_job["city"],
            sources=valid_sources,
            custom_domains=custom_domains,
        ),
    )
    return get_job(new_job_id) or {"id": new_job_id}


@app.get("/api/jobs/{job_id}/export/excel")
def export_excel(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    leads = get_job_leads(job_id)
    content = build_excel_bytes(job, leads)
    filename = f"radar-lead-{job_id[:8]}.xlsx"
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/api/jobs/{job_id}/export/csv")
def export_csv(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    leads = get_job_leads(job_id)
    content = build_csv_bytes(leads)
    filename = f"radar-lead-{job_id[:8]}.csv"
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/api/settings")
def api_get_settings() -> dict[str, Any]:
    return get_settings(mask_secrets=True)


@app.put("/api/settings")
def api_update_settings(updates: dict[str, Any]) -> dict[str, Any]:
    return update_settings(updates)


@app.post("/api/vertical-sources")
def api_add_vertical(req: AddVerticalSourceRequest) -> dict[str, Any]:
    return add_custom_vertical_source(
        req.vertical_key, req.vertical_label, req.domain, req.site_name
    )


@app.delete("/api/vertical-sources/{source_id}")
def api_delete_vertical(source_id: int) -> dict[str, Any]:
    ok = delete_custom_vertical_source(source_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Not found")
    return {"deleted": True}


@app.get("/api/schedules")
def api_list_schedules() -> list[dict[str, Any]]:
    return list_schedules()


@app.post("/api/schedules")
def api_create_schedule(req: CreateScheduleRequest) -> dict[str, Any]:
    return create_schedule(
        schedule_id=str(uuid.uuid4()),
        query=req.query,
        city=req.city,
        scan_depth=req.scan_depth,
        interval_days=req.interval_days,
    )


@app.delete("/api/schedules/{schedule_id}")
def api_delete_schedule(schedule_id: str) -> dict[str, Any]:
    ok = delete_schedule(schedule_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Schedule not found")
    return {"deleted": True}


# Serve built frontend in production
DIST_DIR = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if DIST_DIR.exists():
    app.mount("/assets", StaticFiles(directory=str(DIST_DIR / "assets")), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        target = DIST_DIR / full_path
        if full_path and target.exists() and target.is_file():
            return FileResponse(str(target))
        return FileResponse(str(DIST_DIR / "index.html"))
