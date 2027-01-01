#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JPC Iran — Daily Visual Asset Optimization & Technical Diagram Generator
========================================================================
1. Ensures `inbox-photos/` and `assets/images/products/` exist.
2. Processes real shop photos dropped into `inbox-photos/` (.jpg, .jpeg, .png, .webp):
   - Matches filename against SKUs/MPNs in `data/catalog-500.json`.
   - Resizes (max width 900px, no upscaling) and compresses cleanly to WebP in
     `assets/images/products/<slug>.webp`.
   - Updates `media` (`hasProductPhoto=True`, `imageUrl`, Persian `imageAlt`, `imageStatus`)
     and removes the processed raw file from `inbox-photos/`.
3. Generates clean, self-contained technical specification diagram SVGs (max 5/day)
   for published `/product/<slug>/` items that currently lack a photo or visual:
   - Uses strictly verified specs from `data/catalog-500.json` (Brand, MPN, Persian title,
     bore/stroke or port thread, pressure range, coil voltage, flow rate).
   - Writes `assets/images/products/<slug>.svg` and updates `media` in `data/catalog-500.json`.
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape as xml_esc

from PIL import Image, ImageOps

ROOT_DIR = Path(__file__).resolve().parent.parent
CATALOG_PATH = ROOT_DIR / "data" / "catalog-500.json"
INBOX_DIR = ROOT_DIR / "inbox-photos"
OUTPUT_IMG_DIR = ROOT_DIR / "assets" / "images" / "products"

SUPPORTED_PHOTO_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_PHOTO_WIDTH = 900
DEFAULT_MAX_SVGS_PER_DAY = 5


def get_product_slug(prod: dict) -> str:
    raw = str((prod.get("seo") or {}).get("urlSlug") or "").strip("/")
    if raw.startswith("product/"):
        return raw[len("product/"):].strip("/")
    return raw or str(prod["id"])


def _norm_key(val: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(val or "").lower())


def match_product_by_filename(stem: str, products: list) -> dict | None:
    """Match an inbox image filename stem against SKUs/MPNs/slugs in catalog-500.json."""
    target_raw = stem.strip().lower()
    target_norm = _norm_key(stem)
    if not target_norm:
        return None

    # 1. Exact case-insensitive match on modelCode, sku, articleNumber, slug, or id
    for p in products:
        slug = get_product_slug(p).lower()
        candidates = [
            str(p.get("modelCode") or "").lower(),
            str(p.get("sku") or "").lower(),
            str(p.get("articleNumber") or "").lower(),
            str(p.get("id") or "").lower(),
            slug,
        ]
        if target_raw in candidates:
            return p

    # 2. Normalized alphanumeric match on modelCode / sku / articleNumber / slug
    norm_matches = []
    for p in products:
        slug = get_product_slug(p)
        keys = {
            _norm_key(p.get("modelCode") or ""),
            _norm_key(p.get("sku") or ""),
            _norm_key(p.get("articleNumber") or ""),
            _norm_key(slug),
            _norm_key(p.get("id") or ""),
        }
        keys.discard("")
        if target_norm in keys:
            norm_matches.append(p)
    if len(norm_matches) == 1:
        return norm_matches[0]
    if len(norm_matches) > 1:
        # Prefer published item or JPC item if ambiguous
        pub = [p for p in norm_matches if p.get("publicationStatus") == "published"]
        return pub[0] if pub else norm_matches[0]

    # 3. Check aliases (unique match only)
    alias_matches = []
    for p in products:
        for al in p.get("aliases") or []:
            if _norm_key(al) == target_norm:
                alias_matches.append(p)
                break
    if len(alias_matches) == 1:
        return alias_matches[0]

    return None


def process_inbox_photos(products: list) -> list:
    """Process any real shop photos placed in inbox-photos/ into optimized WebP files."""
    processed = []
    if not INBOX_DIR.exists():
        return processed

    files = sorted(
        p for p in INBOX_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in SUPPORTED_PHOTO_EXTS
    )
    for photo_path in files:
        prod = match_product_by_filename(photo_path.stem, products)
        if not prod:
            print(f"[visual-assets] SKIP inbox photo (no catalog SKU match): {photo_path.name}")
            continue

        slug = get_product_slug(prod)
        out_rel = f"assets/images/products/{slug}.webp"
        out_abs = ROOT_DIR / out_rel

        with Image.open(photo_path) as img:
            img = ImageOps.exif_transpose(img)
            if img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGB")
            w, h = img.size
            if w > MAX_PHOTO_WIDTH:
                new_h = max(1, round(h * (MAX_PHOTO_WIDTH / float(w))))
                img = img.resize((MAX_PHOTO_WIDTH, new_h), Image.Resampling.LANCZOS)
            img.save(out_abs, format="WEBP", quality=82, method=6)

        alt_fa = f"تصویر واقعی {prod['titleFa']} — کد فنی {prod['modelCode']}"
        prod["media"] = {
            "hasProductPhoto": True,
            "imageUrl": out_rel,
            "imageAlt": alt_fa,
            "fallbackSchematicType": prod.get("schematicType", "cylinder-iso"),
            "imageStatus": "verified_local_asset",
        }
        photo_path.unlink()
        processed.append({
            "source": photo_path.name,
            "sku": prod["sku"],
            "slug": slug,
            "output": out_rel,
            "sizeBytes": out_abs.stat().st_size,
        })
        print(f"[visual-assets] Processed photo {photo_path.name} -> {out_rel} ({out_abs.stat().st_size} bytes)")

    return processed


