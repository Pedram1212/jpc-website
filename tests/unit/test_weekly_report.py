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
            # Same date window as the synthetic baseline (2026-12-01..2026-12-14): comparisons must be like-for-like.
            "date": {
                "rows": [
                    {"keys": [f"2026-12-{d:02d}"], "clicks": 1, "impressions": 20, "ctr": 0.05, "position": 8.0}
                    for d in range(1, 15)
                ]
            },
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


import subprocess
import sys


def _daily_rows(start: str, n: int, clicks: int, impr: int):
    d0 = __import__("datetime").date.fromisoformat(start)
    out = []
    for i in range(n):
        ds = (d0 + __import__("datetime").timedelta(days=i)).isoformat()
        out.append({"keys": [ds], "clicks": clicks, "impressions": impr, "ctr": clicks / impr, "position": 10.0})
    return out


def _baseline_d28_and_m3():
    """Baseline raw export holding both a 28-day window (d28) and a since-15-Nov window (m3)."""
    base = _synthetic_baseline_gsc()  # d28:* -> 2026-12-01..2026-12-14
    base.update(
        {
            "m3:total": {"rows": [{"clicks": 17, "impressions": 238, "ctr": 17 / 238, "position": 15.9}]},
            "m3:date": {"rows": _daily_rows("2026-11-15", 45, 0, 5), "metadata": {"firstIncompleteDate": "2026-12-28"}},
            "m3:query": {"rows": [{"keys": ["جک پنوماتیک"], "clicks": 0, "impressions": 22, "ctr": 0, "position": 26.7}]},
            "m3:page": {
                "rows": [
                    {"keys": ["https://jpciran.com/products/pneumatic-cylinders/"], "clicks": 0, "impressions": 22, "ctr": 0, "position": 56.0}
                ]
            },
        }
    )
    return base


def _bundle(start: str, n: int, clicks: int, impr: int):
    return {
        "property": "sc-domain:jpciran.com",
        "collectedAt": "2026-12-30",
        "total": {"rows": [{"clicks": clicks, "impressions": impr, "ctr": clicks / impr, "position": 15.9}]},
        "date": {"rows": _daily_rows(start, n, 0, 5)},
        "query": {"rows": [{"keys": ["جک پنوماتیک"], "clicks": 0, "impressions": 22, "ctr": 0, "position": 26.7}]},
        "page": {
            "rows": [
                {"keys": ["https://jpciran.com/products/pneumatic-cylinders/"], "clicks": 0, "impressions": 22, "ctr": 0, "position": 56.0}
            ]
        },
    }


