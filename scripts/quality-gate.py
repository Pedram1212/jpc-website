#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Jalali Pneumatic Company (JPC) - Automated Quality Gates Suite (Phase 12)
Zero-dependency Python 3 script (stdlib + Node.js subprocess) that validates:
  a) Leaked internal/verification phrases across ALL public HTML files
  b) Catalog JSON (data/catalog-500.json) & JS dataset (assets/js/products-data.js) integrity
  c) Structured data (JSON-LD) validity, forbidden e-commerce @types, BreadcrumbList, Organization.founder
  d) SEO & HTML invariants (<title>, <meta name="description">, <h1>, apex canonicals, domain hygiene,
     visible mentions of «امیر جلالی», E.164 tel: links)
  e) sitemap.xml validity & 100% 1-to-1 parity with public HTML files + 0 broken internal links
  f) Performance & security checks (/guides/ & /compare/ without products-data.js, defer attribute,
     vercel.json CSP & Permissions-Policy, config.js honest RFQ settings)
  g) JS syntax checks & Node.js search normalization/matching regression test against app.js + products-data.js

Exits 0 ONLY when 100% of checks pass; exits non-zero on ANY failure.
"""

import html
import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT_DIR = Path(__file__).resolve().parent.parent
SITE_ORIGIN = "https://jpciran.com"
EXCLUDED_DIRS = {".git", "node_modules", ".vercel", "__pycache__"}

FORBIDDEN_JSONLD_TYPES = {
    "Product",
    "ProductGroup",
    "Offer",
    "AggregateRating",
    "Review",
    "OfferCatalog",
}

LEAKED_PHRASE_PATTERNS = [
    ("verify", re.compile(r"verify", re.IGNORECASE)),
    ("to confirm", re.compile(r"to\s+confirm", re.IGNORECASE)),
    ("female/male", re.compile(r"female/male", re.IGNORECASE)),
    ("pending review", re.compile(r"pending\s+review", re.IGNORECASE)),
    (r"\bTODO\b", re.compile(r"\bTODO\b", re.IGNORECASE)),
    (r"\bTBD\b", re.compile(r"\bTBD\b", re.IGNORECASE)),
    (r"\bplaceholder\b", re.compile(r"\bplaceholder\b", re.IGNORECASE)),
]


class PageInspector(HTMLParser):
    """Single-pass HTML parser extracting visible text, metadata, headings, scripts, and links."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip_depth = 0
        self.in_body = False
        self.in_title = False
        self.in_h1 = False
        self.in_jsonld = False

        self.titles = []
        self._cur_title = []

        self.h1s = []
        self._cur_h1 = []

        self.meta_descriptions = []
        self.canonicals = []
        self.jsonld_blocks = []
        self._cur_jsonld = []

        self.visible_chunks = []
        self.body_visible_chunks = []
        self.meta_alt_title_chunks = []

        self.tel_links = []
        self.internal_refs = []  # (tag, attr, value)
        self.script_tags = []  # list of attrs dict

    def handle_starttag(self, tag, attrs):
        tag_l = tag.lower()
        attr_map = {k.lower(): (v if v is not None else "") for k, v in attrs}

        if tag_l == "body":
            self.in_body = True

        if tag_l == "script":
            self.script_tags.append(attr_map)
            script_type = attr_map.get("type", "").strip().lower()
            if script_type == "application/ld+json":
                self.in_jsonld = True
                self._cur_jsonld = []
            self.skip_depth += 1
        elif tag_l == "style":
            self.skip_depth += 1

        if tag_l == "title" and self.skip_depth == 0:
            self.in_title = True
            self._cur_title = []
        elif tag_l == "h1" and self.skip_depth == 0:
            self.in_h1 = True
            self._cur_h1 = []

        if tag_l == "meta":
            name_val = attr_map.get("name", "").strip().lower()
            content_val = attr_map.get("content", "")
            if name_val == "description":
                self.meta_descriptions.append(content_val.strip())
            if content_val:
                self.meta_alt_title_chunks.append(("meta[content]", content_val))

        if tag_l == "link":
            rel_tokens = attr_map.get("rel", "").lower().split()
            href_val = attr_map.get("href", "").strip()
            if "canonical" in rel_tokens:
                self.canonicals.append(href_val)

        if "alt" in attr_map and attr_map["alt"]:
            self.meta_alt_title_chunks.append((f"{tag_l}[alt]", attr_map["alt"]))
        if "title" in attr_map and attr_map["title"]:
            self.meta_alt_title_chunks.append((f"{tag_l}[title]", attr_map["title"]))

        if "href" in attr_map:
            href_val = attr_map["href"].strip()
            if href_val.lower().startswith("tel:"):
                self.tel_links.append(href_val)
            elif tag_l in ("a", "link", "area"):
                rel_tokens = attr_map.get("rel", "").lower().split()
                if "preconnect" not in rel_tokens and "dns-prefetch" not in rel_tokens:
                    self.internal_refs.append((tag_l, "href", href_val))

        if "src" in attr_map:
            src_val = attr_map["src"].strip()
            if tag_l in ("script", "img", "source", "iframe", "video", "audio"):
                self.internal_refs.append((tag_l, "src", src_val))

    def handle_endtag(self, tag):
        tag_l = tag.lower()
        if tag_l == "body":
            self.in_body = False
        elif tag_l == "script":
            if self.in_jsonld:
                self.jsonld_blocks.append("".join(self._cur_jsonld))
                self.in_jsonld = False
                self._cur_jsonld = []
            if self.skip_depth > 0:
                self.skip_depth -= 1
        elif tag_l == "style":
            if self.skip_depth > 0:
                self.skip_depth -= 1
        elif tag_l == "title" and self.in_title:
            self.titles.append("".join(self._cur_title).strip())
            self.in_title = False
            self._cur_title = []
        elif tag_l == "h1" and self.in_h1:
            self.h1s.append(" ".join("".join(self._cur_h1).split()))
            self.in_h1 = False
            self._cur_h1 = []

    def handle_data(self, data):
        if self.in_jsonld:
            self._cur_jsonld.append(data)
            return
        if self.skip_depth > 0:
            return
        if self.in_title:
            self._cur_title.append(data)
        if self.in_h1:
            self._cur_h1.append(data)
        self.visible_chunks.append(data)
        if self.in_body:
            self.body_visible_chunks.append(data)


