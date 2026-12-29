#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JPC Iran - Redirect Verification Harness (local & live deployment)
Zero-dependency Python 3 stdlib script.

Usage:
  # Local test (parses vercel.json, starts local HTTP server applying redirects):
  python3 scripts/test-redirects.py

  # Live deployment test (does not follow redirects automatically):
  python3 scripts/test-redirects.py --base-url https://jpciran.com [--cookie-file cookies.txt]
"""

import argparse
import concurrent.futures
import http.client
import http.cookiejar
import http.server
import json
import mimetypes
import re
import socketserver
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SITE_ORIGIN = "https://jpciran.com"
VERCEL_JSON_PATH = ROOT_DIR / "vercel.json"
SITEMAP_PATH = ROOT_DIR / "sitemap.xml"

SAMPLE_ASSETS = [
    "/assets/css/styles.css",
    "/assets/js/app.js",
    "/sitemap.xml",
    "/robots.txt",
    "/favicon.svg",
]

CANONICAL_LINK_RE = re.compile(
    r'<link\b[^>]*\brel=["\']canonical["\'][^>]*>',
    re.IGNORECASE,
)
HREF_ATTR_RE = re.compile(r'\bhref=["\']([^"\']+)["\']', re.IGNORECASE)
PARAM_TOKEN_RE = re.compile(r":([A-Za-z_][A-Za-z0-9_]*)")


def compile_path_to_regexp(pattern: str) -> re.Pattern:
    """
    Compile the subset of Vercel path-to-regexp patterns used in vercel.json:
      - Literal path segments (e.g. /index.html, /products/index.html)
      - Single-segment named parameters :name (matches [^/]+)
      - Catch-all wildcard (.*)
    """
    tokens = re.split(r"(:[A-Za-z_][A-Za-z0-9_]*|\(\.\*\))", pattern)
    parts = ["^"]
    for tok in tokens:
        if not tok:
            continue
        if tok == "(.*)":
            parts.append("(.*)")
        elif tok.startswith(":"):
            name = tok[1:]
            parts.append(f"(?P<{name}>[^/]+)")
        else:
            parts.append(re.escape(tok))
    parts.append("$")
    return re.compile("".join(parts))


def apply_destination_params(destination: str, match: re.Match) -> str:
    """Substitute :param tokens in a Vercel redirect/rewrite destination."""
    group_dict = match.groupdict()

    def _repl(m: re.Match) -> str:
        key = m.group(1)
        if key not in group_dict:
            raise ValueError(f"Destination references unknown parameter ':{key}'")
        return group_dict[key]

    return PARAM_TOKEN_RE.sub(_repl, destination)


def match_vercel_rule(path: str, compiled_rules: list):
    """
    Match a URL path (without query string) against compiled Vercel rules.
    Returns (rule_dict, resolved_destination_path) or None.
    """
    for rule, regex in compiled_rules:
        m = regex.match(path)
        if m:
            dest = apply_destination_params(rule["destination"], m)
            return rule, dest
    return None


def build_redirect_location(dest_path: str, query_string: str) -> str:
    """Append incoming query string to a redirect destination (Vercel behavior)."""
    if not query_string:
        return dest_path
    sep = "&" if "?" in dest_path else "?"
    return f"{dest_path}{sep}{query_string}"


def redirect_status_code(rule: dict) -> int:
    """Return HTTP status code for a Vercel redirect rule (permanent:true -> 308)."""
    if "statusCode" in rule and rule["statusCode"] is not None:
        return int(rule["statusCode"])
    return 308 if rule.get("permanent") else 307


def parse_sitemap_urls(sitemap_path: Path = SITEMAP_PATH) -> list:
    """Return list of all <loc> URLs from sitemap.xml."""
    xml_text = sitemap_path.read_text(encoding="utf-8")
    root = ET.fromstring(xml_text)
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    locs = root.findall(".//sm:loc", ns) or root.findall(".//loc")
    return [el.text.strip() for el in locs if el.text and el.text.strip()]


def load_vercel_config(vercel_path: Path = VERCEL_JSON_PATH) -> dict:
    return json.loads(vercel_path.read_text(encoding="utf-8"))


def index_html_variant(clean_path: str) -> str:
    """Given a directory-style clean path ('/' or '/foo/'), return its '/index.html' variant."""
    if clean_path == "/":
        return "/index.html"
    if clean_path.endswith("/"):
        return f"{clean_path}index.html"
    return clean_path


def extract_canonical_from_html(html_text: str):
    """Extract the href of <link rel='canonical'> from HTML text, or None."""
    m_link = CANONICAL_LINK_RE.search(html_text)
    if not m_link:
        return None
    m_href = HREF_ATTR_RE.search(m_link.group(0))
    return m_href.group(1).strip() if m_href else None


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def make_opener(cookie_file: str = None) -> urllib.request.OpenerDirector:
    handlers = [_NoRedirectHandler()]
    if cookie_file:
        jar = http.cookiejar.MozillaCookieJar()
        jar.load(cookie_file, ignore_discard=True, ignore_expires=True)
        handlers.append(urllib.request.HTTPCookieProcessor(jar))
    return urllib.request.build_opener(*handlers)


def fetch_no_redirect(opener: urllib.request.OpenerDirector, url: str, timeout: float = 15.0) -> tuple:
    """
    Perform GET request without following redirects.
    Returns (status_code, headers_dict_lower, body_bytes).
    """
    req = urllib.request.Request(url, headers={"User-Agent": "JPC-Redirect-Tester/1.0"})
    try:
        with opener.open(req, timeout=timeout) as resp:
            status = resp.getcode()
            headers = {k.lower(): v for k, v in resp.headers.items()}
            body = resp.read()
            return status, headers, body
    except urllib.error.HTTPError as err:
        status = err.code
        headers = {k.lower(): v for k, v in err.headers.items()}
        body = err.read() if err.fp else b""
        return status, headers, body


class _ThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def start_local_vercel_server(root_dir: Path, vercel_config: dict) -> tuple:
    """
    Start a local HTTP server implementing vercel.json redirects and rewrites
    before serving static files from root_dir.
    Returns (server, thread, base_url).
    """
    compiled_redirects = [
        (r, compile_path_to_regexp(r["source"]))
        for r in vercel_config.get("redirects", [])
    ]
    compiled_rewrites = [
        (r, compile_path_to_regexp(r["source"]))
        for r in vercel_config.get("rewrites", [])
    ]

    class VercelStaticHandler(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format, *args):
            # Silence request logging during test runs
            return

        def do_GET(self):
            parsed = urllib.parse.urlsplit(self.path)
            req_path = parsed.path
            req_query = parsed.query

            # 1. Apply redirects first (Vercel rule order)
            redir_match = match_vercel_rule(req_path, compiled_redirects)
            if redir_match:
                rule, dest_path = redir_match
                code = redirect_status_code(rule)
                location = build_redirect_location(dest_path, req_query)
                self.send_response(code)
                self.send_header("Location", location)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return

            # 2. Apply rewrites next
            serve_path = req_path
            rewr_match = match_vercel_rule(req_path, compiled_rewrites)
            if rewr_match:
                _, serve_path = rewr_match

            # 3. Resolve static file on disk
            rel = urllib.parse.unquote(serve_path).lstrip("/")
            fs_target = (root_dir / rel).resolve()
            try:
                fs_target.relative_to(root_dir.resolve())
            except ValueError:
                self.send_response(403)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return

            if fs_target.is_dir():
                fs_target = fs_target / "index.html"

            if not fs_target.is_file():
                self.send_response(404)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return

            data = fs_target.read_bytes()
            ctype, _ = mimetypes.guess_type(str(fs_target))
            if not ctype:
                if fs_target.suffix == ".svg":
                    ctype = "image/svg+xml"
                else:
                    ctype = "application/octet-stream"
            if ctype.startswith("text/") or ctype in ("application/javascript", "application/xml", "image/svg+xml"):
                ctype = f"{ctype}; charset=utf-8"

            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    server = _ThreadingHTTPServer(("127.0.0.1", 0), VercelStaticHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread, f"http://127.0.0.1:{port}"


def _location_matches(actual_location: str, expected_path_with_query: str, base_url: str, live_mode: bool) -> bool:
    if actual_location == expected_path_with_query:
        return True
    if live_mode:
        # Allow absolute Location matching the same base_url origin
        base_clean = base_url.rstrip("/")
        if actual_location == f"{base_clean}{expected_path_with_query}":
            return True
    return False


def run_redirect_checks(
    base_url: str,
    sitemap_urls: list,
    opener: urllib.request.OpenerDirector,
    live_mode: bool = False,
    workers: int = 8,
) -> dict:
    """Run all redirect, canonical, query-preservation, legacy, and asset checks concurrently."""
    base_clean = base_url.rstrip("/")
    dir_urls = []
    legacy_urls = []
    for full_url in sitemap_urls:
        path = urllib.parse.urlsplit(full_url).path or "/"
        if path.endswith("/"):
            dir_urls.append((full_url, path))
        else:
            legacy_urls.append((full_url, path))

    failures = []
    stats = {
        "dir_redirects_checked": 0,
        "targets_checked": 0,
        "query_checks": 0,
        "legacy_checked": 0,
        "assets_checked": 0,
        "favicon_ico_checked": 0,
    }

    def check_dir_url(item):
        full_url, clean_path = item
        errs = []
        idx_path = index_html_variant(clean_path)

        # 1. /index.html variant must return 308 -> clean_path
        st, hdrs, _ = fetch_no_redirect(opener, f"{base_clean}{idx_path}")
        loc = hdrs.get("location", "")
        if st != 308:
            errs.append(f"REDIRECT {idx_path}: expected 308, got {st} (Location={loc!r})")
        elif not _location_matches(loc, clean_path, base_clean, live_mode):
            errs.append(f"REDIRECT {idx_path}: expected Location={clean_path!r}, got {loc!r}")

        # 2. Target clean_path must return 200 (no loop) with matching canonical
        st2, hdrs2, body2 = fetch_no_redirect(opener, f"{base_clean}{clean_path}")
        if st2 != 200:
            errs.append(f"TARGET {clean_path}: expected 200 (no loop), got {st2} (Location={hdrs2.get('location', '')!r})")
        else:
            html_txt = body2.decode("utf-8", errors="replace")
            canon = extract_canonical_from_html(html_txt)
            if canon != full_url:
                errs.append(f"CANONICAL {clean_path}: expected {full_url!r}, got {canon!r}")
        return errs

    def check_query_preservation(clean_path: str, query: str):
        errs = []
        idx_path = index_html_variant(clean_path)
        expected_loc = f"{clean_path}?{query}"
        st, hdrs, _ = fetch_no_redirect(opener, f"{base_clean}{idx_path}?{query}")
        loc = hdrs.get("location", "")
        if st != 308:
            errs.append(f"QUERY {idx_path}?{query}: expected 308, got {st}")
        elif not _location_matches(loc, expected_loc, base_clean, live_mode):
            errs.append(f"QUERY {idx_path}?{query}: expected Location={expected_loc!r}, got {loc!r}")
        return errs

    def check_legacy_url(item):
        full_url, path = item
        errs = []
        st, hdrs, body = fetch_no_redirect(opener, f"{base_clean}{path}")
        if st != 200:
            errs.append(f"LEGACY {path}: expected 200 (not redirected), got {st} (Location={hdrs.get('location', '')!r})")
        else:
            canon = extract_canonical_from_html(body.decode("utf-8", errors="replace"))
            if canon != full_url:
                errs.append(f"LEGACY CANONICAL {path}: expected {full_url!r}, got {canon!r}")
        return errs

    def check_asset(asset_path: str):
        errs = []
        st, hdrs, _ = fetch_no_redirect(opener, f"{base_clean}{asset_path}")
        if st != 200:
            errs.append(f"ASSET {asset_path}: expected 200 (not redirected), got {st} (Location={hdrs.get('location', '')!r})")
        return errs

    # Representative query-string preservation test cases (home, hub, category, brand, series, product, compare, guide)
    query_samples = [
        ("/", "q=dsbc&utm_source=test"),
        ("/products/", "category=valves"),
        ("/products/pneumatic-cylinders/", "bore=63&stroke=200"),
        ("/brands/festo/", "ref=direct"),
        ("/series/festo-dsbc/", "page=1"),
        ("/product/festo-dsbc-32-100-ppva-n3/", "qty=5"),
        ("/compare/", "a=1&b=2"),
        ("/guides/", "topic=iso"),
    ]
    dir_path_set = {p for _, p in dir_urls}
    query_samples = [(p, q) for p, q in query_samples if p in dir_path_set]

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        fut_dirs = [ex.submit(check_dir_url, item) for item in dir_urls]
        fut_queries = [ex.submit(check_query_preservation, p, q) for p, q in query_samples]
        fut_legacy = [ex.submit(check_legacy_url, item) for item in legacy_urls]
        fut_assets = [ex.submit(check_asset, ap) for ap in SAMPLE_ASSETS]
        fut_favicon = ex.submit(check_asset, "/favicon.ico") if live_mode else None

        for f in fut_dirs:
            stats["dir_redirects_checked"] += 1
            stats["targets_checked"] += 1
            failures.extend(f.result())
        for f in fut_queries:
            stats["query_checks"] += 1
            failures.extend(f.result())
        for f in fut_legacy:
            stats["legacy_checked"] += 1
            failures.extend(f.result())
        for f in fut_assets:
            stats["assets_checked"] += 1
            failures.extend(f.result())
        if fut_favicon is not None:
            stats["favicon_ico_checked"] = 1
            failures.extend(fut_favicon.result())

    return {
        "passed": len(failures) == 0,
        "stats": stats,
        "failures": failures,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Verify JPC Iran /index.html -> clean URL redirects.")
    parser.add_argument(
        "--base-url",
        default=None,
        help="Live deployment base URL (e.g. https://jpciran.com). Omit for local vercel.json server test.",
    )
    parser.add_argument(
        "--cookie-file",
        default=None,
        help="Optional Netscape cookie jar file for authenticated preview deployments.",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=8,
        help="Number of concurrent worker threads (default: 8).",
    )
    args = parser.parse_args(argv)

    sitemap_urls = parse_sitemap_urls(SITEMAP_PATH)
    opener = make_opener(args.cookie_file)

    server = None
    live_mode = bool(args.base_url)
    try:
        if live_mode:
            base_url = args.base_url.rstrip("/")
            mode_label = f"LIVE ({base_url})"
        else:
            vcfg = load_vercel_config(VERCEL_JSON_PATH)
            server, _, base_url = start_local_vercel_server(ROOT_DIR, vcfg)
            mode_label = f"LOCAL ({base_url}, vercel.json)"

        result = run_redirect_checks(
            base_url=base_url,
            sitemap_urls=sitemap_urls,
            opener=opener,
            live_mode=live_mode,
            workers=max(1, args.workers),
        )
    finally:
        if server is not None:
            server.shutdown()
            server.server_close()

    st = result["stats"]
    print("=" * 72)
    print(f"JPC REDIRECT VERIFICATION SUMMARY — {mode_label}")
    print("=" * 72)
    print(f"Directory /index.html -> 308 redirects checked : {st['dir_redirects_checked']}")
    print(f"Clean target 200 + canonical + no-loop checked : {st['targets_checked']}")
    print(f"Query-string preservation checks               : {st['query_checks']}")
    print(f"Legacy .html pages (no redirect, 200) checked  : {st['legacy_checked']}")
    print(f"Sample static assets (no redirect, 200) checked: {st['assets_checked']}")
    if live_mode:
        print(f"Live /favicon.ico 200 check                    : {st['favicon_ico_checked']}")
    print(f"Failures                                       : {len(result['failures'])}")
    if result["failures"]:
        print("-" * 72)
        for err in result["failures"][:40]:
            print(f"  [FAIL] {err}")
        if len(result["failures"]) > 40:
            print(f"  ... and {len(result['failures']) - 40} more failures")
    print("=" * 72)
    print("RESULT: PASS" if result["passed"] else "RESULT: FAIL")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
