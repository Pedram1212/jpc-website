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
  h) Attribute types (flowRate/bore/stroke) & bore/stroke equivalence integrity (catalog, JS dataset, rendered pages)
  i) Category-appropriate product FAQs & double punctuation
  j) Canonical URL parity against data/canonical-baseline.json
  k) RFQ drawer markup and WhatsApp/email/form payload generation (Node harness)
  l) Optional Playwright E2E suite (--e2e)
  m) Vercel /index.html permanent redirects, cleanUrls hygiene, & zero index.html internal links

Exits 0 ONLY when 100% of checks pass; exits non-zero on ANY failure.
"""

import argparse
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
    ("verify", re.compile(r"\bverify\b", re.IGNORECASE)),
    ("to confirm", re.compile(r"to\s+confirm", re.IGNORECASE)),
    ("not independently verified", re.compile(r"not\s+independently\s+verified", re.IGNORECASE)),
    ("house-brand claim", re.compile(r"house-brand\s+claim", re.IGNORECASE)),
    ("female/male", re.compile(r"female/male", re.IGNORECASE)),
    ("pending review", re.compile(r"pending\s+review", re.IGNORECASE)),
    (r"\bTODO\b", re.compile(r"\bTODO\b", re.IGNORECASE)),
    (r"\bTBD\b", re.compile(r"\bTBD\b", re.IGNORECASE)),
    (r"\bplaceholder\b", re.compile(r"\bplaceholder\b", re.IGNORECASE)),
    ("قبل از انتشار", re.compile(r"قبل\s+از\s+انتشار")),
    ("پیش از انتشار", re.compile(r"پیش\s+از\s+انتشار")),
    ("کنترل فنی", re.compile(r"کنترل\s+فنی")),
    ("انتشار فقط بعد از", re.compile(r"انتشار\s+فقط\s+بعد\s+از")),
    ("fake RFQ success", re.compile(r"در\s+سامانه\s+ثبت\s+گردید")),
    ("باید بررسی شوند", re.compile(r"باید\s+بررسی\s+شوند")),
    ("باید ثبت شوند", re.compile(r"باید\s+ثبت\s+شوند")),
    ("باید جداگانه تأیید شوند", re.compile(r"باید\s+جداگانه\s+تأیید\s+شوند")),
    ("راستی‌آزمایی شوند", re.compile(r"راستی‌آزمایی\s+شوند")),
    ("ادعای سایت", re.compile(r"ادعای\s+سایت")),
]

DOUBLE_PUNCT_RE = re.compile(r"(?<!\.)\.\.(?!\.)|؟؟|!!|،،|\.:")

FLOW_VALUE_RE = re.compile(
    r"^\s*\d+(?:\.\d+)?(?:\s*[–\-~]\s*\d+(?:\.\d+)?)?\s*(?:N?l/min|L/min|لیتر\s+بر\s+دقیقه)\s*$",
    re.IGNORECASE,
)
PORT_OR_TUBE_LOOKALIKE_RE = re.compile(
    r"(?:^[GR]\s*\d/\d|^M\d+|NPT|شیلنگ|مطابق\s+دیتاشیت)", re.IGNORECASE
)

NON_CYLINDER_VALVE_FORBIDDEN_FAQ_TERMS = [
    ("ISO 15552", re.compile(r"ISO\s*15552", re.IGNORECASE)),
    ("ولتاژ بوبین", re.compile(r"ولتاژ\s+(?:و\s+توان\s+)?بوبین")),
    ("توان بوبین", re.compile(r"توان\s+بوبین")),
    ("شیار سنسور", re.compile(r"شیار\s+سنسور")),
    ("سنسور مگنتی", re.compile(r"سنسور\s+مگنتی")),
    ("بوبین", re.compile(r"بوبین|\bcoil\b", re.IGNORECASE)),
    ("ولتاژ", re.compile(r"ولتاژ|\bvoltage\b", re.IGNORECASE)),
    ("سنسور", re.compile(r"سنسور|\bsensor\b", re.IGNORECASE)),
]


# ---------------------------------------------------------------------------
# Pure Reusable Validators (tested by tests/unit/test_quality_gate_validators.py)
# ---------------------------------------------------------------------------
def validate_flow_rate(value) -> tuple:
    """Validate that flowRate is either None or a flow value with valid flow units (never a port/thread size)."""
    if value is None:
        return True, ""
    if not isinstance(value, str):
        return False, f"flowRate must be null or string, got {type(value).__name__}: {value!r}"
    s = value.strip()
    if not s:
        return False, "flowRate must be null instead of empty string"
    if PORT_OR_TUBE_LOOKALIKE_RE.search(s):
        return False, f"flowRate looks like a port/tube/placeholder value: {s!r}"
    if not FLOW_VALUE_RE.match(s):
        return False, f"flowRate lacks recognized flow units (L/min, Nl/min, لیتر بر دقیقه): {s!r}"
    return True, ""


def extract_bore_stroke(text: str):
    """Extract (bore_mm, stroke_mm) integer tuple from cylinder model/SKU strings, or None if not present."""
    if not text:
        return None
    s = str(text)
    for pat in (
        r"(?:DSBC|DNC|ADVU|ADN|DSNU|SDA|CQ2B|CM2B|CA2B|MCQI|CP96SDB|SC|MAL)[\s\-_]*0?(\d{2,3})[\s\-_x×/]+0?(\d{2,4})",
        r"PRA/1820?(\d{2,3})/M/0?(\d{2,4})",
        r"PRA[\-_]0?(\d{2,3})[\-_]0?(\d{2,4})",
        r"RM/80(\d{2})/M/0?(\d{2,4})",
        r"(?:Ø|سایز\s*)(\d{2,3})\s*[x×]\s*(\d{2,4})",
    ):
        m = re.search(pat, s, flags=re.IGNORECASE)
        if m:
            return (int(m.group(1)), int(m.group(2)))
    return None


def validate_equivalence_entry(source_product: dict, target_code_or_product) -> tuple:
    """Validate that a cylinder equivalence does not mismatch bore or stroke."""
    ta = source_product.get("technicalAttributes") or {}
    src_bore = ta.get("boreMm")
    src_stroke = ta.get("strokeMm")
    if src_bore is not None and src_stroke is not None:
        src_bs = (int(src_bore), int(src_stroke))
    else:
        src_bs = extract_bore_stroke(source_product.get("modelCode") or source_product.get("sku") or "")

    if not src_bs:
        return True, ""

    if isinstance(target_code_or_product, dict):
        tta = target_code_or_product.get("technicalAttributes") or {}
        if tta.get("boreMm") is not None and tta.get("strokeMm") is not None:
            tgt_bs = (int(tta["boreMm"]), int(tta["strokeMm"]))
        else:
            tgt_bs = extract_bore_stroke(
                target_code_or_product.get("modelCode") or target_code_or_product.get("sku") or ""
            )
        target_label = target_code_or_product.get("sku") or target_code_or_product.get("modelCode") or ""
    else:
        target_label = str(target_code_or_product or "")
        tgt_bs = extract_bore_stroke(target_label)

    if tgt_bs and tgt_bs != src_bs:
        return (
            False,
            f"{source_product.get('sku')} ({src_bs[0]}x{src_bs[1]}) mapped to mismatched target '{target_label}' ({tgt_bs[0]}x{tgt_bs[1]})",
        )
    return True, ""


def validate_category_faq_text(category_id: str, faq_text: str) -> list:
    """Return list of forbidden cylinder/valve terms appearing in non-cylinder/non-valve FAQs."""
    if category_id in ("pneumatic-cylinders", "directional-control-valves"):
        return []
    hits = []
    for label, rx in NON_CYLINDER_VALVE_FORBIDDEN_FAQ_TERMS:
        if rx.search(faq_text or ""):
            hits.append(label)
    return hits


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
# (a) Leaked internal/verification phrases check (HTML + llms + catalog rendered fields)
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

    # Also scan llms.txt and llms-full.txt
    for llms_name in ("llms.txt", "llms-full.txt"):
        llms_path = ROOT_DIR / llms_name
        if llms_path.exists():
            txt = llms_path.read_text(encoding="utf-8")
            for label, rx in LEAKED_PHRASE_PATTERNS:
                m = rx.search(txt)
                if m:
                    snippet = " ".join(txt[max(0, m.start() - 35) : m.end() + 35].split())
                    failures.append(f"{llms_name} matched '{label}': ...{snippet}...")

    # Also scan rendered fields in data/catalog-500.json
    catalog_path = ROOT_DIR / "data" / "catalog-500.json"
    if catalog_path.exists():
        cat_doc = json.loads(catalog_path.read_text(encoding="utf-8"))
        rendered_keys = (
            "manufacturer",
            "manufacturerAttribution",
            "titleFa",
            "shortDescriptionFa",
            "descriptionFa",
            "applicationsFa",
            "verificationStatusFa",
            "caveatsFa",
        )
        for prod in cat_doc.get("products", []):
            sku = prod.get("sku", "?")
            for k in rendered_keys:
                val = str(prod.get(k) or "")
                for label, rx in LEAKED_PHRASE_PATTERNS:
                    if rx.search(val):
                        failures.append(f"catalog-500.json[{sku}].{k} matched '{label}'")
                        break
            for sp in prod.get("specs") or []:
                if isinstance(sp, dict):
                    sval = str(sp.get("value") or "")
                    for label, rx in LEAKED_PHRASE_PATTERNS:
                        if rx.search(sval):
                            failures.append(f"catalog-500.json[{sku}].specs[{sp.get('label')}] matched '{label}'")
                            break

    report.record(
        "a",
        "Leaked internal/editorial phrases (HTML + llms + catalog)",
        len(failures) == 0,
        f"scanned {len(pages)} HTML files + llms*.txt + 500 catalog records, {len(failures)} matches",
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
        seen_skus = set()
        seen_ids = set()
        dups = []
        invalid_skus = []
        for p in products:
            sku_val = str(p.get("sku") or "").strip()
            id_val = str(p.get("id") or "").strip()
            if not sku_val or not re.match(r"^[A-Za-z0-9._/\- ]{3,}$", sku_val):
                invalid_skus.append(f"row={p.get('catalogRowId')} sku={sku_val!r}")
            if sku_val in seen_skus:
                dups.append(f"sku:{sku_val}")
            seen_skus.add(sku_val)
            if id_val in seen_ids:
                dups.append(f"id:{id_val}")
            seen_ids.add(id_val)
            key = f"{p.get('brand', '')}::{sku_val}"
            if key in seen_keys:
                dups.append(key)
            seen_keys.add(key)
        if dups:
            failures.append(f"data/catalog-500.json: {len(dups)} duplicate SKU/id entries: {dups[:5]}")
        if invalid_skus:
            failures.append(f"data/catalog-500.json: {len(invalid_skus)} invalid SKUs: {invalid_skus[:5]}")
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

                if "inLanguage" in obj and obj["inLanguage"] != "fa-IR":
                    failures.append(
                        f"{rel}: JSON-LD block #{idx}: inLanguage must be 'fa-IR', got {obj['inLanguage']!r}"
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
        f"validated {total_blocks} JSON-LD blocks across {len(pages)} pages ({org_pages} pages with Organization.founder; inLanguage fa-IR checked)",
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
        # /data/* and /reports/* must be served with X-Robots-Tag: noindex
        for noindex_source in ("/data/(.*)", "/reports/(.*)"):
            values = [
                str(h.get("value", ""))
                for rule in vj.get("headers", [])
                if rule.get("source") == noindex_source
                for h in rule.get("headers", [])
                if str(h.get("key", "")).lower() == "x-robots-tag"
            ]
            if not any("noindex" in v.lower() for v in values):
                failures.append(f"vercel.json: missing 'X-Robots-Tag: noindex' header on '{noindex_source}'")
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
        f"{guides_compare_count} /guides/+/compare/ pages skip products-data.js; {products_data_pages} deferred loads; vercel.json CSP+Permissions-Policy OK; /data+/reports X-Robots-Tag noindex OK; config.js OK",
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


# ---------------------------------------------------------------------------
# (h) Attribute types & equivalence integrity (data + rendered product pages)
# ---------------------------------------------------------------------------
def check_attributes_and_equivalences(report: GateReport, pages: dict):
    failures = []
    catalog_path = ROOT_DIR / "data" / "catalog-500.json"
    doc = json.loads(catalog_path.read_text(encoding="utf-8"))
    products = doc.get("products", [])
    by_id = {p["id"]: p for p in products}
    by_sku = {p["sku"]: p for p in products}
    by_slug = {}
    for p in products:
        slug = str((p.get("seo") or {}).get("urlSlug") or "").strip("/").replace("product/", "")
        if slug:
            by_slug[slug] = p

    for prod in products:
        sku = prod.get("sku", "?")
        ta = prod.get("technicalAttributes") or {}

        # 1. flowRate validation
        ok_fr, msg_fr = validate_flow_rate(prod.get("flowRate"))
        if not ok_fr:
            failures.append(f"catalog[{sku}]: {msg_fr}")

        # 2. Numeric attribute types (boreMm, strokeMm, flowRateLMin)
        for num_field in ("boreMm", "strokeMm", "flowRateLMin"):
            val = ta.get(num_field)
            if val is not None:
                if isinstance(val, bool) or not isinstance(val, (int, float)) or val <= 0:
                    failures.append(f"catalog[{sku}]: technicalAttributes.{num_field} invalid numeric value {val!r}")

        # 3. Equivalence bore/stroke consistency across equivalentTo, equivalentCodes, jpcAlternativeId, crossReferences
        for code in prod.get("equivalentTo") or []:
            ok_eq, msg_eq = validate_equivalence_entry(prod, code)
            if not ok_eq:
                failures.append(f"equivalentTo: {msg_eq}")
        for code in prod.get("equivalentCodes") or []:
            ok_eq, msg_eq = validate_equivalence_entry(prod, code)
            if not ok_eq:
                failures.append(f"equivalentCodes: {msg_eq}")
        alt_id = prod.get("jpcAlternativeId")
        if alt_id:
            target_p = by_id.get(alt_id) or prod.get("jpcAlternativeCode") or alt_id
            ok_eq, msg_eq = validate_equivalence_entry(prod, target_p)
            if not ok_eq:
                failures.append(f"jpcAlternativeId: {msg_eq}")
        if prod.get("jpcAlternativeCode"):
            ok_eq, msg_eq = validate_equivalence_entry(prod, prod.get("jpcAlternativeCode"))
            if not ok_eq:
                failures.append(f"jpcAlternativeCode: {msg_eq}")
        for xr in prod.get("crossReferences") or []:
            target_p = by_id.get(xr.get("targetId")) or by_sku.get(xr.get("targetSku")) or xr.get("targetModel")
            ok_eq, msg_eq = validate_equivalence_entry(prod, target_p)
            if not ok_eq:
                failures.append(f"crossReferences: {msg_eq}")
            if xr.get("tier") == "verified_direct_replacement" and not xr.get("evidenceUrl"):
                failures.append(f"crossReferences[{sku}]: verified_direct_replacement without evidenceUrl")

    # 3b. Frontend dataset must carry the same equivalence/flowRate data as the catalog
    js_src = (ROOT_DIR / "assets" / "js" / "products-data.js").read_text(encoding="utf-8")
    m_js = re.search(r"const\s+PRODUCTS_DATA\s*=\s*", js_src)
    if not m_js:
        failures.append("products-data.js: PRODUCTS_DATA not found")
    else:
        try:
            js_products, _ = json.JSONDecoder().raw_decode(js_src[m_js.end():])
        except ValueError as exc:
            js_products = []
            failures.append(f"products-data.js: cannot parse PRODUCTS_DATA ({exc})")
        for jp in js_products:
            cp = by_id.get(jp.get("id"))
            if not cp:
                continue
            for key in ("flowRate", "equivalentTo", "equivalentCodes", "jpcAlternativeId", "jpcAlternativeCode", "crossReferences"):
                if jp.get(key) != cp.get(key):
                    failures.append(f"products-data.js[{jp.get('sku')}].{key} differs from catalog-500.json")

    # 4. Rendered product-page cross-reference link check
    checked_pdp = 0
    for data in pages.values():
        rel = data["rel"]
        if not rel.startswith("product/") or not rel.endswith("/index.html"):
            continue
        slug = rel[len("product/") : -len("/index.html")]
        prod = by_slug.get(slug)
        if not prod:
            continue
        checked_pdp += 1
        raw = data["raw"]
        m_sec = re.search(
            r'id="compatible-products".*?(?=<section\s+class="section"\s+id="product-faq")',
            raw,
            flags=re.DOTALL,
        )
        if m_sec:
            sec_html = m_sec.group(0)
            for m_lnk in re.finditer(r'href="/product/([^/"]+)/"', sec_html):
                tgt_slug = m_lnk.group(1)
                tgt_prod = by_slug.get(tgt_slug)
                # Only cross-brand links (same-family variants intentionally list different strokes)
                if tgt_prod and tgt_prod.get("familyId") != prod.get("familyId"):
                    ok_eq, msg_eq = validate_equivalence_entry(prod, tgt_prod)
                    if not ok_eq:
                        failures.append(f"{rel} rendered cross-ref link: {msg_eq}")

    report.record(
        "h",
        "Attribute types (flowRate/bore/stroke) & equivalence integrity",
        len(failures) == 0,
        f"validated 500 catalog records + {checked_pdp} rendered product pages, {len(failures)} mismatches",
        failures,
    )


# ---------------------------------------------------------------------------
# (i) Category-appropriate FAQ & double punctuation check
# ---------------------------------------------------------------------------
def check_faq_relevance_and_punctuation(report: GateReport, pages: dict):
    failures = []
    catalog_path = ROOT_DIR / "data" / "catalog-500.json"
    doc = json.loads(catalog_path.read_text(encoding="utf-8"))
    by_slug = {}
    for p in doc.get("products", []):
        slug = str((p.get("seo") or {}).get("urlSlug") or "").strip("/").replace("product/", "")
        if slug:
            by_slug[slug] = p

    pdp_checked = 0
    for data in pages.values():
        rel = data["rel"]
        insp = data["inspector"]
        visible_text = " ".join(insp.visible_chunks)

        # Double punctuation in visible text
        m_dp = DOUBLE_PUNCT_RE.search(visible_text)
        if m_dp:
            snippet = " ".join(visible_text[max(0, m_dp.start() - 30) : m_dp.end() + 30].split())
            failures.append(f"{rel} [visible text] double punctuation '{m_dp.group(0)}': ...{snippet}...")

        # Double punctuation + category-appropriate FAQ in JSON-LD FAQPage
        is_pdp = rel.startswith("product/") and rel.endswith("/index.html")
        prod = by_slug.get(rel[len("product/") : -len("/index.html")]) if is_pdp else None
        if prod:
            pdp_checked += 1

        for block in insp.jsonld_blocks:
            try:
                jdoc = json.loads(block)
            except Exception:
                continue
            for obj in _iter_jsonld_objects(jdoc):
                if "FAQPage" in _node_types(obj):
                    for qobj in obj.get("mainEntity") or []:
                        if not isinstance(qobj, dict):
                            continue
                        q_txt = str(qobj.get("name") or "")
                        a_txt = str((qobj.get("acceptedAnswer") or {}).get("text") or "")
                        combo = f"{q_txt} {a_txt}"
                        m_qdp = DOUBLE_PUNCT_RE.search(combo)
                        if m_qdp:
                            snippet = combo[max(0, m_qdp.start() - 25) : m_qdp.end() + 25]
                            failures.append(f"{rel} [FAQ JSON-LD] double punctuation '{m_qdp.group(0)}': ...{snippet}...")
                        if prod:
                            bad_terms = validate_category_faq_text(prod.get("categoryId", ""), combo)
                            if bad_terms:
                                failures.append(
                                    f"{rel} [{prod.get('categoryId')}] inappropriate FAQ terms {bad_terms}: {q_txt[:60]}"
                                )

    # Category-appropriate cross-reference engineering notes
    for p in doc.get("products", []):
        cid = p.get("categoryId", "")
        for xref in p.get("crossReferences") or []:
            note = str(xref.get("engineeringNoteFa") or "")
            bad = list(validate_category_faq_text(cid, note))
            if cid == "pneumatic-cylinders" and "بوبین" in note:
                bad.append("بوبین")
            if cid == "directional-control-valves" and "شیار سنسور" in note:
                bad.append("شیار سنسور")
            if bad:
                failures.append(f"catalog[{p.get('sku')}] [{cid}] inappropriate cross-reference note terms {bad}")

    report.record(
        "i",
        "Category-appropriate FAQs & double punctuation hygiene",
        len(failures) == 0,
        f"checked {len(pages)} pages ({pdp_checked} product FAQs), {len(failures)} issues",
        failures,
    )


# ---------------------------------------------------------------------------
# (j) Canonical baseline parity (against data/canonical-baseline.json from main)
# ---------------------------------------------------------------------------
def check_canonical_baseline(report: GateReport, pages: dict):
    failures = []
    baseline_path = ROOT_DIR / "data" / "canonical-baseline.json"
    if not baseline_path.exists():
        failures.append("Missing data/canonical-baseline.json")
    else:
        bdoc = json.loads(baseline_path.read_text(encoding="utf-8"))
        expected_map = bdoc.get("canonicals", {})
        actual_map = {}
        for data in pages.values():
            rel = data["rel"]
            cans = data["inspector"].canonicals
            actual_map[rel] = cans[0] if cans else ""

        for rel, exp_url in sorted(expected_map.items()):
            if rel not in actual_map:
                failures.append(f"Baseline page removed: {rel} ({exp_url})")
            elif actual_map[rel] != exp_url:
                failures.append(f"Canonical changed on {rel}: expected '{exp_url}', got '{actual_map[rel]}'")
        for rel in sorted(set(actual_map.keys()) - set(expected_map.keys())):
            failures.append(f"Unexpected new HTML page not in canonical baseline: {rel} ({actual_map[rel]})")

    report.record(
        "j",
        "Canonical URL baseline parity (vs main 3d741f4)",
        len(failures) == 0,
        f"matched {len(pages)} pages against data/canonical-baseline.json, {len(failures)} diffs",
        failures,
    )


# ---------------------------------------------------------------------------
# (k) Static RFQ drawer & JS payload wiring check
# ---------------------------------------------------------------------------
RFQ_NODE_HARNESS = r"""
const fs = require('fs');
const vm = require('vm');
const noop = () => {};
const els = {};
function makeEl(id) {
  return { id, dataset: {}, style: {}, value: '', href: '', innerHTML: '', textContent: '',
    classList: { add: noop, remove: noop, toggle: noop, contains: () => false },
    setAttribute: noop, getAttribute: () => null, removeAttribute: noop, addEventListener: noop,
    querySelector: () => null, querySelectorAll: () => [], closest: () => null,
    appendChild: noop, removeChild: noop, scrollIntoView: noop, focus: noop, select: noop };
}
['rfq-whatsapp-send-btn','rfq-email-send-btn','rfq-send-whatsapp-btn','rfq-email-summary-btn',
 'inquiry','b2b-inquiry-form','b2b-tech-code','b2b-quantity','b2b-notes'].forEach((id) => { els[id] = makeEl(id); });