def discover_public_html_files() -> list:
    files = []
    for path in sorted(ROOT_DIR.rglob("*.html")):
        if any(part in EXCLUDED_DIRS for part in path.relative_to(ROOT_DIR).parts):
            continue
        files.append(path)
    return files


def html_path_to_canonical_url(path: Path) -> str:
    rel = path.relative_to(ROOT_DIR).as_posix()
    if rel == "index.html":
        return f"{SITE_ORIGIN}/"
    if rel.endswith("/index.html"):
        return f"{SITE_ORIGIN}/{rel[:-len('index.html')]}"
    return f"{SITE_ORIGIN}/{rel}"


class GateReport:
    def __init__(self):
        self.checks = []

    def record(self, code: str, title: str, passed: bool, summary: str, failures: list = None):
        self.checks.append(
            {
                "code": code,
                "title": title,
                "passed": passed,
                "summary": summary,
                "failures": failures or [],
            }
        )

    def print_and_exit(self) -> int:
        print("=" * 78)
        print("JPC AUTOMATED QUALITY GATE REPORT")
        print("=" * 78)
        passed_count = 0
        failed_count = 0
        for chk in self.checks:
            status = "PASS" if chk["passed"] else "FAIL"
            if chk["passed"]:
                passed_count += 1
            else:
                failed_count += 1
            print(f"[{status}] ({chk['code']}) {chk['title']} — {chk['summary']}")
            if not chk["passed"]:
                for item in chk["failures"][:25]:
                    print(f"       -> {item}")
                if len(chk["failures"]) > 25:
                    print(f"       -> ... and {len(chk['failures']) - 25} more failures")
        print("=" * 78)
        total = passed_count + failed_count
        print(f"TOTAL: {passed_count}/{total} PASSED, {failed_count} FAILED")
        print("=" * 78)
        return 0 if failed_count == 0 else 1


def parse_all_html_pages(html_files: list) -> dict:
    parsed = {}
    for p in html_files:
        raw = p.read_text(encoding="utf-8")
        inspector = PageInspector()
        inspector.feed(raw)
        inspector.close()
        parsed[p] = {
            "raw": raw,
            "rel": p.relative_to(ROOT_DIR).as_posix(),
            "canonical_expected": html_path_to_canonical_url(p),
            "inspector": inspector,
        }
    return parsed


