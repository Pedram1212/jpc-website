#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JPC Iran (jpciran.com) - Weekly Organic Growth & Indexing Report Generator
Zero-dependency Python 3 stdlib script. No credentials or network calls.

Accepts both:
  1. Raw baseline export format:
     - GSC JSON: keys "d28:total", "d28:query", "d28:page", "d28:date" (and optional "m3:*"),
       each containing a raw Search Analytics API response dict.
     - Inspection JSON: list of {"u": url, "r": {"inspectionResult": {...}}}.
  2. Clean documented bundle format:
     - GSC JSON: {"property": "...", "collectedAt": "YYYY-MM-DD", "total": {...}, "query": {...}, "page": {...}, "date": {...}}
       (or nested under "d28": {...}).
     - Inspection JSON: {"property": "...", "collectedAt": "YYYY-MM-DD", "results": [{"url": "...", "inspectionResult": {...}}]}

Privacy note:
  Everything in the repository is publicly served by Vercel. Keep GSC exports and filled
  RFQ lead logs OUTSIDE the repository and pass them via CLI arguments.
"""

import argparse
import csv
import datetime as dt
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlsplit

BRANDED_TERMS = ("jpc", "jalali", "جلالی", "jpciran")

COMMERCIAL_LANDING_PATHS = [
    "/products/pneumatic-cylinders/",
    "/pneumatic-cylinders.html",
    "/products/solenoid-valves/",
    "/solenoid-valves.html",
    "/series/festo-dsbc/",
    "/pneumatics-lalehzar-tehran.html",
]

SECTION_ORDER = [
    ("home", "Home (`/`)"),
    ("products/categories", "Products / Categories (`/products/`)"),
    ("series", "Series (`/series/`)"),
    ("product", "Product (`/product/`)"),
    ("brands", "Brands (`/brands/`)"),
    ("guides", "Guides (`/guides/`)"),
    ("compare", "Compare (`/compare/`)"),
    ("legacy .html", "Legacy `.html`"),
]

COVERAGE_STATES = [
    "Submitted and indexed",
    "Discovered - currently not indexed",
    "Crawled - currently not indexed",
    "URL is unknown to Google",
]

ALLOWED_LEAD_CHANNELS = ("whatsapp", "phone", "email", "telegram", "in_person", "other")
ALLOWED_LEAD_STATUSES = ("new", "quoted", "won", "lost", "no_stock", "spam_or_test")
EXPECTED_LEADS_HEADER = ["date", "channel", "codes", "qty", "source_page", "status"]


def classify_section(url: str) -> str:
    """Classify a canonical site URL into one of the 8 reporting sections."""
    path = urlsplit(url).path or "/"
    if path == "/" or path == "/index.html":
        return "home"
    if path.startswith("/products/"):
        return "products/categories"
    if path.startswith("/series/"):
        return "series"
    if path.startswith("/product/"):
        return "product"
    if path.startswith("/brands/"):
        return "brands"
    if path.startswith("/guides/"):
        return "guides"
    if path.startswith("/compare/"):
        return "compare"
    if path.endswith(".html"):
        return "legacy .html"
    return "legacy .html"


def normalize_jpc_path(url: str):
    """
    Normalize apex/www jpciran.com URLs and strip trailing /index.html to canonical path.
    Returns None for other hosts (e.g. ai.jpciran.com).
    """
    parsed = urlsplit(url.strip())
    host = (parsed.hostname or "").lower()
    if host not in ("jpciran.com", "www.jpciran.com", ""):
        return None
    path = parsed.path or "/"
    if path == "/index.html":
        return "/"
    if path.endswith("/index.html"):
        return path[: -len("index.html")]
    return path


def is_branded_query(query: str) -> bool:
    q = (query or "").casefold()
    return any(term in q for term in BRANDED_TERMS)


GSC_WINDOW_PARTS = ("total", "query", "page", "date")


class WindowMismatchError(ValueError):
    """Raised when baseline and current GSC exports do not cover the same date window."""


def _window_span(date_block) -> tuple:
    """Return (start, end, inclusive_calendar_days, rows_with_data) from a GSC date-dimension block."""
    rows = date_block.get("rows") if isinstance(date_block, dict) else None
    dates = sorted(str(r["keys"][0]) for r in (rows or []) if isinstance(r, dict) and r.get("keys"))
    if not dates:
        return None, None, 0, 0
    start, end = dates[0], dates[-1]
    try:
        span = (dt.date.fromisoformat(end) - dt.date.fromisoformat(start)).days + 1
    except ValueError:
        span = len(dates)
    return start, end, span, len(dates)


def list_gsc_windows(raw: dict) -> list:
    """
    Find every Search Analytics window stored in a GSC export.

    Recognised layouts:
      - prefixed raw export: "d28:total", "m3:query", ... (window key = prefix)
      - nested bundle: {"d28": {"total": ...}, "m3": {...}} (window key = outer key)
      - clean bundle: {"total": ..., "query": ..., "page": ..., "date": ...} (window key = None)
    Each window dict has: key, label, total, query, page, date, start, end, span_days, date_row_count.
    """
    if not isinstance(raw, dict):
        raise ValueError("GSC export JSON must be a JSON object")

    windows = []
    seen = set()

    note = str(raw.get("note") or "")

    def _add(key, blocks):
        if key in seen:
            return
        seen.add(key)
        start, end, span, n = _window_span(blocks.get("date"))
        nominal = _nominal_days(key, note, start)
        # A declared length only applies when the observed data nearly fills it (e.g. the last
        # day has no data yet). Otherwise the observed inclusive span is the window length.
        if nominal and not (nominal - 3 <= span <= nominal):
            nominal = None
        label = key if key is not None else "unprefixed"
        cumulative = _is_cumulative(key, note, start, nominal if nominal else span)
        windows.append(
            {
                "note": note,
                "nominal_days": nominal,
                "length": nominal if nominal else span,
                "cumulative": cumulative,
                "key": key,
                "label": label,
                "total": blocks.get("total") if isinstance(blocks.get("total"), dict) else {},
                "query": blocks.get("query") if isinstance(blocks.get("query"), dict) else {},
                "page": blocks.get("page") if isinstance(blocks.get("page"), dict) else {},
                "date": blocks.get("date") if isinstance(blocks.get("date"), dict) else {},
                "start": start,
                "end": end,
                "span_days": span,
                "date_row_count": n,
            }
        )

    # Prefixed raw export ("<prefix>:<part>")
    prefixes = []
    for k, v in raw.items():
        if isinstance(k, str) and ":" in k and isinstance(v, dict):
            prefix, _, part = k.partition(":")
            if part in GSC_WINDOW_PARTS and prefix and prefix not in prefixes:
                prefixes.append(prefix)
    for prefix in prefixes:
        _add(prefix, {part: raw.get(prefix + ":" + part) for part in GSC_WINDOW_PARTS})

    # Clean unprefixed bundle
    if any(isinstance(raw.get(part), dict) for part in GSC_WINDOW_PARTS):
        _add(None, {part: raw.get(part) for part in GSC_WINDOW_PARTS})

    # Nested bundle ({"m3": {"total": {...}}})
    for k, v in raw.items():
        if (
            isinstance(k, str)
            and ":" not in k
            and k not in GSC_WINDOW_PARTS
            and isinstance(v, dict)
            and any(isinstance(v.get(part), dict) for part in GSC_WINDOW_PARTS)
        ):
            _add(k, {part: v.get(part) for part in GSC_WINDOW_PARTS})

    return windows


CUMULATIVE_START = "2026-11-15"
_NOTE_RANGE_RE = re.compile(r"(\d{4}-\d{2}-\d{2})\s*(?:\.\.|→|->|–|—|to)\s*(\d{4}-\d{2}-\d{2})")
_NOTE_NDAY_RE = re.compile(r"(\d+)\s*-\s*day", re.IGNORECASE)
_KEY_DNUM_RE = re.compile(r"^d(\d+)$", re.IGNORECASE)


def _nominal_days(key, note: str, start):
    """
    Declared window length, when the export states it: a 'dNN' key (d28 -> 28), an 'NN-day'
    phrase in the bundle note, or an explicit requested date range in the note.
    Returns None when nothing is declared (callers then use the observed inclusive span).
    """
    if key:
        m = _KEY_DNUM_RE.match(str(key))
        if m:
            return int(m.group(1))
    if note:
        m = _NOTE_RANGE_RE.search(note)
        if m:
            try:
                a = dt.date.fromisoformat(m.group(1))
                b = dt.date.fromisoformat(m.group(2))
                if b >= a and (start is None or a.isoformat() == str(start)):
                    return (b - a).days + 1
            except ValueError:
                pass
        m = _NOTE_NDAY_RE.search(note)
        if m:
            return int(m.group(1))
    return None


def _is_cumulative(key, note: str, start, length) -> bool:
    """Open-ended cumulative totals: key/naming like 'm3'/'since', or a start fixed at 2026-11-15."""
    k = str(key or "").lower()
    if k in ("m3", "since") or k.startswith("since") or "cumulative" in k:
        return True
    if note and re.search(r"\bsince\b|cumulative", note, re.IGNORECASE) and str(start) == CUMULATIVE_START:
        return True
    if str(start) == CUMULATIVE_START and (length or 0) > 28:
        return True
    return False


def window_length_text(observed, nominal) -> str:
    if nominal and observed and nominal != observed:
        return str(observed) + "d/" + str(nominal) + "d"
    return str(nominal or observed) + "d"


def describe_window(w: dict) -> str:
    if not w.get("start"):
        return w.get("label", "?") + ": no date rows"
    return (
        str(w["start"]) + "→" + str(w["end"]) + " (" + window_length_text(w.get("span_days"), w.get("nominal_days"))
        + ", key '" + str(w.get("label")) + "'" + (", cumulative" if w.get("cumulative") else "") + ")"
    )


def describe_gsc_windows(windows: list) -> str:
    if not windows:
        return "none"
    parts = []
    for w in windows:
        span = (w["start"] + " → " + w["end"] + " (" + str(w["span_days"]) + " days)") if w["start"] else "no date rows"
        parts.append(w["label"] + ": " + span)
    return "; ".join(parts)


def select_gsc_window(raw: dict, window_key=None, prefer_key: str = "d28"):
    """Pick one window from an export. Explicit window_key wins; otherwise prefer 'd28', else the first."""
    windows = list_gsc_windows(raw)
    if not windows:
        return None
    if window_key is not None:
        for w in windows:
            if w["key"] == window_key:
                return w
        raise WindowMismatchError(
            "GSC window '" + str(window_key) + "' not found in export. Available windows: " + describe_gsc_windows(windows)
        )
    for w in windows:
        if w["key"] == prefer_key:
            return w
    return windows[0]


def match_baseline_window(baseline_raw: dict, current_raw: dict) -> tuple:
    """
    Choose the baseline window to compare with the current window.

    Rule (lead decision 2026-12-30): compare only windows of EQUAL LENGTH (d28 vs d28,
    7d vs 7d); any date shift is allowed. Length is the declared length when the export
    states it (dNN key, note), otherwise the inclusive span of the date rows.

    Returns (baseline_window_or_None, current_window, mode) where mode is "compare" or
    "cumulative". Cumulative (open-ended since-15-Nov) windows are never compared as
    deltas; they are reported as totals only. Raises WindowMismatchError when the current
    export is ambiguous or no baseline window has the same length.
    """
    cur_windows = list_gsc_windows(current_raw)
    base_windows = list_gsc_windows(baseline_raw)
    if not cur_windows:
        raise WindowMismatchError(
            "Current GSC export contains no recognisable Search Analytics window "
            "(expected 'total'/'query'/'page'/'date' blocks, optionally prefixed like 'd28:' or 'm3:')."
        )
    if len(cur_windows) > 1:
        raise WindowMismatchError(
            "Current GSC export contains more than one window ("
            + describe_gsc_windows(cur_windows)
            + "); pass a single-window bundle so the comparison window is unambiguous."
        )
    cur = cur_windows[0]
    if not cur["start"] or not cur["end"]:
        raise WindowMismatchError(
            "Current GSC window (" + cur["label"] + ") has no date-dimension rows, so its window length cannot be verified "
            "against the baseline. Include the 'date' dimension export."
        )
    if cur.get("cumulative"):
        cum = [w for w in base_windows if w.get("cumulative") and w["start"]]
        return (cum[0] if cum else None), cur, "cumulative"
    if not base_windows:
        raise WindowMismatchError("Baseline GSC export contains no recognisable Search Analytics window.")

    candidates = [w for w in base_windows if w["start"] and w["end"] and not w.get("cumulative")]
    matches = [w for w in candidates if w["length"] == cur["length"]]
    if not matches:
        raise WindowMismatchError(
            "Window length mismatch: current window " + describe_window(cur) + " has length " + str(cur["length"])
            + " days, but no baseline window has the same length. Baseline windows: "
            + "; ".join(describe_window(w) for w in base_windows)
            + ". Refusing to compare windows of different lengths (only equal-length windows are compared, e.g. d28 vs d28)."
        )
    if len(matches) > 1:
        same_key = [w for w in matches if w["key"] == cur["key"]]
        if len(same_key) == 1:
            return same_key[0], cur, "compare"
        raise WindowMismatchError(
            "Several baseline windows have length " + str(cur["length"]) + " days ("
            + "; ".join(describe_window(w) for w in matches) + "); cannot choose one unambiguously."
        )
    return matches[0], cur, "compare"


def parse_gsc_export(raw: dict, window_key=None) -> dict:
    """
    Normalize either baseline raw format ("d28:total", "m3:total", ...) or clean bundle format
    ({"total": ..., "query": ..., "page": ..., "date": ...} or nested "d28"/"m3").

    When window_key is given, that window is used. Otherwise, when an export holds several
    windows, "d28" is preferred (legacy single-period behaviour); comparisons instead select
    the baseline window via match_baseline_window().
    """
    if not isinstance(raw, dict):
        raise ValueError("GSC export JSON must be a JSON object")

    win = select_gsc_window(raw, window_key)
    if win is None:
        total_block = query_block = page_block = date_block = {}
        win_label, win_key = None, None
    else:
        total_block, query_block, page_block, date_block = win["total"], win["query"], win["page"], win["date"]
        win_label, win_key = win["label"], win["key"]
    win_meta = win or {}

    first_incomplete = None
    for blk in (date_block, total_block, page_block, query_block):
        md = blk.get("metadata") if isinstance(blk, dict) else None
        if isinstance(md, dict) and md.get("firstIncompleteDate"):
            first_incomplete = str(md["firstIncompleteDate"])
            break
    if not first_incomplete and raw.get("firstIncompleteDate"):
        first_incomplete = str(raw["firstIncompleteDate"])

    return {
        "window_key": win_key,
        "window_label": win_label,
        "window_nominal_days": win_meta.get("nominal_days"),
        "window_cumulative": bool(win_meta.get("cumulative")),
        "window_note": win_meta.get("note") or "",
        "total_rows": list(total_block.get("rows") or []),
        "query_rows": list(query_block.get("rows") or []),
        "page_rows": list(page_block.get("rows") or []),
        "date_rows": list(date_block.get("rows") or []),
        "first_incomplete_date": first_incomplete,
    }


def parse_inspection_export(raw) -> list:
    """
    Normalize either baseline raw list ([{"u": url, "r": {"inspectionResult": {...}}}])
    or clean bundle format ({"results": [{"url": ..., "inspectionResult": {...}}]} or direct list).
    Returns list of dicts: {"url": str, "path": str, "section": str, "verdict": str, "coverage_state": str, "indexed": bool}.
    """
    if isinstance(raw, dict):
        items = raw.get("results") or raw.get("urls") or raw.get("items") or []
    elif isinstance(raw, list):
        items = raw
    else:
        raise ValueError("Inspection export JSON must be a list or bundle object")

    parsed = []
    for entry in items:
        if not isinstance(entry, dict):
            continue
        url = entry.get("u") or entry.get("url") or entry.get("inspectionUrl") or ""
        insp_res = (
            (entry.get("r") or {}).get("inspectionResult")
            if isinstance(entry.get("r"), dict)
            else entry.get("inspectionResult")
        )
        isr = (insp_res or {}).get("indexStatusResult") if isinstance(insp_res, dict) else {}
        verdict = str((isr or {}).get("verdict") or entry.get("verdict") or "").strip()
        cov = str((isr or {}).get("coverageState") or entry.get("coverageState") or "Unknown").strip()
        # Normalize en-dash / em-dash variants to standard ASCII hyphen for matching
        cov_norm = cov.replace("\u2013", "-").replace("\u2014", "-")
        indexed = (verdict.upper() == "PASS") and (cov_norm == "Submitted and indexed")
        parsed.append(
            {
                "url": url,
                "path": normalize_jpc_path(url) or urlsplit(url).path or "/",
                "section": classify_section(url),
                "verdict": verdict,
                "coverage_state": cov_norm,
                "indexed": indexed,
            }
        )
    return parsed


def aggregate_rows(rows: list) -> dict:
    """Compute clicks, impressions, CTR, and impression-weighted average position over GSC rows."""
    clicks = sum(int(r.get("clicks", 0) or 0) for r in rows)
    impr = sum(int(r.get("impressions", 0) or 0) for r in rows)
    ctr = (clicks / impr) if impr > 0 else 0.0
    weighted_pos = (
        sum(float(r.get("position", 0.0) or 0.0) * int(r.get("impressions", 0) or 0) for r in rows) / impr
        if impr > 0
        else None
    )
    return {
        "clicks": clicks,
        "impressions": impr,
        "ctr": ctr,
        "position": weighted_pos,
    }


def parse_leads_csv(csv_path: Path) -> dict:
    """Read manual RFQ leads CSV. Does not fail if header-only; returns summary dict."""
    if csv_path is None:
        return {"provided": False, "rows": [], "by_channel": Counter(), "by_status": Counter(), "by_page": Counter()}
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        rows = [
            {k: (v or "").strip() for k, v in r.items()}
            for r in reader
            if any((v or "").strip() for v in r.values())
        ]
    by_channel = Counter(r.get("channel") or "unspecified" for r in rows)
    by_status = Counter(r.get("status") or "unspecified" for r in rows)
    by_page = Counter(r.get("source_page") or "unspecified" for r in rows)
    return {
        "provided": True,
        "path": str(csv_path),
        "rows": rows,
        "by_channel": by_channel,
        "by_status": by_status,
        "by_page": by_page,
    }


def missing_days_note(start, end, dates, nominal_days=None):
    """Describe daily rows missing from a window, or return None when every day is present."""
    if not start or not end:
        return None
    try:
        first = dt.date.fromisoformat(str(start))
        last = dt.date.fromisoformat(str(end))
    except ValueError:
        return None
    if nominal_days:
        last = max(last, first + dt.timedelta(days=int(nominal_days) - 1))
    expected = [(first + dt.timedelta(days=i)).isoformat() for i in range((last - first).days + 1)]
    present = set(dates)
    missing = [d for d in expected if d not in present]
    if not missing:
        return None
    prefix = "rows present " + str(len(expected) - len(missing)) + "/" + str(len(expected)) + " days; "
    if missing == expected[-len(missing):]:
        return prefix + "latest " + str(len(missing)) + " days missing (GSC data lag)"
    return prefix + "missing dates: " + ", ".join(missing)


def analyze_period(gsc_raw: dict, insp_raw, leads_path: Path = None, gsc_window_key=None) -> dict:
    """Compute all structured metrics for a single reporting period (baseline or current)."""
    gsc = parse_gsc_export(gsc_raw, gsc_window_key) if gsc_raw is not None else None
    insp = parse_inspection_export(insp_raw) if insp_raw is not None else None
    leads = parse_leads_csv(leads_path)

    # 1. Index coverage by section
    index_summary = None
    index_by_path = {}
    if insp is not None:
        sec_counts = {sec_key: Counter() for sec_key, _ in SECTION_ORDER}
        sec_indexed = Counter()
        sec_total = Counter()
        total_states = Counter()
        total_indexed = 0
        for item in insp:
            sec = item["section"]
            if sec not in sec_counts:
                sec_counts[sec] = Counter()
            st = item["coverage_state"] if item["coverage_state"] in COVERAGE_STATES else "Other"
            sec_counts[sec][st] += 1
            total_states[st] += 1
            sec_total[sec] += 1
            if item["indexed"]:
                sec_indexed[sec] += 1
                total_indexed += 1
            index_by_path[item["path"]] = item["coverage_state"]
        index_summary = {
            "total_urls": len(insp),
            "total_indexed": total_indexed,
            "sec_counts": sec_counts,
            "sec_indexed": sec_indexed,
            "sec_total": sec_total,
            "total_states": total_states,
            "index_by_path": index_by_path,
        }

    # 2. GSC traffic windows & weekly trend
    traffic = None
    queries_summary = None
    commercial_pages = None
    if gsc is not None:
        date_rows = sorted(
            [r for r in gsc["date_rows"] if r.get("keys")],
            key=lambda r: str(r["keys"][0]),
        )
        last7_rows = date_rows[-7:] if date_rows else []
        prev7_rows = date_rows[-14:-7] if len(date_rows) >= 8 else []

        last7 = aggregate_rows(last7_rows)
        last7["start"] = last7_rows[0]["keys"][0] if last7_rows else None
        last7["end"] = last7_rows[-1]["keys"][0] if last7_rows else None
        last7["days"] = len(last7_rows)

        prev7 = aggregate_rows(prev7_rows)
        prev7["start"] = prev7_rows[0]["keys"][0] if prev7_rows else None
        prev7["end"] = prev7_rows[-1]["keys"][0] if prev7_rows else None
        prev7["days"] = len(prev7_rows)

        if gsc["total_rows"]:
            d28 = aggregate_rows(gsc["total_rows"])
        else:
            d28 = aggregate_rows(date_rows)
        d28["start"] = date_rows[0]["keys"][0] if date_rows else None
        d28["end"] = date_rows[-1]["keys"][0] if date_rows else None
        d28["days"] = len(date_rows)
        if d28["start"] and d28["end"]:
            try:
                d28["span_days"] = (
                    dt.date.fromisoformat(str(d28["end"])) - dt.date.fromisoformat(str(d28["start"]))
                ).days + 1
            except ValueError:
                d28["span_days"] = len(date_rows)
        else:
            d28["span_days"] = 0
        d28["coverage_note"] = missing_days_note(
            d28["start"], d28["end"], [str(r["keys"][0]) for r in date_rows], gsc.get("window_nominal_days")
        )
        d28["window_key"] = gsc.get("window_key")
        d28["window_label"] = gsc.get("window_label")
        d28["nominal_days"] = gsc.get("window_nominal_days")
        d28["cumulative"] = gsc.get("window_cumulative")
        # Re-evaluate cumulative on the analysed dates (covers exports parsed without window metadata).
        if not d28["cumulative"] and d28["start"]:
            d28["cumulative"] = _is_cumulative(
                d28["window_key"], gsc.get("window_note") or "", d28["start"], d28["nominal_days"] or d28["span_days"]
            )

        # Weekly trend grouped by Monday PT date
        weeks_map = defaultdict(list)
        for r in date_rows:
            d_str = str(r["keys"][0])
            try:
                d_obj = dt.date.fromisoformat(d_str)
                wk_start = (d_obj - dt.timedelta(days=d_obj.weekday())).isoformat()
            except ValueError:
                wk_start = d_str
            weeks_map[wk_start].append(r)

        weekly_trend = []
        inc_date = gsc["first_incomplete_date"]
        for wk_start in sorted(weeks_map.keys()):
            wrows = weeks_map[wk_start]
            agg = aggregate_rows(wrows)
            dates_in_wk = [str(r["keys"][0]) for r in wrows]
            has_incomplete = bool(inc_date and any(ds >= inc_date for ds in dates_in_wk))
            weekly_trend.append(
                {
                    "week_of": wk_start,
                    "days": len(wrows),
                    "incomplete": has_incomplete,
                    **agg,
                }
            )

        traffic = {
            "last7": last7,
            "prev7": prev7,
            "d28": d28,
            "weekly_trend": weekly_trend,
            "first_incomplete_date": inc_date,
        }

        # 3. Branded vs Non-branded queries
        q_rows = gsc["query_rows"]
        branded_rows = []
        nonbranded_rows = []
        for r in q_rows:
            q_txt = str((r.get("keys") or [""])[0])
            if is_branded_query(q_txt):
                branded_rows.append(r)
            else:
                nonbranded_rows.append(r)
        br_agg = aggregate_rows(branded_rows)
        nb_agg = aggregate_rows(nonbranded_rows)
        disc_agg = aggregate_rows(q_rows)
        anon_impr = max(0, d28["impressions"] - disc_agg["impressions"])
        anon_clicks = max(0, d28["clicks"] - disc_agg["clicks"])
        queries_summary = {
            "has_query_rows": len(q_rows) > 0,
            "branded_count": len(branded_rows),
            "nonbranded_count": len(nonbranded_rows),
            "branded": br_agg,
            "nonbranded": nb_agg,
            "disclosed": disc_agg,
            "anonymized_impressions": anon_impr,
            "anonymized_clicks": anon_clicks,
            "total_impressions": d28["impressions"],
            "total_clicks": d28["clicks"],
            "rows": sorted(
                q_rows,
                key=lambda r: (-int(r.get("impressions", 0) or 0), -int(r.get("clicks", 0) or 0), str((r.get("keys") or [""])[0])),
            ),
        }

        # 4. Commercial landing pages (merging www/apex and /index.html variants)
        merged_by_path = defaultdict(list)
        for r in gsc["page_rows"]:
            raw_url = str((r.get("keys") or [""])[0])
            norm = normalize_jpc_path(raw_url)
            if norm is not None:
                merged_by_path[norm].append(r)

        commercial_pages = []
        for cpath in COMMERCIAL_LANDING_PATHS:
            vrows = merged_by_path.get(cpath, [])
            agg = aggregate_rows(vrows)
            commercial_pages.append(
                {
                    "path": cpath,
                    "variants_merged": len(vrows),
                    "index_state": index_by_path.get(cpath, "Not inspected"),
                    **agg,
                }
            )

    return {
        "index": index_summary,
        "traffic": traffic,
        "queries": queries_summary,
        "commercial_pages": commercial_pages,
        "leads": leads,
    }


def _fmt_pct(val: float) -> str:
    return f"{val * 100:.1f}%"


def _fmt_pos(val) -> str:
    return f"{val:.1f}" if val is not None else "—"


def format_window_label(traffic) -> str:
    """Human label for a period's main GSC window, derived from its actual dates."""
    if not traffic:
        return "GSC window"
    blk = traffic["d28"]
    if blk.get("start") and blk.get("end"):
        n = blk.get("span_days") or blk.get("days") or 0
        return str(blk["start"]) + " → " + str(blk["end"]) + ", " + str(n) + (" day" if n == 1 else " days")
    return "GSC window (dates unavailable)"


