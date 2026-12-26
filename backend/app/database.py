"""SQLite database layer with WAL mode, composite indexes, DPAPI secret encryption, and safe batch writes."""
from __future__ import annotations

import base64
import ctypes
import ctypes.wintypes
import json
import os
import sqlite3
import threading
from datetime import datetime, timezone
from typing import Any

from .config import DB_PATH, DEFAULT_SETTINGS

_lock = threading.RLock()

SECRET_KEYS = frozenset(
    {
        "llm_api_key",
        "serper_api_key",
        "google_cse_api_key",
        "neshan_api_key",
        "balad_api_key",
        "divar_cookie",
        "sheypoor_cookie",
        "telegram_bot_token",
    }
)

ALLOWED_JOB_FIELDS = frozenset(
    {
        "query",
        "city",
        "expanded_keywords",
        "negative_keywords",
        "sources",
        "custom_domains",
        "status",
        "progress",
        "raw_count",
        "merged_count",
        "new_since_last",
        "source_statuses",
        "error_message",
        "completed_at",
    }
)

ALLOWED_LEAD_STATUSES = frozenset({"new", "contacted", "followup", "won", "irrelevant"})


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


# ---------------------------------------------------------------------------
# Windows DPAPI encryption for local secrets (zero external dependencies)
# ---------------------------------------------------------------------------
class _DATA_BLOB(ctypes.Structure):
    _fields_ = [
        ("cbData", ctypes.wintypes.DWORD),
        ("pbData", ctypes.POINTER(ctypes.c_char)),
    ]


def _dpapi_encrypt(plaintext: str) -> str:
    if not plaintext:
        return ""
    if os.name != "nt":
        return plaintext
    try:
        raw = plaintext.encode("utf-8")
        buf = ctypes.create_string_buffer(raw, len(raw))
        blob_in = _DATA_BLOB(len(raw), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))
        blob_out = _DATA_BLOB()
        ok = ctypes.windll.crypt32.CryptProtectData(
            ctypes.byref(blob_in), "RadarLeadSecret", None, None, None, 0, ctypes.byref(blob_out)
        )
        if not ok:
            return plaintext
        try:
            enc = ctypes.string_at(blob_out.pbData, blob_out.cbData)
            return "dpapi:" + base64.b64encode(enc).decode("ascii")
        finally:
            ctypes.windll.kernel32.LocalFree(blob_out.pbData)
    except Exception:
        return plaintext