# ---------------------------------------------------------------------------
# (a) Leaked internal/verification phrases check
# ---------------------------------------------------------------------------
def check_leaked_phrases(report: GateReport, pages: dict):
    failures = []
    for data in pages.values():
        rel = data["rel"]
        insp = data["inspector"]
        visible_text = " ".join(insp.visible_chunks)

        for label, rx in LEAKED_PHRASE_PATTERNS:
            m = rx.search(visible_text)
            if m:
                start = max(0, m.start() - 35)
                end = min(len(visible_text), m.end() + 35)
                snippet = " ".join(visible_text[start:end].split())
                failures.append(f"{rel} [visible text] matched '{label}': ...{snippet}...")
            for src_attr, val in insp.meta_alt_title_chunks:
                m2 = rx.search(val)
                if m2:
                    snippet = " ".join(val[max(0, m2.start() - 35) : m2.end() + 35].split())
                    failures.append(f"{rel} [{src_attr}] matched '{label}': ...{snippet}...")

    report.record(
        "a",
        "Leaked internal/verification phrases across public HTML",
        len(failures) == 0,
        f"scanned {len(pages)} HTML files, {len(failures)} leaked phrase matches",
        failures,
    )


# ---------------------------------------------------------------------------
# (b) Catalog & JS data integrity
# ---------------------------------------------------------------------------
def check_catalog_and_js_integrity(report: GateReport):
    failures = []
    catalog_path = ROOT_DIR / "data" / "catalog-500.json"
    js_path = ROOT_DIR / "assets" / "js" / "products-data.js"

    cat_summary = ""
    try:
        catalog_doc = json.loads(catalog_path.read_text(encoding="utf-8"))
        products = catalog_doc.get("products", [])
        if len(products) != 500:
            failures.append(f"data/catalog-500.json: expected 500 SKUs, found {len(products)}")

        def _has_null_price(prod: dict) -> bool:
            commercial = prod.get("commercial")
            has_comm_null = isinstance(commercial, dict) and "price" in commercial and commercial["price"] is None
            has_top_null = "price" in prod and prod["price"] is None
            top_non_null = "price" in prod and prod["price"] is not None
            comm_non_null = isinstance(commercial, dict) and "price" in commercial and commercial["price"] is not None
            return (has_comm_null or has_top_null) and not top_non_null and not comm_non_null

        null_price_count = sum(1 for p in products if _has_null_price(p))
        if null_price_count != 500:
            failures.append(f"data/catalog-500.json: expected 500/500 price=null, found {null_price_count}/500")

        pub_count = sum(1 for p in products if p.get("publicationStatus") == "published")
        draft_count = sum(1 for p in products if p.get("publicationStatus") == "draft")
        if pub_count != 46 or draft_count != 454:
            failures.append(
                f"data/catalog-500.json: expected 46 published / 454 draft, found {pub_count} published / {draft_count} draft"
            )

        seen_keys = set()
        dups = []
        for p in products:
            key = f"{p.get('brand', '')}::{p.get('sku', '')}"
            if key in seen_keys:
                dups.append(key)
            seen_keys.add(key)
        if dups:
            failures.append(f"data/catalog-500.json: {len(dups)} duplicate brand::sku entries: {dups[:5]}")
        cat_summary = (
            f"catalog-500.json={len(products)} SKUs ({pub_count} pub / {draft_count} draft, "
            f"{null_price_count}/{len(products)} price=null, {len(dups)} dups)"
        )
    except Exception as exc:
        failures.append(f"data/catalog-500.json parse error: {exc}")

    # Parse assets/js/products-data.js cleanly via Node.js
    node_code = r"""
const fs = require('fs');
const vm = require('vm');
const src = fs.readFileSync(process.argv[1], 'utf8');
const ctx = { window: {} };
vm.runInNewContext(src, ctx, { filename: process.argv[1] });
const arr = ctx.window.PRODUCTS_DATA;
if (!Array.isArray(arr)) {
  console.error('PRODUCTS_DATA is not an array');
  process.exit(2);
}
const nullPriceCount = arr.filter(p => {
  const c = p && p.commercial;
  const hasCommNull = c && typeof c === 'object' && Object.prototype.hasOwnProperty.call(c, 'price') && c.price === null;
  const hasTopNull = Object.prototype.hasOwnProperty.call(p, 'price') && p.price === null;
  const topNonNull = Object.prototype.hasOwnProperty.call(p, 'price') && p.price !== null;
  const commNonNull = c && typeof c === 'object' && Object.prototype.hasOwnProperty.call(c, 'price') && c.price !== null;
  return (hasCommNull || hasTopNull) && !topNonNull && !commNonNull;
}).length;
const pubCount = arr.filter(p => p.publicationStatus === 'published').length;
const draftCount = arr.filter(p => p.publicationStatus === 'draft').length;
console.log(JSON.stringify({ total: arr.length, nullPriceCount, pubCount, draftCount }));
"""
    proc = subprocess.run(
        ["node", "-e", node_code, str(js_path)],
        capture_output=True,
        text=True,
        cwd=str(ROOT_DIR),
    )
    js_summary = ""
    if proc.returncode != 0:
        failures.append(f"assets/js/products-data.js Node.js load failed: {proc.stderr.strip() or proc.stdout.strip()}")
    else:
        try:
            js_stats = json.loads(proc.stdout.strip())
            if js_stats["total"] != 500:
                failures.append(f"assets/js/products-data.js: expected 500 SKUs, found {js_stats['total']}")
            if js_stats["nullPriceCount"] != 500:
                failures.append(
                    f"assets/js/products-data.js: expected 500/500 price=null, found {js_stats['nullPriceCount']}/500"
                )
            js_summary = f"JS={js_stats['total']} SKUs ({js_stats['nullPriceCount']}/{js_stats['total']} price=null)"
        except Exception as exc:
            failures.append(f"assets/js/products-data.js stats JSON parse error: {exc}")

    report.record(
        "b",
        "Catalog JSON & JS dataset integrity",
        len(failures) == 0,
        f"{cat_summary}; {js_summary}",
        failures,
    )