class TestWeeklyReportWindows(unittest.TestCase):
    def _run_cli(self, baseline_gsc, current_gsc, td):
        td = Path(td)
        b = td / "baseline.json"
        c = td / "current.json"
        insp = td / "insp.json"
        out = td / "report.md"
        b.write_text(json.dumps(baseline_gsc, ensure_ascii=False), encoding="utf-8")
        c.write_text(json.dumps(current_gsc, ensure_ascii=False), encoding="utf-8")
        insp.write_text(json.dumps(_synthetic_inspection_raw(), ensure_ascii=False), encoding="utf-8")
        proc = subprocess.run(
            [
                sys.executable, str(WEEKLY_REPORT_PATH),
                "--baseline-gsc", str(b), "--baseline-inspection", str(insp), "--baseline-date", "2026-12-29",
                "--current-gsc", str(c), "--current-inspection", str(insp), "--current-date", "2026-12-30",
                "--out", str(out),
            ],
            capture_output=True, text=True,
        )
        return proc, out

    def test_list_windows_finds_d28_and_m3(self):
        wins = {w["label"]: w for w in wr.list_gsc_windows(_baseline_d28_and_m3())}
        self.assertEqual(set(wins), {"d28", "m3"})
        self.assertEqual((wins["d28"]["start"], wins["d28"]["end"]), ("2026-12-01", "2026-12-14"))
        self.assertEqual((wins["m3"]["start"], wins["m3"]["end"], wins["m3"]["span_days"]), ("2026-11-15", "2026-12-29", 45))

    def test_window_labels_reflect_actual_dates(self):
        base = _baseline_d28_and_m3()
        m3_data = wr.analyze_period(base, _synthetic_inspection_raw(), gsc_window_key="m3")
        self.assertEqual(wr.format_window_label(m3_data["traffic"]), "2026-11-15 → 2026-12-29, 45 days")
        md = wr.render_markdown_report(m3_data, "2026-12-29")
        self.assertIn("| Full window (2026-11-15 → 2026-12-29, 45 days) [key " + chr(96) + "m3" + chr(96) + "] | 2026-11-15 → 2026-12-29 | 45 |", md)
        self.assertIn("### Non-branded vs branded queries (2026-11-15 → 2026-12-29, 45 days)", md)
        self.assertIn("| **Total (2026-11-15 → 2026-12-29, 45 days)** |", md)
        self.assertIn("### Six priority commercial landing pages (2026-11-15 → 2026-12-29, 45 days,", md)
        self.assertNotIn("(28 days)", md)
        self.assertNotIn("| 28 days |", md)

        d28_data = wr.analyze_period(_synthetic_baseline_gsc(), _synthetic_inspection_raw())
        md28 = wr.render_markdown_report(d28_data, "2026-12-29")
        self.assertIn("### Non-branded vs branded queries (2026-12-01 → 2026-12-14, 14 days)", md28)
        self.assertNotIn("28 days", md28)

    def test_baseline_only_m3_without_d28_is_read(self):
        base = {k: v for k, v in _baseline_d28_and_m3().items() if k.startswith("m3:")}
        data = wr.analyze_period(base, _synthetic_inspection_raw())
        self.assertEqual(data["traffic"]["d28"]["impressions"], 238)
        self.assertEqual(data["traffic"]["d28"]["window_key"], "m3")


