# Playwright Browser E2E Regression Suite (`tests/e2e/`)

Automated browser regression tests for the JPC Iran static website covering the multi-item RFQ journey, cross-page `/#inquiry` transfer, product-style vs homepage-style drawer WhatsApp/email links, long `mailto:` fallback, non-product drawer pages (`/guides/`, `/series/`), network hygiene (zero POST requests), honest messaging, and quick-view modal equivalence guards.

## Usage

Run against a local static server (starts `python3 -m http.server` on a free port automatically and stops it on exit):

```bash
bash scripts/run-e2e.sh
```

Run against a deployed environment (read-only; blocks external hosts and never opens `wa.me` or `mailto:`):

```bash
bash scripts/run-e2e.sh --base-url https://jpciran.com
```

Run together with the full static quality gate:

```bash
python3 scripts/quality-gate.py --e2e
```

## Browser Executable Configuration

By default, the test suite uses `/usr/bin/google-chrome` when present and falls back to Playwright's bundled Chromium. Override the executable path via `CHROME_PATH`:

```bash
CHROME_PATH=/usr/bin/google-chrome bash scripts/run-e2e.sh
```