# ---------------------------------------------------------------------------
# (c) Structured data checks across ALL HTML files
# ---------------------------------------------------------------------------
def _iter_jsonld_objects(node):
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from _iter_jsonld_objects(v)
    elif isinstance(node, list):
        for item in node:
            yield from _iter_jsonld_objects(item)


def _node_types(obj: dict) -> list:
    t = obj.get("@type")
    if isinstance(t, str):
        return [t]
    if isinstance(t, list):
        return [str(x) for x in t]
    return []


def check_structured_data(report: GateReport, pages: dict):
    failures = []
    total_blocks = 0
    org_pages = 0

    for data in pages.values():
        rel = data["rel"]
        insp = data["inspector"]
        page_has_org = False
        page_has_founder_amir = False

        for idx, block in enumerate(insp.jsonld_blocks, start=1):
            total_blocks += 1
            try:
                doc = json.loads(block)
            except Exception as exc:
                failures.append(f"{rel} JSON-LD block #{idx}: invalid JSON ({exc})")
                continue

            for obj in _iter_jsonld_objects(doc):
                types = _node_types(obj)
                for t in types:
                    if t in FORBIDDEN_JSONLD_TYPES:
                        failures.append(f"{rel} JSON-LD block #{idx}: forbidden @type '{t}'")

                if "BreadcrumbList" in types:
                    items = obj.get("itemListElement")
                    if not isinstance(items, list) or len(items) == 0:
                        failures.append(f"{rel} JSON-LD block #{idx}: empty or invalid BreadcrumbList.itemListElement")
                    else:
                        for li_idx, li in enumerate(items, start=1):
                            if not isinstance(li, dict):
                                failures.append(f"{rel} BreadcrumbList item #{li_idx}: not an object")
                                continue
                            name = str(li.get("name") or "").strip()
                            item_val = li.get("item")
                            if isinstance(item_val, dict):
                                item_str = str(item_val.get("@id") or item_val.get("url") or "").strip()
                            else:
                                item_str = str(item_val or "").strip()
                            if not name or not item_str:
                                failures.append(
                                    f"{rel} BreadcrumbList item #{li_idx}: missing name='{name}' or item='{item_str}'"
                                )

                if "Organization" in types:
                    page_has_org = True
                    founder = obj.get("founder")
                    if isinstance(founder, dict) and "امیر جلالی" in str(founder.get("name", "")):
                        page_has_founder_amir = True
                    elif isinstance(founder, str) and "امیر جلالی" in founder:
                        page_has_founder_amir = True
                    elif isinstance(founder, list):
                        for f in founder:
                            if isinstance(f, dict) and "امیر جلالی" in str(f.get("name", "")):
                                page_has_founder_amir = True
                            elif isinstance(f, str) and "امیر جلالی" in f:
                                page_has_founder_amir = True

        if page_has_org:
            org_pages += 1
            if not page_has_founder_amir:
                failures.append(f"{rel}: Organization schema present but Organization.founder ('امیر جلالی') missing")

    report.record(
        "c",
        "Structured data (JSON-LD) checks",
        len(failures) == 0,
        f"validated {total_blocks} JSON-LD blocks across {len(pages)} pages ({org_pages} pages with Organization.founder)",
        failures,
    )