def _short_port(port_str: str) -> str:
    if not port_str:
        return "مطابق دیتاشیت"
    s = str(port_str).strip()
    # Extract clean thread size like G1/4, G3/8, G1/8, G1/2, M5 when followed by parenthetical notes
    m = re.match(r"^([GR]\d/\d|M\d+)", s)
    if m and "(" in s:
        return m.group(1)
    return s if len(s) <= 28 else s[:27].rstrip() + "…"


def _short_voltage(volt_str: str) -> str:
    if not volt_str:
        return "—"
    s = str(volt_str).strip()
    if "(" in s:
        base = s.split("(")[0].strip()
        if base:
            return base
    return s if len(s) <= 28 else s[:27].rstrip() + "…"


def _render_schematic_panel(prod: dict) -> str:
    """Render a crisp, high-detail ISO 1219 / mechanical schematic inside x=24..354, y=88..374."""
    stype = prod.get("schematicType") or "cylinder-iso"
    ta = prod.get("technicalAttributes") or {}
    port_short = xml_esc(_short_port(ta.get("portSize") or prod.get("portSize") or ""))
    bore = ta.get("boreMm")
    stroke = ta.get("strokeMm")
    rod = ta.get("rodDiameterMm")
    flow = ta.get("flowRateLMin")

    if stype == "valve-5-2":
        return f"""
    <!-- ISO 1219 5/2 Single Solenoid Schematic -->
    <text x="188" y="122" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="11" font-weight="700" fill="#087F8C">ISO 1219 · 5/2 SINGLE SOLENOID</text>
    <text x="160" y="150" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="11" font-weight="700" fill="#10243A">4(A)</text>
    <text x="208" y="150" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="11" font-weight="700" fill="#10243A">2(B)</text>
    <line x1="160" y1="156" x2="160" y2="174" stroke="#10243A" stroke-width="2"/>
    <line x1="208" y1="156" x2="208" y2="174" stroke="#10243A" stroke-width="2"/>
    <rect x="66" y="196" width="44" height="36" rx="3" fill="#FFF7ED" stroke="#F28C28" stroke-width="2.2"/>
    <line x1="74" y1="226" x2="102" y2="202" stroke="#F28C28" stroke-width="2"/>
    <rect x="110" y="206" width="14" height="16" fill="#F28C28" fill-opacity="0.18" stroke="#F28C28" stroke-width="1.6"/>
    <rect x="124" y="174" width="76" height="80" rx="3" fill="#FFFFFF" stroke="#10243A" stroke-width="2.2"/>
    <rect x="200" y="174" width="76" height="80" rx="3" fill="#FFFFFF" stroke="#10243A" stroke-width="2.2"/>
    <line x1="146" y1="254" x2="160" y2="174" stroke="#087F8C" stroke-width="2.2"/>
    <polygon points="160,174 153,184 162,186" fill="#087F8C"/>
    <line x1="184" y1="174" x2="184" y2="254" stroke="#10243A" stroke-width="2"/>
    <polygon points="184,254 179,243 189,243" fill="#10243A"/>
    <line x1="238" y1="254" x2="220" y2="174" stroke="#F28C28" stroke-width="2.2"/>
    <polygon points="220,174 218,186 227,183" fill="#F28C28"/>
    <line x1="254" y1="174" x2="254" y2="254" stroke="#10243A" stroke-width="2"/>
    <polygon points="254,254 249,243 259,243" fill="#10243A"/>
    <polyline points="276,214 284,202 292,226 300,202 308,226 316,214" fill="none" stroke="#10243A" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
    <line x1="146" y1="254" x2="146" y2="274" stroke="#10243A" stroke-width="2"/>
    <line x1="184" y1="254" x2="184" y2="274" stroke="#10243A" stroke-width="2"/>
    <line x1="238" y1="254" x2="238" y2="274" stroke="#10243A" stroke-width="2"/>
    <line x1="254" y1="254" x2="254" y2="274" stroke="#10243A" stroke-width="2"/>
    <polygon points="146,282 141,274 151,274" fill="#64748B"/>
    <circle cx="184" cy="278" r="4" fill="#087F8C"/>
    <polygon points="254,282 249,274 259,274" fill="#64748B"/>
    <text x="146" y="298" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="10.5" font-weight="700" fill="#475569">5(S)</text>
    <text x="184" y="298" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="11" font-weight="800" fill="#087F8C">1(P)</text>
    <text x="246" y="298" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="10.5" font-weight="700" fill="#475569">3(R)</text>
    <rect x="88" y="320" width="200" height="30" rx="15" fill="#E6F4F6" stroke="#087F8C" stroke-width="1.2"/>
    <text x="188" y="339" text-anchor="middle" font-family="Tahoma, Arial, sans-serif" font-size="12" font-weight="700" fill="#10243A">PORT: {port_short}</text>
"""

    if stype == "valve-5-2-double":
        return f"""
    <!-- ISO 1219 5/2 Double Solenoid Bistable Schematic -->
    <text x="188" y="122" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="11" font-weight="700" fill="#087F8C">ISO 1219 · 5/2 DOUBLE SOLENOID</text>
    <text x="160" y="150" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="11" font-weight="700" fill="#10243A">4(A)</text>
    <text x="216" y="150" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="11" font-weight="700" fill="#10243A">2(B)</text>
    <line x1="160" y1="156" x2="160" y2="174" stroke="#10243A" stroke-width="2"/>
    <line x1="216" y1="156" x2="216" y2="174" stroke="#10243A" stroke-width="2"/>
    <rect x="62" y="196" width="42" height="36" rx="3" fill="#FFF7ED" stroke="#F28C28" stroke-width="2.2"/>
    <line x1="70" y1="226" x2="96" y2="202" stroke="#F28C28" stroke-width="2"/>
    <rect x="104" y="206" width="12" height="16" fill="#F28C28" fill-opacity="0.18" stroke="#F28C28" stroke-width="1.6"/>
    <rect x="272" y="196" width="42" height="36" rx="3" fill="#FFF7ED" stroke="#F28C28" stroke-width="2.2"/>
    <line x1="280" y1="226" x2="306" y2="202" stroke="#F28C28" stroke-width="2"/>
    <rect x="260" y="206" width="12" height="16" fill="#F28C28" fill-opacity="0.18" stroke="#F28C28" stroke-width="1.6"/>
    <rect x="116" y="174" width="72" height="80" rx="3" fill="#FFFFFF" stroke="#10243A" stroke-width="2.2"/>
    <rect x="188" y="174" width="72" height="80" rx="3" fill="#FFFFFF" stroke="#10243A" stroke-width="2.2"/>
    <line x1="138" y1="254" x2="152" y2="174" stroke="#087F8C" stroke-width="2.2"/>
    <polygon points="152,174 146,184 155,186" fill="#087F8C"/>
    <line x1="172" y1="174" x2="172" y2="254" stroke="#10243A" stroke-width="2"/>
    <polygon points="172,254 167,243 177,243" fill="#10243A"/>
    <line x1="228" y1="254" x2="212" y2="174" stroke="#F28C28" stroke-width="2.2"/>
    <polygon points="212,174 209,186 218,183" fill="#F28C28"/>
    <line x1="244" y1="174" x2="244" y2="254" stroke="#10243A" stroke-width="2"/>
    <polygon points="244,254 239,243 249,243" fill="#10243A"/>
    <line x1="138" y1="254" x2="138" y2="274" stroke="#10243A" stroke-width="2"/>
    <line x1="188" y1="254" x2="188" y2="274" stroke="#10243A" stroke-width="2"/>
    <line x1="244" y1="254" x2="244" y2="274" stroke="#10243A" stroke-width="2"/>
    <polygon points="138,282 133,274 143,274" fill="#64748B"/>
    <circle cx="188" cy="278" r="4" fill="#087F8C"/>
    <polygon points="244,282 239,274 249,274" fill="#64748B"/>
    <text x="138" y="298" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="10.5" font-weight="700" fill="#475569">5(S)</text>
    <text x="188" y="298" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="11" font-weight="800" fill="#087F8C">1(P)</text>
    <text x="244" y="298" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="10.5" font-weight="700" fill="#475569">3(R)</text>
    <rect x="88" y="320" width="200" height="30" rx="15" fill="#E6F4F6" stroke="#087F8C" stroke-width="1.2"/>
    <text x="188" y="339" text-anchor="middle" font-family="Tahoma, Arial, sans-serif" font-size="12" font-weight="700" fill="#10243A">PORT: {port_short}</text>
"""

    if stype == "valve-5-3":
        return f"""
    <!-- ISO 1219 5/3 Closed Center Schematic -->
    <text x="188" y="122" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="11" font-weight="700" fill="#087F8C">ISO 1219 · 5/3 CLOSED CENTER</text>
    <text x="166" y="150" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="11" font-weight="700" fill="#10243A">4(A)</text>
    <text x="210" y="150" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="11" font-weight="700" fill="#10243A">2(B)</text>
    <line x1="172" y1="156" x2="172" y2="174" stroke="#10243A" stroke-width="2"/>
    <line x1="204" y1="156" x2="204" y2="174" stroke="#10243A" stroke-width="2"/>
    <rect x="52" y="198" width="32" height="32" rx="3" fill="#FFF7ED" stroke="#F28C28" stroke-width="2"/>
    <line x1="58" y1="224" x2="78" y2="204" stroke="#F28C28" stroke-width="1.8"/>
    <polyline points="84,214 89,205 94,223 99,205 104,214" fill="none" stroke="#10243A" stroke-width="1.8"/>
    <polyline points="272,214 277,205 282,223 287,205 292,214" fill="none" stroke="#10243A" stroke-width="1.8"/>
    <rect x="292" y="198" width="32" height="32" rx="3" fill="#FFF7ED" stroke="#F28C28" stroke-width="2"/>
    <line x1="298" y1="224" x2="318" y2="204" stroke="#F28C28" stroke-width="1.8"/>
    <rect x="104" y="174" width="56" height="80" rx="2" fill="#FFFFFF" stroke="#10243A" stroke-width="2.2"/>
    <rect x="160" y="174" width="56" height="80" rx="2" fill="#F8FAFC" stroke="#087F8C" stroke-width="2.4"/>
    <rect x="216" y="174" width="56" height="80" rx="2" fill="#FFFFFF" stroke="#10243A" stroke-width="2.2"/>
    <line x1="120" y1="254" x2="120" y2="174" stroke="#087F8C" stroke-width="2"/>
    <polygon points="120,174 116,184 124,184" fill="#087F8C"/>
    <line x1="144" y1="174" x2="144" y2="254" stroke="#10243A" stroke-width="2"/>
    <polygon points="144,254 140,244 148,244" fill="#10243A"/>
    <line x1="172" y1="174" x2="172" y2="194" stroke="#F28C28" stroke-width="2"/><line x1="166" y1="194" x2="178" y2="194" stroke="#F28C28" stroke-width="2.4"/>
    <line x1="204" y1="174" x2="204" y2="194" stroke="#F28C28" stroke-width="2"/><line x1="198" y1="194" x2="210" y2="194" stroke="#F28C28" stroke-width="2.4"/>
    <line x1="172" y1="254" x2="172" y2="234" stroke="#10243A" stroke-width="2"/><line x1="166" y1="234" x2="178" y2="234" stroke="#10243A" stroke-width="2.4"/>
    <line x1="188" y1="254" x2="188" y2="234" stroke="#087F8C" stroke-width="2"/><line x1="182" y1="234" x2="194" y2="234" stroke="#087F8C" stroke-width="2.4"/>
    <line x1="204" y1="254" x2="204" y2="234" stroke="#10243A" stroke-width="2"/><line x1="198" y1="234" x2="210" y2="234" stroke="#10243A" stroke-width="2.4"/>
    <line x1="232" y1="254" x2="256" y2="174" stroke="#F28C28" stroke-width="2"/>
    <line x1="256" y1="254" x2="232" y2="174" stroke="#10243A" stroke-width="2"/>
    <!-- Well-spaced bottom port labels -->
    <line x1="172" y1="254" x2="172" y2="266" stroke="#10243A" stroke-width="1.8"/>
    <line x1="188" y1="254" x2="188" y2="266" stroke="#087F8C" stroke-width="1.8"/>
    <line x1="204" y1="254" x2="204" y2="266" stroke="#10243A" stroke-width="1.8"/>
    <text x="150" y="284" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="10.5" font-weight="700" fill="#475569">5(S)</text>
    <text x="188" y="284" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="11" font-weight="800" fill="#087F8C">1(P)</text>
    <text x="226" y="284" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="10.5" font-weight="700" fill="#475569">3(R)</text>
    <rect x="88" y="320" width="200" height="30" rx="15" fill="#E6F4F6" stroke="#087F8C" stroke-width="1.2"/>
    <text x="188" y="339" text-anchor="middle" font-family="Tahoma, Arial, sans-serif" font-size="12" font-weight="700" fill="#10243A">PORT: {port_short}</text>
"""

    if stype == "valve-3-2":
        return f"""
    <!-- ISO 1219 3/2 Normally Closed Schematic -->
    <text x="188" y="122" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="11" font-weight="700" fill="#087F8C">ISO 1219 · 3/2 NORMALLY CLOSED</text>
    <text x="160" y="150" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="11" font-weight="700" fill="#10243A">2(A)</text>
    <line x1="160" y1="156" x2="160" y2="174" stroke="#10243A" stroke-width="2"/>
    <rect x="66" y="196" width="44" height="36" rx="3" fill="#FFF7ED" stroke="#F28C28" stroke-width="2.2"/>
    <line x1="74" y1="226" x2="102" y2="202" stroke="#F28C28" stroke-width="2"/>
    <rect x="110" y="206" width="14" height="16" fill="#F28C28" fill-opacity="0.18" stroke="#F28C28" stroke-width="1.6"/>
    <rect x="124" y="174" width="76" height="80" rx="3" fill="#FFFFFF" stroke="#10243A" stroke-width="2.2"/>
    <rect x="200" y="174" width="76" height="80" rx="3" fill="#FFFFFF" stroke="#10243A" stroke-width="2.2"/>
    <line x1="160" y1="254" x2="160" y2="174" stroke="#087F8C" stroke-width="2.2"/>
    <polygon points="160,174 155,185 165,185" fill="#087F8C"/>
    <line x1="184" y1="254" x2="184" y2="232" stroke="#10243A" stroke-width="2"/>
    <line x1="176" y1="232" x2="192" y2="232" stroke="#10243A" stroke-width="2.4"/>
    <line x1="224" y1="254" x2="224" y2="232" stroke="#087F8C" stroke-width="2"/>
    <line x1="216" y1="232" x2="232" y2="232" stroke="#087F8C" stroke-width="2.4"/>
    <line x1="238" y1="174" x2="254" y2="254" stroke="#F28C28" stroke-width="2.2"/>
    <polygon points="254,254 247,244 257,242" fill="#F28C28"/>
    <polyline points="276,214 284,202 292,226 300,202 308,226 316,214" fill="none" stroke="#10243A" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
    <line x1="160" y1="254" x2="160" y2="274" stroke="#10243A" stroke-width="2"/>
    <line x1="254" y1="254" x2="254" y2="274" stroke="#10243A" stroke-width="2"/>
    <circle cx="160" cy="278" r="4" fill="#087F8C"/>
    <polygon points="254,282 249,274 259,274" fill="#64748B"/>
    <text x="160" y="298" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="11" font-weight="800" fill="#087F8C">1(P)</text>
    <text x="254" y="298" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="10.5" font-weight="700" fill="#475569">3(R)</text>
    <rect x="88" y="320" width="200" height="30" rx="15" fill="#E6F4F6" stroke="#087F8C" stroke-width="1.2"/>
    <text x="188" y="339" text-anchor="middle" font-family="Tahoma, Arial, sans-serif" font-size="12" font-weight="700" fill="#10243A">PORT: {port_short}</text>
"""

    if stype in ("cylinder-iso", "cylinder-tierod", "cylinder-compact", "cylinder-mini"):
        bore_txt = f"Ø{bore} mm" if bore else "ISO"
        stroke_txt = f"STROKE {stroke} mm" if stroke else "DOUBLE ACTING"
        rod_txt = f"ROD Ø{rod} mm" if rod else "CHROME ROD"
        std_label = "ISO 15552 DOUBLE-ACTING" if stype == "cylinder-iso" else "PNEUMATIC ACTUATOR"
        return f"""
    <!-- ISO 15552 / Pneumatic Cylinder Mechanical Schematic -->
    <text x="188" y="122" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="11" font-weight="700" fill="#087F8C">{std_label}</text>
    <line x1="78" y1="176" x2="78" y2="262" stroke="#F28C28" stroke-width="1.6"/>
    <line x1="72" y1="176" x2="90" y2="176" stroke="#F28C28" stroke-width="1.2"/>
    <line x1="72" y1="262" x2="90" y2="262" stroke="#F28C28" stroke-width="1.2"/>
    <text x="72" y="223" text-anchor="end" font-family="ui-monospace, Consolas, monospace" font-size="10.5" font-weight="800" fill="#F28C28">{xml_esc(bore_txt)}</text>
    <rect x="92" y="176" width="150" height="86" rx="4" fill="#FFFFFF" stroke="#10243A" stroke-width="2.4"/>
    <rect x="92" y="176" width="16" height="86" rx="2" fill="#E2E8F0" stroke="#10243A" stroke-width="1.8"/>
    <rect x="226" y="176" width="16" height="86" rx="2" fill="#E2E8F0" stroke="#10243A" stroke-width="1.8"/>
    <line x1="92" y1="186" x2="242" y2="186" stroke="#94A3B8" stroke-width="1.2" stroke-dasharray="4 3"/>
    <line x1="92" y1="252" x2="242" y2="252" stroke="#94A3B8" stroke-width="1.2" stroke-dasharray="4 3"/>
    <rect x="148" y="182" width="18" height="74" rx="2" fill="#F28C28" fill-opacity="0.22" stroke="#F28C28" stroke-width="2.4"/>
    <line x1="157" y1="182" x2="157" y2="256" stroke="#F28C28" stroke-width="2"/>
    <rect x="166" y="211" width="136" height="16" rx="2" fill="#CBD5E1" stroke="#10243A" stroke-width="2"/>
    <rect x="296" y="206" width="14" height="26" rx="2" fill="#F28C28" stroke="#10243A" stroke-width="1.8"/>
    <line x1="118" y1="162" x2="118" y2="176" stroke="#087F8C" stroke-width="2.2"/>
    <circle cx="118" cy="160" r="3.5" fill="#087F8C"/>
    <line x1="216" y1="162" x2="216" y2="176" stroke="#087F8C" stroke-width="2.2"/>
    <circle cx="216" cy="160" r="3.5" fill="#087F8C"/>
    <text x="167" y="156" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="10.5" font-weight="800" fill="#087F8C">PORTS: {port_short}</text>
    <line x1="157" y1="286" x2="303" y2="286" stroke="#10243A" stroke-width="1.6"/>
    <polygon points="157,286 165,282 165,290" fill="#10243A"/>
    <polygon points="303,286 295,282 295,290" fill="#10243A"/>
    <text x="230" y="303" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="10.5" font-weight="800" fill="#10243A">{xml_esc(stroke_txt)}</text>
    <rect x="78" y="320" width="220" height="30" rx="15" fill="#E6F4F6" stroke="#087F8C" stroke-width="1.2"/>
    <text x="188" y="339" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="11.5" font-weight="700" fill="#10243A">{xml_esc(rod_txt)} · {port_short}</text>
"""

    if stype == "frl-unit":
        flow_txt = f"{flow} L/min" if flow else "HIGH FLOW"
        return f"""
    <!-- ISO 1219 FRL Air Preparation Schematic -->
    <text x="188" y="122" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="11" font-weight="700" fill="#087F8C">ISO 1219 · FRL AIR SERVICE UNIT</text>
    <line x1="48" y1="216" x2="78" y2="216" stroke="#10243A" stroke-width="2.4"/>
    <polygon points="68,216 60,211 60,221" fill="#087F8C"/>
    <text x="58" y="204" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="10" font-weight="700" fill="#087F8C">IN</text>
    <polygon points="108,180 138,216 108,252 78,216" fill="#FFFFFF" stroke="#10243A" stroke-width="2.2"/>
    <line x1="88" y1="216" x2="128" y2="216" stroke="#087F8C" stroke-width="2" stroke-dasharray="4 3"/>
    <polyline points="102,240 108,247 114,240" fill="none" stroke="#F28C28" stroke-width="2"/>
    <text x="108" y="272" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="10" font-weight="700" fill="#475569">FILTER</text>
    <line x1="138" y1="216" x2="158" y2="216" stroke="#10243A" stroke-width="2.4"/>
    <polygon points="188,180 218,216 188,252 158,216" fill="#FFFFFF" stroke="#10243A" stroke-width="2.2"/>
    <circle cx="188" cy="156" r="14" fill="#FFF7ED" stroke="#F28C28" stroke-width="2"/>
    <line x1="188" y1="156" x2="196" y2="148" stroke="#F28C28" stroke-width="2" stroke-linecap="round"/>
    <line x1="188" y1="170" x2="188" y2="180" stroke="#10243A" stroke-width="1.8"/>
    <line x1="170" y1="216" x2="206" y2="216" stroke="#10243A" stroke-width="2"/>
    <polygon points="206,216 198,211 198,221" fill="#10243A"/>
    <text x="188" y="272" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="10" font-weight="700" fill="#475569">REG</text>
    <line x1="218" y1="216" x2="238" y2="216" stroke="#10243A" stroke-width="2.4"/>
    <polygon points="268,180 298,216 268,252 238,216" fill="#FFFFFF" stroke="#10243A" stroke-width="2.2"/>
    <line x1="268" y1="192" x2="268" y2="214" stroke="#F28C28" stroke-width="2.2"/>
    <circle cx="268" cy="224" r="4.5" fill="#F28C28"/>
    <text x="268" y="272" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="10" font-weight="700" fill="#475569">LUB</text>
    <line x1="298" y1="216" x2="328" y2="216" stroke="#10243A" stroke-width="2.4"/>
    <polygon points="328,216 320,211 320,221" fill="#087F8C"/>
    <text x="318" y="204" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="10" font-weight="700" fill="#087F8C">OUT</text>
    <rect x="68" y="320" width="240" height="30" rx="15" fill="#E6F4F6" stroke="#087F8C" stroke-width="1.2"/>
    <text x="188" y="339" text-anchor="middle" font-family="Tahoma, Arial, sans-serif" font-size="11.5" font-weight="700" fill="#10243A">{port_short} · {xml_esc(flow_txt)}</text>
"""

    return f"""
    <text x="188" y="122" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="11" font-weight="700" fill="#087F8C">ISO 1219 · PNEUMATIC COMPONENT</text>
    <rect x="108" y="178" width="160" height="72" rx="8" fill="#FFFFFF" stroke="#10243A" stroke-width="2.4"/>
    <line x1="70" y1="214" x2="108" y2="214" stroke="#087F8C" stroke-width="2.4"/>
    <line x1="268" y1="214" x2="306" y2="214" stroke="#087F8C" stroke-width="2.4"/>
    <path d="M140 198 Q188 218 236 198" fill="none" stroke="#F28C28" stroke-width="2.2"/>
    <path d="M140 230 Q188 210 236 230" fill="none" stroke="#10243A" stroke-width="2.2"/>
    <rect x="70" y="320" width="236" height="30" rx="15" fill="#E6F4F6" stroke="#087F8C" stroke-width="1.2"/>
    <text x="188" y="339" text-anchor="middle" font-family="Tahoma, Arial, sans-serif" font-size="11.5" font-weight="700" fill="#10243A">PORT: {port_short}</text>
"""


