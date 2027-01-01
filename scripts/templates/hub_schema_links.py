"""
CollectionPage JSON-LD for catalog hubs and contextual internal links to commercial pages.

Applied by scripts/build-seo.py after all pages are rendered and before sitemap hashing.
Both transformations are idempotent.
"""

import html
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

SITE_DOMAIN = "https://jpciran.com"

COLLECTION_HUBS = [
    "/products/",
    "/products/pneumatic-cylinders/",
    "/products/solenoid-valves/",
    "/products/air-preparation/",
    "/products/pneumatic-fittings/",
    "/products/pneumatic-tubing/",
    "/products/flow-control-valves/",
    "/products/pressure-regulators/",
    "/products/silencers-exhaust/",
    "/brands/bosch-rexroth/",
    "/brands/festo/",
    "/brands/jpc/",
    "/brands/norgren/",
    "/compare/",
]

FLOW = "/products/flow-control-valves/"
PRESSURE = "/products/pressure-regulators/"
SILENCERS = "/products/silencers-exhaust/"
AIR = "/products/air-preparation/"


def _s(*ids):
    return [f"/series/{i}/" for i in ids]


CYLINDERS = _s("festo-dsbc-d3", "jpc-advu", "jpc-mal", "jpc-sc")
VALVES = _s("jpc-3v210", "jpc-4v210", "jpc-4v330c", "norgren-v60", "norgren-v63", "rexroth-hf03-lg")
FITTINGS = _s(
    "festo-qs", "festo-qs-h", "festo-qsh", "festo-qsc", "festo-qss",
    "festo-qssf", "festo-qss-f", "festo-qs-reducing", "festo-qsl-h", "festo-qslv",
)
FRL = _s("norgren-bl72", "norgren-bl73", "norgren-bl74", "jpc-ac4010")