# ---------------------------------------------------------------------------
# (d) SEO & HTML checks across ALL HTML files
# ---------------------------------------------------------------------------
def check_seo_and_html(report: GateReport, pages: dict):
    failures = []
    titles_map = defaultdict(list)
    descs_map = defaultdict(list)
    canonicals_map = defaultdict(list)

    for data in pages.values():
        rel = data["rel"]
        insp = data["inspector"]
        raw = data["raw"]
        expected_canon = data["canonical_expected"]

        # <title>
        if len(insp.titles) != 1 or not insp.titles[0]:
            failures.append(f"{rel}: expected 1 non-empty <title>, found {len(insp.titles)}")
        else:
            titles_map[insp.titles[0]].append(rel)

        # <meta name="description">
        if len(insp.meta_descriptions) != 1 or not insp.meta_descriptions[0]:
            failures.append(f"{rel}: expected 1 non-empty <meta name='description'>, found {len(insp.meta_descriptions)}")
        else:
            descs_map[insp.meta_descriptions[0]].append(rel)

        # Exactly 1 <h1>
        if len(insp.h1s) != 1:
            failures.append(f"{rel}: expected exactly 1 <h1>, found {len(insp.h1s)}")

        # Self-referencing apex canonical
        if len(insp.canonicals) != 1:
            failures.append(f"{rel}: expected exactly 1 canonical link, found {len(insp.canonicals)}")
        else:
            canon = insp.canonicals[0]
            canonicals_map[canon].append(rel)
            if not canon.startswith(f"{SITE_ORIGIN}/"):
                failures.append(f"{rel}: non-apex canonical '{canon}'")
            elif canon != expected_canon:
                failures.append(f"{rel}: canonical mismatch (got '{canon}', expected '{expected_canon}')")

        # Domain hygiene in HTML
        for bad_domain in ("www.jpciran.com", "jalalipneumatic.ir"):
            if bad_domain in raw.lower():
                failures.append(f"{rel}: forbidden legacy/www domain '{bad_domain}' found")

        # Visible mentions of «امیر جلالی» in <body>
        body_text = " ".join(insp.body_visible_chunks)
        mentions = body_text.count("امیر جلالی")
        if mentions < 1 or mentions > 3:
            failures.append(f"{rel}: expected 1-3 visible mentions of 'امیر جلالی' in <body>, found {mentions}")

        # tel: links must be E.164 (no tel:021... or local non-+ numbers)
        for tel in insp.tel_links:
            if re.match(r"^tel:021", tel, re.IGNORECASE) or not re.match(r"^tel:\+\d{8,15}$", tel):
                failures.append(f"{rel}: non-E.164 phone link '{tel}'")

    # Duplicates across pages
    for t, flist in titles_map.items():
        if len(flist) > 1:
            failures.append(f"Duplicate <title> '{t[:60]}...' in: {', '.join(flist)}")
    for d, flist in descs_map.items():
        if len(flist) > 1:
            failures.append(f"Duplicate <meta name='description'> '{d[:60]}...' in: {', '.join(flist)}")
    for c, flist in canonicals_map.items():
        if len(flist) > 1:
            failures.append(f"Duplicate canonical '{c}' in: {', '.join(flist)}")

    # Domain hygiene in sitemap.xml, llms.txt, llms-full.txt, robots.txt
    for extra_name in ("sitemap.xml", "llms.txt", "llms-full.txt", "robots.txt"):
        extra_path = ROOT_DIR / extra_name
        if extra_path.exists():
            txt = extra_path.read_text(encoding="utf-8", errors="ignore").lower()
            for bad_domain in ("www.jpciran.com", "jalalipneumatic.ir"):
                if bad_domain in txt:
                    failures.append(f"{extra_name}: forbidden legacy/www domain '{bad_domain}' found")

    report.record(
        "d",
        "SEO & HTML checks across all pages",
        len(failures) == 0,
        f"verified {len(pages)} pages (unique titles/descriptions/canonicals, 1 <h1>, 1-3 founder mentions, E.164 tel:)",
        failures,
    )


# ---------------------------------------------------------------------------
# (e) Sitemap & internal link integrity
# ---------------------------------------------------------------------------
def _resolve_internal_target(current_file: Path, raw_ref: str) -> Path:
    ref = raw_ref.strip()
    if ref.startswith(f"{SITE_ORIGIN}/") or ref == SITE_ORIGIN:
        parsed = urlparse(ref)
        url_path = unquote(parsed.path or "/")
        target = ROOT_DIR / url_path.lstrip("/")
    elif ref.startswith("/"):
        parsed = urlparse(ref)
        url_path = unquote(parsed.path)
        target = ROOT_DIR / url_path.lstrip("/")
    else:
        parsed = urlparse(ref)
        url_path = unquote(parsed.path)
        target = (current_file.parent / url_path).resolve()

    if target.is_dir():
        return target / "index.html"
    return target


