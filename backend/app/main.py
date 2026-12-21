"""FastAPI entry point for Radar Lead."""
from __future__ import annotations

import asyncio
import json
import uuid
from pathlib import Path
from typing import Any

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .ai_helper import generate_outreach_message
from .database import (
    add_custom_vertical_source,
    bulk_update_lead_status,
    clear_search_cache,
    create_db_backup_bytes,
    create_job,
    delete_custom_vertical_source,
    delete_job,
    get_crm_leads,
    get_db_health,
    get_job,
    get_job_leads,
    get_lead_by_id,
    get_settings,
    init_db,
    list_custom_vertical_sources,
    list_jobs,
    optimize_db,
    restore_db_from_bytes,
    update_lead,
    update_settings,
)
from .exporter import build_csv_bytes, build_excel_bytes
from .runner import SOURCE_LABELS, request_cancel_job, run_discovery_job
from .security import rate_limiter
from .vertical_registry import GENERAL_DIRECTORIES, VERTICAL_REGISTRY

init_db()

app = FastAPI(title="Radar Lead API", version="1.0.0")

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
            "google_serp",
            "vertical_sites",
            "directories",
            "divar",
            "sheypoor",
        ]
    )
    custom_domains: list[str] = Field(default_factory=list)


class UpdateLeadRequest(BaseModel):
    lead_status: str | None = None
    notes: str | None = None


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


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"ok": True, "service": "radar-lead"}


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
        for _ in range(240):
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
    updated = update_lead(lead_id, lead_status=req.lead_status, notes=req.notes)
    if not updated:
        raise HTTPException(status_code=404, detail="Lead not found")
    return updated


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
