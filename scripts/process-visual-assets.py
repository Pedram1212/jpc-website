#!/usr/bin/env python3
"""
JPC Iran — Daily Visual Asset Optimization & Technical Diagram Generator
========================================================================
1. Ensures `inbox-photos/` and `assets/images/products/` exist.
2. Processes any raw shop photos (`.jpg`, `.jpeg`, `.png`, `.webp`) placed in
   `inbox-photos/` named after a product code / MPN / SKU:
   - Matches against `data/catalog-500.json`
   - Resizes (max width 900px) and compresses to `assets/images/products/<slug>.webp`
   - Updates `media` (`hasProductPhoto=True`, `imageUrl`, `imageAlt`, `imageStatus`)
   - Deletes the processed raw file from `inbox-photos/`
3. Finds up to `MAX_DAILY_SVGS` (default 5) published `/product/<slug>/` records
   that lack both a real product photo and a technical visual, and generates a
   crisp, self-contained technical specification card / schematic SVG under
   `assets/images/products/<slug>.svg` using only verified fields from
   `data/catalog-500.json`.

Never scrapes, downloads, or hotlinks external images.
"""

import argparse
import html
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageOps

ROOT_DIR = Path(__file__).resolve().parent.parent
CATALOG_JSON_PATH = ROOT_DIR / "data" / "catalog-500.json"
INBOX_DIR = ROOT_DIR / "inbox-photos"
OUTPUT_IMG_DIR = ROOT_DIR / "assets" / "images" / "products"

ALLOWED_PHOTO_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_WIDTH_PX = 900
WEBP_QUALITY = 82
MAX_DAILY_SVGS = 5


def get_product_slug(product: dict) -> str:
    raw = str((product.get("seo") or {}).get("urlSlug", "")).strip("/")
    if raw.startswith("product/"):
        return raw[len("product/"):].strip("/")
    return raw or str(product.get("id", "")).strip()


def norm_code(val: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(val or "").lower())


def short_port(raw_port: str) -> str:
    if not raw_port:
        return "—"
    s = str(raw_port).strip()
    m = re.search(r"\b(G\d+/\d+|R\d+/\d+|M\d+|NPT\s*\d+/\d+)\b", s, re.IGNORECASE)
    if m:
        return m.group(1)
    if "(" in s:
        head = s.split("(", 1)[0].strip()
        if head:
            return head[:28]
    return s[:28]


def short_pressure(raw_press: str) -> str:
    if not raw_press:
        return "—"
    s = str(raw_press).strip()
    if "(" in s:
        s = s.split("(", 1)[0].strip()
    return s[:28]


def short_voltage(raw_volt: str) -> str:
    if not raw_volt:
        return ""
    s = str(raw_volt).strip()
    if "(" in s:
        s = s.split("(", 1)[0].strip()
    return s[:28]


def short_valve_fn(raw_fn: str) -> str:
    if not raw_fn:
        return ""
    s = str(raw_fn).strip()
    if "(" in s:
        s = s.split("(", 1)[0].strip()
    return s[:30]


def build_product_alt_fa(product: dict, is_photo: bool) -> str:
    brand_fa = product.get("brandFa") or product.get("brand") or ""
    title_fa = product.get("titleFa") or ""
    mpn = product.get("modelCode") or ""
    ta = product.get("technicalAttributes") or {}
    port = short_port(ta.get("portSize") or product.get("portSize") or "")
    if is_photo:
        parts = [title_fa, f"کد فنی {mpn}", f"برند {brand_fa}"]
        if port and port != "—":
            parts.append(f"پورت {port}")
        return " | ".join(p for p in parts if p)
    return f"کارت و شماتیک فنی {title_fa} — کد مدل {mpn} ({product.get('brand', '')})"


def match_product_by_filename(stem: str, products: list) -> dict | None:
    target_exact = stem.strip().lower()
    target_norm = norm_code(stem)
    if not target_norm:
        return None

    # 1. Exact case-insensitive match on modelCode, sku, id, slug, articleNumber
    for p in products:
        slug = get_product_slug(p)
        candidates = [
            p.get("modelCode"),
            p.get("sku"),
            p.get("id"),
            slug,
            p.get("articleNumber"),
        ]
        for cand in candidates:
            if cand and str(cand).strip().lower() == target_exact:
                return p

    # 2. Normalized alphanumeric match (e.g. "DNC-63-100" vs "JPC-DNC-63-100" or punctuation diffs)
    for p in products:
        slug = get_product_slug(p)
        candidates = [
            p.get("modelCode"),
            p.get("sku"),
            p.get("id"),
            slug,
            p.get("articleNumber"),
        ]
        for cand in candidates:
            if cand and norm_code(cand) == target_norm:
                return p

    # 3. Substring suffix match on modelCode/sku when brand prefix omitted (e.g. "4V210-08-24DC")
    matches = []
    for p in products:
        mc_norm = norm_code(p.get("modelCode", ""))
        sku_norm = norm_code(p.get("sku", ""))
        if mc_norm.endswith(target_norm) or sku_norm.endswith(target_norm):
            matches.append(p)
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        # Prefer published or JPC match if unique among published
        pub_matches = [m for m in matches if m.get("publicationStatus") == "published"]
        if len(pub_matches) == 1:
            return pub_matches[0]
    return None