def _blk_len_text(blk) -> str:
    return window_length_text(blk.get("span_days"), blk.get("nominal_days"))


def comparison_label(b_tr, c_tr) -> str:
    """Side-by-side label with both windows' real dates, e.g.
    'baseline 2026-12-02→2026-12-29 (28d) vs current 2026-12-03→2026-12-29 (27d/28d)'."""
    def one(tr):
        if not tr:
            return "n/a"
        blk = tr["d28"]
        if not blk.get("start"):
            return "dates unavailable"
        return str(blk["start"]) + "→" + str(blk["end"]) + " (" + _blk_len_text(blk) + ")"
    return "baseline " + one(b_tr) + " vs current " + one(c_tr)


def window_overlap(b_blk, c_blk) -> tuple:
    """Return (overlap_days, overlap_fraction) of two inclusive date windows; fraction of the shorter window."""
    try:
        bs, be = dt.date.fromisoformat(str(b_blk["start"])), dt.date.fromisoformat(str(b_blk["end"]))
        cs, ce = dt.date.fromisoformat(str(c_blk["start"])), dt.date.fromisoformat(str(c_blk["end"]))
    except (TypeError, ValueError):
        return 0, 0.0
    lo, hi = max(bs, cs), min(be, ce)
    ov = (hi - lo).days + 1 if hi >= lo else 0
    shorter = min((be - bs).days + 1, (ce - cs).days + 1)
    return ov, (ov / shorter if shorter else 0.0)


