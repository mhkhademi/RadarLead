"""Core unit tests for Radar Lead (compatible with both `pytest` and `python -m unittest`)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.auth import create_session_token, is_valid_session_token, verify_password
from app.dedup import compute_score, deduplicate_and_score
from app.extractor import extract_contacts
from app.importer import import_leads_from_file
from app.list_parser import parse_businesses_from_html
from app.normalize import normalize_iran_landline, normalize_iran_mobile, normalize_persian
from app.security import SimpleRateLimiter, is_safe_public_url


class TestNormalize(unittest.TestCase):
    def test_persian_digits_and_mobile(self):
        self.assertEqual(normalize_iran_mobile("۰۹۱۲ ۳۴۵ ۶۷۸۹"), "09123456789")
        self.assertEqual(normalize_iran_mobile("+98 918 111 8183"), "09181118183")
        self.assertIsNone(normalize_iran_mobile("12345"))

    def test_landline_with_city_code(self):
        self.assertEqual(normalize_iran_landline("۰۸۱-۳۸۲۲۱۲۳۴", "همدان"), ("08138221234", True))
        self.assertEqual(normalize_iran_landline("021-88881234", "همدان"), ("02188881234", False))

    def test_arabic_letters(self):
        self.assertEqual(normalize_persian("وكيل يزدان"), "وکیل یزدان")


class TestExtractor(unittest.TestCase):
    def test_extract_mobile_and_instagram(self):
        out = extract_contacts("شماره تماس ۰۹۱۲۱۲۳۴۵۶۷ و اینستا @test_shop", "همدان")
        self.assertIn("09121234567", out["mobiles"])
        self.assertEqual(out["instagram"], "https://instagram.com/test_shop")

    def test_directory_url_excluded_from_website(self):
        out = extract_contacts(
            "دفتر نمونه",
            "همدان",
            urls=["https://behtarino.com/p/123", "https://example-office.ir"],
        )
        self.assertEqual(out["website"], "https://example-office.ir")


class TestDedupAndScoring(unittest.TestCase):
    def test_fuzzy_merge_by_mobile(self):
        raw = [
            {"name": "دفتر نمونه رز", "city": "همدان", "mobiles": ["09121234567"], "sources": ["maps_osm"]},
            {"name": "گالری رز", "city": "همدان", "mobiles": ["09121234567"], "website": "https://roz.ir", "sources": ["google_serp"]},
        ]
        merged = deduplicate_and_score(raw, "همدان")
        self.assertEqual(len(merged), 1)
        self.assertEqual(set(merged[0]["sources"]), {"maps_osm", "google_serp"})
        self.assertGreaterEqual(compute_score(merged[0]), 40)

    def test_garbage_headings_filtered(self):
        raw = [
            {"name": "خدمات کاربردی", "city": "همدان", "sources": ["directories"]},
            {"name": "نماد تجارت الکترونیک", "city": "همدان", "sources": ["directories"]},
            {"name": "10 بهترین وکیل در همدان", "city": "همدان", "sources": ["google_serp"]},
            {"name": "موسسه حقوقی عدل گستر", "city": "همدان", "sources": ["google_serp"]},
        ]
        merged = deduplicate_and_score(raw, "همدان")
        self.assertEqual([m["name"] for m in merged], ["موسسه حقوقی عدل گستر"])


class TestListParser(unittest.TestCase):
    def test_jsonld_itemlist_extraction(self):
        html = """
        <html><head><script type="application/ld+json">
        {"@type":"ItemList","itemListElement":[
          {"@type":"LegalService","name":"دفتر وکالت الف","telephone":"09181112233","address":"همدان، خیابان بوعلی"},
          {"@type":"Attorney","name":"موسسه حقوقی ب","telephone":"08138221234","address":"همدان، میدان آرامگاه"}
        ]}
        </script></head><body><h1>وکیل همدان</h1></body></html>
        """
        items = parse_businesses_from_html(
            html,
            page_url="https://behtarino.com/test",
            city="همدان",
            query="وکیل",
            source_id="directories",
            source_label="بهترینو",
        )
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["website"], "")


class TestSecurity(unittest.TestCase):
    def test_ssrf_blocks_private_and_local_urls(self):
        self.assertFalse(is_safe_public_url("http://127.0.0.1:8000/api/db/backup"))
        self.assertFalse(is_safe_public_url("http://localhost/test"))
        self.assertFalse(is_safe_public_url("http://169.254.169.254/latest/meta-data"))
        self.assertFalse(is_safe_public_url("http://192.168.1.1"))
        self.assertFalse(is_safe_public_url("file:///etc/passwd"))
        self.assertTrue(is_safe_public_url("https://1.1.1.1"))

    def test_rate_limiter(self):
        rl = SimpleRateLimiter()
        self.assertTrue(rl.allow("u1", 2, 60.0))
        self.assertTrue(rl.allow("u1", 2, 60.0))
        self.assertFalse(rl.allow("u1", 2, 60.0))


class TestImporter(unittest.TestCase):
    def test_csv_import_and_dedup(self):
        csv_bytes = (
            "نام,موبایل,شهر\n"
            "کلینیک نمونه الف,۰۹۱۲۱۲۳۴۵۶۷,همدان\n"
            "کلینیک نمونه ب,09121234567,همدان\n"
        ).encode("utf-8")
        raw_n, merged = import_leads_from_file(
            filename="sample.csv", raw_bytes=csv_bytes, default_city="همدان", category="تست"
        )
        self.assertEqual(raw_n, 2)
        self.assertEqual(len(merged), 1)


class TestAuthGate(unittest.TestCase):
    def test_password_and_signed_cookie(self):
        import os

        old = os.environ.get("APP_PASSWORD")
        try:
            os.environ["APP_PASSWORD"] = "s3cr3t-pass!"
            self.assertTrue(verify_password("s3cr3t-pass!"))
            self.assertFalse(verify_password("wrong"))
            token = create_session_token()
            self.assertTrue(is_valid_session_token(token))
            self.assertFalse(is_valid_session_token(token + "x"))
            self.assertFalse(is_valid_session_token("9999999999.bad"))
            # Changing password invalidates existing tokens
            os.environ["APP_PASSWORD"] = "rotated-pass!"
            self.assertFalse(is_valid_session_token(token))
        finally:
            if old is None:
                os.environ.pop("APP_PASSWORD", None)
            else:
                os.environ["APP_PASSWORD"] = old


if __name__ == "__main__":
    unittest.main()