# Explicit, topically related source -> target links. A link is added only when the
# source page's main content does not already link to that target.
RELATED_LINKS = {
    # Homepage: remaining commercial series that the homepage does not yet link to.
    "/": _s(
        "jpc-3v210", "festo-qs-h", "festo-qsh", "festo-qsc", "festo-qss",
        "festo-qss-f", "festo-qs-reducing", "festo-qsl-h", "norgren-bl73", "norgren-bl74",
    ),

    # Category and brand hubs
    "/products/pneumatic-tubing/": _s("festo-qs", "festo-qs-h", "festo-qsh", "festo-qsl-h", "festo-qslv"),
    "/products/pneumatic-fittings/": _s("norgren-t40") + [FLOW, SILENCERS],
    "/products/solenoid-valves/": [SILENCERS, AIR],
    "/products/pneumatic-cylinders/": [FLOW, AIR, PRESSURE],
    "/brands/bosch-rexroth/": [SILENCERS, AIR],
    "/brands/festo/": [FLOW, AIR, PRESSURE],
    "/brands/jpc/": [FLOW, PRESSURE, AIR],
    "/brands/norgren/": [SILENCERS, PRESSURE, AIR] + _s("norgren-bl73"),
    "/compare/": [SILENCERS, PRESSURE, FLOW, AIR],

    # Related series
    "/series/festo-dsbc/": _s("festo-dsbc-d3", "jpc-sc", "jpc-advu") + [FLOW],
    "/series/festo-dsbc-d3/": _s("jpc-sc", "jpc-mal") + [FLOW],
    "/series/jpc-dnc/": CYLINDERS + [FLOW],
    "/series/jpc-advu/": _s("jpc-mal", "jpc-sc") + [FLOW],
    "/series/jpc-mal/": _s("jpc-advu", "jpc-sc") + [FLOW],
    "/series/jpc-sc/": _s("festo-dsbc-d3", "jpc-advu", "jpc-mal") + [FLOW],

    "/series/norgren-v61/": _s("norgren-v60", "norgren-v63", "rexroth-hf03-lg") + [SILENCERS],
    "/series/norgren-v60/": _s("norgren-v63", "jpc-4v210") + [SILENCERS],
    "/series/norgren-v63/": _s("norgren-v60", "jpc-4v330c", "rexroth-hf03-lg") + [SILENCERS],
    "/series/rexroth-hf03-lg/": _s("norgren-v60", "jpc-4v210") + [SILENCERS],
    "/series/jpc-4v220/": _s("jpc-3v210", "jpc-4v210", "jpc-4v330c", "norgren-v60") + [SILENCERS],
    "/series/jpc-4v210/": _s("jpc-3v210", "jpc-4v330c", "norgren-v60") + [SILENCERS],
    "/series/jpc-4v330c/": _s("jpc-3v210", "norgren-v63", "rexroth-hf03-lg") + [SILENCERS],
    "/series/jpc-3v210/": _s("jpc-4v210", "jpc-4v330c", "rexroth-hf03-lg") + [SILENCERS],

    "/series/festo-qs/": _s("festo-qs-h", "festo-qsh", "festo-qsc", "festo-qs-reducing"),
    "/series/festo-qs-h/": _s("festo-qs", "festo-qsh", "festo-qsl-h"),
    "/series/festo-qsh/": _s("festo-qs", "festo-qs-h", "festo-qslv"),
    "/series/festo-qsc/": _s("festo-qs", "festo-qsh") + [SILENCERS],
    "/series/festo-qss/": _s("festo-qssf", "festo-qss-f", "festo-qs"),
    "/series/festo-qssf/": _s("festo-qss-f", "festo-qss", "festo-qslv"),
    "/series/festo-qss-f/": _s("festo-qssf", "festo-qss", "festo-qsl-h"),
    "/series/festo-qs-reducing/": _s("festo-qs", "festo-qs-h", "festo-qslv"),
    "/series/festo-qsl-h/": _s("festo-qslv", "festo-qs-h", "festo-qs"),
    "/series/festo-qslv/": _s("festo-qsl-h", "festo-qsh", "festo-qs-reducing"),
    "/series/jpc-hvff/": [FLOW] + _s("festo-qs", "festo-qslv", "festo-qs-h"),

    "/series/norgren-bl72/": [AIR, PRESSURE] + _s("norgren-bl73", "norgren-bl74", "jpc-ac4010"),
    "/series/norgren-bl73/": [AIR, PRESSURE] + _s("norgren-bl72", "norgren-bl74", "jpc-ac4010"),
    "/series/norgren-bl74/": [AIR, PRESSURE] + _s("norgren-bl72", "norgren-bl73", "jpc-ac4010"),
    "/series/jpc-ac4010/": [AIR, PRESSURE] + _s("norgren-bl72", "norgren-bl73", "norgren-bl74"),
    "/series/norgren-t40/": [SILENCERS] + _s("jpc-4v210", "norgren-v60"),

    # Selected published product pages (two to four related links each)
    "/product/festo-dsbc-32-20-ppva-n3/": _s("festo-dsbc-d3", "jpc-advu") + [FLOW],
    "/product/festo-dsbc-50-250-ppva-n3/": _s("jpc-sc", "festo-dsbc-d3") + [FLOW],
    "/product/festo-dsbc-32-100-d3-ppva-n3/": _s("jpc-sc", "jpc-advu") + [FLOW],
    "/product/jpc-dnc-63-200-ppv-a/": _s("jpc-sc", "festo-dsbc-d3", "jpc-mal") + [FLOW],
    "/product/jpc-advu-40-50-pa/": _s("jpc-mal") + [FLOW],
    "/product/jpc-mal-25x100-ca/": _s("jpc-advu") + [FLOW],
    "/product/festo-qs-4/": _s("festo-qs-h", "festo-qsh", "festo-qsc"),
    "/product/festo-qs-6-100/": _s("festo-qs-h", "festo-qsl-h", "festo-qss"),
    "/product/festo-qs-8/": _s("festo-qsh", "festo-qs-reducing", "festo-qslv"),
    "/product/festo-qss-6/": _s("festo-qssf", "festo-qss-f"),
    "/product/festo-qssf-1-4-8-b/": _s("festo-qss-f", "festo-qss"),
    "/product/festo-qslv-g1-8-6-100/": _s("festo-qsl-h", "festo-qs-reducing") + [FLOW],
    "/product/jpc-hvff-asc-set/": [FLOW] + _s("festo-qs", "festo-qss", "festo-qsl-h"),
    "/product/norgren-v61b413a-a213jh/": _s("norgren-v60", "norgren-v63") + [SILENCERS, AIR],
    "/product/jpc-4v220-08-220ac/": _s("jpc-4v210", "jpc-4v330c", "jpc-3v210") + [SILENCERS],
    "/product/jpc-4v210-08-24dc/": _s("jpc-3v210", "norgren-v60") + [SILENCERS],
    "/product/bosch-rexroth-aventics-0820055051/": _s("norgren-v63", "jpc-4v330c") + [SILENCERS],
    "/product/norgren-bl72-201ga/": [AIR, PRESSURE] + _s("norgren-bl73", "norgren-bl74"),
    "/product/norgren-bl74-401g/": [AIR, PRESSURE] + _s("norgren-bl72", "norgren-bl73"),
    "/product/jpc-ac4010-04-d/": [AIR, PRESSURE] + _s("norgren-bl73", "norgren-bl72"),
    "/product/norgren-t40c2800/": [SILENCERS] + _s("norgren-v60", "jpc-3v210"),

    # Guides and comparisons
    "/guides/iso-15552-pneumatic-cylinder-guide/": _s("festo-dsbc-d3", "jpc-sc") + [FLOW],
    "/guides/solenoid-valve-selection-guide/": VALVES + [SILENCERS],
    "/guides/frl-air-preparation-guide/": [AIR, PRESSURE, SILENCERS] + FRL,
    "/guides/pneumatic-tubing-fittings-guide/": FITTINGS + [FLOW],
    "/guides/pneumatic-troubleshooting-guide/": [PRESSURE, FLOW, AIR, SILENCERS]
    + _s("festo-qsc", "norgren-t40", "jpc-ac4010", "norgren-bl73"),
    "/guides/pneumatic-cross-reference-guide/": _s(
        "festo-dsbc-d3", "jpc-sc", "jpc-advu", "jpc-mal", "jpc-3v210",
        "jpc-4v330c", "norgren-v60", "norgren-v63", "rexroth-hf03-lg",
    ),
    "/guides/": [AIR, PRESSURE, FLOW, SILENCERS],
    "/compare/festo-dsbc-vs-iso-15552-cylinders/": _s("jpc-sc", "jpc-advu", "jpc-mal"),
    "/compare/festo-mfh-vs-jpc-4v-solenoid-valves/": _s("jpc-3v210", "jpc-4v330c", "norgren-v60"),
    "/compare/festo-vuvg-vs-compact-manifold-valves/": _s("norgren-v63", "jpc-4v330c", "rexroth-hf03-lg"),
    "/compare/festo-ms-vs-jpc-frl-air-preparation/": [AIR, PRESSURE, SILENCERS],
    "/compare/rexroth-aventics-hf03-lg-0820055051-replacement/": _s("norgren-v60", "norgren-v63", "jpc-4v210"),

    # Root pages
    "/pneumatic-cylinder-buying-guide.html": CYLINDERS + [FLOW],
    "/pneumatic-cylinders.html": _s("jpc-advu", "jpc-mal", "jpc-sc", "festo-dsbc-d3") + [FLOW],
    "/solenoid-valve-guide.html": _s("jpc-3v210", "jpc-4v330c", "norgren-v60", "norgren-v63", "rexroth-hf03-lg") + [SILENCERS],
    "/solenoid-valves.html": _s("jpc-3v210", "jpc-4v330c", "norgren-v60", "norgren-v63") + [SILENCERS],
    "/frl-accessories.html": [AIR, PRESSURE, FLOW, SILENCERS]
    + _s("norgren-bl73", "norgren-bl74", "norgren-t40", "festo-qsc", "festo-qss-f", "festo-qsl-h"),
    "/festo-cross-reference.html": _s("festo-dsbc-d3", "jpc-advu", "jpc-mal", "norgren-v63", "jpc-3v210"),
    "/what-is-pneumatics-jpc.html": [AIR, PRESSURE, FLOW, SILENCERS] + _s("jpc-advu", "jpc-mal"),
    "/pneumatics-lalehzar-tehran.html": [FLOW, PRESSURE, SILENCERS] + _s("jpc-3v210", "jpc-sc"),
}