class TestWeeklyReportEqualLengthRule(unittest.TestCase):
    _run_cli = TestWeeklyReportWindows._run_cli

    def test_equal_length_shifted_windows_compare_ok(self):
        base = _baseline_d28_and_m3()  # d28 = 2026-12-01..2026-12-14 (14 days)
        current = _bundle("2026-12-03", 14, 9, 150)  # same length, shifted by 2 days
        base_win, cur_win, mode = wr.match_baseline_window(base, current)
        self.assertEqual(mode, "compare")
        self.assertEqual(base_win["key"], "d28")
        with tempfile.TemporaryDirectory() as td:
            proc, out = self._run_cli(base, current, td)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            text = out.read_text(encoding="utf-8")
        self.assertIn("Windows compared: baseline 2026-12-01→2026-12-14 (14d) vs current 2026-12-03→2026-12-16 (14d).", text)
        self.assertIn("| Impressions (baseline 2026-12-01→2026-12-14 (14d) vs current 2026-12-03→2026-12-16 (14d)) | 210 | 150 | -60 |", text)

    def test_unequal_lengths_exit_2(self):
        base = _baseline_d28_and_m3()
        current = _bundle("2026-12-01", 10, 5, 90)  # 10 days vs baseline 14-day d28 / 45-day m3
        with self.assertRaises(wr.WindowMismatchError) as ctx:
            wr.match_baseline_window(base, current)
        self.assertIn("Window length mismatch", str(ctx.exception))
        with tempfile.TemporaryDirectory() as td:
            proc, out = self._run_cli(base, current, td)
            self.assertEqual(proc.returncode, 2)
            self.assertIn("[weekly-report] ERROR: Window length mismatch", proc.stderr)
            self.assertFalse(out.exists())

    def test_overlap_above_50_percent_warns(self):
        base = _baseline_d28_and_m3()
        current = _bundle("2026-12-03", 14, 9, 150)  # overlap 2026-12-03..14 = 12/14 = 85.7%
        with tempfile.TemporaryDirectory() as td:
            proc, out = self._run_cli(base, current, td)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            text = out.read_text(encoding="utf-8")
        self.assertIn("overlapping windows, change not independent", text)
        self.assertIn("overlap 12 days, 85.7%", text)

    def test_overlap_at_or_below_50_percent_does_not_warn(self):
        base = _baseline_d28_and_m3()
        current = _bundle("2026-12-08", 14, 9, 150)  # overlap 2026-12-08..14 = 7/14 = 50%
        with tempfile.TemporaryDirectory() as td:
            proc, out = self._run_cli(base, current, td)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            text = out.read_text(encoding="utf-8")
        self.assertIn("Windows compared: baseline 2026-12-01→2026-12-14 (14d) vs current 2026-12-08→2026-12-21 (14d).", text)
        self.assertNotIn("overlapping windows, change not independent", text)
        far = _bundle("2026-12-20", 14, 9, 150)  # no overlap
        with tempfile.TemporaryDirectory() as td:
            proc, out = self._run_cli(base, far, td)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertNotIn("overlapping windows", out.read_text(encoding="utf-8"))

    def test_cumulative_window_goes_to_cumulative_section_without_deltas(self):
        base = _baseline_d28_and_m3()
        current = _bundle("2026-11-15", 45, 17, 240)
        current["note"] = "since 2026-11-15 through 2026-12-30 query end, dataState=all"
        _, _, mode = wr.match_baseline_window(base, current)
        self.assertEqual(mode, "cumulative")
        with tempfile.TemporaryDirectory() as td:
            proc, out = self._run_cli(base, current, td)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            text = out.read_text(encoding="utf-8")
        self.assertIn("## Cumulative (since 2026-11-15) — totals only", text)
        cum = text[text.index("## Cumulative"):]
        self.assertIn("| Baseline (2026-12-29), key " + chr(96) + "m3" + chr(96) + " | 2026-11-15 → 2026-12-29 (45d) | 17 | 238 |", cum)
        self.assertIn("| Later results (2026-12-30), key " + chr(96) + "unprefixed" + chr(96) + " | 2026-11-15 → 2026-12-29 (45d) | 17 | 240 |", cum)
        self.assertNotIn("Delta", cum)
        comparison = text[text.index("## Comparison"):text.index("## Cumulative")]
        self.assertNotIn("Impressions (", comparison)
        self.assertNotIn("Commercial landing pages delta", text)
        self.assertIn("no baseline-vs-current traffic deltas", comparison)

    def test_baseline_with_d28_and_m3_picks_by_length(self):
        base = _baseline_d28_and_m3()
        # 14-day current -> baseline d28 (14 days here), not the 45-day cumulative m3
        base_win, _, mode = wr.match_baseline_window(base, _bundle("2026-12-02", 14, 9, 150))
        self.assertEqual((base_win["key"], mode), ("d28", "compare"))
        # since-15-Nov current -> cumulative mode, baseline cumulative window m3
        base_win, _, mode = wr.match_baseline_window(base, _bundle("2026-11-15", 45, 17, 240))
        self.assertEqual((base_win["key"], mode), ("m3", "cumulative"))
        # 45-day current that is NOT cumulative by naming but same length as m3 is still not compared? m3 is cumulative -> excluded
        plain45 = _bundle("2026-10-01", 45, 17, 240)
        with self.assertRaises(wr.WindowMismatchError):
            wr.match_baseline_window(base, plain45)

    def test_declared_28_day_window_with_missing_last_day(self):
        base = _baseline_d28_and_m3()
        base["d28:date"]["rows"] = _daily_rows("2026-12-02", 28, 0, 5)  # 2026-12-02..2026-12-29
        current = _bundle("2026-12-03", 27, 8, 134)  # observed 2026-12-03..2026-12-29
        current["note"] = "28-day window 2026-12-03..2026-12-30, dataState=all"
        base_win, cur_win, mode = wr.match_baseline_window(base, current)
        self.assertEqual((base_win["key"], mode, cur_win["length"]), ("d28", "compare", 28))
        with tempfile.TemporaryDirectory() as td:
            proc, out = self._run_cli(base, current, td)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            text = out.read_text(encoding="utf-8")
        self.assertIn("baseline 2026-12-02→2026-12-29 (28d) vs current 2026-12-03→2026-12-29 (27d/28d)", text)
        # Without the declared 28-day range the observed 27 days do not match the 28-day baseline.
        current_no_note = _bundle("2026-12-03", 27, 8, 134)
        with self.assertRaises(wr.WindowMismatchError):
            wr.match_baseline_window(base, current_no_note)

    def test_labels_show_real_dates_side_by_side(self):
        b = wr.analyze_period(_synthetic_baseline_gsc(), _synthetic_inspection_raw())
        c = wr.analyze_period(_bundle("2026-12-03", 14, 9, 150), _synthetic_inspection_raw())
        self.assertEqual(
            wr.comparison_label(b["traffic"], c["traffic"]),
            "baseline 2026-12-01→2026-12-14 (14d) vs current 2026-12-03→2026-12-16 (14d)",
        )