def _format_standards(standards: list, fallback: str, max_len: int = 36) -> str:
    if standards:
        joined = " · ".join(str(s).strip() for s in standards[:2] if str(s).strip())
        if len(joined) <= max_len:
            return joined
        first = str(standards[0]).strip()
        if len(first) <= max_len:
            return first
        return first[: max_len - 1].rstrip() + "…"
    fb = str(fallback).strip()
    return fb if len(fb) <= max_len else fb[: max_len - 1].rstrip() + "…"


def _build_spec_rows(prod: dict) -> list[tuple[str, str]]:
    """Build strictly verified 4-row technical spec summary from catalog-500.json."""
    ta = prod.get("technicalAttributes") or {}
    port_raw = ta.get("portSize") or prod.get("portSize") or ""
    port = str(port_raw).strip()
    if len(port) > 32:
        port = _short_port(port)
    press = str(ta.get("pressureRange") or prod.get("pressureRange") or "مطابق دیتاشیت").strip()
    bore = ta.get("boreMm")
    stroke = ta.get("strokeMm")
    rod = ta.get("rodDiameterMm")
    vfunc = ta.get("valveFunction")
    volt = ta.get("coilVoltage")
    flow = ta.get("flowRateLMin")
    tube = ta.get("tubeOdMm")
    cush = ta.get("cushioning")
    standards = ta.get("standards") or prod.get("standards") or []

    rows = []
    if bore is not None and stroke is not None:
        rod_str = f" (Rod Ø{rod}mm)" if rod else ""
        rows.append(("BORE × STROKE", f"Ø{bore} × {stroke} mm{rod_str}"))
        rows.append(("PORT THREAD", port))
        rows.append(("PRESSURE", press))
        rows.append(("STANDARD", _format_standards(standards, cush or "Double-Acting")))
    elif vfunc:
        func_short = vfunc.split("(")[0].strip() if "(" in vfunc else vfunc
        rows.append(("VALVE TYPE", func_short[:34]))
        rows.append(("PORT THREAD", port))
        rows.append(("COIL VOLTAGE", _short_voltage(volt)))
        flow_str = f" · {flow} L/min" if flow else ""
        rows.append(("PRESSURE / FLOW", f"{press}{flow_str}"[:36]))
    elif tube:
        rows.append(("TUBE OD", f"{tube} mm"))
        rows.append(("PORT THREAD", port))
        rows.append(("PRESSURE", press))
        rows.append(("SERIES / STD", _format_standards(standards, prod.get("family", ""))))
    else:
        rows.append(("SERIES", str(prod.get("family") or "JPC")[:34]))
        rows.append(("PORT THREAD", port))
        rows.append(("PRESSURE", press))
        if flow:
            rows.append(("FLOW / SPEC", f"{flow} L/min"))
        else:
            rows.append(("SPECIFICATION", _format_standards(standards, prod.get("subCategory") or "Industrial")))
    return rows[:4]


