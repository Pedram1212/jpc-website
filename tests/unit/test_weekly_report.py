#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Unit tests for scripts/weekly-report.py and data/leads-log.csv privacy template."""

import csv
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
WEEKLY_REPORT_PATH = ROOT_DIR / "scripts" / "weekly-report.py"
LEADS_TEMPLATE_PATH = ROOT_DIR / "data" / "leads-log.csv"


def _load_module():
    spec = importlib.util.spec_from_file_location("jpc_weekly_report", WEEKLY_REPORT_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


wr = _load_module()


def _synthetic_baseline_gsc():
    # 14 daily rows across 2 full weeks
    date_rows = []
    for day in range(1, 15):
        ds = f"2026-12-{day:02d}"
        impr = 10 if day <= 7 else 20
        clicks = 1 if day <= 7 else 2
        pos = 20.0 if day <= 7 else 10.0
        date_rows.append({"keys": [ds], "clicks": clicks, "impressions": impr, "ctr": clicks / impr, "position": pos})
    return {
        "d28:total": {"rows": [{"clicks": 21, "impressions": 210, "ctr": 0.1, "position": 13.3333}]},
        "d28:date": {"rows": date_rows, "metadata": {"firstIncompleteDate": "2026-12-13"}},
        "d28:query": {
            "rows": [
                {"keys": ["JPC"], "clicks": 2, "impressions": 20, "ctr": 0.1, "position": 3.0},
                {"keys": ["جلالی پنوماتیک"], "clicks": 1, "impressions": 10, "ctr": 0.1, "position": 2.0},
                {"keys": ["جک پنوماتیک"], "clicks": 1, "impressions": 40, "ctr": 0.025, "position": 25.0},
                {"keys": ["dsbc-32-100"], "clicks": 0, "impressions": 30, "ctr": 0.0, "position": 6.0},
            ]
        },
        "d28:page": {
            "rows": [
                {"keys": ["https://jpciran.com/products/pneumatic-cylinders/"], "clicks": 1, "impressions": 10, "ctr": 0.1, "position": 40.0},
                {"keys": ["https://www.jpciran.com/products/pneumatic-cylinders/index.html"], "clicks": 2, "impressions": 30, "ctr": 0.066, "position": 20.0},
                {"keys": ["https://jpciran.com/series/festo-dsbc/index.html"], "clicks": 0, "impressions": 15, "ctr": 0.0, "position": 12.0},
                {"keys": ["https://ai.jpciran.com/"], "clicks": 0, "impressions": 99, "ctr": 0.0, "position": 50.0},
            ]
        },
    }


def _synthetic_inspection_raw():
    return [
        {"u": "https://jpciran.com/", "r": {"inspectionResult": {"indexStatusResult": {"verdict": "PASS", "coverageState": "Submitted and indexed"}}}},
        {"u": "https://jpciran.com/products/pneumatic-cylinders/", "r": {"inspectionResult": {"indexStatusResult": {"verdict": "PASS", "coverageState": "Submitted and indexed"}}}},
        {"u": "https://jpciran.com/series/festo-dsbc/", "r": {"inspectionResult": {"indexStatusResult": {"verdict": "NEUTRAL", "coverageState": "Discovered - currently not indexed"}}}},
        {"u": "https://jpciran.com/compare/festo-mfh-vs-jpc-4v-solenoid-valves/", "r": {"inspectionResult": {"indexStatusResult": {"verdict": "NEUTRAL", "coverageState": "Crawled - currently not indexed"}}}},
        {"u": "https://jpciran.com/products/air-preparation/", "r": {"inspectionResult": {"indexStatusResult": {"verdict": "NEUTRAL", "coverageState": "URL is unknown to Google"}}}},
        {"u": "https://jpciran.com/pneumatic-cylinders.html", "r": {"inspectionResult": {"indexStatusResult": {"verdict": "PASS", "coverageState": "Submitted and indexed"}}}},
    ]


class TestWeeklyReport(unittest.TestCase):
    def test_committed_leads_log_template_has_no_data_rows(self):
        """Committed data/leads-log.csv is publicly served by Vercel and MUST remain header-only."""
        self.assertTrue(LEADS_TEMPLATE_PATH.exists(), "data/leads-log.csv template must exist")
        with LEADS_TEMPLATE_PATH.open("r", encoding="utf-8", newline="") as f:
            rows = list(csv.reader(f))
        self.assertEqual(len(rows), 1, f"data/leads-log.csv must have header only (0 data rows), found {len(rows) - 1} data rows")
        self.assertEqual(rows[0], wr.EXPECTED_LEADS_HEADER)

    def test_branded_classification_and_url_normalization(self):
        for bq in ("JPC", "jpc catalog", "Jalali pneumatic", "جلالی پنوماتیک", "jpciran.com"):
            self.assertTrue(wr.is_branded_query(bq), f"Expected branded: {bq}")
        for nbq in ("جک پنوماتیک", "شیر برقی 4V210", "dsbc-32-100"):
            self.assertFalse(wr.is_branded_query(nbq), f"Expected non-branded: {nbq}")

        self.assertEqual(wr.normalize_jpc_path("https://www.jpciran.com/index.html"), "/")
        self.assertEqual(wr.normalize_jpc_path("https://jpciran.com/products/pneumatic-cylinders/index.html"), "/products/pneumatic-cylinders/")
        self.assertEqual(wr.normalize_jpc_path("https://www.jpciran.com/pneumatic-cylinders.html"), "/pneumatic-cylinders.html")
        self.assertIsNone(wr.normalize_jpc_path("https://ai.jpciran.com/"))

    def test_baseline_only_report_and_merged_commercial_pages(self):
        data = wr.analyze_period(_synthetic_baseline_gsc(), _synthetic_inspection_raw(), LEADS_TEMPLATE_PATH)

        # Indexation counts
        self.assertEqual(data["index"]["total_urls"], 6)
        self.assertEqual(data["index"]["total_indexed"], 3)

        # 7d vs prev 7d
        self.assertEqual(data["traffic"]["prev7"]["impressions"], 70)
        self.assertEqual(data["traffic"]["last7"]["impressions"], 140)
        self.assertEqual(data["traffic"]["first_incomplete_date"], "2026-12-13")

        # Branded vs non-branded & anonymized
        self.assertEqual(data["queries"]["branded"]["impressions"], 30)
        self.assertEqual(data["queries"]["nonbranded"]["impressions"], 70)
        self.assertEqual(data["queries"]["anonymized_impressions"], 110)
        self.assertEqual(data["queries"]["anonymized_clicks"], 17)

        # Merged commercial page (/products/pneumatic-cylinders/ + www.../index.html)
        cyl_row = next(r for r in data["commercial_pages"] if r["path"] == "/products/pneumatic-cylinders/")
        self.assertEqual(cyl_row["variants_merged"], 2)
        self.assertEqual(cyl_row["impressions"], 40)
        self.assertEqual(cyl_row["clicks"], 3)
        self.assertAlmostEqual(cyl_row["position"], (10 * 40.0 + 30 * 20.0) / 40.0)

        md = wr.render_markdown_report(data, "2026-12-29")
        self.assertIn("## Baseline (2026-12-29)", md)
        self.assertIn("## Later results", md)
        self.assertIn("No later results measured yet.", md)
        self.assertIn("Deployment alone is not evidence of SEO success.", md)
        self.assertIn("no entries recorded (manual log empty)", md)
        self.assertIn("not tracked", md)
        self.assertIn("2026-12-13", md)

    def test_clean_bundle_format_and_comparison_with_leads(self):
        bundle_gsc = {
            "property": "sc-domain:jpciran.com",
            "collectedAt": "2027-01-05",
            "total": {"rows": [{"clicks": 12, "impressions": 260, "ctr": 12 / 260, "position": 9.5}]},
            "date": {"rows": [{"keys": ["2027-01-05"], "clicks": 3, "impressions": 30, "ctr": 0.1, "position": 8.0}]},
            "query": {"rows": []},  # Gracefully handle missing/empty query rows
            "page": {"rows": [{"keys": ["https://jpciran.com/products/pneumatic-cylinders/"], "clicks": 5, "impressions": 60, "ctr": 5 / 60, "position": 15.0}]},
        }
        bundle_insp = {
            "property": "sc-domain:jpciran.com",
            "collectedAt": "2027-01-05",
            "results": [
                {"url": "https://jpciran.com/", "inspectionResult": {"indexStatusResult": {"verdict": "PASS", "coverageState": "Submitted and indexed"}}},
                {"url": "https://jpciran.com/products/pneumatic-cylinders/", "inspectionResult": {"indexStatusResult": {"verdict": "PASS", "coverageState": "Submitted and indexed"}}},
                {"url": "https://jpciran.com/series/festo-dsbc/", "inspectionResult": {"indexStatusResult": {"verdict": "PASS", "coverageState": "Submitted and indexed"}}},
            ],
        }
        with tempfile.TemporaryDirectory() as td:
            leads_file = Path(td) / "leads.csv"
            leads_file.write_text(
                "date,channel,codes,qty,source_page,status\n"
                "2027-01-04,whatsapp,DSBC-63-200-PPVA-N3,4,/series/festo-dsbc/,quoted\n"
                "2027-01-05,phone,JPC-4V210-08-24DC,10,/products/solenoid-valves/,new\n",
                encoding="utf-8",
            )
            base_data = wr.analyze_period(_synthetic_baseline_gsc(), _synthetic_inspection_raw())
            cur_data = wr.analyze_period(bundle_gsc, bundle_insp, leads_file)
            md = wr.render_markdown_report(base_data, "2026-12-29", cur_data, "2027-01-05")
            self.assertIn("## Later results (2027-01-05)", md)
            self.assertIn("## Comparison (Baseline 2026-12-29 vs Later results 2027-01-05)", md)
            self.assertIn("No disclosed query rows in this export", md)
            self.assertIn("2 entries recorded", md)
            self.assertIn("`whatsapp`: 1", md)
            self.assertIn("`quoted`: 1", md)


if __name__ == "__main__":
    unittest.main()
