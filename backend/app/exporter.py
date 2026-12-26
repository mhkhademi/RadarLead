"""Campaign-ready multi-sheet Excel & CSV exporter."""
from __future__ import annotations

import csv
import io
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

STATUS_LABELS_FA = {
    "new": "جدید",
    "contacted": "تماس گرفته شده",
    "followup": "در حال پیگیری",
    "won": "مشتری شده",
    "irrelevant": "نامربوط",
}

SIGNAL_LABELS_FA = {
    "no_site_has_mobile": "بدون سایت + موبایل",
    "no_site_has_ig": "بدون سایت + اینستاگرام",
    "ssl_missing": "بدون SSL",
    "slow_site": "سایت کند",
    "has_enamad": "دارای اینماد",
    "has_payment": "درگاه پرداخت",
    "hiring_growth": "در حال استخدام (رشد)",
    "online_shop": "فروشگاه آنلاین",
    "multi_source_verified": "تأیید چندمنبعی",
}


def _format_signals_fa(signals: list[str]) -> list[str]:
    out: list[str] = []
    for s in signals:
        if s.startswith("tech:"):
            out.append(f"فناوری: {s[5:]}")
        else:
            out.append(SIGNAL_LABELS_FA.get(s, s))
    return out


def build_excel_bytes(job: dict[str, Any], leads: list[dict[str, Any]]) -> bytes:
    wb = Workbook()

    # Sheet 1: Summary
    ws_sum = wb.active
    ws_sum.title = "خلاصه آمار"
    ws_sum.sheet_view.rightToLeft = True

    header_fill = PatternFill("solid", fgColor="0F172A")
    header_font = Font(color="FFFFFF", bold=True, size=11)
    accent_fill = PatternFill("solid", fgColor="EEF2FF")

    ws_sum.append(["شاخص", "مقدار"])
    for c in (1, 2):
        cell = ws_sum.cell(row=1, column=c)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    with_mobile = sum(1 for l in leads if l.get("mobiles"))
    with_landline = sum(1 for l in leads if l.get("landlines"))
    without_site = sum(1 for l in leads if not l.get("website"))
    with_ig = sum(1 for l in leads if l.get("instagram"))
    high_score = sum(1 for l in leads if int(l.get("score", 0)) >= 60)
    with_enamad = sum(1 for l in leads if "has_enamad" in (l.get("signals") or []))
    ssl_or_slow = sum(1 for l in leads if any(s in (l.get("signals") or []) for s in ("ssl_missing", "slow_site")))
    hiring_count = sum(1 for l in leads if "hiring_growth" in (l.get("signals") or []))

    stats = [
        ("حوزه شغلی", job.get("query", "")),
        ("شهر", job.get("city", "")),
        ("کل رکوردهای خام", job.get("raw_count", 0)),
        ("کل لیدهای یکتا (پس از ادغام)", len(leads)),
        ("دارای شماره موبایل", with_mobile),
        ("دارای تلفن ثابت", with_landline),
        ("دارای اینستاگرام", with_ig),
        ("بدون وب‌سایت (فرصت فروش طراحی سایت)", without_site),
        ("سایت بدون SSL یا کند", ssl_or_slow),
        ("دارای اینماد", with_enamad),
        ("در حال استخدام / در حال رشد (B2B)", hiring_count),
        ("لیدهای امتیاز بالا (۶۰ به بالا)", high_score),
        ("لیدهای جدید نسبت به جستجوی قبلی", job.get("new_since_last", 0)),
    ]
    for r_idx, (k, v) in enumerate(stats, start=2):
        ws_sum.append([k, v])
        ws_sum.cell(row=r_idx, column=1).fill = accent_fill
        ws_sum.cell(row=r_idx, column=1).font = Font(bold=True)
        ws_sum.cell(row=r_idx, column=2).alignment = Alignment(horizontal="center")

    ws_sum.column_dimensions["A"].width = 38
    ws_sum.column_dimensions["B"].width = 24

    # Sheet 2: All Leads
    ws = wb.create_sheet("لیست کامل لیدها")
    ws.sheet_view.rightToLeft = True
    headers = [
        "نام کسب‌وکار",
        "امتیاز",
        "وضعیت",
        "موبایل‌ها",
        "تلفن‌های ثابت",
        "پیش‌شماره هم‌خوان",
        "آدرس",
        "وب‌سایت",
        "اینستاگرام",
        "تلگرام",
        "ایتا/روبیکا/بله",
        "ایمیل",
        "منابع",
        "سیگنال‌های فروش و تکنولوژی",
        "نیاز به ورود در مرورگر",
        "لینک منبع",
        "یادداشت",
    ]
    ws.append(headers)
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for l in leads:
        ir_socials = " | ".join([x for x in [l.get("eitaa"), l.get("rubika"), l.get("bale")] if x])
        first_url = ""
        if l.get("source_urls"):
            first_url = l["source_urls"][0].get("url", "")
        ws.append(
            [
                l.get("name", ""),
                int(l.get("score", 0)),
                STATUS_LABELS_FA.get(l.get("lead_status", "new"), "جدید"),
                " , ".join(l.get("mobiles") or []),
                " , ".join(l.get("landlines") or []),
                "بله" if l.get("valid_city_landline") else "—",
                l.get("address", ""),
                l.get("website", ""),
                l.get("instagram", ""),
                l.get("telegram", ""),
                ir_socials,
                " , ".join(l.get("emails") or []),
                " , ".join(l.get("sources") or []),
                " | ".join(_format_signals_fa(l.get("signals") or [])),
                "بله" if l.get("needs_login_for_contact") else "خیر",
                first_url,
                l.get("notes", ""),
            ]
        )

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{max(2, len(leads) + 1)}"
    widths = [28, 8, 16, 22, 20, 14, 34, 24, 24, 20, 22, 24, 22, 32, 16, 30, 24]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w

    # Sheet 3: SMS-ready Mobile Numbers
    ws_sms = wb.create_sheet("فقط موبایل (پیامک)")
    ws_sms.sheet_view.rightToLeft = True
    ws_sms.append(["نام کسب‌وکار", "شماره موبایل", "امتیاز", "شهر"])
    for c in range(1, 5):
        cell = ws_sms.cell(row=1, column=c)
        cell.fill = header_fill
        cell.font = header_font
    for l in leads:
        for mob in l.get("mobiles") or []:
            ws_sms.append([l.get("name", ""), mob, int(l.get("score", 0)), l.get("city", "")])
    for col, w in [("A", 30), ("B", 18), ("C", 10), ("D", 16)]:
        ws_sms.column_dimensions[col].width = w

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def build_csv_bytes(leads: list[dict[str, Any]]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "name",
            "score",
            "status",
            "mobiles",
            "landlines",
            "address",
            "website",
            "instagram",
            "telegram",
            "emails",
            "sources",
            "notes",
        ]
    )
    for l in leads:
        writer.writerow(
            [
                l.get("name", ""),
                l.get("score", 0),
                l.get("lead_status", "new"),
                "|".join(l.get("mobiles") or []),
                "|".join(l.get("landlines") or []),
                l.get("address", ""),
                l.get("website", ""),
                l.get("instagram", ""),
                l.get("telegram", ""),
                "|".join(l.get("emails") or []),
                "|".join(l.get("sources") or []),
                l.get("notes", ""),
            ]
        )
    # Add UTF-8 BOM for clean Persian display in Excel
    return ("\ufeff" + buf.getvalue()).encode("utf-8")