def render_technical_spec_svg(prod: dict) -> str:
    brand = str(prod.get("brandDisplay") or prod.get("brand") or "JPC").strip()
    mpn = str(prod.get("modelCode") or prod.get("sku") or "").strip()
    family = str(prod.get("family") or "").strip()
    title_fa = str(prod.get("titleFa") or "").strip()
    title_en = str(prod.get("titleEn") or "").strip()
    if len(title_en) > 58:
        title_en = title_en[:57].rstrip() + "…"

    schematic_svg = _render_schematic_panel(prod)
    spec_rows = _build_spec_rows(prod)

    cards_svg = []
    for idx, (label, val) in enumerate(spec_rows):
        y = 170 + idx * 52
        cards_svg.append(
            f"""    <rect x="372" y="{y}" width="398" height="44" rx="8" fill="#FFFFFF" stroke="#E1E7EE" stroke-width="1.4"/>
    <rect x="372" y="{y}" width="5" height="44" rx="2" fill="#087F8C"/>
    <text x="388" y="{y + 16}" font-family="ui-monospace, Consolas, monospace" font-size="9.5" font-weight="700" fill="#64748B">{xml_esc(label)}</text>
    <text x="388" y="{y + 34}" font-family="Tahoma, Arial, sans-serif" font-size="13" font-weight="800" fill="#10243A">{xml_esc(val)}</text>"""
        )
    cards_block = "\n".join(cards_svg)

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 480" width="800" height="480" role="img" aria-label="{xml_esc(title_fa)} - {xml_esc(mpn)}">
  <defs>
    <pattern id="techGrid" width="20" height="20" patternUnits="userSpaceOnUse">
      <path d="M 20 0 L 0 0 0 20" fill="none" stroke="#E2E8F0" stroke-width="0.7"/>
    </pattern>
  </defs>

  <!-- Card Background & Engineering Grid -->
  <rect x="1" y="1" width="798" height="478" rx="16" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="2"/>
  <rect x="12" y="76" width="776" height="390" rx="10" fill="url(#techGrid)" opacity="0.55"/>

  <!-- Top Industrial Navy Header -->
  <path d="M 1 17 Q 1 1 17 1 L 783 1 Q 799 1 799 17 L 799 70 L 1 70 Z" fill="#10243A"/>
  <rect x="20" y="17" width="54" height="36" rx="8" fill="#F28C28"/>
  <text x="47" y="41" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="17" font-weight="900" fill="#10243A">JPC</text>
  <text x="86" y="32" font-family="ui-monospace, Consolas, monospace" font-size="11" font-weight="800" fill="#94A3B8" letter-spacing="0.8">TECHNICAL SPECIFICATION DIAGRAM</text>
  <text x="86" y="51" font-family="ui-monospace, Consolas, monospace" font-size="15" font-weight="800" fill="#FFFFFF">{xml_esc(brand.upper())} · {xml_esc(mpn)}</text>

  <!-- Right Header Badge -->
  <rect x="646" y="19" width="132" height="32" rx="16" fill="#19344F" stroke="#087F8C" stroke-width="1.4"/>
  <text x="712" y="39" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="11.5" font-weight="700" fill="#38BDF8">SERIES {xml_esc(family)}</text>

  <!-- Left Panel: ISO Schematic / Mechanical Diagram -->
  <rect x="24" y="88" width="330" height="286" rx="12" fill="#FFFFFF" stroke="#E1E7EE" stroke-width="1.6"/>
  {schematic_svg}

  <!-- Right Panel: Verified Spec Sheet -->
  <rect x="372" y="88" width="398" height="68" rx="10" fill="#10243A"/>
  <text x="388" y="110" font-family="ui-monospace, Consolas, monospace" font-size="10" font-weight="700" fill="#F28C28">VERIFIED MPN · BRAND: {xml_esc(brand)}</text>
  <text x="388" y="138" font-family="ui-monospace, Consolas, monospace" font-size="18" font-weight="800" fill="#FFFFFF">{xml_esc(mpn)}</text>