def _length_of(blk) -> int:
    return blk.get("nominal_days") or blk.get("span_days") or 0


def check_comparable_windows(baseline_data: dict, current_data: dict) -> None:
    """Raise WindowMismatchError unless both periods' main GSC windows have the same length."""
    b_tr = baseline_data.get("traffic")
    c_tr = current_data.get("traffic")
    if not b_tr or not c_tr:
        return
    b, c = b_tr["d28"], c_tr["d28"]
    if not b.get("start") or not c.get("start") or _length_of(b) != _length_of(c):
        raise WindowMismatchError(
            "Window length mismatch: " + comparison_label(b_tr, c_tr)
            + ". Refusing to compare windows of different lengths."
        )


def _cumulative_rows(data) -> list:
    """Cumulative windows stored on a period (set by main), as (label, traffic-like dict)."""
    return (data or {}).get("cumulative") or []


def render_cumulative_section(lines: list, baseline_data: dict, current_data: dict, baseline_date: str, cur_lbl: str) -> None:
    rows = []
    for side, data, when in (("Baseline", baseline_data, baseline_date), ("Later results", current_data, cur_lbl)):
        for w in _cumulative_rows(data):
            rows.append((side, when, w))
    if not rows:
        return
    lines.extend(
        [
            "## Cumulative (since 2026-11-15) — totals only",
            "",
            "Open-ended cumulative windows are shown as totals only and are **not** compared as baseline-vs-current deltas.",
            "",
            "| Measurement | Window (dates PT) | Clicks | Impressions | CTR | Impression-weighted position |",
            "|---|---|---:|---:|---:|---:|",
        ]
    )
    for side, when, w in rows:
        blk = w["traffic"]["d28"]
        lines.append(
            "| " + side + " (" + str(when) + "), key " + chr(96) + str(blk.get("window_label")) + chr(96) + " | "
            + str(blk["start"]) + " → " + str(blk["end"]) + " (" + _blk_len_text(blk) + ") | "
            + str(blk["clicks"]) + " | " + str(blk["impressions"]) + " | " + _fmt_pct(blk["ctr"]) + " | "
            + _fmt_pos(blk["position"]) + " |"
        )
    lines.append("")
    notes = []
    for side, when, w in rows:
        blk = w["traffic"]["d28"]
        if blk.get("coverage_note"):
            notes.append("- " + side + " (" + str(when) + "), key " + chr(96) + str(blk.get("window_label")) + chr(96)
                         + ": " + blk["coverage_note"])
    if notes:
        lines.extend(notes + [""])