const basket = [
  { id: 'a', code: 'DSBC-32-200-PPVA-N3', nameFa: 'Test A', brand: 'Festo', brandFa: 'Festo', portSize: 'G1/8', qty: 5, note: '' },
  { id: 'b', code: 'JPC-4V210-08-24DC', nameFa: 'Test B', brand: 'JPC', brandFa: 'JPC', portSize: 'G1/4', qty: 3, note: '' }
];
const storage = new Map([['jpc_rfq_items', JSON.stringify(basket)], ['jpc_rfq_pending_transfer', '1']]);
const doc = { readyState: 'complete', documentElement: makeEl(), body: makeEl(),
  getElementById: (id) => els[id] || null, querySelector: () => null, querySelectorAll: () => [],
  createElement: () => makeEl(), addEventListener: noop, execCommand: () => true };
const win = { location: { pathname: '/', search: '', hash: '#inquiry', href: 'https://jpciran.com/#inquiry' },
  dataLayer: [], scrollY: 0, pageYOffset: 0, addEventListener: noop, dispatchEvent: noop,
  crypto: { getRandomValues: (a) => a } };
win.window = win;
const ctx = { window: win, document: doc, navigator: {}, console, URLSearchParams,
  setTimeout: () => 0, clearTimeout: noop,
  CustomEvent: function () {}, FormData: function () { this.get = () => ''; },
  localStorage: { getItem: (k) => (storage.has(k) ? storage.get(k) : null),
    setItem: (k, v) => storage.set(k, String(v)), removeItem: (k) => storage.delete(k) } };