LINK_START = "<!-- RELATED_CATALOG_LINKS_START -->"
LINK_END = "<!-- RELATED_CATALOG_LINKS_END -->"
LINK_BLOCK_RE = re.compile(re.escape(LINK_START) + r".*?" + re.escape(LINK_END) + r"\n", re.S)
SUPPLIER_MARKER = "  <!-- SECTION L — SUPPLIER & ENGINEERING SUPPORT BLOCK -->"
JSONLD_RE = re.compile(r'(<script\s+type="application/ld\+json"[^>]*>)(.*?)(<\/script>)', re.S)


def path_to_file(root: Path, path: str) -> Path:
    rel = path.lstrip("/")
    if not rel or rel.endswith("/"):
        rel += "index.html"
    return root / rel


def _title(content: str) -> str:
    m = re.search(r"<title>(.*?)</title>", content, re.S)
    if not m:
        raise ValueError("Page has no <title>")
    title = html.unescape(m.group(1)).strip()
    # Drop the trailing site/SEO segments; keep the descriptive first segment.
    return title.split(" | ")[0].strip()


def _h1(content: str) -> str:
    m = re.search(r"<h1[^>]*>(.*?)</h1>", content, re.S)
    if not m:
        raise ValueError("Page has no <h1>")
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", m.group(1))).split())


