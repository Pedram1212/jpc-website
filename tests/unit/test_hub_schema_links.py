#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Unit tests for hub CollectionPage JSON-LD and contextual catalog links."""

import json
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR / "scripts"))

from templates import hub_schema_links as h  # noqa: E402

FORBIDDEN = {"Product", "ProductGroup", "Offer", "AggregateOffer", "AggregateRating", "Review", "OfferCatalog"}


def _types(o):
    if isinstance(o, dict):
        t = o.get("@type")
        for x in (t if isinstance(t, list) else [t]):
            if x:
                yield x
        for v in o.values():
            yield from _types(v)
    elif isinstance(o, list):
        for v in o:
            yield from _types(v)


class TestHubSchemaAndLinks(unittest.TestCase):
    def test_hubs_have_valid_collection_pages(self):
        self.assertEqual(len(h.COLLECTION_HUBS), 14)
        for path in h.COLLECTION_HUBS:
            content = h.path_to_file(ROOT_DIR, path).read_text(encoding="utf-8")
            graph = []
            for m in h.JSONLD_RE.finditer(content):
                doc = json.loads(m.group(2))
                graph.extend(doc.get("@graph", [doc]))
            collections = [n for n in graph if n.get("@type") == "CollectionPage"]
            self.assertEqual(len(collections), 1, path)
            c = collections[0]
            url = h.SITE_DOMAIN + path
            self.assertEqual(c["url"], url, path)
            self.assertTrue(c["name"] and c["description"], path)
            self.assertEqual(c["inLanguage"], "fa-IR", path)
            self.assertEqual(c["isPartOf"], {"@id": h.SITE_DOMAIN + "/#website"}, path)
            items = {n.get("@id"): n for n in graph if n.get("@type") == "ItemList"}
            self.assertIn(c["mainEntity"]["@id"], items, path)
            self.assertTrue(any(n.get("@type") == "BreadcrumbList" for n in graph), path)
            self.assertFalse(set(_types(c)) & FORBIDDEN, path)
            self.assertFalse(set(_types(items[c["mainEntity"]["@id"]])) & FORBIDDEN, path)
            self.assertEqual(h.add_collection_page(content, path), content, path)

    def test_related_links_are_idempotent_and_targets_are_public_hubs(self):
        targets = {t for ts in h.RELATED_LINKS.values() for t in ts}
        pages = {}
        for t in targets:
            self.assertTrue(t.startswith("/series/") or t.startswith("/products/"), t)
            pages[t] = h.path_to_file(ROOT_DIR, t).read_text(encoding="utf-8")
        for source, ts in h.RELATED_LINKS.items():
            content = h.path_to_file(ROOT_DIR, source).read_text(encoding="utf-8")
            self.assertEqual(h.apply_related_links(content, source, pages), content, source)
            linked = h.main_link_paths(content, source)
            for t in ts:
                if t != source:
                    self.assertIn(t, linked, f"{source} -> {t}")


if __name__ == "__main__":
    unittest.main()