def check_sitemap_and_links(report: GateReport, pages: dict):
    failures = []
    sitemap_path = ROOT_DIR / "sitemap.xml"

    expected_urls = {data["canonical_expected"] for data in pages.values()}
    sitemap_urls = []
    try:
        xml_text = sitemap_path.read_text(encoding="utf-8")
        root = ET.fromstring(xml_text)
        ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        locs = root.findall(".//sm:loc", ns)
        if not locs:
            locs = root.findall(".//loc")
        sitemap_urls = [el.text.strip() for el in locs if el.text]
        if len(sitemap_urls) != len(set(sitemap_urls)):
            failures.append(f"sitemap.xml contains duplicate <loc> URLs ({len(sitemap_urls)} total, {len(set(sitemap_urls))} unique)")
        sitemap_set = set(sitemap_urls)
        missing_in_sitemap = sorted(expected_urls - sitemap_set)
        extra_in_sitemap = sorted(sitemap_set - expected_urls)
        for u in missing_in_sitemap:
            failures.append(f"sitemap.xml missing public HTML URL: {u}")
        for u in extra_in_sitemap:
            failures.append(f"sitemap.xml extra URL without HTML file: {u}")
    except Exception as exc:
        failures.append(f"sitemap.xml invalid XML: {exc}")

    # Internal href/src link check across all HTML files
    checked_links = 0
    for html_path, data in pages.items():
        rel = data["rel"]
        insp = data["inspector"]
        for tag, attr, ref in insp.internal_refs:
            if not ref or ref.startswith("#"):
                continue
            low = ref.lower()
            if low.startswith(("mailto:", "tel:", "javascript:", "data:")):
                continue
            if low.startswith(("http://", "https://", "//")):
                if not (ref.startswith(f"{SITE_ORIGIN}/") or ref == SITE_ORIGIN):
                    continue
            # Exclude Vercel Web Analytics runtime endpoint
            parsed_ref = urlparse(ref)
            if parsed_ref.path == "/_vercel/insights/script.js":
                continue

            checked_links += 1
            target = _resolve_internal_target(html_path, ref)
            if not target.exists():
                # Also check directory index fallback when trailing slash omitted
                alt_index = target / "index.html" if not target.suffix else None
                if not (alt_index and alt_index.exists()):
                    failures.append(f"{rel}: broken internal {tag}[{attr}]='{ref}' (resolved: {target})")

    report.record(
        "e",
        "Sitemap parity & internal link integrity",
        len(failures) == 0,
        f"sitemap.xml={len(sitemap_urls)} URLs (1:1 parity with {len(expected_urls)} HTML files); {checked_links} internal links verified",
        failures,
    )


# ---------------------------------------------------------------------------
# (f) Performance & security checks
# ---------------------------------------------------------------------------
def check_performance_and_security(report: GateReport, pages: dict):
    failures = []
    products_data_pages = 0
    guides_compare_count = 0

    for data in pages.values():
        rel = data["rel"]
        insp = data["inspector"]
        is_guide_or_compare = rel.startswith("guides/") or rel.startswith("compare/")
        if is_guide_or_compare:
            guides_compare_count += 1

        for s_attrs in insp.script_tags:
            src = s_attrs.get("src", "")
            if "products-data.js" in src:
                products_data_pages += 1
                if is_guide_or_compare:
                    failures.append(f"{rel}: loads products-data.js ('{src}') — forbidden on /guides/ and /compare/")
                if "defer" not in s_attrs:
                    failures.append(f"{rel}: loads products-data.js ('{src}') without 'defer' attribute")

    # vercel.json security headers check
    vercel_path = ROOT_DIR / "vercel.json"
    try:
        vj = json.loads(vercel_path.read_text(encoding="utf-8"))
        root_headers = {}
        for rule in vj.get("headers", []):
            if rule.get("source") == "/(.*)":
                for h in rule.get("headers", []):
                    root_headers[h.get("key", "")] = h.get("value", "")
        if not root_headers.get("Content-Security-Policy"):
            failures.append("vercel.json: missing Content-Security-Policy header on '/(.*)'")
        if not root_headers.get("Permissions-Policy"):
            failures.append("vercel.json: missing Permissions-Policy header on '/(.*)'")
    except Exception as exc:
        failures.append(f"vercel.json invalid JSON: {exc}")

    # assets/js/config.js checks
    config_path = ROOT_DIR / "assets" / "js" / "config.js"
    try:
        cfg_txt = config_path.read_text(encoding="utf-8")
        if "api.jpciran.com" in cfg_txt.lower():
            failures.append("assets/js/config.js: contains dead endpoint 'api.jpciran.com'")
        if not re.search(r"enableMockSubmission\s*:\s*false\b", cfg_txt):
            failures.append("assets/js/config.js: must set enableMockSubmission: false")
    except Exception as exc:
        failures.append(f"assets/js/config.js read error: {exc}")

    # assets/js/app.js honest RFQ & no-PRODUCTS_DATA safety
    app_path = ROOT_DIR / "assets" / "js" / "app.js"
    try:
        app_txt = app_path.read_text(encoding="utf-8")
        if "در سامانه ثبت گردید" in app_txt:
            failures.append("assets/js/app.js: contains dishonest phrase 'در سامانه ثبت گردید'")
        if "api.jpciran.com" in app_txt.lower():
            failures.append("assets/js/app.js: contains dead endpoint 'api.jpciran.com'")
    except Exception as exc:
        failures.append(f"assets/js/app.js read error: {exc}")

    report.record(
        "f",
        "Performance & security checks",
        len(failures) == 0,
        f"{guides_compare_count} /guides/+/compare/ pages skip products-data.js; {products_data_pages} deferred loads; vercel.json CSP+Permissions-Policy OK; config.js OK",
        failures,
    )