{cards_block}

  <!-- Bottom Persian Title & Engineering Footer -->
  <rect x="24" y="388" width="746" height="72" rx="10" fill="#FFFFFF" stroke="#E1E7EE" stroke-width="1.5"/>
  <text x="752" y="416" text-anchor="start" direction="rtl" unicode-bidi="plaintext" font-family="Tahoma, Arial, sans-serif" font-size="15" font-weight="700" fill="#10243A">{xml_esc(title_fa)}</text>
  <text x="42" y="444" font-family="ui-monospace, Consolas, monospace" font-size="11" font-weight="600" fill="#64748B">{xml_esc(title_en)}</text>
  <text x="752" y="444" text-anchor="end" font-family="ui-monospace, Consolas, monospace" font-size="11" font-weight="700" fill="#087F8C">jpciran.com · 021-33110796</text>
</svg>
"""


def generate_technical_svgs(products: list, max_svgs: int = DEFAULT_MAX_SVGS_PER_DAY) -> list:
    """Generate up to max_svgs technical spec SVGs for published photo-less products."""
    generated = []
    candidates = []
    for p in products:
        if p.get("publicationStatus") != "published":
            continue
        media = p.get("media") or {}
        if media.get("hasProductPhoto"):
            continue
        existing_url = media.get("imageUrl")
        if existing_url and (ROOT_DIR / existing_url).is_file():
            continue
        candidates.append(p)

    # Prioritize JPC proprietary products first, preserving catalog order otherwise
    candidates.sort(key=lambda p: (0 if p.get("brand") == "JPC" else 1))

    for prod in candidates[:max_svgs]:
        slug = get_product_slug(prod)
        out_rel = f"assets/images/products/{slug}.svg"
        out_abs = ROOT_DIR / out_rel
        svg_text = render_technical_spec_svg(prod)
        out_abs.write_text(svg_text, encoding="utf-8")

        prod["media"] = {
            "hasProductPhoto": False,
            "imageUrl": out_rel,
            "imageAlt": f"کارت مشخصات فنی و شماتیک {prod['titleFa']} — کد فنی {prod['modelCode']}",
            "fallbackSchematicType": prod.get("schematicType", "cylinder-iso"),
            "imageStatus": "technical_spec_svg",
        }
        generated.append({
            "sku": prod["sku"],
            "slug": slug,
            "output": out_rel,
            "sizeBytes": out_abs.stat().st_size,
        })
        print(f"[visual-assets] Generated SVG {out_rel} ({out_abs.stat().st_size} bytes)")

    return generated


def main() -> int:
    parser = argparse.ArgumentParser(description="Daily visual asset processor & technical SVG generator")
    parser.add_argument("--max-svgs", type=int, default=DEFAULT_MAX_SVGS_PER_DAY, help="Max technical SVGs per run")
    parser.add_argument("--dry-run", action="store_true", help="Report planned changes without writing files")
    args = parser.parse_args()

    INBOX_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_IMG_DIR.mkdir(parents=True, exist_ok=True)

    catalog_doc = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    products = catalog_doc["products"]

    if args.dry_run:
        inbox_files = [p.name for p in sorted(INBOX_DIR.iterdir()) if p.is_file() and p.suffix.lower() in SUPPORTED_PHOTO_EXTS]
        print(f"[visual-assets] Dry-run inbox photos: {inbox_files}")
        candidates = [
            p for p in products
            if p.get("publicationStatus") == "published"
            and not (p.get("media") or {}).get("hasProductPhoto")
            and not ((p.get("media") or {}).get("imageUrl") and (ROOT_DIR / p["media"]["imageUrl"]).is_file())
        ]
        candidates.sort(key=lambda p: (0 if p.get("brand") == "JPC" else 1))
        candidate_slugs = [get_product_slug(p) for p in candidates]
        print(f"[visual-assets] Dry-run photo-less published candidates ({len(candidate_slugs)} total), next {args.max_svgs}: {candidate_slugs[:args.max_svgs]}")
        return 0

    photos_done = process_inbox_photos(products)
    svgs_done = generate_technical_svgs(products, max_svgs=args.max_svgs)

    if photos_done or svgs_done:
        # Update catalog summary image counts
        from collections import Counter
        photo_counts = Counter((p.get("media") or {}).get("imageStatus", "svg_schematic_fallback") for p in products)
        if "summary" in catalog_doc and isinstance(catalog_doc["summary"], dict):
            catalog_doc["summary"]["byImageResolution"] = dict(photo_counts)
        CATALOG_PATH.write_text(
            json.dumps(catalog_doc, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"[visual-assets] Updated {CATALOG_PATH.relative_to(ROOT_DIR)}: photos={len(photos_done)}, svgs={len(svgs_done)}")
    else:
        print("[visual-assets] No new inbox photos or photo-less published products to process.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