def _meta_description(content: str) -> str:
    m = re.search(r'<meta\s+name="description"\s+content="([^"]*)"', content)
    if not m:
        raise ValueError("Page has no meta description")
    return html.unescape(m.group(1)).strip()


def anchor_for(target: str, target_html: str) -> str:
    """Descriptive anchor derived from the target page's real <title>."""
    title = _title(target_html)
    if target in (FLOW, PRESSURE, SILENCERS, AIR):
        # Category titles list several series in parentheses; the leading phrase
        # is the category name itself.
        title = title.split(" (")[0].strip()
    return title


def add_collection_page(content: str, path: str) -> str:
    expected = f"{SITE_DOMAIN}{path}"
    canon = re.search(r'<link\s+rel="canonical"\s+href="([^"]+)"', content)
    if not canon or html.unescape(canon.group(1)) != expected:
        raise ValueError(f"{path}: unexpected canonical URL")

    blocks = list(JSONLD_RE.finditer(content))
    for m in blocks:
        doc = json.loads(m.group(2))
        graph = doc.get("@graph") if isinstance(doc, dict) else None
        if not isinstance(graph, list):
            continue
        lists = [i for i, n in enumerate(graph) if isinstance(n, dict) and n.get("@type") == "ItemList"]
        if not lists:
            continue
        idx = lists[0]
        item_id = graph[idx].get("@id")
        if not item_id:
            raise ValueError(f"{path}: ItemList has no @id")
        node = {
            "@type": "CollectionPage",
            "@id": f"{expected}#collection",
            "name": _h1(content),
            "url": expected,
            "inLanguage": "fa-IR",
            "description": _meta_description(content),
            "isPartOf": {"@id": f"{SITE_DOMAIN}/#website"},
            "publisher": {"@id": f"{SITE_DOMAIN}/#organization"},
            "mainEntity": {"@id": item_id},
        }
        existing = [i for i, n in enumerate(graph) if isinstance(n, dict) and n.get("@type") == "CollectionPage"]
        if existing:
            graph[existing[0]] = node
        else:
            graph.insert(idx, node)
        body = "\n" + json.dumps(doc, ensure_ascii=False, indent=2).replace("</", "<\\/") + "\n  "
        return content[:m.start()] + m.group(1) + body + m.group(3) + content[m.end():]
    raise ValueError(f"{path}: no ItemList found for CollectionPage")