# ---------------------------------------------------------------------------
# (g) JS syntax & Search Normalization Regression Test (via Node.js)
# ---------------------------------------------------------------------------
def check_js_syntax_and_search_regression(report: GateReport):
    failures = []
    js_files = [
        "assets/js/app.js",
        "assets/js/config.js",
        "assets/js/products-data.js",
    ]
    # Run node --check on each file individually (node --check inspects one entry per invocation)
    for rel_js in js_files:
        proc = subprocess.run(
            ["node", "--check", rel_js],
            capture_output=True,
            text=True,
            cwd=str(ROOT_DIR),
        )
        if proc.returncode != 0:
            failures.append(f"node --check {rel_js} failed: {proc.stderr.strip() or proc.stdout.strip()}")

    # Node.js Search Normalization & Matching Regression Script + undefined PRODUCTS_DATA boot test
    node_regression = r"""
const fs = require('fs');
const vm = require('vm');

function makeSandbox() {
  const storage = new Map();
  const noop = () => {};
  const makeEl = () => ({
    classList: { add: noop, remove: noop, toggle: noop, contains: () => false },
    setAttribute: noop,
    getAttribute: () => null,
    removeAttribute: noop,
    addEventListener: noop,
    querySelector: () => null,
    querySelectorAll: () => [],
    closest: () => null,
    appendChild: noop,
    removeChild: noop,
    scrollIntoView: noop,
    focus: noop,
    select: noop,
    style: {},
    innerHTML: '',
    textContent: '',
    value: ''
  });
  const doc = {
    readyState: 'complete',
    documentElement: makeEl(),
    body: makeEl(),
    getElementById: () => null,
    querySelector: () => null,
    querySelectorAll: () => [],
    createElement: makeEl,
    addEventListener: noop,
    execCommand: () => true
  };
  const win = {
    location: { pathname: '/', search: '', href: 'https://jpciran.com/' },
    dataLayer: [],
    scrollY: 0,
    pageYOffset: 0,
    addEventListener: noop,
    dispatchEvent: noop,
    crypto: { getRandomValues: (arr) => { for (let i = 0; i < arr.length; i++) arr[i] = i + 1; return arr; } }
  };
  const ctx = {
    window: win,
    document: doc,
    localStorage: {
      getItem: (k) => (storage.has(k) ? storage.get(k) : null),
      setItem: (k, v) => storage.set(k, String(v)),
      removeItem: (k) => storage.delete(k)
    },
    navigator: {},
    CustomEvent: function (name, opts) { this.type = name; this.detail = opts && opts.detail; },
    URLSearchParams,
    FormData: function () { this.get = () => ''; },
    setTimeout,
    clearTimeout,
    console
  };
  win.window = win;
  return ctx;
}

const configSrc = fs.readFileSync('assets/js/config.js', 'utf8');
const productsSrc = fs.readFileSync('assets/js/products-data.js', 'utf8');
const appSrc = fs.readFileSync('assets/js/app.js', 'utf8');

// 1. Verify app.js initializes cleanly when window.PRODUCTS_DATA is undefined (/guides/ & /compare/)
{
  const ctxNoData = makeSandbox();
  vm.runInNewContext(configSrc, ctxNoData, { filename: 'assets/js/config.js' });
  vm.runInNewContext(appSrc, ctxNoData, { filename: 'assets/js/app.js' });
}

// 2. Load config.js + products-data.js + app.js (instrumented only to export internal search helpers)
const marker = 'if (document.readyState === "loading")';
if (!appSrc.includes(marker)) {
  console.error('Could not locate init hook in assets/js/app.js');
  process.exit(2);
}
const instrumentedAppSrc = appSrc.replace(
  marker,
  'window.__JPC_SEARCH_API__ = { normalizeSearchText, normalizeCompact, scoreProductMatch, getRankedProducts };\n  ' + marker
);

const ctx = makeSandbox();
vm.runInNewContext(configSrc, ctx, { filename: 'assets/js/config.js' });
vm.runInNewContext(productsSrc, ctx, { filename: 'assets/js/products-data.js' });
vm.runInNewContext(instrumentedAppSrc, ctx, { filename: 'assets/js/app.js' });

const api = ctx.window.__JPC_SEARCH_API__;
if (!api || typeof api.getRankedProducts !== 'function') {
  console.error('Failed to expose search API from assets/js/app.js');
  process.exit(2);
}

const testCases = [
  {
    query: '4V210-08',
    check: (res) => res.length > 0 && /4V210-08/i.test(res[0].item.code || res[0].item.sku || '')
  },
  {
    query: 'DSBC-50-250',
    check: (res) => res.length > 0 && /DSBC-50-250/i.test(res[0].item.code || res[0].item.sku || '')
  },
  {
    query: '0820055051',
    check: (res) => res.length > 0 && (
      /0820055051/.test(res[0].item.code || '') ||
      /0820055051/.test(res[0].item.articleNumber || '') ||
      /0820055051/.test(res[0].item.sku || '')
    )
  },
  {
    query: 'QS-8',
    check: (res) => res.length > 0 && /QS-8/i.test(res[0].item.code || res[0].item.sku || '')
  },
  {
    query: '۴V۲۱۰-۰۸',
    check: (res) => res.length > 0 && /4V210-08/i.test(res[0].item.code || res[0].item.sku || '')
  },
  {
    query: 'شیر برقی پنوماتیک',
    check: (res) => res.length > 0 && res[0].item.category === 'valves'
  },
  {
    query: 'جک پنوماتیک',
    check: (res) => res.length > 0 && res[0].item.category === 'cylinders'
  }
];

const report = [];
let failed = false;
for (const tc of testCases) {
  const res = api.getRankedProducts(tc.query, true);
  const ok = tc.check(res);
  if (!ok) failed = true;
  report.push({
    query: tc.query,
    count: res.length,
    topCode: res[0] ? res[0].item.code : null,
    topCategory: res[0] ? res[0].item.category : null,
    topScore: res[0] ? res[0].match.score : 0,
    ok
  });
}

console.log(JSON.stringify({ ok: !failed, results: report }));
if (failed) process.exit(1);
"""

    proc = subprocess.run(
        ["node", "-e", node_regression],
        capture_output=True,
        text=True,
        cwd=str(ROOT_DIR),
    )
    regression_summary = ""
    if proc.returncode != 0:
        detail = proc.stdout.strip() or proc.stderr.strip()
        failures.append(f"Search regression / undefined PRODUCTS_DATA test failed: {detail}")
    else:
        try:
            res_obj = json.loads(proc.stdout.strip())
            passed_q = sum(1 for r in res_obj["results"] if r["ok"])
            total_q = len(res_obj["results"])
            tops = ", ".join(f"{r['query']}->{r['topCode']}({r['count']})" for r in res_obj["results"])
            regression_summary = f"{passed_q}/{total_q} search queries passed ({tops}); undefined PRODUCTS_DATA boot OK"
        except Exception as exc:
            failures.append(f"Could not parse regression JSON output: {exc}")

    report.record(
        "g",
        "JS syntax & search normalization regression test",
        len(failures) == 0,
        f"node --check passed (3 JS files); {regression_summary}",
        failures,
    )


def main() -> int:
    html_files = discover_public_html_files()
    pages = parse_all_html_pages(html_files)

    report = GateReport()
    check_leaked_phrases(report, pages)
    check_catalog_and_js_integrity(report)
    check_structured_data(report, pages)
    check_seo_and_html(report, pages)
    check_sitemap_and_links(report, pages)
    check_performance_and_security(report, pages)
    check_js_syntax_and_search_regression(report)

    return report.print_and_exit()


if __name__ == "__main__":
    sys.exit(main())