vm.runInNewContext(fs.readFileSync('assets/js/config.js', 'utf8'), ctx);
vm.runInNewContext(fs.readFileSync('assets/js/app.js', 'utf8'), ctx);
const errs = [];
function expectItems(label, text) {
  for (const it of basket) {
    const re1 = new RegExp(it.code + ' \\(×' + it.qty + '\\)');
    const re2 = new RegExp(it.code + '[^\\n]*تعداد: ' + it.qty + ' عدد');
    if (!re1.test(text) && !re2.test(text)) errs.push(label + ' missing ' + it.code + ' x' + it.qty);
  }
}
for (const id of ['rfq-whatsapp-send-btn', 'rfq-send-whatsapp-btn']) {
  const h = els[id].href || '';
  if (!h.startsWith('https://wa.me/989121305167?text=')) errs.push(id + ' bad href ' + h.slice(0, 60));
  else expectItems(id, decodeURIComponent(h.split('?text=')[1]));
}
for (const id of ['rfq-email-send-btn', 'rfq-email-summary-btn']) {
  const h = els[id].href || '';
  if (!h.startsWith('mailto:info@jpciran.com?subject=') || !h.includes('&body=')) errs.push(id + ' bad href ' + h.slice(0, 60));
  else expectItems(id, decodeURIComponent(h.split('&body=')[1]));
}
expectItems('b2b-tech-code', els['b2b-tech-code'].value);
expectItems('b2b-notes', els['b2b-notes'].value);
if (!String(els['b2b-quantity'].value).includes('8')) errs.push('b2b-quantity missing total 8');
if (errs.length) { console.log(errs.join('; ')); process.exit(1); }
"""


def check_rfq_static_wiring(report: GateReport, pages: dict):
    failures = []
    app_txt = (ROOT_DIR / "assets" / "js" / "app.js").read_text(encoding="utf-8")
    required_js_tokens = [
        ("rfq-whatsapp-send-btn", "product-style WhatsApp button sync"),
        ("rfq-send-whatsapp-btn", "homepage-style WhatsApp button sync"),
        ("rfq-email-send-btn", "product-style email button sync"),
        ("rfq-email-summary-btn", "summary email button sync"),
        ("jpc_rfq_pending_transfer", "cross-page /#inquiry transfer flag"),
        ("applyBasketToInquiryForm", "inquiry form basket auto-population"),
        ("MAX_MAILTO_URL_LENGTH", "long mailto clipboard fallback"),
    ]
    for tok, desc in required_js_tokens:
        if tok not in app_txt:
            failures.append(f"assets/js/app.js missing {desc} ('{tok}')")

    home_style = 0
    prod_style = 0
    for data in pages.values():
        rel = data["rel"]
        raw = data["raw"]
        if 'id="rfq-drawer"' not in raw:
            failures.append(f"{rel}: missing #rfq-drawer")
            continue
        if 'id="rfq-populate-form-btn"' not in raw:
            failures.append(f"{rel}: missing #rfq-populate-form-btn")
        has_prod_btns = 'id="rfq-whatsapp-send-btn"' in raw and 'id="rfq-email-send-btn"' in raw
        has_home_btns = 'id="rfq-send-whatsapp-btn"' in raw
        if has_prod_btns:
            prod_style += 1
        elif has_home_btns:
            home_style += 1
        else:
            failures.append(f"{rel}: RFQ drawer missing recognized WhatsApp/email button IDs")

        if rel.startswith("product/"):
            m_btn = re.search(r'<button[^>]*id="pdp-add-rfq-btn"[^>]*>', raw)
            if not m_btn:
                failures.append(f"{rel}: missing #pdp-add-rfq-btn")
            else:
                for attr in ("data-product-id", "data-code"):
                    if not re.search(rf'{attr}="[^"]+"', m_btn.group(0)):
                        failures.append(f"{rel}: #pdp-add-rfq-btn missing {attr}")
            if 'id="pdp-rfq-qty"' not in raw:
                failures.append(f"{rel}: missing #pdp-rfq-qty")
        if 'id="inquiry"' in raw:
            for fid in ("b2b-inquiry-form", "b2b-tech-code", "b2b-quantity", "b2b-notes"):
                if f'id="{fid}"' not in raw:
                    failures.append(f"{rel}: inquiry form missing #{fid}")

    # Execute the real RFQ payload builders in Node with a synthetic basket
    proc = subprocess.run(["node", "-e", RFQ_NODE_HARNESS], capture_output=True, text=True, cwd=str(ROOT_DIR))
    if proc.returncode != 0:
        failures.append("RFQ payload harness failed: " + (proc.stdout.strip() or proc.stderr.strip())[:800])

    report.record(
        "k",
        "RFQ drawer markup & JS payload wiring",
        len(failures) == 0,
        f"{home_style} homepage-style + {prod_style} product-style drawers; {len(failures)} issues (incl. Node payload harness)",
        failures,
    )


# ---------------------------------------------------------------------------
# (l) Optional Playwright E2E regression check (--e2e)
# ---------------------------------------------------------------------------
def check_e2e_suite(report: GateReport):
    runner = ROOT_DIR / "scripts" / "run-e2e.sh"
    if not runner.exists():
        report.record("l", "Playwright E2E regression suite", False, "missing scripts/run-e2e.sh", ["scripts/run-e2e.sh not found"])
        return
    proc = subprocess.run(["bash", str(runner)], capture_output=True, text=True, cwd=str(ROOT_DIR))
    ok = proc.returncode == 0
    tail = (proc.stdout + "\n" + proc.stderr).strip().splitlines()[-10:]
    report.record(
        "l",
        "Playwright E2E regression suite (--e2e)",
        ok,
        "scripts/run-e2e.sh passed" if ok else f"scripts/run-e2e.sh exited {proc.returncode}",
        [] if ok else tail,
    )


# ---------------------------------------------------------------------------
# (m) Vercel /index.html permanent redirects & internal link hygiene
# ---------------------------------------------------------------------------
_VERCEL_PARAM_RE = re.compile(r":([A-Za-z_][A-Za-z0-9_]*)")
_INDEX_HTML_REF_RE = re.compile(r"(?:^|/|['\"(\s])index\.html(?:[?#]|['\")\s]|$)", re.IGNORECASE)


def compile_vercel_path_pattern(pattern: str) -> re.Pattern:
    """Compile Vercel path-to-regexp subset (:param and (.*)) into a regex."""
    tokens = re.split(r"(:[A-Za-z_][A-Za-z0-9_]*|\(\.\*\))", pattern)
    parts = ["^"]
    for tok in tokens:
        if not tok:
            continue
        if tok == "(.*)":
            parts.append("(.*)")
        elif tok.startswith(":"):
            parts.append(f"(?P<{tok[1:]}>[^/]+)")
        else:
            parts.append(re.escape(tok))
    parts.append("$")
    return re.compile("".join(parts))


def match_vercel_redirect(path: str, redirect_rules: list):
    """Return (rule, resolved_destination) for the first matching Vercel redirect rule, or None."""
    for rule in redirect_rules:
        src = rule.get("source", "")
        dest = rule.get("destination", "")
        rx = compile_vercel_path_pattern(src)
        m = rx.match(path)
        if m:
            gd = m.groupdict()
            resolved = _VERCEL_PARAM_RE.sub(lambda pm: gd[pm.group(1)], dest)
            return rule, resolved
    return None


def validate_vercel_redirects(vercel_config: dict, sitemap_urls: list) -> list:
    """
    Pure validator for vercel.json redirect configuration against sitemap URLs.
    Returns list of error strings (empty list means pass).
    """
    errors = []
    if vercel_config.get("cleanUrls") is not False:
        errors.append(f"vercel.json: cleanUrls must be false, got {vercel_config.get('cleanUrls')!r}")

    redirects = vercel_config.get("redirects")
    if not isinstance(redirects, list) or len(redirects) == 0:
        errors.append("vercel.json: missing non-empty 'redirects' array")
        return errors

    # No redirect rule may target a .html destination
    for idx, rule in enumerate(redirects):
        dest = str(rule.get("destination") or "")
        if dest.endswith(".html"):
            errors.append(f"vercel.json redirects[{idx}]: destination targets .html page ({dest!r})")

    dir_paths = []
    legacy_paths = []
    all_canonical_paths = []
    for full_url in sitemap_urls:
        p = urlparse(full_url).path or "/"
        all_canonical_paths.append(p)
        if p.endswith("/"):
            dir_paths.append(p)
        else:
            legacy_paths.append(p)

    # 1. Every directory-style sitemap URL must have a permanent redirect from its /index.html form to clean path
    for clean_path in dir_paths:
        idx_path = "/index.html" if clean_path == "/" else f"{clean_path}index.html"
        hit = match_vercel_redirect(idx_path, redirects)
        if not hit:
            errors.append(f"Missing redirect for {idx_path} -> {clean_path}")
            continue
        rule, resolved_dest = hit
        is_perm = rule.get("permanent") is True or rule.get("statusCode") in (301, 308)
        if not is_perm:
            errors.append(f"Redirect for {idx_path} is not permanent (rule={rule!r})")
        if resolved_dest != clean_path:
            errors.append(f"Redirect for {idx_path} resolves to {resolved_dest!r}, expected {clean_path!r}")

    # 2. No redirect may match any canonical URL (including legacy .html pages) as source
    for canon_path in all_canonical_paths:
        hit = match_vercel_redirect(canon_path, redirects)
        if hit:
            rule, resolved_dest = hit
            errors.append(
                f"Canonical URL {canon_path!r} is matched as redirect source by {rule.get('source')!r} -> {resolved_dest!r}"
            )

    # 3. No redirect may match legacy .html pages (explicit check even if not in canonical list)
    for leg_path in legacy_paths:
        hit = match_vercel_redirect(leg_path, redirects)
        if hit:
            rule, _ = hit
            errors.append(f"Legacy page {leg_path!r} is matched by redirect rule {rule.get('source')!r}")

    return errors


def check_redirects_and_index_links(report: GateReport, pages: dict):
    failures = []
    vercel_path = ROOT_DIR / "vercel.json"
    sitemap_path = ROOT_DIR / "sitemap.xml"

    dir_count = 0
    try:
        vj = json.loads(vercel_path.read_text(encoding="utf-8"))
        root = ET.fromstring(sitemap_path.read_text(encoding="utf-8"))
        ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        locs = root.findall(".//sm:loc", ns) or root.findall(".//loc")
        sitemap_urls = [el.text.strip() for el in locs if el.text and el.text.strip()]
        dir_count = sum(1 for u in sitemap_urls if (urlparse(u).path or "/").endswith("/"))
        failures.extend(validate_vercel_redirects(vj, sitemap_urls))
    except Exception as exc:
        failures.append(f"Failed validating vercel.json redirects: {exc}")

    # Verify zero internal href/src pointing to index.html across HTML files
    for data in pages.values():
        rel = data["rel"]
        for tag, attr, ref in data["inspector"].internal_refs:
            if not ref or ref.startswith("#"):
                continue
            low = ref.lower()
            if low.startswith(("mailto:", "tel:", "javascript:", "data:")):
                continue
            if low.startswith(("http://", "https://", "//")):
                if not (ref.startswith(f"{SITE_ORIGIN}/") or ref == SITE_ORIGIN):
                    continue
            ref_path = urlparse(ref).path
            if ref_path == "index.html" or ref_path.endswith("/index.html"):
                failures.append(f"{rel}: internal {tag}[{attr}] points to index.html ({ref!r})")

    # Verify zero references to index.html in JS files
    for js_file in sorted((ROOT_DIR / "assets" / "js").glob("*.js")):
        txt = js_file.read_text(encoding="utf-8", errors="ignore")
        if _INDEX_HTML_REF_RE.search(txt):
            failures.append(f"{js_file.relative_to(ROOT_DIR).as_posix()}: contains reference to index.html")

    # Verify zero references to index.html in sitemap.xml, llms.txt, llms-full.txt
    for fname in ("sitemap.xml", "llms.txt", "llms-full.txt"):
        fpath = ROOT_DIR / fname
        if fpath.exists():
            txt = fpath.read_text(encoding="utf-8", errors="ignore")
            if _INDEX_HTML_REF_RE.search(txt):
                failures.append(f"{fname}: contains reference to index.html")

    report.record(
        "m",
        "Vercel /index.html permanent redirects & internal link hygiene",
        len(failures) == 0,
        f"verified {dir_count} directory-style URLs have permanent /index.html -> clean redirects, cleanUrls=false, 0 index.html links",
        failures,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="JPC Iran Automated Quality Gate Suite")
    parser.add_argument("--e2e", action="store_true", help="Also run the Playwright E2E suite (scripts/run-e2e.sh)")
    args = parser.parse_args()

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
    check_attributes_and_equivalences(report, pages)
    check_faq_relevance_and_punctuation(report, pages)
    check_canonical_baseline(report, pages)
    check_rfq_static_wiring(report, pages)
    check_redirects_and_index_links(report, pages)
    if args.e2e:
        check_e2e_suite(report)

    return report.print_and_exit()


if __name__ == "__main__":
    sys.exit(main())
