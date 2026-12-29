#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JPC Iran — Automated Playwright Browser E2E Regression Suite
Covers:
  1. Homepage RFQ journey (search, add, set qty 5, drawer hrefs, populate form, submit dispatch links)
  2. Product-page RFQ journey (add, set qty 5, drawer primary WhatsApp & email hrefs, transfer to /#inquiry,
     direct arrival at /#inquiry without clobbering user text, submit dispatch links)
  3. Multi-item basket across product drawer, /#inquiry form, and post-submit dispatch links + long mailto fallback
  4. Non-product drawer pages (/guides/ without products-data.js, and /series/) carrying the full basket
  5. Zero POST requests and absence of dishonest phrase «در سامانه ثبت گردید»
  6. Quick-view modal equivalence guard (non-63x200 DSBC never shows JPC-DNC-63-200-PPV-A) & non-null flowRate

Safety:
  - Uses strictly synthetic customer data (TEST-E2E-SYNTHETIC, 00000000000).
  - Blocks all external hosts via context.route.
  - Never navigates to wa.me or mailto:; inspects href attributes only.
"""

import argparse
import json
import os
import re
import sys
import unittest
from pathlib import Path
from urllib.parse import unquote, urlparse

from playwright.sync_api import sync_playwright

BASE_URL = os.environ.get("JPC_E2E_BASE_URL", "http://127.0.0.1:8000").rstrip("/")


def _launch_browser(p):
    chrome_env = os.environ.get("CHROME_PATH", "").strip()
    if chrome_env:
        return p.chromium.launch(executable_path=chrome_env, headless=True)
    default_chrome = "/usr/bin/google-chrome"
    if Path(default_chrome).is_file():
        return p.chromium.launch(executable_path=default_chrome, headless=True)
    return p.chromium.launch(headless=True)


def has_item_qty(text, code, qty):
    """True only if the exact model code is followed on the same line by the exact quantity."""
    c = re.escape(code)
    pats = [
        rf"{c} \(×{qty}\)",
        rf"{c}[^\n]*تعداد: {qty} عدد",
    ]
    return any(re.search(p, text or "") for p in pats)


def payload_of(href):
    """Return the decoded message payload (text= or body=) of a WhatsApp/mailto href."""
    m = re.search(r"[?&](?:text|body)=(.*)$", href or "", flags=re.S)
    return unquote(m.group(1)) if m else ""


class JpcE2ERegressionTests(unittest.TestCase):
    def assertItemQty(self, text, code, qty, label=""):
        self.assertTrue(has_item_qty(text, code, qty), f"{label}: expected {code} x{qty} in: {text[:600]!r}")

    @classmethod
    def setUpClass(cls):
        cls._pw = sync_playwright().start()
        cls.browser = _launch_browser(cls._pw)
        cls.allowed_origin = f"{urlparse(BASE_URL).scheme}://{urlparse(BASE_URL).netloc}"

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls._pw.stop()

    def _new_isolated_page(self):
        ctx = self.browser.new_context(viewport={"width": 1366, "height": 900}, locale="fa-IR")
        non_get_requests = []
        blocked_external = []

        def route_handler(route):
            req = route.request
            parsed = urlparse(req.url)
            origin = f"{parsed.scheme}://{parsed.netloc}"
            if parsed.scheme in ("http", "https") and origin != self.allowed_origin:
                blocked_external.append(req.url)
                route.abort()
                return
            route.continue_()

        ctx.route("**/*", route_handler)
        page = ctx.new_page()
        page.on(
            "request",
            lambda r: non_get_requests.append((r.method, r.url))
            if r.method not in ("GET", "HEAD")
            else None,
        )
        return ctx, page, non_get_requests

    def _open_drawer_if_closed(self, page):
        drawer = page.locator("#rfq-drawer")
        if drawer.get_attribute("aria-hidden") != "false":
            openers = page.locator(".js-open-rfq-drawer")
            for i in range(openers.count()):
                if openers.nth(i).is_visible():
                    openers.nth(i).click()
                    break
            page.wait_for_timeout(400)

    # 1. Homepage journey
    def test_01_homepage_rfq_journey(self):
        ctx, page, non_get = self._new_isolated_page()
        try:
            page.goto(f"{BASE_URL}/", wait_until="domcontentloaded")
            page.evaluate("() => localStorage.clear()")
            page.reload(wait_until="networkidle")

            # Search & add DSBC-32-200-PPVA-N3
            page.fill("#hero-quick-search-input", "FESTO-DSBC-32-200-PPVA-N3")
            page.wait_for_timeout(500)
            add_btn = page.locator('#catalog-products-grid .js-add-rfq-btn[data-id="festo-dsbc-32-200-ppva-n3"]').first
            add_btn.click()
            page.wait_for_timeout(300)

            # Open drawer, set qty to 5
            self._open_drawer_if_closed(page)
            qty_in = page.locator("#rfq-drawer .js-rfq-qty-input").first
            qty_in.fill("5")
            qty_in.dispatch_event("change")
            page.wait_for_timeout(300)

            # Verify homepage drawer WhatsApp & email hrefs
            wa_href = unquote(page.locator("#rfq-send-whatsapp-btn").get_attribute("href") or "")
            em_href = unquote(page.locator("#rfq-email-summary-btn").get_attribute("href") or "")
            self.assertIn("https://wa.me/989121305167?text=", wa_href)
            self.assertIn("DSBC-32-200-PPVA-N3", wa_href)
            self.assertItemQty(wa_href, "DSBC-32-200-PPVA-N3", 5, "drawer whatsapp")
            self.assertIn("mailto:info@jpciran.com?", em_href)
            self.assertIn("DSBC-32-200-PPVA-N3", em_href)
            self.assertItemQty(em_href, "DSBC-32-200-PPVA-N3", 5, "drawer email")

            # Populate form & verify fields
            page.click("#rfq-populate-form-btn")
            page.wait_for_timeout(300)
            self.assertIn("DSBC-32-200-PPVA-N3", page.input_value("#b2b-tech-code"))
            self.assertItemQty(page.input_value("#b2b-tech-code"), "DSBC-32-200-PPVA-N3", 5, "form codes")
            self.assertIn("مجموعاً 5 عدد", page.input_value("#b2b-quantity"))
            self.assertIn("DSBC-32-200-PPVA-N3", page.input_value("#b2b-notes"))
            self.assertItemQty(page.input_value("#b2b-notes"), "DSBC-32-200-PPVA-N3", 5, "form notes")

            # Submit with synthetic data
            page.fill("#b2b-company-name", "TEST-E2E-SYNTHETIC")
            page.fill("#b2b-contact-person", "TEST-USER")
            page.fill("#b2b-phone", "00000000000")
            page.click('#b2b-inquiry-form button[type="submit"]')
            page.wait_for_timeout(400)

            dispatch_wa = unquote(page.locator('#b2b-form-feedback a[href*="wa.me"]').first.get_attribute("href") or "")
            dispatch_em = unquote(page.locator('#b2b-form-feedback a[href^="mailto:"]').first.get_attribute("href") or "")
            self.assertIn("DSBC-32-200-PPVA-N3", dispatch_wa)
            self.assertItemQty(dispatch_wa, "DSBC-32-200-PPVA-N3", 5, "dispatch whatsapp")
            self.assertIn("DSBC-32-200-PPVA-N3", dispatch_em)
            self.assertItemQty(dispatch_em, "DSBC-32-200-PPVA-N3", 5, "dispatch email")

            # No POST requests & no fake success phrase
            self.assertEqual(non_get, [])
            self.assertNotIn("در سامانه ثبت گردید", page.inner_text("body"))
        finally:
            ctx.close()

    # 2. Product-page journey + transfer to /#inquiry + user text preservation
    def test_02_product_page_rfq_journey_and_transfer(self):
        ctx, page, non_get = self._new_isolated_page()
        try:
            page.goto(f"{BASE_URL}/product/festo-dsbc-32-200-ppva-n3/", wait_until="domcontentloaded")
            page.evaluate("() => localStorage.clear()")
            page.reload(wait_until="networkidle")

            # Add product with qty 3, then raise to 5 inside the drawer
            page.fill("#pdp-rfq-qty", "3")
            page.click("#pdp-add-rfq-btn")
            page.wait_for_timeout(500)

            self._open_drawer_if_closed(page)
            qty_in = page.locator("#rfq-drawer .js-rfq-qty-input").first
            self.assertEqual(qty_in.input_value(), "3")
            qty_in.fill("5")
            qty_in.dispatch_event("change")
            page.wait_for_timeout(300)
            wa_href = unquote(page.locator("#rfq-whatsapp-send-btn").get_attribute("href") or "")
            em_href = unquote(page.locator("#rfq-email-send-btn").get_attribute("href") or "")
            self.assertItemQty(payload_of(page.locator("#rfq-email-send-btn").get_attribute("href")), "DSBC-32-200-PPVA-N3", 5, "mailto body")
            self.assertItemQty(payload_of(page.locator("#rfq-whatsapp-send-btn").get_attribute("href")), "DSBC-32-200-PPVA-N3", 5, "wa text")
            self.assertIn("https://wa.me/989121305167?text=", wa_href)
            self.assertIn("DSBC-32-200-PPVA-N3", wa_href)
            self.assertItemQty(wa_href, "DSBC-32-200-PPVA-N3", 5, "drawer whatsapp")
            self.assertIn("mailto:info@jpciran.com?subject=", em_href)
            self.assertIn("DSBC-32-200-PPVA-N3", em_href)
            self.assertItemQty(em_href, "DSBC-32-200-PPVA-N3", 5, "drawer email")

            # Click transfer to /#inquiry
            page.click("#rfq-populate-form-btn")
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(500)
            self.assertTrue(page.url.endswith("/#inquiry"))

            # Verify homepage form is populated automatically with exact model + qty 5
            self.assertIn("DSBC-32-200-PPVA-N3", page.input_value("#b2b-tech-code"))
            self.assertItemQty(page.input_value("#b2b-tech-code"), "DSBC-32-200-PPVA-N3", 5, "form codes")
            self.assertIn("DSBC-32-200-PPVA-N3", page.input_value("#b2b-notes"))
            self.assertItemQty(page.input_value("#b2b-notes"), "DSBC-32-200-PPVA-N3", 5, "form notes")
            self.assertIn("مجموعاً 5 عدد", page.input_value("#b2b-quantity"))

            # Verify user-typed text is not clobbered when triggering hashchange/auto-populate
            page.fill("#b2b-notes", "USER-CUSTOM-NOTE-DO-NOT-CLOBBER")
            page.locator("#b2b-notes").dispatch_event("input")
            page.evaluate("() => { window.location.hash = '#top'; window.location.hash = '#inquiry'; }")
            page.wait_for_timeout(300)
            self.assertEqual(page.input_value("#b2b-notes"), "USER-CUSTOM-NOTE-DO-NOT-CLOBBER")

            # Submit with synthetic data and inspect dispatch links
            page.fill("#b2b-company-name", "TEST-E2E-SYNTHETIC")
            page.fill("#b2b-contact-person", "TEST-USER")
            page.fill("#b2b-phone", "00000000000")
            page.click('#b2b-inquiry-form button[type="submit"]')
            page.wait_for_timeout(400)

            dispatch_wa = unquote(page.locator('#b2b-form-feedback a[href*="wa.me"]').first.get_attribute("href") or "")
            dispatch_em = unquote(page.locator('#b2b-form-feedback a[href^="mailto:"]').first.get_attribute("href") or "")
            self.assertIn("DSBC-32-200-PPVA-N3", dispatch_wa)
            self.assertItemQty(dispatch_wa, "DSBC-32-200-PPVA-N3", 5, "dispatch whatsapp")
            self.assertIn("DSBC-32-200-PPVA-N3", dispatch_em)
            self.assertItemQty(dispatch_em, "DSBC-32-200-PPVA-N3", 5, "dispatch email")
            self.assertItemQty(payload_of(page.locator('#b2b-form-feedback a[href^="mailto:"]').first.get_attribute("href")), "DSBC-32-200-PPVA-N3", 5, "dispatch mailto body")
            self.assertEqual(non_get, [])
            self.assertNotIn("در سامانه ثبت گردید", page.inner_text("body"))
        finally:
            ctx.close()

    # 3. Multi-item basket + direct arrival at /#inquiry + long mailto fallback
    def test_03_multi_item_basket_and_long_mailto_fallback(self):
        ctx, page, non_get = self._new_isolated_page()
        try:
            # Add item 1 on product page 1 (qty 5)
            page.goto(f"{BASE_URL}/product/festo-dsbc-32-200-ppva-n3/", wait_until="networkidle")
            page.evaluate("() => localStorage.clear()")
            page.reload(wait_until="networkidle")
            page.fill("#pdp-rfq-qty", "5")
            page.click("#pdp-add-rfq-btn")
            page.wait_for_timeout(400)

            # Add item 2 on product page 2 (qty 3)
            page.goto(f"{BASE_URL}/product/jpc-4v210-08-24dc/", wait_until="networkidle")
            page.fill("#pdp-rfq-qty", "3")
            page.click("#pdp-add-rfq-btn")
            page.wait_for_timeout(400)

            self._open_drawer_if_closed(page)
            wa_href = unquote(page.locator("#rfq-whatsapp-send-btn").get_attribute("href") or "")
            em_href = unquote(page.locator("#rfq-email-send-btn").get_attribute("href") or "")
            for target in (wa_href, em_href):
                self.assertItemQty(target, "DSBC-32-200-PPVA-N3", 5, "multi drawer")
                self.assertItemQty(target, "JPC-4V210-08-24DC", 3, "multi drawer")

            # Arrive directly at /#inquiry (without clicking transfer button)
            page.goto(f"{BASE_URL}/#inquiry", wait_until="networkidle")
            page.wait_for_timeout(400)
            tech_val = page.input_value("#b2b-tech-code")
            notes_val = page.input_value("#b2b-notes")
            self.assertIn("DSBC-32-200-PPVA-N3 (×5)", tech_val)
            self.assertIn("JPC-4V210-08-24DC (×3)", tech_val)
            self.assertItemQty(notes_val, "DSBC-32-200-PPVA-N3", 5, "multi notes")
            self.assertItemQty(notes_val, "JPC-4V210-08-24DC", 3, "multi notes")

            # Submit and verify both items in dispatch panel links
            page.fill("#b2b-company-name", "TEST-E2E-MULTI")
            page.fill("#b2b-contact-person", "TEST-USER")
            page.fill("#b2b-phone", "00000000000")
            page.click('#b2b-inquiry-form button[type="submit"]')
            page.wait_for_timeout(400)

            dispatch_wa = unquote(page.locator('#b2b-form-feedback a[href*="wa.me"]').first.get_attribute("href") or "")
            dispatch_em = unquote(page.locator('#b2b-form-feedback a[href^="mailto:"]').first.get_attribute("href") or "")
            for target in (dispatch_wa, dispatch_em):
                self.assertItemQty(target, "DSBC-32-200-PPVA-N3", 5, "multi dispatch")
                self.assertItemQty(target, "JPC-4V210-08-24DC", 3, "multi dispatch")

            # Test long mailto fallback (>1900 chars) on product page drawer
            big_items = [
                {
                    "id": f"item-{i}",
                    "code": f"DSBC-32-{i*10}-PPVA-N3",
                    "nameFa": f"جک پنوماتیک تست شماره {i} جهت بررسی محدودیت طول لینک ایمیل",
                    "brand": "Festo",
                    "brandFa": "فستو",
                    "portSize": "G1/8",
                    "qty": i,
                    "note": "یادداشت طولانی تست برای عبور از حد مجاز لینک ایمیل"
                }
                for i in range(1, 12)
            ]
            page.goto(f"{BASE_URL}/product/festo-dsbc-32-200-ppva-n3/", wait_until="networkidle")
            page.evaluate("(items) => localStorage.setItem('jpc_rfq_items', JSON.stringify(items))", big_items)
            page.reload(wait_until="networkidle")
            self._open_drawer_if_closed(page)
            em_btn = page.locator("#rfq-email-send-btn")
            self.assertEqual(em_btn.get_attribute("data-mailto-too-long"), "1")
            em_btn.click()
            page.wait_for_timeout(300)
            notice = page.locator("#rfq-mailto-length-notice")
            self.assertTrue(notice.is_visible())
            self.assertIn("کپی شد", notice.inner_text())
            fallback_text = notice.locator("textarea").input_value()
            for it in big_items:
                self.assertItemQty(fallback_text, it["code"], it["qty"], "mailto fallback")
            self.assertEqual(non_get, [])
        finally:
            ctx.close()

    # 4. Non-product drawer pages (/guides/ without products-data.js, and /series/)
    def test_04_non_product_drawer_pages_carry_basket(self):
        ctx, page, non_get = self._new_isolated_page()
        try:
            seed_items = [
                {
                    "id": "festo-dsbc-32-200-ppva-n3",
                    "code": "DSBC-32-200-PPVA-N3",
                    "nameFa": "جک پنوماتیک فستو DSBC قطر 32 mm کورس 200 mm (PPVA)",
                    "brand": "Festo",
                    "brandFa": "فستو (Festo)",
                    "portSize": "G1/8",
                    "qty": 4,
                    "note": ""
                }
            ]
            for path in ("/guides/iso-15552-pneumatic-cylinder-guide/", "/series/festo-dsbc/"):
                page.goto(f"{BASE_URL}{path}", wait_until="networkidle")
                page.evaluate("(items) => localStorage.setItem('jpc_rfq_items', JSON.stringify(items))", seed_items)
                page.reload(wait_until="networkidle")
                self._open_drawer_if_closed(page)
                wa_href = unquote(page.locator("#rfq-whatsapp-send-btn").get_attribute("href") or "")
                em_href = unquote(page.locator("#rfq-email-send-btn").get_attribute("href") or "")
                self.assertIn("DSBC-32-200-PPVA-N3", wa_href, f"WhatsApp missing SKU on {path}")
                self.assertItemQty(wa_href, "DSBC-32-200-PPVA-N3", 4, path)
                self.assertIn("DSBC-32-200-PPVA-N3", em_href, f"Email missing SKU on {path}")
                self.assertItemQty(em_href, "DSBC-32-200-PPVA-N3", 4, path)
            self.assertEqual(non_get, [])
        finally:
            ctx.close()

    # 5 & 6. Quick-view modal equivalence guard + non-null flowRate + product page equivalence check
    def test_05_quick_view_modal_equivalence_and_flowrate_guard(self):
        ctx, page, non_get = self._new_isolated_page()
        try:
            page.goto(f"{BASE_URL}/", wait_until="networkidle")
            page.fill("#hero-quick-search-input", "DSBC-32-200-PPVA-N3")
            page.wait_for_timeout(500)

            spec_btn = page.locator('#catalog-products-grid .js-spec-trigger[data-id="festo-dsbc-32-200-ppva-n3"]').first
            spec_btn.click()
            page.wait_for_timeout(400)

            modal_text = page.locator("#tech-detail-modal").inner_text()
            self.assertIn("DSBC-32-200-PPVA-N3", modal_text)
            self.assertNotIn("JPC-DNC-63-200-PPV-A", modal_text)
            self.assertNotIn("null", modal_text.lower())
            self.assertNotIn("undefined", modal_text.lower())

            # Also verify on the product page itself: no link to jpc-dnc-63-200-ppv-a on a 32x200 DSBC
            page.goto(f"{BASE_URL}/product/festo-dsbc-32-200-ppva-n3/", wait_until="networkidle")
            compat_text = page.locator("#compatible-products").inner_text()
            self.assertNotIn("JPC-DNC-63-200-PPV-A", compat_text)
            self.assertEqual(page.locator('#compatible-products a[href*="jpc-dnc-63-200-ppv-a"]').count(), 0)
            self.assertEqual(non_get, [])
            self.assertNotIn("در سامانه ثبت گردید", page.inner_text("body"))
        finally:
            ctx.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run JPC Playwright E2E regression tests")
    parser.add_argument("--base-url", default=BASE_URL, help="Target base URL (default: http://127.0.0.1:8000)")
    args, remaining = parser.parse_known_args()
    BASE_URL = args.base_url.rstrip("/")
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(JpcE2ERegressionTests)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
