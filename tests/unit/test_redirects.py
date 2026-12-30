#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Unit tests for vercel.json redirects, scripts/test-redirects.py, and quality-gate check (m)."""

import importlib.util
import json
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
GATE_PATH = ROOT_DIR / "scripts" / "quality-gate.py"
TEST_REDIRECTS_PATH = ROOT_DIR / "scripts" / "test-redirects.py"
VERCEL_JSON_PATH = ROOT_DIR / "vercel.json"
SITEMAP_PATH = ROOT_DIR / "sitemap.xml"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


gate = _load_module("jpc_quality_gate_redir", GATE_PATH)
tr = _load_module("jpc_test_redirects", TEST_REDIRECTS_PATH)


class TestRedirectRulesAndHarness(unittest.TestCase):
    def setUp(self):
        self.vcfg = json.loads(VERCEL_JSON_PATH.read_text(encoding="utf-8"))
        self.sitemap_urls = tr.parse_sitemap_urls(SITEMAP_PATH)

    def test_vercel_config_passes_gate_validator(self):
        errors = gate.validate_vercel_redirects(self.vcfg, self.sitemap_urls)
        self.assertEqual(errors, [], f"Unexpected redirect validation errors: {errors}")

    def test_clean_urls_enabled_is_rejected(self):
        bad_cfg = dict(self.vcfg)
        bad_cfg["cleanUrls"] = True
        errors = gate.validate_vercel_redirects(bad_cfg, self.sitemap_urls)
        self.assertTrue(any("cleanUrls" in e for e in errors))

    def test_missing_section_redirect_is_caught(self):
        bad_cfg = dict(self.vcfg)
        bad_cfg["redirects"] = [r for r in self.vcfg["redirects"] if r["source"] != "/series/:slug/index.html"]
        errors = gate.validate_vercel_redirects(bad_cfg, self.sitemap_urls)
        self.assertTrue(any("/series/" in e for e in errors))

    def test_canonical_url_as_redirect_source_is_rejected(self):
        bad_cfg = dict(self.vcfg)
        bad_cfg["redirects"] = list(self.vcfg["redirects"]) + [
            {"source": "/pneumatic-cylinders.html", "destination": "/products/pneumatic-cylinders/", "permanent": True}
        ]
        errors = gate.validate_vercel_redirects(bad_cfg, self.sitemap_urls)
        self.assertTrue(any("/pneumatic-cylinders.html" in e for e in errors))

    def test_destination_targeting_html_is_rejected(self):
        bad_cfg = dict(self.vcfg)
        bad_cfg["redirects"] = list(self.vcfg["redirects"]) + [
            {"source": "/foo/index.html", "destination": "/solenoid-valves.html", "permanent": True}
        ]
        errors = gate.validate_vercel_redirects(bad_cfg, self.sitemap_urls)
        self.assertTrue(any("targets .html" in e for e in errors))

    def test_path_to_regexp_matching_and_query_preservation(self):
        compiled = [(r, tr.compile_path_to_regexp(r["source"])) for r in self.vcfg["redirects"]]

        # Matches
        for src, expected in [
            ("/index.html", "/"),
            ("/products/index.html", "/products/"),
            ("/products/pneumatic-cylinders/index.html", "/products/pneumatic-cylinders/"),
            ("/brands/festo/index.html", "/brands/festo/"),
            ("/series/festo-dsbc/index.html", "/series/festo-dsbc/"),
            ("/product/festo-dsbc-32-100-ppva-n3/index.html", "/product/festo-dsbc-32-100-ppva-n3/"),
            ("/compare/index.html", "/compare/"),
            ("/compare/festo-dsbc-vs-iso-15552-cylinders/index.html", "/compare/festo-dsbc-vs-iso-15552-cylinders/"),
            ("/guides/index.html", "/guides/"),
            ("/guides/frl-air-preparation-guide/index.html", "/guides/frl-air-preparation-guide/"),
        ]:
            hit = tr.match_vercel_rule(src, compiled)
            self.assertIsNotNone(hit, f"Expected match for {src}")
            rule, dest = hit
            self.assertEqual(dest, expected)
            self.assertEqual(tr.redirect_status_code(rule), 308)

        # Non-matches (clean URLs, legacy .html, assets, nested deeper paths, nonexistent section index)
        for non_src in [
            "/",
            "/products/",
            "/products/pneumatic-cylinders/",
            "/pneumatic-cylinders.html",
            "/solenoid-valves.html",
            "/brands/index.html",
            "/series/index.html",
            "/product/index.html",
            "/products/a/b/index.html",
            "/assets/css/styles.css",
            "/assets/js/app.js",
            "/sitemap.xml",
            "/robots.txt",
            "/favicon.svg",
        ]:
            self.assertIsNone(tr.match_vercel_rule(non_src, compiled), f"Should NOT redirect {non_src}")

        self.assertEqual(tr.build_redirect_location("/products/", "q=dsbc&a=1"), "/products/?q=dsbc&a=1")
        self.assertEqual(tr.build_redirect_location("/", ""), "/")

    def test_local_http_server_e2e_redirects(self):
        server, _, base_url = tr.start_local_vercel_server(ROOT_DIR, self.vcfg)
        try:
            opener = tr.make_opener()
            res = tr.run_redirect_checks(base_url, self.sitemap_urls, opener, live_mode=False, workers=4)
            self.assertTrue(res["passed"], f"Local redirect checks failed: {res['failures']}")
            self.assertEqual(res["stats"]["dir_redirects_checked"], 103)
            self.assertEqual(res["stats"]["legacy_checked"], 8)
            self.assertEqual(res["stats"]["assets_checked"], 5)
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