def _render_period_sections(lines: list, data: dict) -> None:
    # 1. Indexed canonical URLs by section
    lines.append("### Indexed canonical URLs by section")
    lines.append("")
    idx = data["index"]
    if idx is None:
        lines.append("_No URL Inspection data provided for this period._")
        lines.append("")
    else:
        pct = (idx["total_indexed"] / idx["total_urls"] * 100.0) if idx["total_urls"] else 0.0
        lines.append(
            f"Indexed total (verdict `PASS` / `Submitted and indexed`): **{idx['total_indexed']}/{idx['total_urls']} ({pct:.1f}%)**."
        )
        lines.append("")
        lines.append(
            "| Section | Submitted and indexed | Discovered - currently not indexed | Crawled - currently not indexed | URL is unknown to Google | Other | Total | Indexed % |"
        )
        lines.append("|---|---:|---:|---:|---:|---:|---:|---:|")
        for sec_key, sec_label in SECTION_ORDER:
            c = idx["sec_counts"].get(sec_key, Counter())
            tot = idx["sec_total"].get(sec_key, 0)
            ind = idx["sec_indexed"].get(sec_key, 0)
            spct = f"{(ind / tot * 100.0):.1f}%" if tot else "—"
            lines.append(
                f"| {sec_label} | {c['Submitted and indexed']} | {c['Discovered - currently not indexed']} | "
                f"{c['Crawled - currently not indexed']} | {c['URL is unknown to Google']} | {c['Other']} | {tot} | {spct} |"
            )
        tc = idx["total_states"]
        lines.append(
            f"| **Total** | **{tc['Submitted and indexed']}** | **{tc['Discovered - currently not indexed']}** | "
            f"**{tc['Crawled - currently not indexed']}** | **{tc['URL is unknown to Google']}** | **{tc['Other']}** | **{idx['total_urls']}** | **{pct:.1f}%** |"
        )
        lines.append("")

    # 2. Google impressions and clicks
    lines.append("### Google Search impressions and clicks")
    lines.append("")
    tr = data["traffic"]
    if tr is None:
        lines.append("_No GSC Search Analytics data provided for this period._")
        lines.append("")
    else:
        inc = tr["first_incomplete_date"]
        if inc:
            lines.append(
                f"- `firstIncompleteDate`: **`{inc}`** (dates on or after `{inc}` are still being finalized by Google)."
            )
        else:
            lines.append("- `firstIncompleteDate`: not reported in export metadata.")
        lines.append("")
        lines.append("| Window | Dates (PT) | Days with data | Clicks | Impressions | CTR | Impression-weighted position |")
        lines.append("|---|---|---:|---:|---:|---:|---:|")
        full_label = "Full window (" + format_window_label(tr) + ")"
        if tr["d28"].get("window_label"):
            full_label += " [key " + chr(96) + str(tr["d28"]["window_label"]) + chr(96) + "]"
        for label, blk in (
            ("Last 7 days", tr["last7"]),
            ("Previous 7 days", tr["prev7"]),
            (full_label, tr["d28"]),
        ):
            drange = f"{blk['start']} → {blk['end']}" if blk["start"] and blk["end"] else "—"
            lines.append(
                f"| {label} | {drange} | {blk['days']} | {blk['clicks']} | {blk['impressions']} | "
                f"{_fmt_pct(blk['ctr'])} | {_fmt_pos(blk['position'])} |"
            )
        lines.append("")
        if tr["d28"].get("coverage_note"):
            lines.extend(["- Full window: " + tr["d28"]["coverage_note"], ""])

        lines.append("#### Weekly trend (weeks starting Monday, PT)")
        lines.append("")
        if not tr["weekly_trend"]:
            lines.append("_No daily rows available to build weekly trend._")
            lines.append("")
        else:
            lines.append("| Week of | Days | Clicks | Impressions | CTR | Weighted position | Note |")
            lines.append("|---|---:|---:|---:|---:|---:|---|")
            for w in tr["weekly_trend"]:
                note = "Incomplete (includes `firstIncompleteDate`)" if w["incomplete"] else ("Partial week" if w["days"] < 7 else "Final")
                lines.append(
                    f"| {w['week_of']} | {w['days']} | {w['clicks']} | {w['impressions']} | "
                    f"{_fmt_pct(w['ctr'])} | {_fmt_pos(w['position'])} | {note} |"
                )
            lines.append("")

    # 3. Non-branded vs branded queries
    win_lbl = format_window_label(data["traffic"])
    lines.append("### Non-branded vs branded queries (" + win_lbl + ")")
    lines.append("")
    qs = data["queries"]
    if qs is None:
        lines.append("_No GSC data provided for this period._")
        lines.append("")
    elif not qs["has_query_rows"]:
        lines.append(
            f"No disclosed query rows in this export. Total traffic in this window: **{qs['total_clicks']} clicks**, **{qs['total_impressions']} impressions** (100% anonymized or query dimension omitted)."
        )
        lines.append("")
    else:
        anon_pct = (qs["anonymized_impressions"] / qs["total_impressions"] * 100.0) if qs["total_impressions"] else 0.0
        lines.append(
            f"Branded query rule: contains any of `jpc`, `jalali`, `جلالی`, `jpciran` (case-insensitive). "
            f"Anonymized (undisclosed by Google): **{qs['anonymized_impressions']}/{qs['total_impressions']} impressions ({anon_pct:.1f}%)** and **{qs['anonymized_clicks']}/{qs['total_clicks']} clicks**."
        )
        lines.append("")
        lines.append("| Segment | Disclosed queries | Clicks | Impressions | CTR | Weighted position |")
        lines.append("|---|---:|---:|---:|---:|---:|")
        lines.append(
            f"| Non-branded (disclosed) | {qs['nonbranded_count']} | {qs['nonbranded']['clicks']} | "
            f"{qs['nonbranded']['impressions']} | {_fmt_pct(qs['nonbranded']['ctr'])} | {_fmt_pos(qs['nonbranded']['position'])} |"
        )
        lines.append(
            f"| Branded (disclosed) | {qs['branded_count']} | {qs['branded']['clicks']} | "
            f"{qs['branded']['impressions']} | {_fmt_pct(qs['branded']['ctr'])} | {_fmt_pos(qs['branded']['position'])} |"
        )
        lines.append(
            f"| Anonymized (not disclosed by Google) | — | {qs['anonymized_clicks']} | {qs['anonymized_impressions']} | — | — |"
        )
        lines.append(
            f"| **Total ({win_lbl})** | **{qs['nonbranded_count'] + qs['branded_count']} disclosed** | **{qs['total_clicks']}** | **{qs['total_impressions']}** | "
            f"**{_fmt_pct(qs['total_clicks'] / qs['total_impressions'] if qs['total_impressions'] else 0.0)}** | — |"
        )
        lines.append("")
        lines.append("| Query | Segment | Clicks | Impressions | CTR | Position |")
        lines.append("|---|---|---:|---:|---:|---:|")
        for r in qs["rows"]:
            q_txt = str((r.get("keys") or [""])[0]).replace("|", "\\|")
            seg = "Branded" if is_branded_query(q_txt) else "Non-branded"
            cl = int(r.get("clicks", 0) or 0)
            im = int(r.get("impressions", 0) or 0)
            ct = (cl / im) if im else 0.0
            po = float(r.get("position", 0.0) or 0.0) if im else None
            lines.append(f"| `{q_txt}` | {seg} | {cl} | {im} | {_fmt_pct(ct)} | {_fmt_pos(po)} |")
        lines.append("")

    # 4. Commercial landing pages
    lines.append("### Six priority commercial landing pages (" + format_window_label(data["traffic"]) + ", apex/www & `/index.html` merged)")
    lines.append("")
    cp = data["commercial_pages"]
    if cp is None:
        lines.append("_No GSC page data provided for this period._")
        lines.append("")
    else:
        lines.append("| Canonical Path | Variants merged | Clicks | Impressions | CTR | Weighted position | Index state |")
        lines.append("|---|---:|---:|---:|---:|---:|---|")
        for row in cp:
            lines.append(
                f"| `{row['path']}` | {row['variants_merged']} | {row['clicks']} | {row['impressions']} | "
                f"{_fmt_pct(row['ctr'])} | {_fmt_pos(row['position'])} | {row['index_state']} |"
            )
        lines.append("")

    # 5. RFQ leads
    lines.append("### RFQ leads & inquiry log")
    lines.append("")
    lines.append("- **Clicks to open WhatsApp / email links:** **not tracked** (client-side handoff only; no server-side RFQ tracking).")
    leads = data["leads"]
    if not leads["rows"]:
        lines.append("- **Actually received inquiries (manual CSV):** **no entries recorded (manual log empty)** — this reflects an empty manual log, not zero demand.")
    else:
        lines.append(f"- **Actually received inquiries (manual CSV):** **{len(leads['rows'])} entries recorded** ({len(leads['rows']) - leads['by_status'].get('spam_or_test', 0)} excluding spam/test).")
        ch_str = ", ".join(f"`{k}`: {v}" for k, v in sorted(leads["by_channel"].items()))
        st_str = ", ".join(f"`{k}`: {v}" for k, v in sorted(leads["by_status"].items()))
        lines.append(f"  - By channel: {ch_str}")
        lines.append(f"  - By status: {st_str}")
    lines.append(
        f"- **Manual CSV schema (`data/leads-log.csv` template only):** `date,channel,codes,qty,source_page,status`. "
        f"Allowed `channel`: {', '.join(f'`{c}`' for c in ALLOWED_LEAD_CHANNELS)}. "
        f"Allowed `status`: {', '.join(f'`{s}`' for s in ALLOWED_LEAD_STATUSES)}."
    )
    lines.append(
        "- **Privacy rule:** Because this repository is publicly served by Vercel, `data/leads-log.csv` is a header-only template. "
        "Keep filled inquiry logs and GSC exports outside the repo and pass them with `--leads`; never store customer names or phone numbers in the CSV."
    )
    lines.append("")