class TestWeeklyReportMissingDaysNote(unittest.TestCase):
    _run_cli = TestWeeklyReportWindows._run_cli

    def _base(self):
        base = _baseline_d28_and_m3()
        base["d28:date"]["rows"] = _daily_rows("2026-12-02", 28, 0, 5)
        return base

    def _current(self):
        current = _bundle("2026-12-03", 28, 8, 134)
        current["note"] = "28-day window 2026-12-03..2026-12-30, dataState=all"
        return current

    def _report(self, base, current):
        with tempfile.TemporaryDirectory() as td:
            proc, out = self._run_cli(base, current, td)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            return out.read_text(encoding="utf-8")

    def test_note_present_when_latest_days_missing(self):
        current = self._current()
        current["date"]["rows"] = current["date"]["rows"][:27]
        self.assertIn("- Current: rows present 27/28 days; latest 1 days missing (GSC data lag)", self._report(self._base(), current))
        current["date"]["rows"] = current["date"]["rows"][:25]
        text = self._report(self._base(), current)
        self.assertIn("- Full window: rows present 25/28 days; latest 3 days missing (GSC data lag)", text)
        self.assertNotIn("- Baseline: rows present", text)

    def test_note_absent_when_window_complete(self):
        text = self._report(self._base(), self._current())
        self.assertNotIn("rows present", text)

    def test_note_lists_dates_when_internal_days_missing(self):
        current = self._current()
        current["date"]["rows"] = [r for r in current["date"]["rows"] if r["keys"][0] not in ("2026-12-05", "2026-12-10")]
        text = self._report(self._base(), current)
        self.assertIn("- Current: rows present 26/28 days; missing dates: 2026-12-05, 2026-12-10", text)
        self.assertNotIn("GSC data lag)", text)

    def test_note_lists_dates_for_mixed_internal_and_latest_gaps(self):
        current = self._current()
        current["date"]["rows"] = [r for r in current["date"]["rows"][:27] if r["keys"][0] != "2026-12-05"]
        text = self._report(self._base(), current)
        self.assertIn("- Current: rows present 26/28 days; missing dates: 2026-12-05, 2026-12-30", text)

    def test_cumulative_section_shows_missing_days(self):
        base = self._base()
        base["m3:date"]["rows"] = [r for r in base["m3:date"]["rows"] if r["keys"][0] != "2026-11-20"]
        text = self._report(base, self._current())
        self.assertIn("rows present 44/45 days; missing dates: 2026-11-20", text[text.index("## Cumulative"):])


if __name__ == "__main__":
    unittest.main()
