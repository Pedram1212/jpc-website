#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Unit tests for deterministic builds: sitemap lastmod from the content-hash manifest,
and idempotent chrome sync (scripts/build-seo.py)."""

import importlib.util
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

ROOT_DIR = Path(__file__).resolve().parents[2]
BUILD_SEO_PATH = ROOT_DIR / "scripts" / "build-seo.py"

ROOT_PAGES = [
    "index.html",
    "solenoid-valves.html",
    "pneumatic-cylinders.html",
    "frl-accessories.html",
    "festo-cross-reference.html",
    "pneumatic-cylinder-buying-guide.html",
    "solenoid-valve-guide.html",
    "pneumatics-lalehzar-tehran.html",
    "what-is-pneumatics-jpc.html",
]


def _load_build_seo():
    spec = importlib.util.spec_from_file_location("jpc_build_seo_determinism", BUILD_SEO_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


bs = _load_build_seo()

A = "https://jpciran.com/"
B = "https://jpciran.com/solenoid-valves.html"
C = "https://jpciran.com/guides/new-guide/"
TODAY = "2026-12-30"


class TestSitemapLastmodManifest(unittest.TestCase):
    def setUp(self):
        self.existing = {A: "2026-12-28", B: "2026-12-29"}
        self.hashes = {A: "hash-a", B: "hash-b"}
        self.manifest = {
            A: {"sha256": "hash-a", "lastmod": "2026-12-28"},
            B: {"sha256": "hash-b", "lastmod": "2026-12-29"},
        }

    def test_unchanged_hash_keeps_lastmod(self):
        lastmods, new_manifest, stats = bs.resolve_sitemap_lastmods(
            [A, B], self.hashes, self.manifest, self.existing, TODAY
        )
        self.assertEqual(lastmods, {A: "2026-12-28", B: "2026-12-29"})
        self.assertEqual(stats["unchanged"], 2)
        self.assertEqual(new_manifest[A], {"sha256": "hash-a", "lastmod": "2026-12-28"})

    def test_unchanged_hash_is_stable_across_later_dates(self):
        first, m1, _ = bs.resolve_sitemap_lastmods([A, B], self.hashes, self.manifest, self.existing, TODAY)
        second, _, _ = bs.resolve_sitemap_lastmods([A, B], self.hashes, m1, first, "2027-03-01")
        self.assertEqual(first, second)

    def test_changed_hash_gets_today(self):
        hashes = dict(self.hashes, **{B: "hash-b-edited"})
        lastmods, new_manifest, stats = bs.resolve_sitemap_lastmods(
            [A, B], hashes, self.manifest, self.existing, TODAY
        )
        self.assertEqual(lastmods[A], "2026-12-28")
        self.assertEqual(lastmods[B], TODAY)
        self.assertEqual(stats["changed"], 1)
        self.assertEqual(new_manifest[B], {"sha256": "hash-b-edited", "lastmod": TODAY})
        # Next build with no further change keeps the new date.
        again, _, _ = bs.resolve_sitemap_lastmods([A, B], hashes, new_manifest, lastmods, "2027-01-15")
        self.assertEqual(again[B], TODAY)

    def test_new_url_gets_today(self):
        hashes = dict(self.hashes, **{C: "hash-c"})
        lastmods, new_manifest, stats = bs.resolve_sitemap_lastmods(
            [A, B, C], hashes, self.manifest, self.existing, TODAY
        )
        self.assertEqual(lastmods[C], TODAY)
        self.assertEqual(lastmods[A], "2026-12-28")
        self.assertEqual(stats["new"], 1)
        self.assertEqual(new_manifest[C]["lastmod"], TODAY)

    def test_missing_manifest_falls_back_safely(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "sitemap-hashes.json"
            self.assertIsNone(bs.read_sitemap_hash_manifest(missing))
            malformed = Path(tmp) / "bad.json"
            malformed.write_text("{not json", encoding="utf-8")
            self.assertIsNone(bs.read_sitemap_hash_manifest(malformed))
        # Even if content differs from anything recorded, nothing already dated is re-dated.
        hashes = {A: "whatever", B: "changed"}
        lastmods, new_manifest, stats = bs.resolve_sitemap_lastmods(
            [A, B, C], hashes, None, self.existing, TODAY
        )
        self.assertEqual(lastmods[A], "2026-12-28")
        self.assertEqual(lastmods[B], "2026-12-29")
        self.assertEqual(lastmods[C], TODAY)  # absent from the sitemap -> today
        self.assertEqual(stats["fallback"], 3)
        self.assertEqual(set(new_manifest), {A, B})

    def test_manifest_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sitemap-hashes.json"
            bs.write_sitemap_hash_manifest(path, self.manifest)
            self.assertEqual(bs.read_sitemap_hash_manifest(path), self.manifest)
            before = path.read_text(encoding="utf-8")
            bs.write_sitemap_hash_manifest(path, self.manifest)
            self.assertEqual(path.read_text(encoding="utf-8"), before)
            json.loads(before)

    def test_committed_manifest_matches_committed_sitemap(self):
        manifest = bs.read_sitemap_hash_manifest(ROOT_DIR / "data" / "sitemap-hashes.json")
        self.assertIsNotNone(manifest, "data/sitemap-hashes.json missing or invalid")
        sitemap = bs.read_existing_sitemap_lastmod(ROOT_DIR / "sitemap.xml")
        self.assertEqual(len(sitemap), 111)
        self.assertEqual(set(manifest), set(sitemap))
        for loc, lm in sitemap.items():
            self.assertEqual(manifest[loc]["lastmod"], lm, loc)
        current = bs._snapshot_html_hashes()
        for loc in sitemap:
            self.assertEqual(manifest[loc]["sha256"], current.get(loc), f"stale manifest hash for {loc}")


class TestChromeSyncIdempotent(unittest.TestCase):
    def test_chrome_sync_is_idempotent_on_root_pages(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ROOT_PAGES:
                src = ROOT_DIR / name
                dst = Path(tmp) / name
                shutil.copyfile(src, dst)
                bs.sync_page_chrome_and_assets(dst)
                once = dst.read_text(encoding="utf-8")
                self.assertEqual(once, src.read_text(encoding="utf-8"), f"{name}: sync changed committed page")
                bs.sync_page_chrome_and_assets(dst)
                twice = dst.read_text(encoding="utf-8")
                self.assertEqual(once, twice, f"{name}: second sync changed the page")

    def test_chrome_sync_normalizes_drifted_indentation(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = ROOT_DIR / "index.html"
            dst = Path(tmp) / "index.html"
            text = src.read_text(encoding="utf-8")
            drifted = text.replace('\n  <!-- =====', '\n' + ' ' * 40 + '<!-- =====', 1)
            drifted = drifted.replace('\n  <footer class="site-footer">', '\n' + ' ' * 40 + '<footer class="site-footer">', 1)
            self.assertNotEqual(drifted, text)
            dst.write_text(drifted, encoding="utf-8")
            bs.sync_page_chrome_and_assets(dst)
            self.assertEqual(dst.read_text(encoding="utf-8"), text)


if __name__ == "__main__":
    unittest.main()