def _dpapi_decrypt(stored: str) -> str:
    if not stored or not stored.startswith("dpapi:"):
        return stored
    if os.name != "nt":
        return ""
    try:
        enc = base64.b64decode(stored[6:])
        buf = ctypes.create_string_buffer(enc, len(enc))
        blob_in = _DATA_BLOB(len(enc), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))
        blob_out = _DATA_BLOB()
        ok = ctypes.windll.crypt32.CryptUnprotectData(
            ctypes.byref(blob_in), None, None, None, None, 0, ctypes.byref(blob_out)
        )
        if not ok:
            return ""
        try:
            dec = ctypes.string_at(blob_out.pbData, blob_out.cbData)
            return dec.decode("utf-8")
        finally:
            ctypes.windll.kernel32.LocalFree(blob_out.pbData)
    except Exception:
        return ""


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False, timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("PRAGMA busy_timeout=5000;")
    conn.execute("PRAGMA temp_store=MEMORY;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def init_db() -> None:
    with _lock:
        conn = get_conn()
        try:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS jobs (
                    id TEXT PRIMARY KEY,
                    query TEXT NOT NULL,
                    city TEXT NOT NULL,
                    expanded_keywords TEXT NOT NULL DEFAULT '[]',
                    negative_keywords TEXT NOT NULL DEFAULT '[]',
                    sources TEXT NOT NULL DEFAULT '[]',
                    custom_domains TEXT NOT NULL DEFAULT '[]',
                    status TEXT NOT NULL DEFAULT 'queued',
                    progress INTEGER NOT NULL DEFAULT 0,
                    raw_count INTEGER NOT NULL DEFAULT 0,
                    merged_count INTEGER NOT NULL DEFAULT 0,
                    new_since_last INTEGER NOT NULL DEFAULT 0,
                    source_statuses TEXT NOT NULL DEFAULT '{}',
                    error_message TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    completed_at TEXT
                );

                CREATE TABLE IF NOT EXISTS leads (
                    id TEXT PRIMARY KEY,
                    job_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    normalized_name TEXT NOT NULL,
                    category TEXT DEFAULT '',
                    city TEXT NOT NULL,
                    mobiles TEXT NOT NULL DEFAULT '[]',
                    landlines TEXT NOT NULL DEFAULT '[]',
                    valid_city_landline INTEGER NOT NULL DEFAULT 0,
                    emails TEXT NOT NULL DEFAULT '[]',
                    address TEXT DEFAULT '',
                    lat REAL,
                    lng REAL,
                    website TEXT DEFAULT '',
                    website_alive INTEGER,
                    instagram TEXT DEFAULT '',
                    telegram TEXT DEFAULT '',
                    whatsapp TEXT DEFAULT '',
                    eitaa TEXT DEFAULT '',
                    rubika TEXT DEFAULT '',
                    bale TEXT DEFAULT '',
                    linkedin TEXT DEFAULT '',
                    description TEXT DEFAULT '',
                    sources TEXT NOT NULL DEFAULT '[]',
                    source_urls TEXT NOT NULL DEFAULT '[]',
                    primary_source TEXT DEFAULT '',
                    score INTEGER NOT NULL DEFAULT 0 CHECK (score >= 0 AND score <= 100),
                    confidence REAL NOT NULL DEFAULT 0.0,
                    lead_status TEXT NOT NULL DEFAULT 'new',
                    notes TEXT DEFAULT '',
                    is_new_in_diff INTEGER NOT NULL DEFAULT 0,
                    needs_login_for_contact INTEGER NOT NULL DEFAULT 0,
                    fingerprint TEXT DEFAULT '',
                    signals TEXT NOT NULL DEFAULT '[]',
                    tags TEXT NOT NULL DEFAULT '[]',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS schedules (
                    id TEXT PRIMARY KEY,
                    query TEXT NOT NULL,
                    city TEXT NOT NULL,
                    scan_depth TEXT NOT NULL DEFAULT 'standard',
                    interval_days INTEGER NOT NULL DEFAULT 7,
                    enabled INTEGER NOT NULL DEFAULT 1,
                    last_run_at TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS custom_vertical_sources (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    vertical_key TEXT NOT NULL,
                    vertical_label TEXT NOT NULL,
                    domain TEXT NOT NULL,
                    site_name TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS search_cache (
                    cache_key TEXT PRIMARY KEY,
                    payload TEXT NOT NULL,
                    created_at REAL NOT NULL
                );

                -- Composite & performance indexes
                CREATE INDEX IF NOT EXISTS idx_leads_job ON leads(job_id);
                CREATE INDEX IF NOT EXISTS idx_leads_job_score ON leads(job_id, score DESC, name ASC);
                CREATE INDEX IF NOT EXISTS idx_leads_score ON leads(score DESC);
                CREATE INDEX IF NOT EXISTS idx_leads_fp ON leads(fingerprint);
                CREATE UNIQUE INDEX IF NOT EXISTS idx_leads_unique_job_fp
                    ON leads(job_id, fingerprint) WHERE fingerprint != '';
                CREATE INDEX IF NOT EXISTS idx_jobs_query_city ON jobs(query, city, created_at DESC);
                """
            )
            conn.commit()
            # Safe schema migration: add `tags` column if upgrading from <= v1.5.0
            lead_cols = {r[1] for r in conn.execute("PRAGMA table_info(leads)").fetchall()}
            if "tags" not in lead_cols:
                conn.execute("ALTER TABLE leads ADD COLUMN tags TEXT NOT NULL DEFAULT '[]'")
                conn.commit()
            if "signals" not in lead_cols:
                conn.execute("ALTER TABLE leads ADD COLUMN signals TEXT NOT NULL DEFAULT '[]'")
                conn.commit()
            _migrate_plaintext_secrets_and_cleanup(conn)
        finally:
            conn.close()


def _migrate_plaintext_secrets_and_cleanup(conn: sqlite3.Connection) -> None:
    """Encrypt any plaintext secrets in-place with DPAPI and remove empty secret rows."""
    now = _utc_now()
    rows = conn.execute("SELECT key, value FROM settings").fetchall()
    changed = False
    for row in rows:
        key = row["key"]
        if key not in SECRET_KEYS:
            continue
        try:
            raw_val = json.loads(row["value"])
        except Exception:
            raw_val = row["value"]
        if not isinstance(raw_val, str) or not raw_val.strip():
            conn.execute("DELETE FROM settings WHERE key = ?", (key,))
            changed = True
        elif not raw_val.startswith("dpapi:"):
            enc = _dpapi_encrypt(raw_val)
            if enc != raw_val:
                conn.execute(
                    "UPDATE settings SET value = ?, updated_at = ? WHERE key = ?",
                    (json.dumps(enc, ensure_ascii=False), now, key),
                )
                changed = True
    if changed:
        conn.commit()


def optimize_db() -> dict[str, Any]:
    """Run integrity check, remove empty secret rows, purge expired cache, PRAGMA optimize, and VACUUM."""
    import time

    with _lock:
        conn = get_conn()
        try:
            _migrate_plaintext_secrets_and_cleanup(conn)
            conn.execute("DELETE FROM search_cache WHERE created_at < ?", (time.time() - 86400,))
            conn.execute("PRAGMA optimize;")
            conn.commit()
            # VACUUM cannot run inside a transaction
            conn.isolation_level = None
            conn.execute("VACUUM;")
            conn.isolation_level = ""
            integrity = conn.execute("PRAGMA integrity_check;").fetchone()[0]
            freelist = conn.execute("PRAGMA freelist_count;").fetchone()[0]
            journal = conn.execute("PRAGMA journal_mode;").fetchone()[0]
            counts = {
                t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                for t in ("settings", "jobs", "leads", "custom_vertical_sources", "search_cache")
            }
        finally:
            conn.close()
    size_kb = round(DB_PATH.stat().st_size / 1024, 1) if DB_PATH.exists() else 0.0
    return {
        "integrity": integrity,
        "journal_mode": journal,
        "freelist_count": freelist,
        "size_kb": size_kb,
        "counts": counts,
    }


def get_db_health() -> dict[str, Any]:
    with _lock:
        conn = get_conn()
        try:
            integrity = conn.execute("PRAGMA integrity_check;").fetchone()[0]
            freelist = conn.execute("PRAGMA freelist_count;").fetchone()[0]
            journal = conn.execute("PRAGMA journal_mode;").fetchone()[0]
            counts = {
                t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                for t in ("settings", "jobs", "leads", "custom_vertical_sources", "search_cache")
            }
            indexes = [
                r[0]
                for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='index' AND sql IS NOT NULL ORDER BY name"
                ).fetchall()
            ]
        finally:
            conn.close()
    size_kb = round(DB_PATH.stat().st_size / 1024, 1) if DB_PATH.exists() else 0.0
    return {
        "integrity": integrity,
        "journal_mode": journal,
        "freelist_count": freelist,
        "size_kb": size_kb,
        "counts": counts,
        "indexes": indexes,
    }


def get_cache(cache_key: str, ttl_sec: int = 86400) -> Any | None:
    import time

    now = time.time()
    with _lock:
        conn = get_conn()
        try:
            row = conn.execute(
                "SELECT payload, created_at FROM search_cache WHERE cache_key = ?",
                (cache_key,),
            ).fetchone()
            if not row:
                return None
            if now - float(row["created_at"]) > ttl_sec:
                conn.execute("DELETE FROM search_cache WHERE cache_key = ?", (cache_key,))
                conn.commit()
                return None
            try:
                return json.loads(row["payload"])
            except Exception:
                return None
        finally:
            conn.close()


def set_cache(cache_key: str, payload: Any) -> None:
    import time

    with _lock:
        conn = get_conn()
        try:
            conn.execute(
                """
                INSERT INTO search_cache (cache_key, payload, created_at)
                VALUES (?, ?, ?)
                ON CONFLICT(cache_key) DO UPDATE SET payload=excluded.payload, created_at=excluded.created_at
                """,
                (cache_key, json.dumps(payload, ensure_ascii=False), time.time()),
            )
            conn.commit()
        finally:
            conn.close()


def clear_search_cache() -> int:
    with _lock:
        conn = get_conn()
        try:
            cur = conn.execute("DELETE FROM search_cache")
            conn.commit()
            return cur.rowcount
        finally:
            conn.close()


def create_db_backup_bytes(include_secrets: bool = True) -> bytes:
    """Create a consistent online SQLite backup and return its raw bytes.

    When `include_secrets=False`, strips API keys and session cookies from the backup copy
    so it can be safely transferred to another computer/OS (since DPAPI keys only open on the
    original Windows user account).
    """
    import tempfile

    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        tmp_path = tmp.name
    try:
        with _lock:
            src = get_conn()
            dst = sqlite3.connect(tmp_path)
            try:
                src.backup(dst)
                if not include_secrets:
                    placeholders = ",".join("?" for _ in SECRET_KEYS)
                    dst.execute(f"DELETE FROM settings WHERE key IN ({placeholders})", list(SECRET_KEYS))
                    dst.execute("DELETE FROM search_cache")
                    dst.commit()
                    dst.isolation_level = None
                    dst.execute("VACUUM;")
                else:
                    dst.commit()
            finally:
                dst.close()
                src.close()
        with open(tmp_path, "rb") as f:
            return f.read()
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                pass


def restore_db_from_bytes(raw_bytes: bytes) -> dict[str, Any]:
    """Validate an uploaded SQLite DB file in a temp location, then safely replace DB_PATH."""
    import shutil
    import tempfile

    if not raw_bytes or not raw_bytes.startswith(b"SQLite format 3\x00"):
        raise ValueError("فایل آپلودشده یک دیتابیس معتبر SQLite نیست.")

    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        tmp_path = tmp.name
        tmp.write(raw_bytes)

    try:
        check_conn = sqlite3.connect(tmp_path)
        try:
            res = check_conn.execute("PRAGMA integrity_check;").fetchone()[0]
            if res != "ok":
                raise ValueError(f"یکپارچگی فایل بکاپ نامعتبر است: {res}")
            tables = {
                r[0]
                for r in check_conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
            }
            if not {"jobs", "leads", "settings"}.issubset(tables):
                raise ValueError("ساختار جداول فایل بکاپ با رادار لید مطابقت ندارد.")
        finally:
            check_conn.close()

        with _lock:
            # Remove stale WAL/SHM before replacing
            for suf in ("-wal", "-shm"):
                side = str(DB_PATH) + suf
                if os.path.exists(side):
                    try:
                        os.remove(side)
                    except Exception:
                        pass
            shutil.copyfile(tmp_path, str(DB_PATH))
        init_db()
        return get_db_health()
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                pass


def get_settings(mask_secrets: bool = False) -> dict[str, Any]:
    with _lock:
        conn = get_conn()
        try:
            rows = conn.execute("SELECT key, value FROM settings").fetchall()
        finally:
            conn.close()

    data = dict(DEFAULT_SETTINGS)
    for row in rows:
        try:
            val = json.loads(row["value"])
        except Exception:
            val = row["value"]
        if row["key"] in SECRET_KEYS and isinstance(val, str):
            val = _dpapi_decrypt(val)
        data[row["key"]] = val

    if mask_secrets:
        masked = dict(data)
        for k in SECRET_KEYS:
            val = str(masked.get(k) or "")
            if val:
                masked[f"{k}_set"] = True
                masked[k] = "" if len(val) < 8 else (val[:4] + "..." + val[-4:])
            else:
                masked[f"{k}_set"] = False
                masked[k] = ""
        return masked
    return data


def update_settings(updates: dict[str, Any]) -> dict[str, Any]:
    now = _utc_now()
    with _lock:
        conn = get_conn()
        try:
            for key, value in updates.items():
                if key not in DEFAULT_SETTINGS:
                    continue
                if key in SECRET_KEYS:
                    if isinstance(value, str) and "..." in value and len(value) < 20:
                        # Ignore masked preview sent back by UI
                        continue
                    cleaned = value.strip() if isinstance(value, str) else ""
                    if not cleaned:
                        conn.execute("DELETE FROM settings WHERE key = ?", (key,))
                        continue
                    stored_val = _dpapi_encrypt(cleaned)
                else:
                    stored_val = value
                conn.execute(
                    """
                    INSERT INTO settings (key, value, updated_at)
                    VALUES (?, ?, ?)
                    ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at
                    """,
                    (key, json.dumps(stored_val, ensure_ascii=False), now),
                )
            conn.commit()
        finally:
            conn.close()
    return get_settings(mask_secrets=True)


def create_job(job: dict[str, Any]) -> None:
    now = _utc_now()
    with _lock:
        conn = get_conn()
        try:
            conn.execute(
                """
                INSERT INTO jobs (
                    id, query, city, expanded_keywords, negative_keywords,
                    sources, custom_domains, status, progress, raw_count,
                    merged_count, new_since_last, source_statuses, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    job["id"],
                    job["query"],
                    job["city"],
                    json.dumps(job.get("expanded_keywords", []), ensure_ascii=False),
                    json.dumps(job.get("negative_keywords", []), ensure_ascii=False),
                    json.dumps(job.get("sources", []), ensure_ascii=False),
                    json.dumps(job.get("custom_domains", []), ensure_ascii=False),
                    job.get("status", "queued"),
                    job.get("progress", 0),
                    0,
                    0,
                    0,
                    json.dumps(job.get("source_statuses", {}), ensure_ascii=False),
                    now,
                    now,
                ),
            )
            conn.commit()
        finally:
            conn.close()


def update_job(job_id: str, **fields: Any) -> None:
    if not fields:
        return
    json_fields = {"expanded_keywords", "negative_keywords", "sources", "custom_domains", "source_statuses"}
    cols: list[str] = []
    vals: list[Any] = []
    for k, v in fields.items():
        if k not in ALLOWED_JOB_FIELDS:
            continue
        cols.append(f"{k} = ?")
        if k in json_fields:
            vals.append(json.dumps(v, ensure_ascii=False))
        else:
            vals.append(v)
    if not cols:
        return
    cols.append("updated_at = ?")
    vals.append(_utc_now())
    vals.append(job_id)

    with _lock:
        conn = get_conn()
        try:
            conn.execute(f"UPDATE jobs SET {', '.join(cols)} WHERE id = ?", vals)
            conn.commit()
        finally:
            conn.close()


def _row_to_job(row: sqlite3.Row) -> dict[str, Any]:
    d = dict(row)
    for k in ("expanded_keywords", "negative_keywords", "sources", "custom_domains", "source_statuses"):
        try:
            d[k] = json.loads(d[k])
        except Exception:
            d[k] = {} if k == "source_statuses" else []
    return d


def get_job(job_id: str) -> dict[str, Any] | None:
    with _lock:
        conn = get_conn()
        try:
            row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        finally:
            conn.close()
    return _row_to_job(row) if row else None


def list_jobs(limit: int = 50) -> list[dict[str, Any]]:
    with _lock:
        conn = get_conn()
        try:
            rows = conn.execute(
                "SELECT * FROM jobs ORDER BY created_at DESC LIMIT ?", (max(1, min(limit, 200)),)
            ).fetchall()
        finally:
            conn.close()
    return [_row_to_job(r) for r in rows]


def delete_job(job_id: str) -> bool:
    with _lock:
        conn = get_conn()
        try:
            cur = conn.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
            conn.commit()
            return cur.rowcount > 0
        finally:
            conn.close()


def get_previous_fingerprints(query: str, city: str, exclude_job_id: str) -> set[str]:
    """Global cross-scan dedup: return fingerprints of ALL leads previously discovered
    in the same city (regardless of exact query wording, e.g. 'وکیل' vs 'دفتر حقوقی').
    """
    with _lock:
        conn = get_conn()
        try:
            rows = conn.execute(
                """
                SELECT DISTINCT l.fingerprint
                FROM leads l
                JOIN jobs j ON j.id = l.job_id
                WHERE lower(trim(j.city)) = lower(trim(?))
                  AND j.id != ?
                  AND l.fingerprint != ''
                """,
                (city, exclude_job_id),
            ).fetchall()
        finally:
            conn.close()
    return {r["fingerprint"] for r in rows}


def get_tracked_crm_fingerprints() -> dict[str, str]:
    """Return {fingerprint: lead_status} for leads already tracked in CRM across all scans."""
    with _lock:
        conn = get_conn()
        try:
            rows = conn.execute(
                """
                SELECT fingerprint, lead_status
                FROM leads
                WHERE lead_status != 'new' AND fingerprint != ''
                ORDER BY updated_at DESC
                """
            ).fetchall()
        finally:
            conn.close()
    out: dict[str, str] = {}
    for r in rows:
        if r["fingerprint"] not in out:
            out[r["fingerprint"]] = r["lead_status"]
    return out


def replace_job_leads(job_id: str, leads: list[dict[str, Any]]) -> None:
    """Batch-insert clean, validated, unique leads for a job in a single transaction."""
    now = _utc_now()
    rows: list[tuple[Any, ...]] = []
    seen_fps: set[str] = set()

    for lead in leads:
        name = str(lead.get("name") or "").strip()
        if len(name) < 2:
            continue
        fp = str(lead.get("fingerprint") or "").strip()
        if fp:
            if fp in seen_fps:
                continue
            seen_fps.add(fp)
        score = max(0, min(100, int(lead.get("score", 0))))
        status = str(lead.get("lead_status") or "new")
        if status not in ALLOWED_LEAD_STATUSES:
            status = "new"

        rows.append(
            (
                lead["id"],
                job_id,
                name[:120],
                str(lead.get("normalized_name") or "").strip()[:120],
                str(lead.get("category") or "")[:60],
                str(lead.get("city") or "")[:80],
                json.dumps(lead.get("mobiles", []), ensure_ascii=False),
                json.dumps(lead.get("landlines", []), ensure_ascii=False),
                1 if lead.get("valid_city_landline") else 0,
                json.dumps(lead.get("emails", []), ensure_ascii=False),
                str(lead.get("address") or "")[:240],
                lead.get("lat"),
                lead.get("lng"),
                str(lead.get("website") or "")[:240],
                None if lead.get("website_alive") is None else (1 if lead.get("website_alive") else 0),
                str(lead.get("instagram") or "")[:240],
                str(lead.get("telegram") or "")[:240],
                str(lead.get("whatsapp") or "")[:240],
                str(lead.get("eitaa") or "")[:240],
                str(lead.get("rubika") or "")[:240],
                str(lead.get("bale") or "")[:240],
                str(lead.get("linkedin") or "")[:240],
                str(lead.get("description") or "")[:400],
                json.dumps(lead.get("sources", []), ensure_ascii=False),
                json.dumps(lead.get("source_urls", []), ensure_ascii=False),
                str(lead.get("primary_source") or "")[:40],
                score,
                float(lead.get("confidence", 0.0)),
                status,
                str(lead.get("notes") or "")[:1000],
                1 if lead.get("is_new_in_diff") else 0,
                1 if lead.get("needs_login_for_contact") else 0,
                fp,
                json.dumps(list(dict.fromkeys(lead.get("signals") or [])), ensure_ascii=False),
                json.dumps(list(dict.fromkeys(lead.get("tags") or [])), ensure_ascii=False),
                now,
                now,
            )
        )

    with _lock:
        conn = get_conn()
        try:
            conn.execute("DELETE FROM leads WHERE job_id = ?", (job_id,))
            if rows:
                conn.executemany(
                    """
                    INSERT INTO leads (
                        id, job_id, name, normalized_name, category, city,
                        mobiles, landlines, valid_city_landline, emails, address,
                        lat, lng, website, website_alive, instagram, telegram,
                        whatsapp, eitaa, rubika, bale, linkedin, description,
                        sources, source_urls, primary_source, score, confidence,
                        lead_status, notes, is_new_in_diff, needs_login_for_contact,
                        fingerprint, signals, tags, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    rows,
                )
            conn.commit()
        finally:
            conn.close()


def _row_to_lead(row: sqlite3.Row) -> dict[str, Any]:
    d = dict(row)
    for k in ("mobiles", "landlines", "emails", "sources", "source_urls", "tags", "signals"):
        if k in d:
            try:
                d[k] = json.loads(d[k])
            except Exception:
                d[k] = []
        else:
            d[k] = []
    d["valid_city_landline"] = bool(d.get("valid_city_landline"))
    d["is_new_in_diff"] = bool(d.get("is_new_in_diff"))
    d["needs_login_for_contact"] = bool(d.get("needs_login_for_contact"))
    if d.get("website_alive") is not None:
        d["website_alive"] = bool(d["website_alive"])
    return d


def get_job_leads(job_id: str) -> list[dict[str, Any]]:
    with _lock:
        conn = get_conn()
        try:
            rows = conn.execute(
                "SELECT * FROM leads WHERE job_id = ? ORDER BY score DESC, name ASC",
                (job_id,),
            ).fetchall()
        finally:
            conn.close()
    return [_row_to_lead(r) for r in rows]


def get_lead_by_id(lead_id: str) -> dict[str, Any] | None:
    with _lock:
        conn = get_conn()
        try:
            row = conn.execute("SELECT * FROM leads WHERE id = ?", (lead_id,)).fetchone()
        finally:
            conn.close()
    return _row_to_lead(row) if row else None


def get_crm_leads(status_filter: str = "all") -> dict[str, Any]:
    """Return all tracked leads (lead_status != 'new') across all jobs plus per-status counts."""
    with _lock:
        conn = get_conn()
        try:
            count_rows = conn.execute(
                """
                SELECT lead_status, COUNT(*) AS cnt
                FROM leads
                WHERE lead_status != 'new'
                GROUP BY lead_status
                """
            ).fetchall()
            counts = {r["lead_status"]: r["cnt"] for r in count_rows}

            if status_filter and status_filter != "all" and status_filter in ALLOWED_LEAD_STATUSES:
                rows = conn.execute(
                    """
                    SELECT l.*, j.query AS job_query, j.city AS job_city
                    FROM leads l
                    LEFT JOIN jobs j ON j.id = l.job_id
                    WHERE l.lead_status = ?
                    ORDER BY l.updated_at DESC
                    """,
                    (status_filter,),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT l.*, j.query AS job_query, j.city AS job_city
                    FROM leads l
                    LEFT JOIN jobs j ON j.id = l.job_id
                    WHERE l.lead_status != 'new'
                    ORDER BY l.updated_at DESC
                    """
                ).fetchall()
        finally:
            conn.close()

    items = []
    for r in rows:
        d = _row_to_lead(r)
        items.append(d)
    return {
        "counts": {
            "total": sum(counts.values()),
            "contacted": counts.get("contacted", 0),
            "followup": counts.get("followup", 0),
            "won": counts.get("won", 0),
            "irrelevant": counts.get("irrelevant", 0),
        },
        "leads": items,
    }


def update_lead(
    lead_id: str,
    lead_status: str | None = None,
    notes: str | None = None,
    tags: list[str] | None = None,
) -> dict[str, Any] | None:
    cols: list[str] = []
    vals: list[Any] = []
    if lead_status is not None and lead_status in ALLOWED_LEAD_STATUSES:
        cols.append("lead_status = ?")
        vals.append(lead_status)
    if notes is not None:
        cols.append("notes = ?")
        vals.append(str(notes)[:1000])
    if tags is not None:
        clean_tags = list(dict.fromkeys([str(t).strip()[:32] for t in tags if str(t).strip()]))[:15]
        cols.append("tags = ?")
        vals.append(json.dumps(clean_tags, ensure_ascii=False))
    if not cols:
        return None
    cols.append("updated_at = ?")
    vals.append(_utc_now())
    vals.append(lead_id)

    with _lock:
        conn = get_conn()
        try:
            conn.execute(f"UPDATE leads SET {', '.join(cols)} WHERE id = ?", vals)
            conn.commit()
            row = conn.execute("SELECT * FROM leads WHERE id = ?", (lead_id,)).fetchone()
        finally:
            conn.close()
    return _row_to_lead(row) if row else None


def bulk_update_lead_status(lead_ids: list[str], lead_status: str) -> int:
    if not lead_ids or lead_status not in ALLOWED_LEAD_STATUSES:
        return 0
    now = _utc_now()
    clean_ids = [str(i) for i in lead_ids[:500] if i]
    if not clean_ids:
        return 0
    placeholders = ",".join("?" for _ in clean_ids)
    with _lock:
        conn = get_conn()
        try:
            cur = conn.execute(
                f"UPDATE leads SET lead_status = ?, updated_at = ? WHERE id IN ({placeholders})",
                [lead_status, now, *clean_ids],
            )
            conn.commit()
            return cur.rowcount
        finally:
            conn.close()


def list_custom_vertical_sources() -> list[dict[str, Any]]:
    with _lock:
        conn = get_conn()
        try:
            rows = conn.execute(
                "SELECT * FROM custom_vertical_sources ORDER BY created_at DESC"
            ).fetchall()
        finally:
            conn.close()
    return [dict(r) for r in rows]


def add_custom_vertical_source(
    vertical_key: str, vertical_label: str, domain: str, site_name: str
) -> dict[str, Any]:
    now = _utc_now()
    with _lock:
        conn = get_conn()
        try:
            cur = conn.execute(
                """
                INSERT INTO custom_vertical_sources (vertical_key, vertical_label, domain, site_name, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (vertical_key.strip(), vertical_label.strip(), domain.strip().lower(), site_name.strip(), now),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM custom_vertical_sources WHERE id = ?", (cur.lastrowid,)
            ).fetchone()
        finally:
            conn.close()
    return dict(row)


def delete_custom_vertical_source(source_id: int) -> bool:
    with _lock:
        conn = get_conn()
        try:
            cur = conn.execute("DELETE FROM custom_vertical_sources WHERE id = ?", (source_id,))
            conn.commit()
            return cur.rowcount > 0
        finally:
            conn.close()


# ---------------------------------------------------------------------------
# Scheduled recurring scans (weekly / monthly)
# ---------------------------------------------------------------------------
def list_schedules() -> list[dict[str, Any]]:
    with _lock:
        conn = get_conn()
        try:
            rows = conn.execute("SELECT * FROM schedules ORDER BY created_at DESC").fetchall()
        finally:
            conn.close()
    return [{**dict(r), "enabled": bool(r["enabled"])} for r in rows]


def create_schedule(
    schedule_id: str, query: str, city: str, scan_depth: str = "standard", interval_days: int = 7
) -> dict[str, Any]:
    now = _utc_now()
    safe_depth = scan_depth if scan_depth in ("fast", "standard", "deep") else "standard"
    safe_interval = max(1, min(int(interval_days), 90))
    with _lock:
        conn = get_conn()
        try:
            conn.execute(
                """
                INSERT INTO schedules (id, query, city, scan_depth, interval_days, enabled, created_at)
                VALUES (?, ?, ?, ?, ?, 1, ?)
                """,
                (schedule_id, query.strip(), city.strip(), safe_depth, safe_interval, now),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM schedules WHERE id = ?", (schedule_id,)).fetchone()
        finally:
            conn.close()
    return {**dict(row), "enabled": bool(row["enabled"])}


def delete_schedule(schedule_id: str) -> bool:
    with _lock:
        conn = get_conn()
        try:
            cur = conn.execute("DELETE FROM schedules WHERE id = ?", (schedule_id,))
            conn.commit()
            return cur.rowcount > 0
        finally:
            conn.close()


def mark_schedule_run(schedule_id: str) -> None:
    now = _utc_now()
    with _lock:
        conn = get_conn()
        try:
            conn.execute("UPDATE schedules SET last_run_at = ? WHERE id = ?", (now, schedule_id))
            conn.commit()
        finally:
            conn.close()
