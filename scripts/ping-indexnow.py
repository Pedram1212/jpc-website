#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
IndexNow Instant Indexing Submitter for jpciran.com (Bing, ChatGPT Search, Yandex, etc.)
Reads sitemap.xml, auto-detects the 32-char lowercase hex <key>.txt file in repo root
(or accepts --key), supports --dry-run, and submits all canonical URLs to
https://api.indexnow.org/indexnow.
"""

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_HOST = "jpciran.com"
INDEXNOW_ENDPOINT = "https://api.indexnow.org/indexnow"
HEX32_RE = re.compile(r"^[0-9a-f]{32}$")


def detect_key_file(root_dir: Path) -> str:
    matches = []
    for p in sorted(root_dir.iterdir()):
        if p.is_file() and p.suffix == ".txt" and HEX32_RE.match(p.stem):
            content = p.read_text(encoding="utf-8").strip()
            if content == p.stem:
                matches.append(p.stem)
    if not matches:
        raise FileNotFoundError(
            f"No valid 32-char lowercase hex <key>.txt file found in {root_dir}"
        )
    if len(matches) > 1:
        raise RuntimeError(
            f"Multiple IndexNow key files found in {root_dir}: {matches}. Pass --key explicitly."
        )
    return matches[0]


def load_sitemap_urls(sitemap_path: Path) -> list:
    if not sitemap_path.is_file():
        raise FileNotFoundError(f"Sitemap not found: {sitemap_path}")
    tree = ET.parse(sitemap_path)
    root = tree.getroot()
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    urls = [
        loc.text.strip()
        for loc in root.findall(".//sm:loc", ns)
        if loc.text and loc.text.strip()
    ]
    if not urls:
        raise ValueError(f"No <loc> URLs found in {sitemap_path}")
    return urls


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Submit jpciran.com sitemap URLs to IndexNow (Bing & ChatGPT Search)."
    )
    parser.add_argument(
        "--key",
        help="32-char lowercase hex IndexNow key (auto-detected from <key>.txt in repo root if omitted).",
    )
    parser.add_argument(
        "--sitemap",
        default=str(ROOT_DIR / "sitemap.xml"),
        help="Path to sitemap.xml (default: repo root sitemap.xml).",
    )
    parser.add_argument(
        "--host",
        default=DEFAULT_HOST,
        help=f"Site host (default: {DEFAULT_HOST}).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate key, key file, and payload without sending HTTP request.",
    )
    args = parser.parse_args()

    key = args.key.strip() if args.key else detect_key_file(ROOT_DIR)
    if not HEX32_RE.match(key):
        print(f"ERROR: Key must be 32 lowercase hex characters, got: {key!r}", file=sys.stderr)
        return 1

    key_file = ROOT_DIR / f"{key}.txt"
    if not key_file.is_file() or key_file.read_text(encoding="utf-8").strip() != key:
        print(
            f"ERROR: Expected key file {key_file.name} containing only {key}",
            file=sys.stderr,
        )
        return 1

    urls = load_sitemap_urls(Path(args.sitemap))
    payload = {
        "host": args.host,
        "key": key,
        "keyLocation": f"https://{args.host}/{key}.txt",
        "urlList": urls,
    }

    if args.dry_run:
        print(f"[IndexNow DRY-RUN] Endpoint: {INDEXNOW_ENDPOINT}")
        print(f"[IndexNow DRY-RUN] Host: {payload['host']}")
        print(f"[IndexNow DRY-RUN] Key file verified: {key_file.name}")
        print(f"[IndexNow DRY-RUN] keyLocation: {payload['keyLocation']}")
        print(f"[IndexNow DRY-RUN] URLs ready to submit: {len(urls)}")
        print(f"[IndexNow DRY-RUN] Sample URLs: {urls[:3]} ... {urls[-2:]}")
        return 0

    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        INDEXNOW_ENDPOINT,
        data=body,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            status = resp.status
            resp_text = resp.read().decode("utf-8", errors="replace").strip()
            print(f"[IndexNow] Submitted {len(urls)} URLs -> HTTP {status} {resp_text}")
            return 0 if 200 <= status < 300 else 1
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace").strip()
        print(f"[IndexNow] HTTP Error {e.code}: {err_body}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"[IndexNow] Request failed: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