def process_inbox_photos(products: list) -> list[dict]:
    processed = []
    raw_files = sorted(
        p for p in INBOX_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in ALLOWED_PHOTO_EXTS
    )
    for raw_path in raw_files:
        product = match_product_by_filename(raw_path.stem, products)
        if not product:
            print(f"[visual-assets] SKIP inbox photo (no SKU/MPN match): {raw_path.name}")
            continue

        slug = get_product_slug(product)
        dest_path = OUTPUT_IMG_DIR / f"{slug}.webp"

        with Image.open(raw_path) as im:
            im = ImageOps.exif_transpose(im)
            if im.mode not in ("RGB", "RGBA"):
                im = im.convert("RGBA" if "A" in im.getbands() else "RGB")
            w, h = im.size
            if w > MAX_WIDTH_PX:
                new_h = max(1, round(h * (MAX_WIDTH_PX / float(w))))
                im = im.resize((MAX_WIDTH_PX, new_h), Image.Resampling.LANCZOS)
            im.save(dest_path, format="WEBP", quality=WEBP_QUALITY, method=6)

        rel_url = f"assets/images/products/{slug}.webp"
        alt_fa = build_product_alt_fa(product, is_photo=True)
        media = product.setdefault("media", {})
        media["hasProductPhoto"] = True
        media["imageUrl"] = rel_url
        media["imageAlt"] = alt_fa
        media["imageStatus"] = "verified_local_asset"

        raw_path.unlink()
        processed.append({
            "source": raw_path.name,
            "slug": slug,
            "mpn": product.get("modelCode"),
            "output": rel_url,
            "bytes": dest_path.stat().st_size,
        })
        print(f"[visual-assets] PHOTO {raw_path.name} -> {rel_url} ({dest_path.stat().st_size} bytes)")
    return processed


