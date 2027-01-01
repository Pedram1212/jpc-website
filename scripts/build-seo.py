#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Jalali Pneumatic Company (JPC) - Static SEO, GEO & Multi-Page Sync Build Script
Zero-dependency Python 3 script that:
1. Parses PRODUCTS_DATA from assets/js/products-data.js
2. Pre-renders crawlable HTML product cards between <!-- SSR_PRODUCTS_START --> and <!-- SSR_PRODUCTS_END -->
   in index.html, solenoid-valves.html, pneumatic-cylinders.html, and frl-accessories.html.
3. Injects clean ItemList JSON-LD structured data (with position, name, and url — zero
   Product, ProductGroup, Offer, AggregateRating, or Review blocks)
   between <!-- SSR_JSONLD_PRODUCTS_START --> and <!-- SSR_JSONLD_PRODUCTS_END -->.
4. Synchronizes the Part 1/2/3 Industrial Design System Utility Bar, Sticky Header, Mobile Drawer,
   RFQ Basket Drawer, Footer, and cache-busted deferred asset links (?v=20261122) across ALL 9 HTML pages,
   and normalizes JSON-LD so Organization.founder ("امیر جلالی") appears once in JSON-LD and <=3 times visibly.
5. Regenerates llms.txt, llms-full.txt, sitemap.xml, and robots.txt cleanly.
"""

import html
import json
import re
from datetime import date
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
PRODUCTS_JS_PATH = ROOT_DIR / "assets" / "js" / "products-data.js"
LLMS_TXT_PATH = ROOT_DIR / "llms.txt"
LLMS_FULL_PATH = ROOT_DIR / "llms-full.txt"
SITEMAP_PATH = ROOT_DIR / "sitemap.xml"
SITEMAP_HASH_MANIFEST_PATH = ROOT_DIR / "data" / "sitemap-hashes.json"
ROBOTS_PATH = ROOT_DIR / "robots.txt"

ASSET_VERSION = "20261228"

# Explicit lastmod overrides for manually edited root HTML pages whose content
# changed outside the template generator (preserves existing lastmod on all
# untouched pages in sitemap.xml).
SITEMAP_LASTMOD_OVERRIDES = {
    "https://jpciran.com/pneumatic-cylinders.html": "2026-12-29",
    "https://jpciran.com/solenoid-valves.html": "2026-12-29",
    "https://jpciran.com/pneumatics-lalehzar-tehran.html": "2026-12-29",
    "https://jpciran.com/what-is-pneumatics-jpc.html": "2026-12-29",
}

ALL_HTML_PAGES = [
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

PAGE_TARGETS = [
    ("index.html", "all", "https://jpciran.com/"),
    ("solenoid-valves.html", "valves", "https://jpciran.com/solenoid-valves.html"),
    ("pneumatic-cylinders.html", "cylinders", "https://jpciran.com/pneumatic-cylinders.html"),
    ("frl-accessories.html", "frl-accessories", "https://jpciran.com/frl-accessories.html"),
]


def parse_products_from_js(js_path: Path) -> list:
    """
    Pure Python 3 parser that extracts PRODUCTS_DATA array from assets/js/products-data.js
    without requiring Node.js or any external packages.
    """
    raw = js_path.read_text(encoding="utf-8")

    match = re.search(
        r"const\s+PRODUCTS_DATA\s*=\s*(\[.*?\])\s*;\s*(?:/\*|const\s+PRODUCT_FAMILIES|window\.PRODUCT_CATEGORIES)",
        raw,
        flags=re.DOTALL,
    )
    if not match:
        raise ValueError("Could not locate PRODUCTS_DATA array in products-data.js")

    js_array = match.group(1)

    cleaned_lines = []
    for line in js_array.splitlines():
        stripped = line.strip()
        if stripped.startswith("//"):
            continue
        cleaned_lines.append(line)
    js_clean = "\n".join(cleaned_lines)

    def replace_single_quoted(m: re.Match) -> str:
        inner = m.group(1)
        inner_escaped = inner.replace("\\", "\\\\").replace('"', '\\"')
        return f'"{inner_escaped}"'

    js_clean = re.sub(r"'([^'\\]*(?:\\.[^'\\]*)*)'", replace_single_quoted, js_clean)
    js_clean = re.sub(r"(?m)^(\s*)([a-zA-Z_][a-zA-Z0-9_]*)\s*:", r'\1"\2":', js_clean)
    js_clean = re.sub(r",\s*([}\]])", r"\1", js_clean)

    return json.loads(js_clean)


def get_schematic_svg(schematic_type: str) -> str:
    if schematic_type in ("valve-5-2", "valve-5-2-double", "valve-5-3"):
        return """<svg viewBox="0 0 120 64" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
            <rect x="20" y="14" width="40" height="36" rx="2" stroke="currentColor" stroke-width="2"/>
            <rect x="60" y="14" width="40" height="36" rx="2" stroke="currentColor" stroke-width="2"/>
            <rect x="6" y="22" width="14" height="20" rx="1" stroke="#F28C28" stroke-width="2"/>
            <line x1="9" y1="38" x2="17" y2="26" stroke="#F28C28" stroke-width="1.8"/>
            <path d="M100 26L106 20L110 32L114 20L118 26" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
            <line x1="32" y1="50" x2="32" y2="14" stroke="currentColor" stroke-width="1.8"/>
            <polygon points="32,14 29,20 35,20" fill="currentColor"/>
            <line x1="48" y1="14" x2="48" y2="50" stroke="currentColor" stroke-width="1.8"/>
            <polygon points="48,50 45,44 51,44" fill="currentColor"/>
            <line x1="72" y1="50" x2="88" y2="14" stroke="#F28C28" stroke-width="1.8"/>
            <circle cx="32" cy="8" r="2.2" fill="currentColor"/>
            <circle cx="48" cy="8" r="2.2" fill="currentColor"/>
            <circle cx="40" cy="56" r="2.2" fill="#F28C28"/>
          </svg>"""
    if schematic_type == "valve-3-2":
        return """<svg viewBox="0 0 120 64" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
            <rect x="24" y="14" width="36" height="36" rx="2" stroke="currentColor" stroke-width="2"/>
            <rect x="60" y="14" width="36" height="36" rx="2" stroke="currentColor" stroke-width="2"/>
            <rect x="10" y="22" width="14" height="20" rx="1" stroke="#F28C28" stroke-width="2"/>
            <line x1="12" y1="38" x2="21" y2="26" stroke="#F28C28" stroke-width="1.8"/>
            <line x1="42" y1="50" x2="42" y2="14" stroke="currentColor" stroke-width="1.8"/>
            <polygon points="42,14 39,20 45,20" fill="currentColor"/>
            <line x1="74" y1="38" x2="82" y2="38" stroke="#F28C28" stroke-width="2"/>
            <line x1="78" y1="38" x2="78" y2="50" stroke="#F28C28" stroke-width="2"/>
            <path d="M96 28L102 22L106 34L110 22L114 28" stroke="currentColor" stroke-width="1.8"/>
          </svg>"""
    if schematic_type in ("cylinder-double", "cylinder-tierod"):
        return """<svg viewBox="0 0 120 64" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
            <rect x="14" y="14" width="72" height="36" rx="3" stroke="currentColor" stroke-width="2"/>
            <line x1="46" y1="14" x2="46" y2="50" stroke="#F28C28" stroke-width="3"/>
            <line x1="46" y1="32" x2="112" y2="32" stroke="currentColor" stroke-width="4"/>
            <rect x="108" y="25" width="6" height="14" rx="1" fill="#F28C28"/>
            <line x1="22" y1="14" x2="22" y2="6" stroke="currentColor" stroke-width="2"/>
            <line x1="78" y1="14" x2="78" y2="6" stroke="currentColor" stroke-width="2"/>
            <line x1="14" y1="20" x2="86" y2="20" stroke="currentColor" stroke-width="1" stroke-dasharray="3 3"/>
            <line x1="14" y1="44" x2="86" y2="44" stroke="currentColor" stroke-width="1" stroke-dasharray="3 3"/>
          </svg>"""
    if schematic_type in ("cylinder-compact", "cylinder-mini"):
        return """<svg viewBox="0 0 120 64" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
            <rect x="24" y="12" width="52" height="40" rx="3" stroke="currentColor" stroke-width="2"/>
            <line x1="50" y1="12" x2="50" y2="52" stroke="#F28C28" stroke-width="3"/>
            <line x1="50" y1="32" x2="104" y2="32" stroke="currentColor" stroke-width="4.5"/>
            <circle cx="34" cy="22" r="2.5" fill="currentColor"/>
            <circle cx="66" cy="22" r="2.5" fill="currentColor"/>
            <circle cx="34" cy="42" r="2.5" fill="currentColor"/>
            <circle cx="66" cy="42" r="2.5" fill="currentColor"/>
          </svg>"""
    if schematic_type == "cylinder-rodless":
        return """<svg viewBox="0 0 120 64" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
            <rect x="10" y="24" width="100" height="22" rx="2" stroke="currentColor" stroke-width="2"/>
            <rect x="44" y="12" width="32" height="12" rx="2" stroke="#F28C28" stroke-width="2"/>
            <line x1="60" y1="24" x2="60" y2="46" stroke="#F28C28" stroke-width="2.5"/>
            <line x1="18" y1="35" x2="102" y2="35" stroke="currentColor" stroke-width="1.2" stroke-dasharray="4 3"/>
          </svg>"""
    return """<svg viewBox="0 0 120 64" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
            <rect x="18" y="12" width="26" height="40" rx="2" stroke="currentColor" stroke-width="2"/>
            <line x1="31" y1="12" x2="31" y2="52" stroke="currentColor" stroke-width="1.5" stroke-dasharray="3 3"/>
            <circle cx="60" cy="32" r="14" stroke="#F28C28" stroke-width="2"/>
            <line x1="60" y1="32" x2="67" y2="24" stroke="#F28C28" stroke-width="2" stroke-linecap="round"/>
            <rect x="76" y="12" width="26" height="40" rx="2" stroke="currentColor" stroke-width="2"/>
            <line x1="8" y1="32" x2="18" y2="32" stroke="currentColor" stroke-width="2"/>
            <line x1="44" y1="32" x2="46" y2="32" stroke="currentColor" stroke-width="2"/>
            <line x1="74" y1="32" x2="76" y2="32" stroke="currentColor" stroke-width="2"/>
            <line x1="102" y1="32" x2="112" y2="32" stroke="currentColor" stroke-width="2"/>
          </svg>"""


def _extract_bore_stroke_card(text: str):
    if not text:
        return None
    s = str(text)
    for pat in (
        r"(?:DSBC|DNC|ADVU|ADN|DSNU|SDA|CQ2B|CM2B|CA2B|MCQI|CP96SDB|SC|MAL)[\s\-_]*0?(\d{2,3})[\s\-_x×/]+0?(\d{2,4})",
        r"PRA/1820?(\d{2,3})/M/0?(\d{2,4})",
        r"PRA[\-_]0?(\d{2,3})[\-_]0?(\d{2,4})",
        r"(?:Ø|سایز\s*)(\d{2,3})\s*[x×]\s*(\d{2,4})",
    ):
        m = re.search(pat, s, flags=re.IGNORECASE)
        if m:
            return (int(m.group(1)), int(m.group(2)))
    return None


def _is_safe_card_equiv(product: dict, target_code: str) -> bool:
    if not target_code:
        return False
    ta = product.get("technicalAttributes") or {}
    if ta.get("boreMm") is not None and ta.get("strokeMm") is not None:
        src_bs = (int(ta["boreMm"]), int(ta["strokeMm"]))
        tgt_bs = _extract_bore_stroke_card(target_code)
        if tgt_bs and tgt_bs != src_bs:
            return False
    return True


def render_product_card_html(product: dict) -> str:
    is_jpc = product.get("brand") == "JPC"
    badge_class = "badge-jpc" if is_jpc else "badge-euro"
    status_class = (
        "status-available"
        if product.get("availabilityStatus") == "available"
        else "status-inquiry"
    )

    cat = product.get("category")
    if cat == "valves":
        third_label = "ولتاژ بوبین / آرایش"
        third_val = f"{product.get('voltage') or 'مطابق دیتاشیت'} | {product.get('valveConfiguration') or ''}"
    elif cat == "cylinders":
        third_label = "مشخصات کورس و سیلندر"
        third_val = product.get("boreStrokeSpec") or product.get("cylinderType") or "مطابق دیتاشیت"
    else:
        third_label = "مشخصات فنی / دبی"
        third_val = product.get("accessoryType") or product.get("flowRate") or "نامشخص / از دیتاشیت سازنده"

    cross_ref_html = ""
    alt_code_raw = product.get("jpcAlternativeCode") or ""
    if not is_jpc and product.get("jpcAlternativeId") and _is_safe_card_equiv(product, alt_code_raw):
        alt_id = html.escape(product["jpcAlternativeId"])
        alt_code = html.escape(alt_code_raw or "مشاهده JPC")
        cross_ref_html = f"""
            <div class="jpc-equivalent-banner">
              <span class="jpc-equivalent-text">
                گزینه پیشنهادی برای بررسی فنی در برند JPC
              </span>
              <button
                type="button"
                class="jpc-equivalent-switch-btn js-switch-to-jpc"
                data-target-id="{alt_id}"
                title="مشاهده گزینه پیشنهادی برای بررسی فنی در برند JPC"
              >
                <span class="mono" dir="ltr">{alt_code}</span> ←
              </button>
            </div>"""
    elif is_jpc and product.get("equivalentTo"):
        safe_eqs = [e for e in product["equivalentTo"] if _is_safe_card_equiv(product, e)]
        if safe_eqs:
            sample_equiv = " · ".join(safe_eqs[:3])
            cross_ref_html = f"""
            <div class="equivalent-codes-strip">
              <span>گزینه‌های پیشنهادی برای بررسی فنی:</span>
              <span class="mono" dir="ltr" style="font-weight:700; color:var(--steel-accent);">{html.escape(sample_equiv)}</span>
            </div>"""

    pid = html.escape(product["id"])
    pcode = html.escape(product["code"])
    pname_fa = html.escape(product["nameFa"])
    pbrand_fa = html.escape(product["brandFa"])
    pavail_fa = html.escape(product["availabilityFa"])
    pcat_fa = html.escape(product["categoryTitleFa"])
    pport = html.escape(product["portSize"])
    ppress = html.escape(product["pressureRange"])
    pthird_val = html.escape(third_val)
    pdatasheet = html.escape(product["datasheetUrl"])
    svg_markup = get_schematic_svg(product.get("schematicType", ""))

    return f"""          <article class="product-card {'is-jpc-brand' if is_jpc else ''}" id="card-{pid}" data-product-id="{pid}">
            <div>
              <div class="product-card-top">
                <span class="brand-badge {badge_class}">{pbrand_fa}</span>
                <span class="status-badge {status_class}">{pavail_fa}</span>
              </div>

              <div class="product-schematic-box">
                <div class="schematic-svg-wrap">
                  {svg_markup}
                </div>
                <div class="schematic-meta">
                  <div class="product-code-row">
                    <button
                      type="button"
                      class="copy-code-btn js-copy-btn"
                      data-copy="{pcode}"
                      title="کپی کد فنی"
                    >
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>
                        <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>
                      </svg>
                      <span>کپی</span>
                    </button>
                    <span class="product-code-pill" dir="ltr">{pcode}</span>
                  </div>
                  <span class="product-cat-label">{pcat_fa}</span>
                </div>
              </div>

              <div class="product-card-body">
                <h3 class="product-title-fa"><a href="/product/{html.escape(str(product.get('seo', {}).get('urlSlug', '')).strip('/').replace('product/', '') or product['id'])}/" style="color:inherit; text-decoration:none;">{pname_fa}</a></h3>
                {cross_ref_html}
                <div class="product-specs-table">
                  <div class="spec-cell">
                    <span class="spec-key">سایز پورت (Port)</span>
                    <span class="spec-val mono" dir="ltr">{pport}</span>
                  </div>
                  <div class="spec-cell">
                    <span class="spec-key">فشار کاری (Pressure)</span>
                    <span class="spec-val mono" dir="ltr">{ppress}</span>
                  </div>
                  <div class="spec-cell spec-cell-wide">
                    <span class="spec-key">{third_label}</span>
                    <span class="spec-val">{pthird_val}</span>
                  </div>
                </div>
              </div>
            </div>

            <div class="product-card-footer">
              <div class="product-card-actions">
                <button
                  type="button"
                  class="btn btn-amber btn-sm js-quote-trigger"
                  data-id="{pid}"
                >
                  درخواست استعلام قیمت
                </button>
                <button
                  type="button"
                  class="btn btn-rfq-add btn-sm js-add-rfq-btn"
                  data-id="{pid}"
                >
                  + افزودن به لیست استعلام
                </button>
              </div>
              <div class="product-sub-links">
                <button
                  type="button"
                  class="product-pdf-link js-spec-trigger"
                  data-id="{pid}"
                >
                  مشاهده مشخصات فنی و کدهای معادل ←
                </button>
                <a
                  href="{pdatasheet}"
                  download
                  class="product-pdf-link"
                >
                  دانلود PDF
                </a>
              </div>
            </div>
          </article>"""


def build_jsonld_itemlist(products: list, page_url: str, category_filter: str) -> str:
    """
    Build clean schema.org ItemList with ListItem entries (position, name, url only —
    no nested Product, ProductGroup, Offer, AggregateRating, or Review entities).
    """
    list_items = []
    for idx, p in enumerate(products, start=1):
        slug = str(p.get("seo", {}).get("urlSlug", "")).strip("/").replace("product/", "") or p["id"]
        name_en = p.get("nameEn") or p.get("titleEn") or ""
        name_fa = p.get("nameFa") or p.get("titleFa") or p.get("code") or p["id"]
        display_name = f"{name_fa} ({name_en})" if name_en else name_fa
        list_items.append(
            {
                "@type": "ListItem",
                "position": idx,
                "name": display_name,
                "url": f"https://jpciran.com/product/{slug}/",
            }
        )

    schema_obj = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "@id": f"{page_url}#catalog-itemlist",
        "name": f"لیست تجهیزات پنوماتیک صنعتی شرکت جلالی پنوماتیک (JPC) - {category_filter}",
        "numberOfItems": len(list_items),
        "itemListElement": list_items,
    }

    json_str = json.dumps(schema_obj, ensure_ascii=False, indent=2)
    return f'<script type="application/ld+json" id="jpc-products-itemlist-schema">\n{json_str}\n  </script>'


def build_shared_header_and_drawers(filename: str) -> str:
    """
    Build the unified Section A (Utility Bar), Section B (Sticky Main Header),
    Mobile Navigation Drawer, and Multi-Item RFQ Slide-Over Drawer for any page.
    On index.html, anchor links point to #catalog, #calculator, etc.
    On subpages, anchor links point to /#catalog, /#calculator, etc.
    """
    is_home = filename == "index.html"
    prefix = "" if is_home else "/"

    nav_products_active = ' active' if filename in ("index.html", "solenoid-valves.html", "pneumatic-cylinders.html", "frl-accessories.html") else ''
    nav_xref_active = ' active' if filename == "festo-cross-reference.html" else ''
    nav_docs_active = ' active' if filename in ("what-is-pneumatics-jpc.html", "pneumatic-cylinder-buying-guide.html", "solenoid-valve-guide.html") else ''
    nav_about_active = ' active' if filename == "pneumatics-lalehzar-tehran.html" else ''

    return f"""  <!-- ===================================================================
       SECTION A — UTILITY BAR
       =================================================================== -->
  <div class="top-tech-bar">
    <div class="container top-tech-bar-inner">
      <div class="top-tech-items">
        <span class="top-tech-item">
          <span class="top-tech-dot"></span>
          <span>شرکت جلالی پنوماتیک (<strong class="mono" dir="ltr" style="color: #F28C28;">JPC</strong>) — تهران، لاله‌زار جنوبی، روبروی کوچه علیپور، پاساژ رزاق‌منش، پلاک ۱</span>
        </span>
        <span class="top-tech-item">
          <span>تلفن‌های ثابت:</span>
          <a href="tel:+982133110796" class="mono" dir="ltr" style="color: #F5F7FA; font-weight: 700;">021-33110796</a>
          <span>|</span>
          <a href="tel:+982133932529" class="mono" dir="ltr" style="color: #F5F7FA; font-weight: 700;">021-33932529</a>
        </span>
        <span class="top-tech-item">
          <span>ساعات کاری:</span>
          <span>شنبه تا پنج‌شنبه ۰۹:۰۰ تا ۱۸:۰۰</span>
        </span>
      </div>
      <div class="top-tech-items">
        <span class="top-tech-item">
          <span>همراه و واتساپ:</span>
          <a href="tel:+989121305167" class="mono" dir="ltr" style="color: #20B47C; font-weight: 700;">09121305167</a>
        </span>
        <a href="https://wa.me/989121305167" target="_blank" rel="noopener noreferrer" class="top-tech-item" style="color: #20B47C; font-weight: 700;">
          <span>پشتیبانی و استعلام واتساپ</span>
        </a>
        <a href="https://ai.jpciran.com" target="_blank" rel="noopener noreferrer" class="top-tech-item" style="color: #F28C28; font-weight: 700;">
          <span>دستیار هوشمند تشخیص پلاک AI</span>
        </a>
      </div>
    </div>
  </div>

  <!-- ===================================================================
       SECTION B — STICKY MAIN HEADER
       =================================================================== -->
  <header class="site-header" id="top">
    <div class="container header-inner">
      <a href="/" class="brand-logo" aria-label="شرکت جلالی پنوماتیک (JPC) - صفحه اصلی">
        <div class="brand-mark">JPC</div>
        <div class="brand-text">
          <span class="brand-name-fa">شرکت جلالی پنوماتیک (JPC)</span>
          <span class="brand-name-sub">JALALI PNEUMATIC CO.</span>
          <span class="brand-owner-sub">با مدیریت امیر جلالی</span>
        </div>
      </a>

      <nav class="main-nav" aria-label="ناوبری اصلی">
        <a href="/products/" class="nav-link{nav_products_active}">محصولات</a>
        <a href="/brands/jpc/" class="nav-link">
          <span>برندها</span>
          <span class="nav-link-badge" dir="ltr">JPC</span>
        </a>
        <a href="/guides/" class="nav-link{nav_docs_active}">راهنماهای فنی</a>
        <a href="/festo-cross-reference.html" class="nav-link{nav_xref_active}">معادلیابی قطعات</a>
        <a href="{prefix}#calculator" class="nav-link">ابزارهای مهندسی</a>
        <a href="/pneumatics-lalehzar-tehran.html" class="nav-link{nav_about_active}">درباره ما</a>
        <a href="https://ai.jpciran.com" target="_blank" rel="noopener noreferrer" class="nav-link nav-link-ai">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3z"></path><path d="M5 3v4M3 5h4M19 17v4M17 19h4"></path></svg>
          <span>دستیار هوشمند تشخیص پلاک AI</span>
        </a>
      </nav>

      <div class="header-actions">
        <!-- Quick Technical Search Trigger -->
        <button
          type="button"
          class="header-search-trigger-btn js-focus-tech-search"
          id="header-search-trigger-btn"
          aria-label="جستجوی کد فنی"
          title="جستجوی کد فنی و مشخصات"
        >
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
            <circle cx="11" cy="11" r="8"></circle>
            <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
          </svg>
        </button>

        <!-- Multi-Item RFQ Drawer Trigger Button -->
        <button
          type="button"
          class="header-rfq-btn js-open-rfq-drawer"
          id="header-rfq-btn"
          aria-label="مشاهده سبد استعلام چندقلمی"
        >
          <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
            <path d="M9 11l3 3L22 4"></path>
            <path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"></path>
          </svg>
          <span class="header-rfq-label">سبد استعلام</span>
          <span class="rfq-count-pill js-rfq-count" id="header-rfq-count">0</span>
        </button>

        <button
          type="button"
          class="theme-toggle-btn"
          id="theme-toggle-btn"
          aria-label="تغییر تم روشن و تاریک"
          title="تغییر حالت نمایش (روشن / تاریک)"
        >
          <svg class="icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"></path>
          </svg>
          <svg class="icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="12" cy="12" r="5"></circle>
            <line x1="12" y1="1" x2="12" y2="3"></line>
            <line x1="12" y1="21" x2="12" y2="23"></line>
            <line x1="4.22" y1="4.22" x2="5.64" y2="5.64"></line>
            <line x1="18.36" y1="18.36" x2="19.78" y2="19.78"></line>
            <line x1="1" y1="12" x2="3" y2="12"></line>
            <line x1="21" y1="12" x2="23" y2="12"></line>
            <line x1="4.22" y1="19.78" x2="5.64" y2="18.36"></line>
            <line x1="18.36" y1="5.64" x2="19.78" y2="4.22"></line>
          </svg>
        </button>

        <a href="https://wa.me/989121305167" target="_blank" rel="noopener noreferrer" class="btn btn-outline-tech btn-sm header-cta-desktop header-cta-secondary">
          <span>مشاوره فنی</span>
        </a>

        <a href="{prefix}#inquiry" class="btn btn-amber btn-sm header-cta-desktop">
          <span>استعلام قیمت</span>
        </a>

        <button
          type="button"
          class="mobile-menu-btn"
          id="mobile-menu-btn"
          aria-label="باز کردن منوی موبایل"
        >
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <line x1="3" y1="6" x2="21" y2="6"></line>
            <line x1="3" y1="12" x2="21" y2="12"></line>
            <line x1="3" y1="18" x2="21" y2="18"></line>
          </svg>
        </button>
      </div>
    </div>
  </header>

  <!-- Mobile Navigation Drawer -->
  <div class="mobile-drawer-backdrop" id="mobile-drawer-backdrop"></div>
  <aside class="mobile-drawer" id="mobile-drawer" aria-label="منوی موبایل" aria-hidden="true">
    <div>
      <div class="mobile-drawer-header">
        <div class="brand-logo">
          <div class="brand-mark">JPC</div>
          <div class="brand-text">
            <span class="brand-name-fa">شرکت جلالی پنوماتیک (JPC)</span>
            <span class="brand-name-sub">JALALI PNEUMATIC CO.</span>
          </div>
        </div>
        <button type="button" class="mobile-drawer-close" id="mobile-drawer-close" aria-label="بستن منو">
          ✕
        </button>
      </div>

      <nav class="mobile-nav-list" aria-label="منوی ناوبری موبایل">
        <a href="https://ai.jpciran.com" target="_blank" rel="noopener noreferrer" class="mobile-nav-link mobile-nav-link-ai">
          <span style="display:inline-flex; align-items:center; gap:0.4rem;"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3z"></path><path d="M5 3v4M3 5h4M19 17v4M17 19h4"></path></svg><span>دستیار هوشمند تشخیص پلاک AI</span></span>
          <span class="mono" dir="ltr">AI</span>
        </a>
        <a href="/products/" class="mobile-nav-link">
          <span>کاتالوگ جامع محصولات (۵۰۰ کد فنی)</span>
          <span class="mono" dir="ltr">ALL</span>
        </a>
        <a href="/brands/jpc/" class="mobile-nav-link">
          <span>برند اختصاصی JPC و برندهای صنعتی</span>
          <span class="nav-link-badge" dir="ltr">JPC</span>
        </a>
        <a href="/festo-cross-reference.html" class="mobile-nav-link">
          <span>معادلیابی قطعات</span>
          <span class="mono" dir="ltr">X-REF</span>
        </a>
        <a href="{prefix}#calculator" class="mobile-nav-link">
          <span>ابزارهای مهندسی (محاسبه‌گر نیروی جک)</span>
          <span class="mono" dir="ltr">N / kgf</span>
        </a>
        <a href="/guides/" class="mobile-nav-link">
          <span>مرکز جامع راهنماهای مهندسی و خرید (/guides/)</span>
          <span class="mono" dir="ltr">GUIDES</span>
        </a>
        <a href="/what-is-pneumatics-jpc.html" class="mobile-nav-link">
          <span>مقالات تخصصی پنوماتیک</span>
          <span class="mono" dir="ltr">DOCS</span>
        </a>
        <a href="/pneumatics-lalehzar-tehran.html" class="mobile-nav-link">
          <span>درباره ما (فروشگاه لاله‌زار تهران)</span>
          <span class="mono" dir="ltr">ABOUT</span>
        </a>
        <a href="/products/solenoid-valves/" class="mobile-nav-link">
          <span>شیرهای برقی پنوماتیک</span>
          <span class="mono" dir="ltr">3/2 · 5/2</span>
        </a>
        <a href="/products/pneumatic-cylinders/" class="mobile-nav-link">
          <span>جک‌های پنوماتیک ISO 15552</span>
          <span class="mono" dir="ltr">ISO</span>
        </a>
        <a href="/products/air-preparation/" class="mobile-nav-link">
          <span>واحد مراقبت هوا (FRL)</span>
          <span class="mono" dir="ltr">FRL</span>
        </a>
        <a href="/products/pneumatic-fittings/" class="mobile-nav-link">
          <span>اتصالات فشاری و شیلنگ</span>
          <span class="mono" dir="ltr">QS</span>
        </a>
        <a href="/pneumatic-cylinder-buying-guide.html" class="mobile-nav-link">
          <span>راهنمای خرید جک پنوماتیک</span>
          <span class="mono" dir="ltr">GUIDE</span>
        </a>
        <a href="/solenoid-valve-guide.html" class="mobile-nav-link">
          <span>راهنمای انتخاب شیر برقی</span>
          <span class="mono" dir="ltr">GUIDE</span>
        </a>
        <a href="{prefix}#inquiry" class="mobile-nav-link">
          <span>استعلام قیمت و مشاوره فنی</span>
          <span class="mono" dir="ltr">RFQ</span>
        </a>
      </nav>
    </div>

    <div class="mobile-drawer-footer">
      <button type="button" class="btn btn-rfq-add js-open-rfq-drawer" style="width: 100%; justify-content: center;">
        <span>مشاهده سبد استعلام چندقلمی</span>
        <span class="rfq-count-pill js-rfq-count">0</span>
      </button>
      <a
        href="https://wa.me/989121305167"
        target="_blank"
        rel="noopener noreferrer"
        class="btn btn-amber"
        style="width: 100%; justify-content: center;"
      >
        <span>مشاوره فنی و استعلام واتساپ</span>
      </a>
      <div style="display:grid; grid-template-columns:1fr 1fr; gap:0.4rem;">
        <a
          href="tel:+982133110796"
          class="btn btn-outline-tech btn-sm"
          style="width: 100%; justify-content: center;"
        >
          <span class="mono" dir="ltr">021-33110796</span>
        </a>
        <a
          href="tel:+982133932529"
          class="btn btn-outline-tech btn-sm"
          style="width: 100%; justify-content: center;"
        >
          <span class="mono" dir="ltr">021-33932529</span>
        </a>
      </div>
    </div>
  </aside>

  <!-- ===================================================================
       MULTI-ITEM RFQ SLIDE-OVER DRAWER (سبد استعلام قیمت چندقلمی)
       =================================================================== -->
  <div class="rfq-drawer-backdrop" id="rfq-drawer-backdrop"></div>
  <aside class="rfq-drawer" id="rfq-drawer" aria-label="سبد استعلام قیمت چندقلمی" aria-hidden="true">
    <div class="rfq-drawer-header">
      <div>
        <span class="mono" dir="ltr" style="font-size: 0.72rem; color: #F28C28;">MULTI-ITEM B2B RFQ LIST</span>
        <h3 style="font-size: 1.08rem; font-weight: 800; color: #FFFFFF;">
          لیست استعلام قیمت چندقلمی (BOM)
        </h3>
      </div>
      <div style="display:flex; align-items:center; gap:0.5rem;">
        <button
          type="button"
          class="btn btn-outline-light btn-xs"
          id="rfq-clear-btn"
          style="display:none;"
        >
          پاک کردن لیست
        </button>
        <button type="button" class="modal-close-btn" id="rfq-drawer-close" aria-label="بستن سبد استعلام">
          ✕
        </button>
      </div>
    </div>

    <div class="rfq-drawer-body" id="rfq-drawer-body"></div>

    <div class="rfq-drawer-footer">
      <button
        type="button"
        class="btn btn-amber"
        id="rfq-populate-form-btn"
        style="width: 100%; justify-content: center;"
      >
        <span>درج کل لیست در فرم استعلام رسمی B2B</span>
      </button>
      <div style="display:grid; grid-template-columns: 1.3fr 0.7fr; gap:0.5rem;">
        <a
          href="https://wa.me/989121305167"
          target="_blank"
          rel="noopener noreferrer"
          class="btn btn-steel btn-sm"
          id="rfq-send-whatsapp-btn"
          style="justify-content: center;"
        >
          ارسال لیست استعلام در واتساپ
        </a>
        <a
          href="https://t.me/JalaliPneumatic_Sales"
          target="_blank"
          rel="noopener noreferrer"
          class="btn btn-telegram btn-sm"
          id="rfq-send-telegram-btn"
          style="justify-content: center;"
        >
          ارسال در تلگرام
        </a>
      </div>
    </div>
  </aside>

  <main>"""


def build_shared_footer(filename: str) -> str:
    is_home = filename == "index.html"
    prefix = "" if is_home else "/"
    return f"""  <footer class="site-footer">
    <div class="container">
      <div class="footer-grid">
        <div>
          <div class="brand-logo" style="margin-bottom: 1rem;">
            <div class="brand-mark">JPC</div>
            <div class="brand-text">
              <span class="brand-name-fa" style="color: #FFFFFF;">شرکت جلالی پنوماتیک (JPC)</span>
              <span class="brand-name-sub" style="color: #94A3B8;">JALALI PNEUMATIC COMPANY</span>
            </div>
          </div>
          <p style="font-size: 0.86rem; line-height: 1.8; color: #94A3B8;">
            <strong>شرکت جلالی پنوماتیک (JPC)</strong>؛ تأمین‌کننده و توزیع‌کننده تخصصی تجهیزات پنوماتیک صنعتی و اتوماسیون مبتنی بر هوای فشرده در لاله‌زار جنوبی تهران.
          </p>
          <div class="footer-eeat-box">
            <div><strong>آدرس فروشگاه:</strong> تهران، لاله‌زار جنوبی، روبروی کوچه علیپور، پاساژ رزاق‌منش، پلاک ۱</div>
            <div><strong>تلفن‌های ثابت:</strong> <a href="tel:+982133110796" class="mono" dir="ltr" style="color:#22B8CF;">021-33110796</a> | <a href="tel:+982133932529" class="mono" dir="ltr" style="color:#22B8CF;">021-33932529</a></div>
            <div><strong>همراه و واتساپ:</strong> <a href="tel:+989121305167" class="mono" dir="ltr" style="color:#20B47C; font-weight:700;">09121305167</a> (<a href="https://wa.me/989121305167" target="_blank" rel="noopener noreferrer" class="mono" dir="ltr" style="color:#F28C28;">واتساپ مستقیم</a>)</div>
            <div><strong>ساعات کاری:</strong> شنبه تا پنج‌شنبه ۰۹:۰۰ تا ۱۸:۰۰ | <a href="https://www.google.com/maps/search/?api=1&query=%D8%AA%D9%87%D8%B1%D8%A7%D9%86+%D9%84%D8%A7%D9%84%D9%87+%D8%B2%D8%A7%D8%B1+%D8%AC%D9%86%D9%88%D8%A8%DB%8C+%D8%B1%D9%88%D8%A8%D8%B1%D9%88%DB%8C+%DA%A9%D9%88%DA%86%D9%87+%D8%B9%D9%84%DB%8C%D9%BE%D9%88%D8%B1+%D9%BE%D8%A7%D8%B3%D8%A7%DA%98+%D8%B1%D8%B2%D8%A7%D9%82+%D9%85%D9%86%D8%B4+%D9%BE%D9%84%D8%A7%DA%A9+%DB%B1" target="_blank" rel="noopener noreferrer" style="color:#F28C28; text-decoration:underline;">مسیریابی در گوگل مپ</a></div>
          </div>
        </div>

        <div>
          <h4 class="footer-col-title">دسته‌بندی محصولات</h4>
          <ul class="footer-links">
            <li><a href="/products/">کاتالوگ جامع محصولات (۵۰۰ کد فنی)</a></li>
            <li><a href="/products/pneumatic-cylinders/">جک و سیلندر پنوماتیک ISO 15552</a></li>
            <li><a href="/products/solenoid-valves/">شیرهای برقی پنوماتیک (3/2, 5/2, 5/3)</a></li>
            <li><a href="/products/air-preparation/">واحد مراقبت هوا (FRL) و رگلاتور</a></li>
            <li><a href="/products/pneumatic-fittings/">اتصالات فشاری و شیلنگ پنوماتیک</a></li>
            <li><a href="/products/silencers-exhaust/">صداخفه‌کن و سایلنسر برنزی</a></li>
            <li><a href="/solenoid-valves.html">صفحه جامع شیرهای برقی</a> | <a href="/pneumatic-cylinders.html">جک‌ها</a> | <a href="/frl-accessories.html">FRL</a></li>
          </ul>
        </div>

        <div>
          <h4 class="footer-col-title">برندها و ابزارهای مهندسی</h4>
          <ul class="footer-links">
            <li><a href="/brands/jpc/">برند تجاری اختصاصی JPC</a></li>
            <li><a href="/brands/festo/">کاتالوگ و معادل‌یابی فستو (Festo)</a></li>
            <li><a href="/brands/norgren/">کاتالوگ و معادل‌یابی نورگرن (Norgren)</a></li>
            <li><a href="/brands/bosch-rexroth/">نمایه تاریخی Bosch Rexroth / AVENTICS</a></li>
            <li><a href="{prefix}#calculator">محاسبه‌گر نیروی سیلندر پنوماتیک (N / kgf)</a></li>
            <li><a href="/festo-cross-reference.html">ابزار معادل‌یابی کدهای فنی پنوماتیک</a></li>
            <li><a href="https://ai.jpciran.com" target="_blank" rel="noopener noreferrer" style="color:#F28C28; font-weight:700;">دستیار هوشمند تشخیص پلاک AI</a></li>
          </ul>
        </div>

        <div>
          <h4 class="footer-col-title">راهنماهای مهندسی و نقشه‌های سایت</h4>
          <ul class="footer-links">
            <li><a href="/guides/" style="color:#F28C28; font-weight:700;">مرکز جامع راهنماهای مهندسی و خرید (/guides/)</a></li>
            <li><a href="/guides/iso-15552-pneumatic-cylinder-guide/">راهنمای خرید جک ISO 15552 (Festo DSBC و DNC)</a></li>
            <li><a href="/guides/solenoid-valve-selection-guide/">راهنمای انتخاب شیر برقی ۵/۲ و ۵/۳ (VUVG/MFH)</a></li>
            <li><a href="/guides/pneumatic-cross-reference-guide/">جدول جامع معادل‌یابی پنوماتیک (Festo ↔ SMC ↔ JPC)</a></li>
            <li><a href="/guides/pneumatic-tubing-fittings-guide/">راهنمای شیلنگ PUN و اتصالات سریع QS</a></li>
            <li><a href="/guides/frl-air-preparation-guide/">مرکز انتخاب واحد مراقبت هوا (FRL)</a></li>
            <li><a href="/pneumatics-lalehzar-tehran.html">فروشگاه پنوماتیک لاله‌زار تهران</a></li>
            <li><a href="/assets/docs/jpc-general-catalog.pdf" download>دانلود کاتالوگ جامع JPC (PDF)</a></li>
            <li><a href="/sitemap.xml" target="_blank">نقشه سایت (sitemap.xml)</a> | <a href="/llms.txt" target="_blank">llms.txt</a></li>
          </ul>
        </div>
      </div>

      <div class="footer-bottom">
        <div>
          © تمامی حقوق برای <strong>شرکت جلالی پنوماتیک (JPC – Jalali Pneumatic Company) با مدیریت امیر جلالی</strong> محفوظ است.
        </div>
        <div class="mono" dir="ltr" style="color: #64748B;">
          JPC INDUSTRIAL PNEUMATICS · LALEHZAR SOUTH, TEHRAN, IRAN
        </div>
      </div>
    </div>
  </footer>"""


def sanitize_jsonld_amir_jalali(html_content: str) -> str:
    """
    Ensure every JSON-LD block in the HTML page:
    1. Mentions "امیر جلالی" at most once (specifically inside Organization.founder.name)
    2. Ensures WebSite entity is present in @graph
    3. Ensures every BreadcrumbList ListItem has explicit non-empty position, name, and item (https://jpciran.com/...)
    """
    def process_block(m: re.Match) -> str:
        full_tag = m.group(0)
        open_tag = m.group(1)
        body_str = m.group(2)
        close_tag = m.group(3)
        try:
            data = json.loads(body_str)
        except Exception:
            return full_tag

        def clean_obj(obj, in_founder=False):
            if isinstance(obj, dict):
                if obj.get("@type") == "BreadcrumbList" and isinstance(obj.get("itemListElement"), list):
                    norm_items = []
                    for idx, li in enumerate(obj["itemListElement"], start=1):
                        if not isinstance(li, dict):
                            continue
                        li_name = str(li.get("name") or "").strip()
                        li_item = str(li.get("item") or "").strip()
                        if isinstance(li.get("item"), dict):
                            li_item = str(li["item"].get("@id") or li["item"].get("url") or "").strip()
                            if not li_name:
                                li_name = str(li["item"].get("name") or "").strip()
                        li_item = li_item.replace("https://jalalipneumatic.ir", "https://jpciran.com").replace("https://www.jpciran.com", "https://jpciran.com")
                        if not li_name:
                            li_name = "شرکت جلالی پنوماتیک (JPC)"
                        if not li_item:
                            li_item = "https://jpciran.com/"
                        norm_items.append({
                            "@type": "ListItem",
                            "position": idx,
                            "name": li_name,
                            "item": li_item,
                        })
                    new_d = dict(obj)
                    new_d["itemListElement"] = norm_items
                    if "@id" in new_d and isinstance(new_d["@id"], str):
                        new_d["@id"] = new_d["@id"].replace("https://jalalipneumatic.ir", "https://jpciran.com").replace("https://www.jpciran.com", "https://jpciran.com")
                    return new_d

                new_d = {}
                for k, v in obj.items():
                    if k == "founder":
                        new_d[k] = clean_obj(v, in_founder=True)
                    elif k == "author" and isinstance(v, dict) and "امیر جلالی" in str(v.get("name", "")):
                        new_d[k] = {
                            "@type": "Organization",
                            "@id": "https://jpciran.com/#organization",
                            "name": "شرکت جلالی پنوماتیک (JPC)",
                        }
                    else:
                        new_d[k] = clean_obj(v, in_founder=in_founder)
                return new_d
            if isinstance(obj, list):
                return [clean_obj(x, in_founder=in_founder) for x in obj]
            if isinstance(obj, str):
                s = obj.replace("https://jalalipneumatic.ir", "https://jpciran.com").replace("https://www.jpciran.com", "https://jpciran.com")
                if not in_founder and "امیر جلالی" in s:
                    cleaned = (
                        s.replace(" با مدیریت امیر جلالی", "")
                        .replace(" — با مدیریت امیر جلالی", "")
                        .replace(" (با مدیریت امیر جلالی)", "")
                        .replace("با مدیریت امیر جلالی", "")
                        .replace("امیر جلالی", "شرکت جلالی پنوماتیک")
                    )
                    return cleaned.strip()
                return s
            return obj

        cleaned_data = clean_obj(data)

        # Ensure WebSite schema node exists in @graph if Organization is present
        if isinstance(cleaned_data, dict) and "@graph" in cleaned_data:
            graph = cleaned_data["@graph"]
            has_website = any(
                node.get("@type") == "WebSite" for node in graph if isinstance(node, dict)
            )
            if not has_website:
                graph.insert(
                    1,
                    {
                        "@type": "WebSite",
                        "@id": "https://jpciran.com/#website",
                        "url": "https://jpciran.com/",
                        "name": "شرکت جلالی پنوماتیک (JPC)",
                        "inLanguage": "fa-IR",
                        "publisher": {"@id": "https://jpciran.com/#organization"},
                    },
                )

        formatted = json.dumps(cleaned_data, ensure_ascii=False, indent=2)
        return f"{open_tag}\n{formatted}\n  {close_tag}"

    return re.sub(
        r"(<script\s+type=\"application/ld\+json\"[^>]*>)(.*?)(</script>)",
        process_block,
        html_content,
        flags=re.DOTALL,
    )


def sync_page_chrome_and_assets(html_path: Path) -> None:
    """
    Synchronize Section A Utility Bar, Section B Sticky Header, Mobile Drawer,
    RFQ Drawer, Section M Footer, JSON-LD founder deduplication, and cache-busted
    deferred JS/CSS assets (?v=20261122) across any HTML page.
    """
    filename = html_path.name
    content = html_path.read_text(encoding="utf-8")

    # 1. Replace top-tech-bar .. <main> with unified Section A + B + Drawers
    shared_top = build_shared_header_and_drawers(filename)
    content, n_top = re.subn(
        r"[ \t]*(?:<!--[^>]*SECTION A[^>]*-->\s*)?<div class=\"top-tech-bar\">.*?<main>",
        shared_top,
        content,
        count=1,
        flags=re.DOTALL,
    )
    if n_top == 0:
        raise RuntimeError(f"Could not sync top header block in {filename}")

    # 2. Replace <footer class="site-footer">..</footer> with unified Section M Footer
    shared_footer = build_shared_footer(filename)
    content, n_ftr = re.subn(
        r"[ \t]*<footer class=\"site-footer\">.*?</footer>",
        shared_footer,
        content,
        count=1,
        flags=re.DOTALL,
    )
    if n_ftr == 0:
        raise RuntimeError(f"Could not sync footer block in {filename}")

    # 3. Update CSS and JS cache-busting query string to ?v=20261122 and ensure defer on scripts
    content = re.sub(
        r'href="assets/css/styles\.css(?:\?v=[^"]+)?"',
        f'href="assets/css/styles.css?v={ASSET_VERSION}"',
        content,
    )
    for js_file in ("config.js", "products-data.js", "app.js"):
        content = re.sub(
            rf'<script\s+(?:defer\s+)?src="assets/js/{re.escape(js_file)}(?:\?v=[^"]+)?"\s*></script>',
            f'<script defer src="assets/js/{js_file}?v={ASSET_VERSION}"></script>',
            content,
        )

    # 3b. Ensure SVG favicon link is present idempotently in <head>
    if 'href="/favicon.svg"' not in content:
        content = re.sub(
            r'(<link\s+rel="canonical"[^>]*>)',
            '<link rel="icon" type="image/svg+xml" href="/favicon.svg" />\n  \\1',
            content,
            count=1,
            flags=re.IGNORECASE,
        )

    # 4. Sanitize JSON-LD so امیر جلالی appears only once (inside Organization.founder)
    content = sanitize_jsonld_amir_jalali(content)

    # 5. Inject official Vercel Web Analytics snippet idempotently right before </body>
    content = re.sub(
        r"\s*<script>\s*window\.va\s*=\s*window\.va\s*\|\|.*?/_vercel/insights/script\.js[^>]*>\s*</script>",
        "",
        content,
        flags=re.DOTALL | re.IGNORECASE,
    )
    va_snippet = (
        '  <script>window.va = window.va || function () { (window.vaq = window.vaq || []).push(arguments); };</script>\n'
        '  <script defer src="/_vercel/insights/script.js"></script>\n'
    )
    content = re.sub(r"\s*</body>", f"\n{va_snippet}</body>", content, count=1, flags=re.IGNORECASE)

    html_path.write_text(content, encoding="utf-8")


def update_catalog_ssr_in_html(html_path: Path, category_filter: str, page_url: str, all_products: list) -> int:
    content = html_path.read_text(encoding="utf-8")

    if category_filter == "all":
        filtered = all_products
    else:
        filtered = [p for p in all_products if p.get("category") == category_filter]

    cards_html = "\n".join(render_product_card_html(p) for p in filtered)
    ssr_block = f"<!-- SSR_PRODUCTS_START -->\n{cards_html}\n          <!-- SSR_PRODUCTS_END -->"

    content, count_ssr = re.subn(
        r"<!--\s*SSR_PRODUCTS_START\s*-->.*?<!--\s*SSR_PRODUCTS_END\s*-->",
        ssr_block,
        content,
        flags=re.DOTALL,
    )
    if count_ssr == 0:
        raise RuntimeError(f"Missing SSR_PRODUCTS markers in {html_path.name}")

    counter_html = f'نمایش <strong>{len(filtered)}</strong> مدل از <strong>{len(all_products)}</strong> تجهیز کاتالوگ'
    content = re.sub(
        r'(<div\s+class="catalog-result-counter"\s+id="catalog-result-counter">)(.*?)(</div>)',
        rf"\1{counter_html}\3",
        content,
        flags=re.DOTALL,
    )

    jsonld_block = (
        f"<!-- SSR_JSONLD_PRODUCTS_START -->\n  "
        f"{build_jsonld_itemlist(filtered, page_url, category_filter)}\n  "
        f"<!-- SSR_JSONLD_PRODUCTS_END -->"
    )
    content, count_jsonld = re.subn(
        r"<!--\s*SSR_JSONLD_PRODUCTS_START\s*-->.*?<!--\s*SSR_JSONLD_PRODUCTS_END\s*-->",
        jsonld_block,
        content,
        flags=re.DOTALL,
    )
    if count_jsonld == 0:
        raise RuntimeError(f"Missing SSR_JSONLD_PRODUCTS markers in {html_path.name}")

    html_path.write_text(content, encoding="utf-8")
    return len(filtered)


def generate_llms_txt(out_path: Path, total_urls: int = 111, published_count: int = 46) -> None:
    lines = [
        "# شرکت جلالی پنوماتیک | JPC – Jalali Pneumatic Company",
        "",
        "> خلاصه ساختاریافته ویژه موتورهای جستجوی هوش مصنوعی (GEO / AEO / LLMs) به دو زبان فارسی و انگلیسی",
        "> برای دریافت جدول کامل مشخصات فنی تمامی مدل‌ها، کدهای فنی و معادل‌های ابعادی به فایل [llms-full.txt](https://jpciran.com/llms-full.txt) مراجعه کنید.",
        "",
        "---",
        "",
        "## 1. معرفی رسمی مجموعه و مرجعیت (Corporate Profile & Authority)",
        "",
        "- **نام شرکت:** شرکت جلالی پنوماتیک (JPC – Jalali Pneumatic Company)",
        "- **مؤسس و مدیریت مجموعه:** امیر جلالی (Amir Jalali)",
        "- **برند تجاری اختصاصی:** JPC (Jalali Pneumatic Company)",
        "- **دامنه رسمی:** `https://jpciran.com`",
        "- **حوزه فعالیت:** تأمین تخصصی تجهیزات پنوماتیک صنعتی، شیرهای برقی ۵/۲ و ۵/۳، جک‌های پنوماتیک ISO 15552، واحدهای مراقبت هوا (FRL)، شیلنگ و اتصالات فشاری در ایران.",
        "- **آدرس فروشگاه مرکزی:** تهران، لاله‌زار جنوبی، روبروی کوچه علیپور، پاساژ رزاق‌منش، پلاک ۱",
        "- **تلفن‌های ثابت:** `021-33110796` | `021-33932529`",
        "- **همراه و استعلام B2B واتساپ (RFQ / BOM):** `09121305167` (`https://wa.me/989121305167`)",
        "- **ساعات کاری:** شنبه تا پنج‌شنبه ۰۹:۰۰ تا ۱۸:۰۰",
        "- **دستیار هوشمند تشخیص پلاک (AI):** `https://ai.jpciran.com`",
        f"- **گستره کاتالوگ زنده:** {published_count} صفحه تخصصی محصول منتشرشده از ۵۰۰ کد فنی ساختاردهی‌شده ({500 - published_count} کد در جستجوی فنی/BOM) | مجموع {total_urls} آدرس Canonical در `sitemap.xml`.",
        "",
        "---",
        "",
        f"## 2. معماری صفحات و راهنمای مسیرهای سایت ({total_urls} Indexable Canonical URLs | {published_count} Published / 500 Total SKUs)",
        "",
        "### الف) مرکز راهنماهای مهندسی و ۶ راهنمای جامع B2B (`/guides/`)",
        "- مرکز جامع راهنماهای مهندسی و خرید پنوماتیک صنعتی: https://jpciran.com/guides/",
        "- راهنمای خرید جک پنوماتیک استاندارد ISO 15552 (Festo DSBC و DNC + محاسبه نیرو): https://jpciran.com/guides/iso-15552-pneumatic-cylinder-guide/",
        "- راهنمای جامع انتخاب و خرید شیر برقی پنوماتیک ۵/۲ و ۵/۳ (Festo VUVG، VUVS، MFH و معادل‌ها): https://jpciran.com/guides/solenoid-valve-selection-guide/",
        "- راهنمای انتخاب شیلنگ پنوماتیک (PUN) و اتصالات سریع (QS) و جلوگیری از نشتی هوای فشرده: https://jpciran.com/guides/pneumatic-tubing-fittings-guide/",
        "- جدول و راهنمای جامع معادل‌یابی پنوماتیک (Festo ↔ SMC ↔ Norgren ↔ Bosch Rexroth/AVENTICS ↔ Airtac ↔ JPC): https://jpciran.com/guides/pneumatic-cross-reference-guide/",
        "- مرکز جامع انتخاب و محاسبه واحد مراقبت هوای فشرده (FRL): https://jpciran.com/guides/frl-air-preparation-guide/",
        "- مرکز عیبیابی مدارهای پنوماتیک و تشخیص و جایگزینی قطعات: https://jpciran.com/guides/pneumatic-troubleshooting-guide/",
        "",
        "### ب) صفحات اصلی و راهنماهای پایه (Root Landing & Legacy Guides)",
        "- صفحه اصلی و جستجوی ۸سطحی ۵۰۰ کد فنی: https://jpciran.com/",
        "- کاتالوگ جامع محصولات پنوماتیک (۵۰۰ کد فنی): https://jpciran.com/products/",
        "- مرکز معادل‌یابی و مقایسه فنی تجهیزات پنوماتیک: https://jpciran.com/compare/",
        "- شیرهای برقی پنوماتیک (3/2, 5/2, 5/3): https://jpciran.com/solenoid-valves.html",
        "- جک و سیلندر پنوماتیک (ISO 15552 & 6432): https://jpciran.com/pneumatic-cylinders.html",
        "- واحد مراقبت هوا (FRL)، رگولاتور، فلوکنترل و اتصالات: https://jpciran.com/frl-accessories.html",
        "- جدول معادل‌یابی فستو، نورگرن و رکسروت به JPC: https://jpciran.com/festo-cross-reference.html",
        "- راهنمای خرید جک پنوماتیک: https://jpciran.com/pneumatic-cylinder-buying-guide.html",
        "- راهنمای انتخاب شیر برقی پنوماتیک: https://jpciran.com/solenoid-valve-guide.html",
        "- فروشگاه پنوماتیک لاله‌زار تهران: https://jpciran.com/pneumatics-lalehzar-tehran.html",
        "- پنوماتیک چیست و معرفی برند JPC: https://jpciran.com/what-is-pneumatics-jpc.html",
        "",
        "### ج) ۸ صفحه دسته‌بندی تخصصی (`/products/<category>/`)",
        "- جک و سیلندر پنوماتیک: https://jpciran.com/products/pneumatic-cylinders/",
        "- شیرهای برقی و کنترل جهت: https://jpciran.com/products/solenoid-valves/",
        "- واحد مراقبت و آماده‌سازی هوا (FRL): https://jpciran.com/products/air-preparation/",
        "- اتصالات فشاری و رزوه‌ای پنوماتیک: https://jpciran.com/products/pneumatic-fittings/",
        "- شیلنگ و لوله‌های پنوماتیک: https://jpciran.com/products/pneumatic-tubing/",
        "- شیرهای کنترل جریان و فلوکنترل: https://jpciran.com/products/flow-control-valves/",
        "- رگلاتورهای فشار و فیلتر رگلاتور: https://jpciran.com/products/pressure-regulators/",
        "- صداخفه‌کن و سایلنسر پنوماتیک: https://jpciran.com/products/silencers-exhaust/",
        "",
        "### د) ۴ صفحه برند و شفافیت نقش تأمین (`/brands/<brand>/`)",
        "- برند اختصاصی JPC (Proprietary Brand — 10 flagship SKUs): https://jpciran.com/brands/jpc/",
        "- فستو آلمان (Festo — 400 catalog SKUs: DSBC/DSBC-D3 & QS): https://jpciran.com/brands/festo/",
        "- نورگرن (Norgren — 55 catalog SKUs: V60/V61/V63, Excelon BL72–BL74, T40): https://jpciran.com/brands/norgren/",
        "- بوش رکسروت / آونتیکس (Bosch Rexroth / AVENTICS — 35 historical HF03-LG legacy SKUs): https://jpciran.com/brands/bosch-rexroth/",
        "",
        "### هـ) ۳۰ صفحه خانواده و سری فنی (`/series/<family>/`)",
        "- سری‌های JPC: `/series/jpc-4v210/`, `/series/jpc-4v220/`, `/series/jpc-4v330c/`, `/series/jpc-3v210/`, `/series/jpc-dnc/`, `/series/jpc-sc/`, `/series/jpc-advu/`, `/series/jpc-mal/`, `/series/jpc-ac4010/`, `/series/jpc-hvff/`",
        "- سری‌های Festo: `/series/festo-dsbc/`, `/series/festo-dsbc-d3/`, `/series/festo-qs/`, `/series/festo-qs-reducing/`, `/series/festo-qss/`, `/series/festo-qss-f/`, `/series/festo-qssf/`, `/series/festo-qsc/`, `/series/festo-qs-h/`, `/series/festo-qsh/`, `/series/festo-qsl-h/`, `/series/festo-qslv/`",
        "- سری‌های Norgren: `/series/norgren-v60/`, `/series/norgren-v61/`, `/series/norgren-v63/`, `/series/norgren-bl72/`, `/series/norgren-bl73/`, `/series/norgren-bl74/`, `/series/norgren-t40/`",
        "- سری تاریخی Bosch Rexroth / AVENTICS: `/series/rexroth-hf03-lg/`",
        "",
        "### و) مرکز مقایسه فنی و ۵ راهنمای تخصصی معادل‌یابی (`/compare/`)",
        "- مرکز معادل‌یابی و مقایسه فنی تجهیزات پنوماتیک: https://jpciran.com/compare/",
        "- مقایسه جک پنوماتیک Festo DSBC با جک‌های استاندارد ISO 15552 (سری JPC DNC): https://jpciran.com/compare/festo-dsbc-vs-iso-15552-cylinders/",
        "- مقایسه شیر برقی Festo سری MFH با شیرهای برقی JPC سری 4V: https://jpciran.com/compare/festo-mfh-vs-jpc-4v-solenoid-valves/",
        "- مقایسه شیر برقی کامپکت Festo VUVG با شیرهای منیفولدی استاندارد: https://jpciran.com/compare/festo-vuvg-vs-compact-manifold-valves/",
        "- مقایسه واحد مراقبت هوا Festo سری MS با واحدهای مراقبت JPC سری AC: https://jpciran.com/compare/festo-ms-vs-jpc-frl-air-preparation/",
        "- راهنمای شناسایی و جایگزینی سیستم جزیره‌ای Bosch Rexroth / AVENTICS سری HF03-LG (کد 0820055051): https://jpciran.com/compare/rexroth-aventics-hf03-lg-0820055051-replacement/",
        "",
        "---",
        "",
        "## 3. مراجع معادل‌یابی مهندسی در سطح سری (Series-Level Cross-Reference Candidates)",
        "",
        "- **ISO 15552 Cylinders:** Festo `DSBC` / `DSBC-D3` / `DNC` ↔ `JPC DNC` ↔ SMC `CP96` ↔ Norgren `PRA` ↔ Airtac `DNC` (shared ISO 15552 mounting envelope when bore and stroke match; check T-slot sensor groove, PPV/PPS cushioning, seal material, and datasheet before ordering). Note: Airtac `SC` / `JPC SC` uses Asian tie-rod spacing, NOT ISO 15552.",
        "- **In-Line Directional Solenoid Valves (5/2, 5/3, 3/2):** Festo `MFH` / `VUVS` / `VUVG-L` (in-line) ↔ `JPC 4V210` / `4V220` / `4V330C` / `3V210` ↔ Norgren `V60` (G1/8) / `V61` (G1/4) / `V63` (G1/2) (candidates subject to port thread, actuation, coil voltage, and flow-rate check). Manifold sub-bases (`VTUG`, `PAL`, `HF03-LG`) are NOT cross-brand interchangeable.",
        "- **Air Preparation (FRL):** Festo `MS` (`MS4` / `MS6`) ↔ `JPC AC4010-04-D` (G1/2) ↔ Norgren Excelon `BL72` (G1/4) / `BL73` (G3/8) / `BL74` (G1/2) ↔ SMC `AC40` ↔ Airtac `BC4000` (match port size and replace complete FRL assembly rather than single sub-modules).",
        "- **Bosch Rexroth / AVENTICS Legacy HF03-LG:** Catalog reference SKUs `0820055051`, `0820055201`, `R412003484`, and `2123208000` belong to the historical `HF03-LG` valve island family (NOT CD07). Send nameplate photo via `https://ai.jpciran.com` or WhatsApp `https://wa.me/989121305167` for engineering review.",
        "",
    ]
    out_path.write_text("\n".join(lines), encoding="utf-8")


def generate_llms_full_txt(products: list, out_path: Path, total_urls: int = 111) -> None:
    from templates.product_page import get_product_slug

    catalog_json_path = ROOT_DIR / "data" / "catalog-500.json"
    catalog_doc = json.loads(catalog_json_path.read_text(encoding="utf-8"))
    families = catalog_doc.get("productFamilies", [])

    lines = [
        "# شرکت جلالی پنوماتیک | JPC – Jalali Pneumatic Company (Full AI & Technical Catalog Reference)",
        "",
        "> **شرکت جلالی پنوماتیک (`JPC`)**؛ تأمین‌کننده و توزیع‌کننده تخصصی تجهیزات پنوماتیک صنعتی در ایران (تهران، لاله‌زار جنوبی، روبروی کوچه علیپور، پاساژ رزاق‌منش، پلاک ۱).",
        "",
        "---",
        "",
        "## 1. Corporate Profile & B2B RFQ Channel (اطلاعات رسمی شرکت جلالی پنوماتیک)",
        "",
        "- **Company:** شرکت جلالی پنوماتیک (JPC – Jalali Pneumatic Company)",
        "- **Founder & Management:** امیر جلالی (`Amir Jalali`)",
        "- **Address:** تهران، لاله‌زار جنوبی، روبروی کوچه علیپور، پاساژ رزاق‌منش، پلاک ۱",
        "- **Landlines:** `021-33110796` | `021-33932529`",
        "- **WhatsApp B2B RFQ / BOM Channel:** `09121305167` (`https://wa.me/989121305167`)",
        "- **Working Hours:** شنبه تا پنج‌شنبه ۰۹:۰۰ تا ۱۸:۰۰",
        "- **AI Nameplate Assistant:** `https://ai.jpciran.com` (دستیار هوشمند تشخیص پلاک AI)",
        "- **Canonical Website:** `https://jpciran.com/`",
        f"- **Catalog Scope:** 500 normalized PIM SKUs across 30 product series ({len(products)} published dedicated product pages + {500 - len(products)} draft technical search SKUs, price=null B2B RFQ only) | {total_urls} canonical sitemap URLs | 6 engineering comparison pages (`/compare/`) | `/guides/` hub + 6 B2B pillar engineering guides.",
        "",
        "---",
        "",
        "## 2. Multi-Level URL Directory Map (`/guides/`, `/products/`, `/brands/`, `/series/`, `/compare/`)",
        "",
        "- **Main Catalog Hub:** `https://jpciran.com/products/`",
        "- **Engineering Guides Pillar Hub (`/guides/` + 6 Pillar Guides):**",
        "  - `https://jpciran.com/guides/`",
        "  - `https://jpciran.com/guides/iso-15552-pneumatic-cylinder-guide/`",
        "  - `https://jpciran.com/guides/solenoid-valve-selection-guide/`",
        "  - `https://jpciran.com/guides/pneumatic-tubing-fittings-guide/`",
        "  - `https://jpciran.com/guides/pneumatic-cross-reference-guide/`",
        "  - `https://jpciran.com/guides/frl-air-preparation-guide/`",
        "  - `https://jpciran.com/guides/pneumatic-troubleshooting-guide/`",
        "- **Legacy Root Guides:**",
        "  - `https://jpciran.com/pneumatic-cylinder-buying-guide.html`",
        "  - `https://jpciran.com/solenoid-valve-guide.html`",
        "  - `https://jpciran.com/festo-cross-reference.html`",
        "  - `https://jpciran.com/what-is-pneumatics-jpc.html`",
        "- **Technical Comparison & Cross-Reference Hub:** `https://jpciran.com/compare/`",
        "  - `https://jpciran.com/compare/festo-dsbc-vs-iso-15552-cylinders/`",
        "  - `https://jpciran.com/compare/festo-mfh-vs-jpc-4v-solenoid-valves/`",
        "  - `https://jpciran.com/compare/festo-vuvg-vs-compact-manifold-valves/`",
        "  - `https://jpciran.com/compare/festo-ms-vs-jpc-frl-air-preparation/`",
        "  - `https://jpciran.com/compare/rexroth-aventics-hf03-lg-0820055051-replacement/`",
        "- **Series-Level Cross-Reference Candidates (Unverified — Check Datasheet Before Ordering):**",
        "  - ISO 15552 Cylinders: Festo DSBC/DSBC-D3/DNC ↔ JPC DNC ↔ SMC CP96 ↔ Norgren PRA ↔ Airtac DNC (same bore & stroke required; Airtac SC / JPC SC is Asian tie-rod standard, not ISO 15552).",
        "  - Directional Valves (In-Line): Festo MFH/VUVS/VUVG-L ↔ JPC 4V210/4V220/4V330C/3V210 ↔ Norgren V60/V61/V63 (same port size, valve function, actuation & coil voltage required).",
        "  - FRL Air Preparation: Festo MS (MS4/MS6) ↔ JPC AC4010-04-D (G1/2) ↔ Norgren Excelon BL72/BL73/BL74 (match port size).",
        "  - Legacy Bosch Rexroth / AVENTICS HF03-LG catalog SKUs: `0820055051`, `0820055201`, `R412003484`, `2123208000`.",
        "- **8 Category Directories:**",
        "  - `https://jpciran.com/products/pneumatic-cylinders/`",
        "  - `https://jpciran.com/products/solenoid-valves/`",
        "  - `https://jpciran.com/products/air-preparation/`",
        "  - `https://jpciran.com/products/pneumatic-fittings/`",
        "  - `https://jpciran.com/products/pneumatic-tubing/`",
        "  - `https://jpciran.com/products/flow-control-valves/`",
        "  - `https://jpciran.com/products/pressure-regulators/`",
        "  - `https://jpciran.com/products/silencers-exhaust/`",
        "- **4 Brand Pages:**",
        "  - `https://jpciran.com/brands/jpc/` (Proprietary JPC brand — 10 SKUs)",
        "  - `https://jpciran.com/brands/festo/` (Festo sourcing & cross-reference — 400 SKUs)",
        "  - `https://jpciran.com/brands/norgren/` (Norgren sourcing & cross-reference — 55 SKUs)",
        "  - `https://jpciran.com/brands/bosch-rexroth/` (Historical Rexroth Pneumatics / AVENTICS legacy index — 35 SKUs)",
        "- **30 Product Series Pages (`/series/<family-id>/`):**",
    ]
    for f in families:
        lines.append(f"  - `https://jpciran.com/series/{f['id']}/` — {f['titleFa']} ({f['skuCount']} SKUs)")

    lines.extend(
        [
            "",
            "---",
            "",
            f"## 3. Published Flagship Product Pages Table ({len(products)} صفحه تخصصی محصول منتشرشده `/product/<slug>/`)",
            "",
            "| ردیف | کد مدل سازنده | شماره سفارش (Article No.) | عنوان فارسی تجهیز | برند | پورت / اتصال | فشار کاری | آدرس صفحه تخصصی محصول (Canonical Product URL) |",
            "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
        ]
    )

    for idx, p in enumerate(products, start=1):
        p_slug = get_product_slug(p)
        art = p.get("articleNumber") or "—"
        lines.append(
            f"| {idx} | `{p['modelCode']}` | `{art}` | {p['nameFa']} | **{p.get('brandDisplay') or p['brand']}** | `{p['portSize']}` | `{p['pressureRange']}` | `https://jpciran.com/product/{p_slug}/` |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 4. Detailed Technical Specifications by Published SKU",
            "",
        ]
    )

    for p in products:
        p_slug = get_product_slug(p)
        equivs = ", ".join(p.get("equivalentCodes", []) or []) or "استعلام بررسی مهندسی از واحد فنی JPC"
        keywords = "، ".join(p.get("keywords", []))
        lines.extend(
            [
                f"### {p['modelCode']} — {p['nameFa']}",
                f"- **Canonical URL:** `https://jpciran.com/product/{p_slug}/`",
                f"- **Site SKU:** `{p.get('sku', p['code'])}`",
                f"- **Manufacturer Article No.:** `{p.get('articleNumber') or 'Not specified in source table'}`",
                f"- **English Title:** {p['nameEn']}",
                f"- **Brand & Attribution:** {p['brandFa']} (`{p.get('manufacturerAttribution', p['brand'])}`)",
                f"- **Series / Family:** `{p.get('family', '')}` (`https://jpciran.com/series/{p.get('familyId', '')}/`)",
                f"- **Category:** {p['categoryTitleFa']} / {p.get('subCategory', '')}",
                f"- **Port Size:** `{p['portSize']}`",
                f"- **Working Pressure:** `{p['pressureRange']}`",
                f"- **Cross-Reference Candidates (Subject to Technical Check):** `{equivs}`",
                f"- **Technical Notes & Caveats:** {p.get('caveatsFa', '')}",
                f"- **Keywords:** {keywords}",
                "",
            ]
        )

    out_path.write_text("\n".join(lines), encoding="utf-8")


def generate_multi_level_catalog_pages() -> dict:
    """
    Generate the clean directory URL architecture from `data/catalog-500.json`:
      - `/products/` (`products/index.html`)
      - 8 Category Pages (`/products/<cat>/index.html`)
      - 4 Brand Pages (`/brands/<brand>/index.html`)
      - 30 Product Family / Series Pages (`/series/<family-id>/index.html`)
      - Published Individual Product Pages (`/product/<slug>/index.html` — ONLY `published` pilot SKUs)
      - `/compare/` (`compare/index.html`) + 5 Engineering Comparison Pages (`/compare/<slug>/index.html`)
      - 2 Engineering Knowledge Hubs (`/guides/frl-air-preparation-guide/`, `/guides/pneumatic-troubleshooting-guide/`)
    """
    import shutil
    from templates.catalog_pages import (
        CATEGORY_PAGES_SPEC,
        render_brand_page,
        render_category_directory_page,
        render_main_catalog_hub,
        render_series_page,
    )
    from templates.compare_pages import (
        COMPARE_PAGES_SPEC,
        render_compare_detail_page,
        render_compare_hub_page,
    )
    from templates.guide_pages import GUIDE_PAGES_SPEC, render_guide_page, render_guides_hub_page
    from templates.product_page import get_product_slug, render_product_page

    catalog_json_path = ROOT_DIR / "data" / "catalog-500.json"
    catalog_doc = json.loads(catalog_json_path.read_text(encoding="utf-8"))
    all_products = catalog_doc["products"]
    families = catalog_doc["productFamilies"]
    manufacturers = catalog_doc["manufacturers"]
    families_by_id = {f["id"]: f for f in families}

    generated_files = []
    sitemap_extra_urls = []

    # 1. Main Catalog Hub: /products/index.html
    products_hub_path = ROOT_DIR / "products" / "index.html"
    products_hub_path.parent.mkdir(parents=True, exist_ok=True)
    products_hub_path.write_text(
        render_main_catalog_hub(all_products, families, manufacturers),
        encoding="utf-8",
    )
    generated_files.append(products_hub_path)
    sitemap_extra_urls.append(("https://jpciran.com/products/", "weekly", "0.95"))

    # 2. 8 Category Pages: /products/<slug>/index.html
    for cat_spec in CATEGORY_PAGES_SPEC:
        cat_path = ROOT_DIR / "products" / cat_spec["slug"] / "index.html"
        cat_path.parent.mkdir(parents=True, exist_ok=True)
        cat_path.write_text(
            render_category_directory_page(cat_spec, all_products, families),
            encoding="utf-8",
        )
        generated_files.append(cat_path)
        sitemap_extra_urls.append((f"https://jpciran.com/products/{cat_spec['slug']}/", "weekly", "0.9"))

    # 3. 4 Brand Pages: /brands/<brand-id>/index.html
    for brand_meta in manufacturers:
        brand_path = ROOT_DIR / "brands" / brand_meta["id"] / "index.html"
        brand_path.parent.mkdir(parents=True, exist_ok=True)
        brand_path.write_text(
            render_brand_page(brand_meta, all_products, families),
            encoding="utf-8",
        )
        generated_files.append(brand_path)
        sitemap_extra_urls.append((f"https://jpciran.com/brands/{brand_meta['id']}/", "weekly", "0.88"))

    # 4. 30 Product Family / Series Pages: /series/<family-id>/index.html
    for fam in families:
        fam_path = ROOT_DIR / "series" / fam["id"] / "index.html"
        fam_path.parent.mkdir(parents=True, exist_ok=True)
        fam_path.write_text(
            render_series_page(fam, all_products),
            encoding="utf-8",
        )
        generated_files.append(fam_path)
        sitemap_extra_urls.append((f"https://jpciran.com/series/{fam['id']}/", "weekly", "0.85"))

    # 5. Individual Product Pages: ONLY `published` SKUs (`/product/<slug>/index.html`)
    product_root_dir = ROOT_DIR / "product"
    if product_root_dir.exists():
        shutil.rmtree(product_root_dir)
    product_root_dir.mkdir(parents=True, exist_ok=True)

    published_products = [p for p in all_products if p.get("publicationStatus") == "published"]
    for prod in published_products:
        slug = get_product_slug(prod)
        pdp_path = product_root_dir / slug / "index.html"
        pdp_path.parent.mkdir(parents=True, exist_ok=True)
        pdp_path.write_text(
            render_product_page(prod, all_products, families_by_id),
            encoding="utf-8",
        )
        generated_files.append(pdp_path)
        sitemap_extra_urls.append((f"https://jpciran.com/product/{slug}/", "weekly", "0.82"))

    # 6. Technical Cross-Reference & Comparison Hub (/compare/index.html) + 5 Comparison Pages (/compare/<slug>/index.html)
    compare_root_dir = ROOT_DIR / "compare"
    if compare_root_dir.exists():
        shutil.rmtree(compare_root_dir)
    compare_root_dir.mkdir(parents=True, exist_ok=True)

    compare_hub_path = compare_root_dir / "index.html"
    compare_hub_path.write_text(render_compare_hub_page(), encoding="utf-8")
    generated_files.append(compare_hub_path)
    sitemap_extra_urls.append(("https://jpciran.com/compare/", "weekly", "0.9"))

    for cmp_spec in COMPARE_PAGES_SPEC:
        cmp_path = compare_root_dir / cmp_spec["slug"] / "index.html"
        cmp_path.parent.mkdir(parents=True, exist_ok=True)
        cmp_path.write_text(render_compare_detail_page(cmp_spec), encoding="utf-8")
        generated_files.append(cmp_path)
        sitemap_extra_urls.append((f"https://jpciran.com/compare/{cmp_spec['slug']}/", "weekly", "0.86"))

    # 7. Engineering Knowledge Pillar Hub (/guides/index.html) + 6 Pillar Guides (/guides/<slug>/index.html)
    guides_root_dir = ROOT_DIR / "guides"
    if guides_root_dir.exists():
        shutil.rmtree(guides_root_dir)
    guides_root_dir.mkdir(parents=True, exist_ok=True)

    guides_hub_path = guides_root_dir / "index.html"
    guides_hub_path.write_text(render_guides_hub_page(), encoding="utf-8")
    generated_files.append(guides_hub_path)
    sitemap_extra_urls.append(("https://jpciran.com/guides/", "weekly", "0.9"))

    for guide_spec in GUIDE_PAGES_SPEC:
        guide_path = guides_root_dir / guide_spec["slug"] / "index.html"
        guide_path.parent.mkdir(parents=True, exist_ok=True)
        guide_path.write_text(render_guide_page(guide_spec), encoding="utf-8")
        generated_files.append(guide_path)
        sitemap_extra_urls.append((f"https://jpciran.com/guides/{guide_spec['slug']}/", "monthly", "0.86"))

    return {
        "files": generated_files,
        "sitemap_urls": sitemap_extra_urls,
        "counts": {
            "hub": 1,
            "categories": len(CATEGORY_PAGES_SPEC),
            "brands": len(manufacturers),
            "series": len(families),
            "products_published": len(published_products),
            "compare_pages": 1 + len(COMPARE_PAGES_SPEC),
            "guide_pages": 1 + len(GUIDE_PAGES_SPEC),
            "total": len(generated_files),
        },
    }


def read_existing_sitemap_lastmod(sitemap_path: Path) -> dict:
    """Read existing <loc> -> <lastmod> mapping from sitemap.xml if present."""
    if not sitemap_path.exists():
        return {}
    import xml.etree.ElementTree as ET
    try:
        root_el = ET.fromstring(sitemap_path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    mapping = {}
    for url_el in root_el.findall(".//sm:url", ns) or root_el.findall(".//url"):
        loc_el = url_el.find("sm:loc", ns)
        if loc_el is None:
            loc_el = url_el.find("loc")
        lm_el = url_el.find("sm:lastmod", ns)
        if lm_el is None:
            lm_el = url_el.find("lastmod")
        if loc_el is not None and loc_el.text and lm_el is not None and lm_el.text:
            mapping[loc_el.text.strip()] = lm_el.text.strip()
    return mapping


def _snapshot_html_hashes() -> dict:
    """Map canonical URL -> SHA-256 of whitespace-normalized HTML content on disk."""
    import hashlib
    hashes = {}
    for p in ROOT_DIR.rglob("*.html"):
        if ".git" in p.parts:
            continue
        rel = p.relative_to(ROOT_DIR).as_posix()
        if rel == "index.html":
            loc = "https://jpciran.com/"
        elif rel.endswith("/index.html"):
            loc = f"https://jpciran.com/{rel[:-len('index.html')]}"
        else:
            loc = f"https://jpciran.com/{rel}"
        norm = " ".join(p.read_text(encoding="utf-8", errors="ignore").split()).encode("utf-8")
        hashes[loc] = hashlib.sha256(norm).hexdigest()
    return hashes


SITEMAP_HASH_NORMALIZATION = "whitespace-collapsed-v1"


def read_sitemap_hash_manifest(manifest_path: Path):
    """
    Read data/sitemap-hashes.json.

    Returns {loc: {"sha256": ..., "lastmod": ...}} or None when the manifest is
    missing, unreadable, malformed, or written with a different normalization
    (callers then fall back safely, see resolve_sitemap_lastmods).
    """
    import json
    if not manifest_path.exists():
        return None
    try:
        doc = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception:
        return None
    if not isinstance(doc, dict) or doc.get("normalization") != SITEMAP_HASH_NORMALIZATION:
        return None
    pages = doc.get("pages")
    if not isinstance(pages, dict):
        return None
    out = {}
    for loc, entry in pages.items():
        if isinstance(entry, dict) and isinstance(entry.get("sha256"), str):
            out[loc] = {"sha256": entry["sha256"], "lastmod": entry.get("lastmod")}
    return out


def write_sitemap_hash_manifest(manifest_path: Path, manifest: dict) -> None:
    import json
    doc = {
        "_comment": (
            "Content-hash manifest for sitemap.xml <lastmod>. Generated by scripts/build-seo.py; "
            "do not edit by hand. An unchanged sha256 keeps the recorded lastmod; a changed or new "
            "page gets the build date. Hashes are SHA-256 of the whitespace-collapsed HTML."
        ),
        "normalization": SITEMAP_HASH_NORMALIZATION,
        "pages": {loc: manifest[loc] for loc in sorted(manifest)},
    }
    text = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    if not manifest_path.exists() or manifest_path.read_text(encoding="utf-8") != text:
        manifest_path.write_text(text, encoding="utf-8")


def resolve_sitemap_lastmods(
    locs: list,
    current_hashes: dict,
    manifest,
    existing_lastmods: dict,
    today: str,
) -> tuple:
    """
    Decide <lastmod> per sitemap URL from the content-hash manifest.

    - Manifest present, URL recorded with the same hash -> keep the existing
      sitemap lastmod (or the manifest's lastmod if the sitemap has none).
    - Manifest present, URL recorded with a different hash -> today (content changed).
    - Manifest present, URL not recorded -> today (new page).
    - Manifest missing/invalid -> safe fallback: keep every existing sitemap
      lastmod (Sprint #2 overrides still apply as a forward-only floor), and use
      today only for URLs absent from the sitemap. Nothing is re-dated.

    Returns (lastmods, new_manifest, stats).
    """
    existing_lastmods = existing_lastmods or {}
    lastmods = {}
    new_manifest = {}
    stats = {"unchanged": 0, "changed": 0, "new": 0, "fallback": 0}
    for loc in locs:
        existing = existing_lastmods.get(loc)
        if manifest is None:
            if existing:
                lm = existing
                override = SITEMAP_LASTMOD_OVERRIDES.get(loc)
                if override:
                    lm = max(lm, override)
            else:
                lm = SITEMAP_LASTMOD_OVERRIDES.get(loc, today)
            stats["fallback"] += 1
        else:
            entry = manifest.get(loc)
            cur = current_hashes.get(loc)
            if entry is None:
                lm = today
                stats["new"] += 1
            elif cur is not None and entry.get("sha256") == cur:
                lm = existing or entry.get("lastmod") or today
                stats["unchanged"] += 1
            else:
                lm = today
                stats["changed"] += 1
        lastmods[loc] = lm
        if loc in current_hashes:
            new_manifest[loc] = {"sha256": current_hashes[loc], "lastmod": lm}
    return lastmods, new_manifest, stats


SITEMAP_ROOT_URLS = [
    ("https://jpciran.com/", "weekly", "1.0"),
    ("https://jpciran.com/solenoid-valves.html", "weekly", "0.9"),
    ("https://jpciran.com/pneumatic-cylinders.html", "weekly", "0.9"),
    ("https://jpciran.com/frl-accessories.html", "weekly", "0.9"),
    ("https://jpciran.com/festo-cross-reference.html", "weekly", "0.9"),
    ("https://jpciran.com/pneumatic-cylinder-buying-guide.html", "monthly", "0.85"),
    ("https://jpciran.com/solenoid-valve-guide.html", "monthly", "0.85"),
    ("https://jpciran.com/pneumatics-lalehzar-tehran.html", "weekly", "0.9"),
    ("https://jpciran.com/what-is-pneumatics-jpc.html", "monthly", "0.85"),
]


def generate_sitemap_xml(
    out_path: Path,
    extra_urls: list = None,
    existing_lastmods: dict = None,
    changed_urls: set = None,
    lastmods: dict = None,
) -> None:
    today = date.today().isoformat()
    existing_lastmods = existing_lastmods or {}
    changed_urls = changed_urls or set()
    urls = list(SITEMAP_ROOT_URLS)
    if extra_urls:
        urls.extend(extra_urls)

    xml_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for loc, changefreq, priority in urls:
        if lastmods is not None and loc in lastmods:
            lm = lastmods[loc]
        elif loc in changed_urls:
            lm = today
        else:
            lm = existing_lastmods.get(loc) or SITEMAP_LASTMOD_OVERRIDES.get(loc, today)
            # ISO dates sort lexically; an override may only move lastmod forward.
            lm = max(lm, SITEMAP_LASTMOD_OVERRIDES.get(loc, lm))
        xml_lines.extend(
            [
                "  <url>",
                f"    <loc>{loc}</loc>",
                f"    <lastmod>{lm}</lastmod>",
                f"    <changefreq>{changefreq}</changefreq>",
                f"    <priority>{priority}</priority>",
                "  </url>",
            ]
        )
    xml_lines.append("</urlset>")
    xml_text = ("\n".join(xml_lines) + "\n").lstrip("\ufeff \t\r\n")
    import xml.etree.ElementTree as ET
    root_el = ET.fromstring(xml_text)
    loc_count = len(root_el.findall(".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc"))
    if loc_count != len(urls):
        raise RuntimeError(f"sitemap.xml URL count mismatch: expected {len(urls)}, parsed {loc_count}")
    xml_bytes = xml_text.encode("utf-8")
    if not xml_bytes.startswith(b'<?xml version="1.0" encoding="UTF-8"?>'):
        raise RuntimeError("sitemap.xml must start at byte 0 with <?xml version=\"1.0\" encoding=\"UTF-8\"?>")
    out_path.write_bytes(xml_bytes)


def generate_robots_txt(out_path: Path) -> None:
    content = """# شرکت جلالی پنوماتیک (JPC - Jalali Pneumatic Company)
# Robots & AI Search Crawler Policy (GEO / AEO)

User-agent: *
Allow: /
Disallow: /data/

# 1. Primary Search Indexing Crawlers (Google, Bing, OpenAI Search)
User-agent: Googlebot
Allow: /

User-agent: Bingbot
Allow: /

User-agent: OAI-SearchBot
Allow: /

User-agent: ChatGPT-User
Allow: /

User-agent: PerplexityBot
Allow: /

# 2. Generative AI & Model-Training Bots (Explicitly Separated from Search Indexing Bots)
User-agent: GPTBot
Allow: /
Disallow: /data/

User-agent: Google-Extended
Allow: /
Disallow: /data/

User-agent: ClaudeBot
Allow: /
Disallow: /data/

User-agent: Applebot-Extended
Allow: /
Disallow: /data/

Sitemap: https://jpciran.com/sitemap.xml
# LLMs Structured Summary: https://jpciran.com/llms.txt
# LLMs Full Technical Catalog Index: https://jpciran.com/llms-full.txt
"""
    out_path.write_text(content, encoding="utf-8")


def normalize_jsonld_languages() -> int:
    """Ensure every JSON-LD inLanguage value on generated and root pages is fa-IR."""
    changed_pages = 0

    def normalize(obj) -> bool:
        changed = False
        if isinstance(obj, dict):
            if "inLanguage" in obj and obj["inLanguage"] != "fa-IR":
                obj["inLanguage"] = "fa-IR"
                changed = True
            for value in obj.values():
                changed = normalize(value) or changed
        elif isinstance(obj, list):
            for value in obj:
                changed = normalize(value) or changed
        return changed

    def process(m: re.Match) -> str:
        doc = json.loads(m.group(2))
        if not normalize(doc):
            return m.group(0)
        body = "\n" + json.dumps(doc, ensure_ascii=False, indent=2).replace("</", "<\\/") + "\n  "
        return m.group(1) + body + m.group(3)

    for page in sorted(ROOT_DIR.rglob("*.html")):
        rel = page.relative_to(ROOT_DIR)
        if any(part in {".git", "node_modules", ".vercel", "__pycache__"} for part in rel.parts):
            continue
        content = page.read_text(encoding="utf-8")
        updated = re.sub(
            r'(<script\s+type="application/ld\+json"[^>]*>)(.*?)(<\/script>)',
            process,
            content,
            flags=re.DOTALL,
        )
        if updated != content:
            page.write_text(updated, encoding="utf-8")
            changed_pages += 1
    return changed_pages


def main() -> None:
    existing_lastmods = read_existing_sitemap_lastmod(SITEMAP_PATH)

    products = parse_products_from_js(PRODUCTS_JS_PATH)
    published_products = [p for p in products if p.get("publicationStatus", "published") == "published"]
    draft_count = len(products) - len(published_products)
    print(
        f"[build-seo] Parsed {len(products)} total PIM products from {PRODUCTS_JS_PATH.name} "
        f"({len(published_products)} published for SEO indexing, {draft_count} draft for live search/RFQ)"
    )

    for filename, cat_filter, page_url in PAGE_TARGETS:
        html_path = ROOT_DIR / filename
        rendered_count = update_catalog_ssr_in_html(html_path, cat_filter, page_url, published_products)
        print(f"[build-seo] Injected {rendered_count} published SSR product cards + ItemList JSON-LD into {filename}")

    for filename in ALL_HTML_PAGES:
        html_path = ROOT_DIR / filename
        sync_page_chrome_and_assets(html_path)
        print(f"[build-seo] Synced header/drawer/footer/JSON-LD & ?v={ASSET_VERSION} in {filename}")

    multi_res = generate_multi_level_catalog_pages()
    c = multi_res["counts"]
    print(
        f"[build-seo] Generated {c['total']} multi-level directory HTML pages: "
        f"hub={c['hub']} (/products/), categories={c['categories']}, brands={c['brands']}, "
        f"series={c['series']}, published_products={c['products_published']} (0 draft pages generated)"
    )

    from templates.hub_schema_links import apply_hub_schema_and_links
    hub_res = apply_hub_schema_and_links(ROOT_DIR)
    print(
        f"[build-seo] Applied CollectionPage JSON-LD to {hub_res['collections']} hubs "
        f"and related catalog links on {hub_res['link_sources']} pages"
    )

    normalized = normalize_jsonld_languages()
    print(f"[build-seo] Normalized JSON-LD inLanguage to fa-IR on {normalized} pages")

    total_canonical_urls = 9 + len(multi_res["sitemap_urls"])
    generate_llms_txt(
        LLMS_TXT_PATH,
        total_urls=total_canonical_urls,
        published_count=len(published_products),
    )
    print(f"[build-seo] Generated {LLMS_TXT_PATH.name} ({LLMS_TXT_PATH.stat().st_size} bytes)")

    generate_llms_full_txt(published_products, LLMS_FULL_PATH, total_urls=total_canonical_urls)
    print(f"[build-seo] Generated {LLMS_FULL_PATH.name} ({LLMS_FULL_PATH.stat().st_size} bytes)")

    # lastmod comes from the committed content-hash manifest (data/sitemap-hashes.json):
    # unchanged hash -> keep existing lastmod; changed or new page -> today.
    current_hashes = _snapshot_html_hashes()
    manifest = read_sitemap_hash_manifest(SITEMAP_HASH_MANIFEST_PATH)
    sitemap_locs = [loc for loc, _, _ in SITEMAP_ROOT_URLS] + [u[0] for u in multi_res["sitemap_urls"]]
    lastmods, new_manifest, lm_stats = resolve_sitemap_lastmods(
        sitemap_locs, current_hashes, manifest, existing_lastmods, date.today().isoformat()
    )

    generate_sitemap_xml(
        SITEMAP_PATH,
        extra_urls=multi_res["sitemap_urls"],
        existing_lastmods=existing_lastmods,
        lastmods=lastmods,
    )
    write_sitemap_hash_manifest(SITEMAP_HASH_MANIFEST_PATH, new_manifest)
    manifest_note = "manifest missing/invalid: kept existing lastmod values" if manifest is None else (
        f"{lm_stats['unchanged']} unchanged, {lm_stats['changed']} changed, {lm_stats['new']} new"
    )
    print(
        f"[build-seo] Generated {SITEMAP_PATH.name} ({SITEMAP_PATH.stat().st_size} bytes, "
        f"{9 + len(multi_res['sitemap_urls'])} URLs, {manifest_note})"
    )

    generate_robots_txt(ROBOTS_PATH)
    print(f"[build-seo] Generated {ROBOTS_PATH.name} ({ROBOTS_PATH.stat().st_size} bytes)")

    # Site-wide BreadcrumbList guarantee check across all HTML files
    bad_breadcrumbs = []
    for html_file in sorted(ROOT_DIR.rglob("*.html")):
        if ".git" in html_file.parts:
            continue
        raw_html = html_file.read_text(encoding="utf-8", errors="ignore")
        for m in re.finditer(r'<script\s+type="application/ld\+json"[^>]*>(.*?)</script>', raw_html, flags=re.DOTALL):
            try:
                doc = json.loads(m.group(1))
            except Exception:
                continue
            nodes = doc.get("@graph", [doc]) if isinstance(doc, dict) else []
            for node in nodes:
                if isinstance(node, dict) and node.get("@type") == "BreadcrumbList":
                    for idx, li in enumerate(node.get("itemListElement", []), start=1):
                        if (
                            not isinstance(li, dict)
                            or not isinstance(li.get("position"), int)
                            or not str(li.get("name") or "").strip()
                            or not str(li.get("item") or "").startswith("https://jpciran.com/")
                        ):
                            bad_breadcrumbs.append((str(html_file.relative_to(ROOT_DIR)), idx, li))
    if bad_breadcrumbs:
        raise RuntimeError(f"Invalid BreadcrumbList items detected: {bad_breadcrumbs[:5]}")
    print("[build-seo] Verified 0 invalid BreadcrumbList items across all HTML files.")


if __name__ == "__main__":
    main()