class _LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.depth = 0
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        if tag == "main":
            self.depth += 1
        elif tag == "a" and self.depth:
            href = dict(attrs).get("href")
            if href:
                self.hrefs.append(href)

    def handle_endtag(self, tag):
        if tag == "main" and self.depth:
            self.depth -= 1


def main_link_paths(content: str, source: str) -> set:
    parser = _LinkParser()
    parser.feed(content)
    out = set()
    for href in parser.hrefs:
        u = urlparse(urljoin(SITE_DOMAIN + source, href))
        if u.netloc == "jpciran.com":
            out.add(unquote(u.path))
    return out


def apply_related_links(content: str, source: str, target_pages: dict) -> str:
    content = LINK_BLOCK_RE.sub("", content)
    wanted = RELATED_LINKS.get(source, [])
    if not wanted:
        return content
    existing = main_link_paths(content, source)
    chosen = []
    for t in wanted:
        if t == source or t in existing or t in chosen:
            continue
        chosen.append(t)
    if not chosen:
        return content

    items = []
    for t in chosen:
        if t not in target_pages:
            raise ValueError(f"{source}: link target does not exist: {t}")
        anchor = html.escape(anchor_for(t, target_pages[t]), quote=True)
        items.append(
            f'          <li><a href="{html.escape(t, quote=True)}" '
            f'style="color: #087F8C; font-weight: 600; text-decoration: underline;">{anchor}</a></li>'
        )
    block = (
        f"{LINK_START}\n"
        '  <section class="section" id="related-catalog-links" style="padding: 1.75rem 0;">\n'
        '    <div class="container">\n'
        '      <h2 style="font-size: 1.15rem; font-weight: 800; color: #10243A; margin: 0 0 0.75rem;">'
        "دسته‌بندی‌ها و سری‌های مرتبط</h2>\n"
        '      <ul style="display: flex; flex-wrap: wrap; gap: 0.5rem 1.5rem; margin: 0; padding-inline-start: 1.25rem; line-height: 1.9;">\n'
        + "\n".join(items)
        + "\n      </ul>\n"
        "    </div>\n"
        "  </section>\n"
        f"{LINK_END}\n"
    )
    if SUPPLIER_MARKER in content:
        pos = content.index(SUPPLIER_MARKER)
    else:
        m = re.search(r"[ \t]*</main>", content)
        if not m:
            raise ValueError(f"{source}: no </main>")
        pos = m.start()
    return content[:pos] + block + content[pos:]


def apply_hub_schema_and_links(root: Path) -> dict:
    targets = sorted({t for ts in RELATED_LINKS.values() for t in ts})
    target_pages = {}
    for t in targets:
        f = path_to_file(root, t)
        if not f.is_file():
            raise FileNotFoundError(f"Link target does not exist: {t}")
        target_pages[t] = f.read_text(encoding="utf-8")

    for path in sorted(set(COLLECTION_HUBS) | set(RELATED_LINKS)):
        f = path_to_file(root, path)
        if not f.is_file():
            raise FileNotFoundError(f"Source page does not exist: {path}")
        original = f.read_text(encoding="utf-8")
        content = original
        if path in COLLECTION_HUBS:
            content = add_collection_page(content, path)
        content = apply_related_links(content, path, target_pages)
        if content != original:
            f.write_text(content, encoding="utf-8")
    return {"collections": len(COLLECTION_HUBS), "link_sources": len(RELATED_LINKS)}