def _render_cylinder_blueprint(product: dict) -> str:
    ta = product.get("technicalAttributes") or {}
    bore = ta.get("boreMm")
    stroke = ta.get("strokeMm")
    rod = ta.get("rodDiameterMm")
    port = short_port(ta.get("portSize") or product.get("portSize") or "")
    cush = ta.get("cushioning") or ""
    has_ppv = "PPV" in str(cush).upper() or "PPV" in str(product.get("modelCode", "")).upper()
    is_compact = product.get("schematicType") in ("cylinder-compact", "cylinder-mini")

    body_x = 85 if is_compact else 65
    body_w = 130 if is_compact else 165
    body_y = 205
    body_h = 84
    piston_x = body_x + int(body_w * 0.42)
    rod_end_x = body_x + body_w + 88

    bore_label = f"Bore Ø{bore} mm" if bore else "ISO Cylinder"
    stroke_label = f"Stroke {stroke} mm" if stroke else "Double-Acting"
    rod_label = f"Rod Ø{rod} mm" if rod else ""

    ppv_svg = ""
    if has_ppv:
        ppv_svg = f"""
        <circle cx="{body_x + 14}" cy="{body_y + 12}" r="4.5" fill="#FFFFFF" stroke="#F28C28" stroke-width="1.8"/>
        <line x1="{body_x + 11}" y1="{body_y + 15}" x2="{body_x + 17}" y2="{body_y + 9}" stroke="#F28C28" stroke-width="1.5"/>
        <circle cx="{body_x + body_w - 14}" cy="{body_y + 12}" r="4.5" fill="#FFFFFF" stroke="#F28C28" stroke-width="1.8"/>
        <line x1="{body_x + body_w - 17}" y1="{body_y + 15}" x2="{body_x + body_w - 11}" y2="{body_y + 9}" stroke="#F28C28" stroke-width="1.5"/>
        <rect x="156" y="373" width="186" height="30" rx="6" fill="#FFF7ED" stroke="#F28C28" stroke-width="1.2"/>
        <text x="249" y="392" font-size="10" font-weight="800" fill="#B45309" text-anchor="middle" font-family="'SFMono-Regular', Consolas, monospace">PPV ADJUSTABLE CUSHIONING</text>
        """

    return f"""
      <!-- Cylinder Cross-Section Blueprint -->
      <rect x="{body_x}" y="{body_y}" width="{body_w}" height="{body_h}" rx="4" fill="#FFFFFF" stroke="#10243A" stroke-width="2.6"/>
      <!-- End Caps -->
      <rect x="{body_x}" y="{body_y}" width="22" height="{body_h}" rx="2" fill="#E2E8F0" stroke="#10243A" stroke-width="2.2"/>
      <rect x="{body_x + body_w - 22}" y="{body_y}" width="22" height="{body_h}" rx="2" fill="#E2E8F0" stroke="#10243A" stroke-width="2.2"/>
      <!-- Barrel Internal Bore Lines -->
      <line x1="{body_x + 22}" y1="{body_y + 12}" x2="{body_x + body_w - 22}" y2="{body_y + 12}" stroke="#64748B" stroke-width="1.2" stroke-dasharray="4 3"/>
      <line x1="{body_x + 22}" y1="{body_y + body_h - 12}" x2="{body_x + body_w - 22}" y2="{body_y + body_h - 12}" stroke="#64748B" stroke-width="1.2" stroke-dasharray="4 3"/>
      <!-- Piston & Magnet Ring -->
      <rect x="{piston_x - 10}" y="{body_y + 12}" width="20" height="{body_h - 24}" rx="2" fill="#087F8C" stroke="#10243A" stroke-width="1.8"/>
      <rect x="{piston_x - 3}" y="{body_y + 14}" width="6" height="{body_h - 28}" fill="#F28C28"/>
      <!-- Piston Rod -->
      <rect x="{piston_x + 10}" y="{body_y + body_h/2 - 8}" width="{rod_end_x - (piston_x + 10)}" height="16" fill="#CBD5E1" stroke="#10243A" stroke-width="2"/>
      <!-- Rod Thread Tip -->
      <rect x="{rod_end_x}" y="{body_y + body_h/2 - 6}" width="16" height="12" rx="1" fill="#F28C28" stroke="#10243A" stroke-width="1.8"/>
      <!-- Pneumatic Ports -->
      <rect x="{body_x + 7}" y="{body_y - 9}" width="10" height="9" fill="#087F8C"/>
      <rect x="{body_x + body_w - 17}" y="{body_y - 9}" width="10" height="9" fill="#087F8C"/>
      <text x="{body_x + 12}" y="{body_y - 14}" font-size="10" font-weight="700" fill="#087F8C" text-anchor="middle" font-family="'SFMono-Regular', Consolas, monospace">{html.escape(port)}</text>
      <text x="{body_x + body_w - 12}" y="{body_y - 14}" font-size="10" font-weight="700" fill="#087F8C" text-anchor="middle" font-family="'SFMono-Regular', Consolas, monospace">{html.escape(port)}</text>
      {ppv_svg}
      <!-- Dimension Arrows: Bore (Vertical Left) -->
      <line x1="{body_x - 20}" y1="{body_y}" x2="{body_x - 20}" y2="{body_y + body_h}" stroke="#087F8C" stroke-width="1.5"/>
      <line x1="{body_x - 26}" y1="{body_y}" x2="{body_x - 12}" y2="{body_y}" stroke="#087F8C" stroke-width="1.2"/>
      <line x1="{body_x - 26}" y1="{body_y + body_h}" x2="{body_x - 12}" y2="{body_y + body_h}" stroke="#087F8C" stroke-width="1.2"/>
      <text x="{body_x - 24}" y="{body_y + body_h/2 + 4}" font-size="10" font-weight="700" fill="#10243A" text-anchor="middle" transform="rotate(-90 {body_x - 24} {body_y + body_h/2 + 4})" font-family="'SFMono-Regular', Consolas, monospace">{html.escape(bore_label)}</text>
      <!-- Dimension Arrows: Stroke (Bottom) -->
      <line x1="{body_x + 22}" y1="{body_y + body_h + 24}" x2="{body_x + body_w - 22}" y2="{body_y + body_h + 24}" stroke="#F28C28" stroke-width="1.8"/>
      <polygon points="{body_x + 22},{body_y + body_h + 24} {body_x + 30},{body_y + body_h + 20} {body_x + 30},{body_y + body_h + 28}" fill="#F28C28"/>
      <polygon points="{body_x + body_w - 22},{body_y + body_h + 24} {body_x + body_w - 30},{body_y + body_h + 20} {body_x + body_w - 30},{body_y + body_h + 28}" fill="#F28C28"/>
      <text x="{body_x + body_w/2}" y="{body_y + body_h + 41}" font-size="11" font-weight="800" fill="#10243A" text-anchor="middle" font-family="'SFMono-Regular', Consolas, monospace">{html.escape(stroke_label)}</text>
      <!-- Rod Callout -->
      <text x="{rod_end_x - 28}" y="{body_y + body_h/2 - 16}" font-size="10.5" font-weight="700" fill="#334155" text-anchor="middle" font-family="'SFMono-Regular', Consolas, monospace">{html.escape(rod_label)}</text>
      <!-- Mini ISO 1219 Symbol Stamp -->
      <g transform="translate(46, 368)">
        <rect x="0" y="0" width="96" height="40" rx="6" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1"/>
        <rect x="12" y="10" width="44" height="20" fill="none" stroke="#10243A" stroke-width="1.6"/>
        <line x1="32" y1="10" x2="32" y2="30" stroke="#087F8C" stroke-width="2.2"/>
        <line x1="32" y1="20" x2="72" y2="20" stroke="#10243A" stroke-width="2.2"/>
        <text x="80" y="24" font-size="8.5" font-weight="700" fill="#64748B" text-anchor="middle" font-family="'SFMono-Regular', Consolas, monospace">ISO</text>
      </g>
    """