def render_markdown_report(
    baseline_data: dict,
    baseline_date: str,
    current_data: dict = None,
    current_date: str = None,
) -> str:
    lines = [
        "# JPC Iran (jpciran.com) — Weekly Organic Growth & Indexing Report",
        "",
        "> **Methodological note:** Deployment alone is not evidence of SEO success. Organic progress must be judged only from subsequent Google Search Console crawl/indexation, non-branded search visibility, and real buyer inquiries recorded externally.",
        ">",
        "> **Public-repository privacy rule:** All files in this repository are publicly served by Vercel. Do **not** commit GSC JSON exports or filled lead logs. `data/leads-log.csv` is a header-only template; keep filled logs outside the repository and pass them via `--leads`, and never record customer names or phone numbers.",
        "",
        f"## Baseline ({baseline_date})",
        "",
    ]

    _render_period_sections(lines, baseline_data)

    if current_data is None:
        lines.extend(
            [
                "## Later results",
                "",
                "No later results measured yet.",
                "",
                "To record a follow-up check after deployment, collect fresh GSC Search Analytics (`d28`) and URL Inspection exports outside the repo and run `scripts/weekly-report.py` with `--current-gsc`, `--current-inspection`, `--current-date`, and (optionally) `--leads /path/outside/repo/leads.csv`.",
                "",
            ]
        )
    else:
        cur_lbl = current_date or "unspecified date"
        lines.extend(
            [
                f"## Later results ({cur_lbl})",
                "",
            ]
        )
        _render_period_sections(lines, current_data)

        # Comparison section: only equal-length windows may be compared; cumulative windows
        # are reported separately as totals only.
        cumulative_mode = bool(baseline_data.get("cumulative_mode") or current_data.get("cumulative_mode"))
        if cumulative_mode:
            lines.extend(
                [
                    f"## Comparison (Baseline {baseline_date} vs Later results {cur_lbl})",
                    "",
                    "The current GSC export is a cumulative since-2026-11-15 window, so no baseline-vs-current traffic deltas are computed. See the Cumulative section below.",
                    "",
                ]
            )
            b_idx = baseline_data["index"]
            c_idx = current_data["index"]
            if b_idx and c_idx:
                d_ind = c_idx["total_indexed"] - b_idx["total_indexed"]
                lines.extend(["| Metric | Baseline | Later results | Delta |", "|---|---:|---:|---:|"])
                lines.append(
                    f"| Indexed canonical URLs | {b_idx['total_indexed']}/{b_idx['total_urls']} | "
                    f"{c_idx['total_indexed']}/{c_idx['total_urls']} | {d_ind:+d} |"
                )
                lines.append("")
            render_cumulative_section(lines, baseline_data, current_data, baseline_date, cur_lbl)
            return "\n".join(lines)

        check_comparable_windows(baseline_data, current_data)
        cmp_lbl = comparison_label(baseline_data["traffic"], current_data["traffic"])
        lines.extend(
            [
                f"## Comparison (Baseline {baseline_date} vs Later results {cur_lbl})",
                "",
                "Windows compared: " + cmp_lbl + ".",
                "",
            ]
        )
        coverage = []
        for side, period in (("Baseline", baseline_data), ("Current", current_data)):
            period_tr = period.get("traffic")
            if period_tr and period_tr["d28"].get("coverage_note"):
                coverage.append("- " + side + ": " + period_tr["d28"]["coverage_note"])
        if coverage:
            lines.extend(coverage + [""])
        b_tr0 = baseline_data["traffic"]
        c_tr0 = current_data["traffic"]
        if b_tr0 and c_tr0:
            ov_days, ov_frac = window_overlap(b_tr0["d28"], c_tr0["d28"])
            if ov_frac > 0.5:
                lines.extend(
                    [
                        "> ⚠️ **overlapping windows, change not independent** (overlap " + str(ov_days)
                        + " days, " + f"{ov_frac * 100:.1f}" + "% of the shorter window).",
                        "",
                    ]
                )
        lines.extend(
            [
                "| Metric | Baseline | Later results | Delta |",
                "|---|---:|---:|---:|",
            ]
        )
        b_idx = baseline_data["index"]
        c_idx = current_data["index"]
        if b_idx and c_idx:
            d_ind = c_idx["total_indexed"] - b_idx["total_indexed"]
            lines.append(
                f"| Indexed canonical URLs | {b_idx['total_indexed']}/{b_idx['total_urls']} | "
                f"{c_idx['total_indexed']}/{c_idx['total_urls']} | {d_ind:+d} |"
            )
        b_tr = baseline_data["traffic"]
        c_tr = current_data["traffic"]
        if b_tr and c_tr:
            for lbl, key in (("Impressions (" + cmp_lbl + ")", "d28"), ("Last 7d impressions", "last7")):
                bv = b_tr[key]["impressions"]
                cv = c_tr[key]["impressions"]
                lines.append(f"| {lbl} | {bv} | {cv} | {cv - bv:+d} |")
            for lbl, key in (("Clicks (" + cmp_lbl + ")", "d28"), ("Last 7d clicks", "last7")):
                bv = b_tr[key]["clicks"]
                cv = c_tr[key]["clicks"]
                lines.append(f"| {lbl} | {bv} | {cv} | {cv - bv:+d} |")
        b_q = baseline_data["queries"]
        c_q = current_data["queries"]
        if b_q and c_q:
            bv = b_q["nonbranded"]["impressions"]
            cv = c_q["nonbranded"]["impressions"]
            lines.append(f"| Non-branded disclosed impressions ({cmp_lbl}) | {bv} | {cv} | {cv - bv:+d} |")
        b_l = len(baseline_data["leads"]["rows"]) - baseline_data["leads"]["by_status"].get("spam_or_test", 0)
        c_l = len(current_data["leads"]["rows"]) - current_data["leads"]["by_status"].get("spam_or_test", 0)
        if baseline_data["leads"]["rows"]:
            lines.append(f"| Received RFQ inquiries (excl. spam/test) | {b_l} | {c_l} | {c_l - b_l:+d} |")
        else:
            lines.append(f"| Received RFQ inquiries (excl. spam/test) | not recorded | {c_l if current_data['leads']['rows'] else 'not recorded'} | n/a |")
        lines.append("")

        if baseline_data["commercial_pages"] and current_data["commercial_pages"]:
            c_map = {r["path"]: r for r in current_data["commercial_pages"]}
            lines.extend(
                [
                    "### Commercial landing pages delta (" + cmp_lbl + ")",
                    "",
                    "| Canonical Path | Baseline Impr | Current Impr | Delta Impr | Baseline Clicks | Current Clicks | Delta Clicks | Current Index State |",
                    "|---|---:|---:|---:|---:|---:|---:|---|",
                ]
            )
            for brow in baseline_data["commercial_pages"]:
                crow = c_map.get(brow["path"], {"impressions": 0, "clicks": 0, "index_state": "—"})
                lines.append(
                    f"| `{brow['path']}` | {brow['impressions']} | {crow['impressions']} | {crow['impressions'] - brow['impressions']:+d} | "
                    f"{brow['clicks']} | {crow['clicks']} | {crow['clicks'] - brow['clicks']:+d} | {crow['index_state']} |"
                )
            lines.append("")

    if current_data is not None:
        render_cumulative_section(lines, baseline_data, current_data, baseline_date, current_date or "unspecified date")
    else:
        render_cumulative_section(lines, baseline_data, None, baseline_date, "")

    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Render a Markdown weekly organic growth report for jpciran.com from GSC & URL Inspection JSON exports."
    )
    parser.add_argument("--baseline-gsc", required=True, help="Path to baseline GSC Search Analytics JSON export.")
    parser.add_argument("--baseline-inspection", required=True, help="Path to baseline URL Inspection JSON export.")
    parser.add_argument("--baseline-date", required=True, help="Baseline measurement date (YYYY-MM-DD).")
    parser.add_argument("--current-gsc", default=None, help="Optional path to current GSC Search Analytics JSON export.")
    parser.add_argument("--current-inspection", default=None, help="Optional path to current URL Inspection JSON export.")
    parser.add_argument("--current-date", default=None, help="Optional current measurement date (YYYY-MM-DD).")
    parser.add_argument("--baseline-leads", default=None, help="Optional path to baseline manual RFQ leads CSV (kept outside repo).")
    parser.add_argument("--leads", default=None, help="Optional path to current manual RFQ leads CSV (kept outside repo).")
    parser.add_argument("--out", required=True, help="Output Markdown file path.")
    args = parser.parse_args(argv)

    base_gsc = json.loads(Path(args.baseline_gsc).read_text(encoding="utf-8"))
    base_insp = json.loads(Path(args.baseline_inspection).read_text(encoding="utf-8"))
    base_leads = Path(args.baseline_leads) if args.baseline_leads else None
    baseline_window_key = None
    matched_note = None
    mode = "baseline-only"
    base_cum_win = None
    cur_cum_win = None

    current_data = None
    if args.current_gsc or args.current_inspection:
        cur_gsc = json.loads(Path(args.current_gsc).read_text(encoding="utf-8")) if args.current_gsc else None
        if cur_gsc is not None:
            base_win, cur_win, mode = match_baseline_window(base_gsc, cur_gsc)
            if mode == "compare":
                baseline_window_key = base_win["key"]
                matched_note = (
                    "[weekly-report] Comparing equal-length windows (" + str(cur_win["length"]) + " days): baseline "
                    + describe_window(base_win) + "; current " + describe_window(cur_win)
                )
            else:
                base_cum_win = base_win
                cur_cum_win = cur_win
                # Keep the baseline period on its regular (non-cumulative) window when one exists.
                regular = [w for w in list_gsc_windows(base_gsc) if not w.get("cumulative")]
                if regular:
                    pref = [w for w in regular if w["key"] == "d28"] or regular
                    baseline_window_key = pref[0]["key"]
                matched_note = (
                    "[weekly-report] Current window is cumulative (" + describe_window(cur_win)
                    + "); reporting cumulative totals only, no baseline-vs-current deltas"
                )
    if mode in ("baseline-only", "compare"):
        base_cums = [w for w in list_gsc_windows(base_gsc) if w.get("cumulative") and w["start"]]
        base_cum_win = base_cums[0] if base_cums else None
    baseline_data = analyze_period(base_gsc, base_insp, base_leads, baseline_window_key)

    if args.current_gsc or args.current_inspection:
        cur_insp = json.loads(Path(args.current_inspection).read_text(encoding="utf-8")) if args.current_inspection else None
        cur_leads = Path(args.leads) if args.leads else None
        current_data = analyze_period(cur_gsc, cur_insp, cur_leads)
    elif args.leads and not args.baseline_leads:
        # If --leads is passed in baseline-only mode, attach it to baseline_data
        baseline_data = analyze_period(base_gsc, base_insp, Path(args.leads))

    if mode == "cumulative":
        current_data["cumulative_mode"] = True
        baseline_data["cumulative_mode"] = True
        current_data["cumulative"] = [{"traffic": current_data["traffic"]}] if current_data.get("traffic") else []
    baseline_data["cumulative"] = []
    if base_cum_win is not None and not (
        baseline_data.get("traffic") and baseline_data["traffic"]["d28"].get("window_key") == base_cum_win["key"]
    ):
        cum_data = analyze_period(base_gsc, None, None, base_cum_win["key"])
        if cum_data.get("traffic"):
            baseline_data["cumulative"].append({"traffic": cum_data["traffic"]})
    if current_data is not None:
        current_data.setdefault("cumulative", [])
        if mode != "cumulative":
            cur_windows = list_gsc_windows(cur_gsc) if cur_gsc is not None else []
            for w in cur_windows:
                if w.get("cumulative") and w["start"] and current_data.get("traffic") and \
                        current_data["traffic"]["d28"].get("window_key") != w["key"]:
                    cd = analyze_period(cur_gsc, None, None, w["key"])
                    if cd.get("traffic"):
                        current_data["cumulative"].append({"traffic": cd["traffic"]})

    if matched_note:
        print(matched_note)
    md = render_markdown_report(
        baseline_data=baseline_data,
        baseline_date=args.baseline_date,
        current_data=current_data,
        current_date=args.current_date,
    )
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(md, encoding="utf-8")
    print(f"[weekly-report] Wrote {out_path} ({len(md)} chars)")
    return 0


def _cli(argv=None) -> int:
    try:
        return main(argv)
    except WindowMismatchError as exc:
        print("[weekly-report] ERROR: " + str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(_cli())