def _render_valve_blueprint(product: dict) -> str:
    ta = product.get("technicalAttributes") or {}
    port = short_port(ta.get("portSize") or product.get("portSize") or "")
    volt = short_voltage(ta.get("coilVoltage") or product.get("voltage") or "")
    flow = ta.get("flowRateLMin")
    stype = product.get("schematicType", "valve-5-2")
    is_double = stype == "valve-5-2-double"
    is_53 = stype == "valve-5-3"
    is_32 = stype == "valve-3-2"

    volt_badge = html.escape(volt or "SOLENOID")
    flow_badge = f"Qn = {flow} L/min" if flow else "ISO 1219 VALVE"

    if is_32:
        boxes_svg = """
          <rect x="132" y="218" width="68" height="68" rx="2" fill="#FFFFFF" stroke="#10243A" stroke-width="2.4"/>
          <rect x="200" y="218" width="68" height="68" rx="2" fill="#FFFFFF" stroke="#10243A" stroke-width="2.4"/>
          <rect x="92" y="234" width="40" height="36" rx="2" fill="#FFF7ED" stroke="#F28C28" stroke-width="2.2"/>
          <line x1="100" y1="264" x2="124" y2="240" stroke="#F28C28" stroke-width="2.2"/>
          <polyline points="268,252 276,240 284,264 292,240 300,264 308,252" fill="none" stroke="#10243A" stroke-width="2.2"/>
          <!-- Active box flow -->
          <line x1="154" y1="286" x2="154" y2="218" stroke="#087F8C" stroke-width="2.2"/>
          <polygon points="154,218 149,228 159,228" fill="#087F8C"/>
          <line x1="178" y1="266" x2="178" y2="286" stroke="#10243A" stroke-width="2"/>
          <line x1="171" y1="266" x2="185" y2="266" stroke="#10243A" stroke-width="2"/>
          <!-- Spring position -->
          <line x1="222" y1="218" x2="244" y2="286" stroke="#10243A" stroke-width="2"/>
          <polygon points="244,286 237,277 246,274" fill="#10243A"/>
          <line x1="222" y1="266" x2="222" y2="286" stroke="#F28C28" stroke-width="2"/>
          <line x1="215" y1="266" x2="229" y2="266" stroke="#F28C28" stroke-width="2"/>
          <!-- Ports -->
          <text x="222" y="206" font-size="11" font-weight="800" fill="#10243A" text-anchor="middle" font-family="'SFMono-Regular', Consolas, monospace">2 (A)</text>
          <text x="222" y="306" font-size="11" font-weight="800" fill="#087F8C" text-anchor="middle" font-family="'SFMono-Regular', Consolas, monospace">1 (P)</text>
          <text x="248" y="306" font-size="11" font-weight="800" fill="#64748B" text-anchor="middle" font-family="'SFMono-Regular', Consolas, monospace">3 (R)</text>
        """
    elif is_53:
        boxes_svg = """
          <rect x="104" y="220" width="60" height="64" rx="2" fill="#FFFFFF" stroke="#10243A" stroke-width="2.4"/>
          <rect x="164" y="220" width="60" height="64" rx="2" fill="#FFFFFF" stroke="#10243A" stroke-width="2.4"/>
          <rect x="224" y="220" width="60" height="64" rx="2" fill="#FFFFFF" stroke="#10243A" stroke-width="2.4"/>
          <rect x="70" y="236" width="34" height="32" rx="2" fill="#FFF7ED" stroke="#F28C28" stroke-width="2.2"/>
          <line x1="76" y1="262" x2="98" y2="242" stroke="#F28C28" stroke-width="2"/>
          <rect x="284" y="236" width="34" height="32" rx="2" fill="#FFF7ED" stroke="#F28C28" stroke-width="2.2"/>
          <line x1="290" y1="262" x2="312" y2="242" stroke="#F28C28" stroke-width="2"/>
          <!-- Center closed -->
          <line x1="180" y1="268" x2="180" y2="284" stroke="#10243A" stroke-width="2"/><line x1="174" y1="268" x2="186" y2="268" stroke="#10243A" stroke-width="2"/>
          <line x1="208" y1="268" x2="208" y2="284" stroke="#10243A" stroke-width="2"/><line x1="202" y1="268" x2="214" y2="268" stroke="#10243A" stroke-width="2"/>
          <line x1="180" y1="220" x2="180" y2="236" stroke="#10243A" stroke-width="2"/><line x1="174" y1="236" x2="186" y2="236" stroke="#10243A" stroke-width="2"/>
          <line x1="208" y1="220" x2="208" y2="236" stroke="#10243A" stroke-width="2"/><line x1="202" y1="236" x2="214" y2="236" stroke="#10243A" stroke-width="2"/>
          <text x="180" y="208" font-size="10.5" font-weight="800" fill="#10243A" text-anchor="middle" font-family="'SFMono-Regular', Consolas, monospace">4(A)  2(B)</text>
          <text x="194" y="305" font-size="10.5" font-weight="800" fill="#087F8C" text-anchor="middle" font-family="'SFMono-Regular', Consolas, monospace">5(S)  1(P)  3(R)</text>
        """
    else:
        right_op = (
            """
            <rect x="274" y="234" width="38" height="36" rx="2" fill="#FFF7ED" stroke="#F28C28" stroke-width="2.2"/>
            <line x1="282" y1="264" x2="304" y2="240" stroke="#F28C28" stroke-width="2.2"/>
            """
            if is_double
            else """
            <polyline points="274,252 282,240 290,264 298,240 306,264 314,252" fill="none" stroke="#10243A" stroke-width="2.2"/>
            """
        )
        boxes_svg = f"""
          <rect x="126" y="216" width="74" height="72" rx="2" fill="#FFFFFF" stroke="#10243A" stroke-width="2.5"/>
          <rect x="200" y="216" width="74" height="72" rx="2" fill="#FFFFFF" stroke="#10243A" stroke-width="2.5"/>
          <!-- Left Solenoid Coil -->
          <rect x="88" y="234" width="38" height="36" rx="2" fill="#FFF7ED" stroke="#F28C28" stroke-width="2.2"/>
          <line x1="96" y1="264" x2="118" y2="240" stroke="#F28C28" stroke-width="2.2"/>
          {right_op}
          <!-- Left box arrows (1->4, 2->3) -->
          <line x1="150" y1="288" x2="150" y2="216" stroke="#087F8C" stroke-width="2.2"/>
          <polygon points="150,216 145,226 155,226" fill="#087F8C"/>
          <line x1="176" y1="216" x2="176" y2="288" stroke="#10243A" stroke-width="2"/>
          <polygon points="176,288 171,278 181,278" fill="#10243A"/>
          <!-- Right box arrows (1->2, 4->5) -->
          <line x1="224" y1="288" x2="250" y2="216" stroke="#087F8C" stroke-width="2.2"/>
          <polygon points="250,216 242,223 251,227" fill="#087F8C"/>
          <line x1="224" y1="216" x2="250" y2="288" stroke="#10243A" stroke-width="2"/>
          <polygon points="250,288 242,281 251,277" fill="#10243A"/>
          <!-- Ports -->
          <circle cx="224" cy="216" r="3" fill="#10243A"/>
          <circle cx="250" cy="216" r="3" fill="#10243A"/>
          <circle cx="216" cy="288" r="3" fill="#64748B"/>
          <circle cx="237" cy="288" r="3.5" fill="#087F8C"/>
          <circle cx="258" cy="288" r="3" fill="#64748B"/>
          <text x="224" y="204" font-size="11" font-weight="800" fill="#10243A" text-anchor="middle" font-family="'SFMono-Regular', Consolas, monospace">4(A)</text>
          <text x="252" y="204" font-size="11" font-weight="800" fill="#10243A" text-anchor="middle" font-family="'SFMono-Regular', Consolas, monospace">2(B)</text>
          <text x="210" y="308" font-size="10.5" font-weight="700" fill="#64748B" text-anchor="middle" font-family="'SFMono-Regular', Consolas, monospace">5(S)</text>
          <text x="237" y="308" font-size="11" font-weight="800" fill="#087F8C" text-anchor="middle" font-family="'SFMono-Regular', Consolas, monospace">1(P)</text>
          <text x="264" y="308" font-size="10.5" font-weight="700" fill="#64748B" text-anchor="middle" font-family="'SFMono-Regular', Consolas, monospace">3(R)</text>
        """

    return f"""
      <!-- Directional Valve ISO 1219 Schematic -->
      {boxes_svg}
      <!-- Port & Flow Callout Pills -->
      <rect x="46" y="346" width="142" height="30" rx="6" fill="#FFFFFF" stroke="#087F8C" stroke-width="1.3"/>
      <text x="117" y="365" font-size="11" font-weight="800" fill="#087F8C" text-anchor="middle" font-family="'SFMono-Regular', Consolas, monospace">PORT: {html.escape(port)}</text>
      <rect x="198" y="346" width="170" height="30" rx="6" fill="#FFFFFF" stroke="#F28C28" stroke-width="1.3"/>
      <text x="283" y="365" font-size="10.5" font-weight="800" fill="#B45309" text-anchor="middle" font-family="'SFMono-Regular', Consolas, monospace">{volt_badge}</text>
      <text x="208" y="398" font-size="11" font-weight="700" fill="#334155" text-anchor="middle" font-family="'SFMono-Regular', Consolas, monospace">{html.escape(flow_badge)}</text>
    """


def _render_frl_blueprint(product: dict) -> str:
    ta = product.get("technicalAttributes") or {}
    port = short_port(ta.get("portSize") or product.get("portSize") or "")
    press = short_pressure(ta.get("pressureRange") or product.get("pressureRange") or "")
    flow = ta.get("flowRateLMin")
    flow_txt = f"Qn = {flow} L/min" if flow else "F + R + L ASSEMBLY"

    return f"""
      <!-- FRL ISO 1219 Assembly Schematic -->
      <!-- Main Air Line -->
      <line x1="48" y1="252" x2="366" y2="252" stroke="#10243A" stroke-width="2.6"/>
      <polygon points="68,252 58,247 58,257" fill="#087F8C"/>
      <polygon points="366,252 356,247 356,257" fill="#087F8C"/>

      <!-- Filter (F) -->
      <polygon points="116,216 152,252 116,288 80,252" fill="#FFFFFF" stroke="#10243A" stroke-width="2.4"/>
      <line x1="116" y1="216" x2="116" y2="288" stroke="#087F8C" stroke-width="2" stroke-dasharray="4 3"/>
      <line x1="116" y1="288" x2="116" y2="306" stroke="#10243A" stroke-width="1.8"/>
      <polygon points="116,308 112,300 120,300" fill="#087F8C"/>
      <text x="116" y="204" font-size="10.5" font-weight="800" fill="#10243A" text-anchor="middle" font-family="'SFMono-Regular', Consolas, monospace">FILTER</text>

      <!-- Regulator (R) + Gauge -->
      <polygon points="208,216 244,252 208,288 172,252" fill="#FFFFFF" stroke="#10243A" stroke-width="2.4"/>
      <circle cx="208" cy="186" r="15" fill="#FFFFFF" stroke="#F28C28" stroke-width="2.2"/>
      <line x1="208" y1="186" x2="217" y2="177" stroke="#F28C28" stroke-width="2.2" stroke-linecap="round"/>
      <line x1="208" y1="201" x2="208" y2="216" stroke="#10243A" stroke-width="2"/>
      <text x="208" y="308" font-size="10.5" font-weight="800" fill="#B45309" text-anchor="middle" font-family="'SFMono-Regular', Consolas, monospace">REGULATOR</text>

      <!-- Lubricator (L) -->
      <polygon points="300,216 336,252 300,288 264,252" fill="#FFFFFF" stroke="#10243A" stroke-width="2.4"/>
      <path d="M300 236 C300 236 308 248 308 254 A8 8 0 1 1 292 254 C292 248 300 236 300 236 Z" fill="#F28C28" opacity="0.85"/>
      <text x="300" y="204" font-size="10.5" font-weight="800" fill="#10243A" text-anchor="middle" font-family="'SFMono-Regular', Consolas, monospace">LUBRICATOR</text>

      <!-- Callout Badges -->
      <rect x="46" y="346" width="142" height="30" rx="6" fill="#FFFFFF" stroke="#087F8C" stroke-width="1.3"/>
      <text x="117" y="365" font-size="11" font-weight="800" fill="#087F8C" text-anchor="middle" font-family="'SFMono-Regular', Consolas, monospace">PORT: {html.escape(port)}</text>
      <rect x="198" y="346" width="170" height="30" rx="6" fill="#FFFFFF" stroke="#F28C28" stroke-width="1.3"/>
      <text x="283" y="365" font-size="10.5" font-weight="800" fill="#B45309" text-anchor="middle" font-family="'SFMono-Regular', Consolas, monospace">{html.escape(press)}</text>
      <text x="208" y="398" font-size="11" font-weight="700" fill="#334155" text-anchor="middle" font-family="'SFMono-Regular', Consolas, monospace">{html.escape(flow_txt)}</text>
    """


def _render_generic_fitting_blueprint(product: dict) -> str:
    ta = product.get("technicalAttributes") or {}
    port = short_port(ta.get("portSize") or product.get("portSize") or "")
    press = short_pressure(ta.get("pressureRange") or product.get("pressureRange") or "")
    tube = ta.get("tubeOdMm")
    tube_txt = f"Tube OD: {tube} mm" if tube else f"Port: {port}"

    return f"""
      <!-- Pneumatic Fitting / Accessory Technical Cross-Section -->
      <line x1="56" y1="252" x2="358" y2="252" stroke="#10243A" stroke-width="2.6"/>
      <rect x="130" y="220" width="154" height="64" rx="8" fill="#FFFFFF" stroke="#10243A" stroke-width="2.5"/>
      <rect x="108" y="228" width="22" height="48" rx="3" fill="#087F8C" stroke="#10243A" stroke-width="2"/>
      <rect x="284" y="228" width="22" height="48" rx="3" fill="#F28C28" stroke="#10243A" stroke-width="2"/>
      <line x1="154" y1="236" x2="260" y2="236" stroke="#64748B" stroke-width="1.4" stroke-dasharray="4 3"/>
      <line x1="154" y1="268" x2="260" y2="268" stroke="#64748B" stroke-width="1.4" stroke-dasharray="4 3"/>
      <rect x="46" y="346" width="146" height="30" rx="6" fill="#FFFFFF" stroke="#087F8C" stroke-width="1.3"/>
      <text x="119" y="365" font-size="11" font-weight="800" fill="#087F8C" text-anchor="middle" font-family="'SFMono-Regular', Consolas, monospace">{html.escape(tube_txt)}</text>
      <rect x="202" y="346" width="166" height="30" rx="6" fill="#FFFFFF" stroke="#F28C28" stroke-width="1.3"/>
      <text x="285" y="365" font-size="10.5" font-weight="800" fill="#B45309" text-anchor="middle" font-family="'SFMono-Regular', Consolas, monospace">{html.escape(press)}</text>
    """


def build_technical_spec_svg(product: dict) -> str:
    ta = product.get("technicalAttributes") or {}
    brand = product.get("brandDisplay") or product.get("brand") or ""
    brand_fa = product.get("brandFa") or brand
    mpn = product.get("modelCode") or product.get("sku") or ""
    title_fa = product.get("titleFa") or ""
    title_en = product.get("titleEn") or ""
    if len(title_en) > 58:
        title_en = title_en[:55].rstrip() + "..."

    port = short_port(ta.get("portSize") or product.get("portSize") or "")
    press = short_pressure(ta.get("pressureRange") or product.get("pressureRange") or "")
    volt = short_voltage(ta.get("coilVoltage") or product.get("voltage") or "")
    bore = ta.get("boreMm")
    stroke = ta.get("strokeMm")
    rod = ta.get("rodDiameterMm")
    vfunc = short_valve_fn(ta.get("valveFunction") or "")
    flow = ta.get("flowRateLMin")
    tube = ta.get("tubeOdMm")
    standards = ta.get("standards") or product.get("standards") or []
    std_str = " / ".join(str(s) for s in standards[:2]) if standards else "ISO"
    if len(std_str) > 28:
        std_str = std_str[:25] + "..."

    is_jpc = str(product.get("brand", "")).upper() == "JPC"
    accent_color = "#F28C28" if is_jpc else "#087F8C"

    # Build strictly verified specification rows (max 6 rows)
    spec_rows = [
        ("برند سازنده", brand, True),
        ("کد مدل (MPN)", mpn, True),
    ]
    if bore and stroke:
        spec_rows.append(("قطر پیستون × کورس", f"Ø{bore} × {stroke} mm", True))
    elif vfunc:
        spec_rows.append(("آرایش عملکرد شیر", vfunc, True))
    elif tube:
        spec_rows.append(("قطر خارجی شیلنگ", f"{tube} mm", True))

    if port and port != "—":
        spec_rows.append(("سایز پورت / رزوه", port, True))
    if press and press != "—":
        spec_rows.append(("محدوده فشار کاری", press, True))
    if volt:
        spec_rows.append(("ولتاژ بوبین", volt, True))
    elif flow is not None:
        spec_rows.append(("دبی اسمی (Qn)", f"{flow} L/min", True))
    elif rod is not None:
        spec_rows.append(("قطر شفت (Rod Ø)", f"{rod} mm", True))
    else:
        spec_rows.append(("استاندارد مرجع", std_str, True))

    spec_rows = spec_rows[:6]

    stype = product.get("schematicType", "")
    if stype in ("cylinder-iso", "cylinder-tierod", "cylinder-compact", "cylinder-mini", "cylinder-rodless"):
        blueprint_svg = _render_cylinder_blueprint(product)
    elif stype in ("valve-5-2", "valve-5-2-double", "valve-5-3", "valve-3-2"):
        blueprint_svg = _render_valve_blueprint(product)
    elif stype == "frl-unit":
        blueprint_svg = _render_frl_blueprint(product)
    else:
        blueprint_svg = _render_generic_fitting_blueprint(product)

    # Blueprint grid lines
    grid_lines = []
    for gx in range(44, 390, 22):
        grid_lines.append(f'<line x1="{gx}" y1="142" x2="{gx}" y2="424" stroke="#E2E8F0" stroke-width="0.7"/>')
    for gy in range(164, 424, 22):
        grid_lines.append(f'<line x1="24" y1="{gy}" x2="390" y2="{gy}" stroke="#E2E8F0" stroke-width="0.7"/>')
    grid_svg = "\n      ".join(grid_lines)

    # Spec rows SVG
    rows_svg_parts = []
    row_y = 142
    row_h = 43
    row_gap = 6
    for idx, (lbl_fa, val_en, is_ltr) in enumerate(spec_rows):
        bg = "#F8FAFC" if idx % 2 == 0 else "#FFFFFF"
        val_color = accent_color if idx == 1 else "#10243A"
        val_str = str(val_en)
        has_fa = bool(re.search(r"[\u0600-\u06FF]", val_str))
        val_font = (
            "Tahoma, 'Segoe UI', Arial, sans-serif"
            if has_fa
            else "'SFMono-Regular', Consolas, 'Liberation Mono', monospace"
        )
        rows_svg_parts.append(f"""
      <rect x="406" y="{row_y}" width="370" height="{row_h}" rx="8" fill="{bg}" stroke="#E1E7EE" stroke-width="1"/>
      <text x="762" y="{row_y + 26}" font-size="12" font-weight="700" fill="#475569" text-anchor="end" direction="rtl" unicode-bidi="embed" font-family="Tahoma, 'Segoe UI', Arial, sans-serif">{html.escape(lbl_fa)}</text>
      <text x="420" y="{row_y + 26}" font-size="12.5" font-weight="800" fill="{val_color}" text-anchor="start" direction="ltr" unicode-bidi="embed" font-family="{val_font}">{html.escape(val_str)}</text>""")
        row_y += row_h + row_gap
    rows_svg = "\n".join(rows_svg_parts)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 480" width="800" height="480" role="img" aria-label="{html.escape(title_fa)} — {html.escape(mpn)}">
  <defs>
    <clipPath id="blueprint-clip">
      <rect x="24" y="142" width="366" height="284" rx="10"/>
    </clipPath>
  </defs>

  <!-- Outer Card -->
  <rect x="1" y="1" width="798" height="478" rx="14" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="2"/>

  <!-- Top Header Bar -->
  <path d="M1 15 A14 14 0 0 1 15 1 L785 1 A14 14 0 0 1 799 15 L799 68 L1 68 Z" fill="#10243A"/>
  <rect x="24" y="16" width="110" height="36" rx="8" fill="{accent_color}"/>
  <text x="79" y="39" font-size="14" font-weight="800" fill="#FFFFFF" text-anchor="middle" font-family="'SFMono-Regular', Consolas, monospace">{html.escape(brand.upper())}</text>

  <rect x="144" y="16" width="248" height="36" rx="8" fill="#19344F" stroke="{accent_color}" stroke-width="1.2"/>
  <text x="268" y="39" font-size="13.5" font-weight="800" fill="#F8FAFC" text-anchor="middle" font-family="'SFMono-Regular', Consolas, monospace">{html.escape(mpn)}</text>

  <text x="776" y="32" font-size="13" font-weight="800" fill="#FFFFFF" text-anchor="end" direction="rtl" unicode-bidi="embed" font-family="Tahoma, 'Segoe UI', Arial, sans-serif">{html.escape(brand_fa)}</text>
  <text x="776" y="52" font-size="11" font-weight="600" fill="#94A3B8" text-anchor="end" direction="rtl" unicode-bidi="embed" font-family="Tahoma, 'Segoe UI', Arial, sans-serif">{html.escape(product.get('categoryTitleFa', 'تجهیزات پنوماتیک صنعتی'))}</text>

  <!-- Title Strip -->
  <rect x="2" y="68" width="796" height="58" fill="#F8FAFC"/>
  <line x1="2" y1="126" x2="798" y2="126" stroke="#E1E7EE" stroke-width="1.5"/>
  <text x="776" y="92" font-size="15.5" font-weight="800" fill="#10243A" text-anchor="end" direction="rtl" unicode-bidi="embed" font-family="Tahoma, 'Segoe UI', Arial, sans-serif">{html.escape(title_fa)}</text>
  <text x="24" y="114" font-size="11" font-weight="600" fill="#64748B" text-anchor="start" direction="ltr" unicode-bidi="embed" font-family="'SFMono-Regular', Consolas, monospace">{html.escape(title_en)}</text>

  <!-- Left Column: Blueprint Canvas -->
  <rect x="24" y="142" width="366" height="284" rx="10" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.5"/>
  <g clip-path="url(#blueprint-clip)">
    {grid_svg}
    {blueprint_svg}
  </g>
  <rect x="34" y="152" width="152" height="22" rx="5" fill="#10243A" opacity="0.9"/>
  <text x="110" y="167" font-size="9.5" font-weight="700" fill="#F8FAFC" text-anchor="middle" font-family="'SFMono-Regular', Consolas, monospace">ISO 1219 · {html.escape(stype.upper())}</text>

  <!-- Right Column: Verified Technical Specs -->
  {rows_svg}

  <!-- Footer -->
  <path d="M1 440 L799 440 L799 465 A14 14 0 0 1 785 479 L15 479 A14 14 0 0 1 1 465 Z" fill="#F1F5F9"/>
  <line x1="1" y1="440" x2="799" y2="440" stroke="#E1E7EE" stroke-width="1"/>
  <text x="24" y="464" font-size="10.5" font-weight="700" fill="#64748B" text-anchor="start" font-family="'SFMono-Regular', Consolas, monospace">JPCIRAN.COM · TECHNICAL SPECIFICATION DIAGRAM</text>
  <text x="776" y="464" font-size="11" font-weight="700" fill="#334155" text-anchor="end" direction="rtl" unicode-bidi="embed" font-family="Tahoma, 'Segoe UI', Arial, sans-serif">شرکت جلالی پنوماتیک (JPC) · داده‌های کاتالوگ مرجع</text>
</svg>
"""


def select_photoless_published_products(products: list, limit: int) -> list[dict]:
    candidates = []
    for p in products:
        if p.get("publicationStatus") != "published":
            continue
        slug = get_product_slug(p)
        media = p.get("media") or {}
        webp_exists = (OUTPUT_IMG_DIR / f"{slug}.webp").is_file()
        svg_exists = (OUTPUT_IMG_DIR / f"{slug}.svg").is_file()
        if media.get("hasProductPhoto") or media.get("imageUrl") or webp_exists or svg_exists:
            continue
        candidates.append(p)

    # Prioritize diverse flagship items across JPC / Festo / Norgren and across categories
    seen_cats_brands = set()
    diverse_first = []
    remaining = []
    # Put JPC proprietary items first, then other published items
    ordered = sorted(
        candidates,
        key=lambda x: (0 if x.get("manufacturerId") == "jpc" else 1, x.get("catalogRowId", 9999)),
    )
    for p in ordered:
        key = (p.get("manufacturerId"), p.get("category"))
        if key not in seen_cats_brands:
            seen_cats_brands.add(key)
            diverse_first.append(p)
        else:
            remaining.append(p)
    return (diverse_first + remaining)[:limit]


def generate_technical_svgs(products: list, limit: int = MAX_DAILY_SVGS) -> list[dict]:
    selected = select_photoless_published_products(products, limit)
    generated = []
    for p in selected:
        slug = get_product_slug(p)
        svg_path = OUTPUT_IMG_DIR / f"{slug}.svg"
        svg_content = build_technical_spec_svg(p)
        svg_path.write_text(svg_content, encoding="utf-8")

        rel_url = f"assets/images/products/{slug}.svg"
        alt_fa = build_product_alt_fa(p, is_photo=False)
        media = p.setdefault("media", {})
        media["hasProductPhoto"] = False
        media["imageUrl"] = rel_url
        media["imageAlt"] = alt_fa
        media["imageStatus"] = "technical_diagram_svg"

        generated.append({
            "slug": slug,
            "brand": p.get("brand"),
            "mpn": p.get("modelCode"),
            "output": rel_url,
            "bytes": svg_path.stat().st_size,
        })
        print(f"[visual-assets] SVG {slug} ({p.get('modelCode')}) -> {rel_url} ({svg_path.stat().st_size} bytes)")
    return generated


def main() -> int:
    parser = argparse.ArgumentParser(description="JPC Daily Visual Asset Optimization & SVG Technical Diagram Generator")
    parser.add_argument("--max-svgs", type=int, default=MAX_DAILY_SVGS, help="Maximum technical SVGs to generate per run")
    parser.add_argument("--dry-run", action="store_true", help="Inspect without writing changes")
    args = parser.parse_args()

    INBOX_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_IMG_DIR.mkdir(parents=True, exist_ok=True)

    catalog_doc = json.loads(CATALOG_JSON_PATH.read_text(encoding="utf-8"))
    products = catalog_doc["products"]

    if args.dry_run:
        inbox_files = [p.name for p in sorted(INBOX_DIR.iterdir()) if p.is_file() and p.suffix.lower() in ALLOWED_PHOTO_EXTS]
        svg_targets = [get_product_slug(p) for p in select_photoless_published_products(products, args.max_svgs)]
        print(f"[visual-assets] dry-run: inbox_photos={inbox_files}, next_svgs={svg_targets}")
        return 0

    photos_done = process_inbox_photos(products)
    svgs_done = generate_technical_svgs(products, limit=args.max_svgs)

    if photos_done or svgs_done:
        CATALOG_JSON_PATH.write_text(
            json.dumps(catalog_doc, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(
            f"[visual-assets] Updated {CATALOG_JSON_PATH.relative_to(ROOT_DIR)}: "
            f"{len(photos_done)} photo(s) processed, {len(svgs_done)} technical SVG(s) generated."
        )
    else:
        print("[visual-assets] No new inbox photos or photo-less published products found.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
