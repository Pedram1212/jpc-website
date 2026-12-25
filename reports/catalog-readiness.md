# JPC Catalog Hygiene & Publication Readiness Audit (`data/catalog-500.json`)

**Audit Date:** 2026-12-25 (Weekly Audit)  
**Repository / Branch:** `Pedram1212/jpc-website` (`main`)  
**Catalog Schema Version:** `2.0.0` (`data/catalog-schema.json`)  
**Scope:** 500 Normalized PIM SKUs (`44 published` pilot SKUs + `456 draft` unpublished SKUs)  
**Change Since Previous Audit (2026-12-18):** `+4` SKUs promoted from `draft` → `published` (`FESTO-DSBC-32-50-PPVA-N3`, `FESTO-DSBC-40-50-PPVA-N3`, `FESTO-QS-6-100`, `NORGREN-V61B513A-A213JH`)

---

## 1. Executive Summary & Inventory Snapshot

| Brand / Manufacturer | Total SKUs | Published | Draft (Unpublished) | Sourcing & Governance Role |
| :--- | :---: | :---: | :---: | :--- |
| **JPC** (`jpc`) | 10 | 10 | 0 | Proprietary JPC brand (100% published) |
| **Festo** (`festo`) | 400 | 21 | 379 | International sourcing & cross-reference (`DSBC`, `DSBC-D3`, `QS*`) |
| **Norgren** (`norgren`) | 55 | 9 | 46 | International sourcing & cross-reference (`V60`, `V61`, `V63`, `BL72–74`, `T40`) |
| **Bosch Rexroth / AVENTICS** (`bosch-rexroth`) | 35 | 4 | 31 | Historical legacy reference (`HF03-LG`) |
| **SMC** (Cross-Reference Only) | 0 standalone | 0 | 0 | Referenced as cross-reference equivalents on published JPC SKUs (see Section 3) |
| **Total** | **500** | **44** | **456** | **8.8% Published / 91.2% Draft Searchable in RFQ** |

### Draft Inventory Breakdown by Category (`456` unpublished SKUs)
- `pneumatic-cylinders` (Festo `DSBC`: 216, `DSBC-D3`: 70): **286**
- `pneumatic-fittings` (Festo `QS*`: 93, Rexroth `2123210000` / `2123212000`: 2): **95**
- `directional-control-valves` (Norgren `V60`: 14, `V61`: 14, `V63`: 1; Rexroth `0820055...`: 7): **36**
- `valve-manifold-accessories` (Rexroth `HF03-LG` `R412...` / `R422...` / `R419...`): **22**
- `air-preparation-frl` (Norgren `BL72`: 3, `BL73`: 4, `BL74`: 3): **10**
- `silencers-exhaust` (Norgren `T40`): **7**

---

## 2. Weekly Formatting Hygiene Summary (`204 / 456` Draft SKUs Standardized + 1 Schema Fix)

All formatting standardizations were applied strictly across `publicationStatus == "draft"` records in `data/catalog-500.json` and mirrored in-place to `assets/js/products-data.js` (0 diffs across all 500 SKUs, preserving array order and leaving all `44` published SKUs untouched) **without inventing or guessing any missing engineering specifications**:

1. **Schema Conformance Fix (`company.workingHoursFa` in `data/catalog-500.json`):**
   - Corrected typo `'شنبه تا پنج‌شنبه ۰۰۹:۰۰ تا ۱۸:۰۰'` → `'شنبه تا پنج‌شنبه ۰۹:۰۰ تا ۱۸:۰۰'` to match the `const` constraint in `data/catalog-schema.json`.
2. **Tube & Fitting `mm` Unit Consistency (`93` Festo `QS*` draft SKUs):**
   - Standardized `<size> میلی‌متر` → `<size> mm` across `shortDescriptionFa`, `descriptionFa`, `applicationsFa`, and `seo.metaDescription` (aligning all `QS*` draft prose with the `DSBC` / `DSBC-D3` draft standard and `specs`/`flowRate`/`accessoryType`).
   - Added uniform space in `aliases` and `equivalentTo` (`186` occurrences across `93` draft SKUs, e.g., `'QS 4mm push in fitting'` → `'QS 4 mm push in fitting'`, `'QS-reducing 6/4mm push in fitting'` → `'QS-reducing 6/4 mm push in fitting'`). Client search in `assets/js/app.js` uses `normalizeCompact()` (stripping spaces), so search recall is unaffected.
3. **Thread Size & Pressure Unit Audit (`456` draft SKUs verified):**
   - Verified zero spacing or casing errors in thread/port tokens: `G1/8` (87), `G1/4` (123), `G3/8` (75), `G1/2` (51), `R1/8` (1), `R1/4` (1), `R3/8` (1), `R1/2` (1). Preserved `QSSF` unverified thread caveats (`'1/8 (نیازمند تأیید نوع رزوه و نر/ماده)'`, 12 SKUs) without assuming unverified `G` vs `Rp` or thread gender.
   - Verified uniform en-dash and `bar` spacing across all `425` draft SKUs with numeric pressure ranges (`0.6 – 12 bar`, `-0.95 – 14 bar`, `0.3 – 10 bar`, `0 – 10 bar`, `2 – 10 bar (بسته به مدل پایلوت)`), and uniform `<bore> mm × <stroke> mm` across all `286` `DSBC` / `DSBC-D3` drafts.
4. **Clean Persian Technical Descriptions & Wording (`93` Festo `QS*` draft SKUs):**
   - Removed redundant series prefixes in `QSSF` (12 SKUs) and `QSLV` (8 SKUs) `shortDescriptionFa` and `seo.metaDescription` (`'رابط پنلی رزوه‌دار سری QSSF فستو مدل ...'` → `'رابط پنلی رزوه‌دار فستو مدل ...'`, `'زانویی رزوه‌ای سری QSLV فستو مدل ...'` → `'زانویی رزوه‌ای فستو مدل ...'`), matching `titleFa`.
   - Clarified `'کد سفارش سازنده <modelCode>'` → `'کد مدل سازنده <modelCode>'` across `93` `QS*` draft `descriptionFa` / `applicationsFa` fields so the model/type code is never conflated with the separate numeric `articleNumber` (`null` on `67` of those `93` SKUs).
5. **Persian ZWNJ Normalization in Search Metadata (`80` draft SKUs):**
   - Normalized `'DSBC سه شیار'` → `'DSBC سه‌شیار'` in `keywords` and `synonyms` across `70` `DSBC-D3` draft SKUs (`140` entries).
   - Normalized `'روغن زن'` → `'روغن‌زن'` in `keywords` and `synonyms` across `10` Norgren `BL72/BL73/BL74` draft SKUs (`20` entries).
6. **Nested Parentheses Cleanup (`31` Bosch Rexroth / AVENTICS `HF03-LG` draft SKUs):**
   - Cleaned `specs[0].value` from `'Bosch Rexroth / AVENTICS (Historical Rexroth Pneumatics branding; AVENTICS (current brand attribution to confirm))'` → `'Bosch Rexroth / AVENTICS (Historical Rexroth Pneumatics branding; current AVENTICS brand attribution to confirm)'`.

---

## 3. Readiness Gap Distribution & JPC / SMC Equivalent Coverage

### Missing / Unverified Field Prevalence Across All `456` Draft SKUs
| Missing / Unverified Field | Draft SKUs Affected | Share | Impact on Publication Readiness |
| :--- | :---: | :---: | :--- |
| `media.imageUrl` (`hasProductPhoto: false`) | 456 / 456 | 100.0% | Currently uses ISO 1219 SVG schematic fallback; real product photos in `assets/products/<SKU>.webp` recommended for PDP quality |
| `verificationStatus` final engineering QA sign-off | 456 / 456 | 100.0% | `425` remain `manufacturer_catalog_verified_pending_final_qa`; `31` remain `historical_catalog_reference_only` |
| `technicalAttributes.flowRateLMin` | 427 / 456 | 93.6% | Critical for Norgren FRLs (`BL72/73/74`), silencers (`T40`), and Rexroth valves; optional (air consumption) for DSBC cylinders & QS fittings |
| `technicalAttributes.packQuantity` | 422 / 456 | 92.5% | `34` Festo pack-suffix drafts (`-100`/`-50`/`-20`) are populated; remaining non-pack/unconfirmed SKUs need unit-vs-pack clarification before quoting |
| `articleNumber` (Manufacturer Order No.) | 249 / 456 | 54.6% | Missing on Festo `DSBC` bores 50/63/80 (`105`), non-`QS`/`QSS`/`QS-reducing` fittings (`67`), all Norgren drafts (`46`), and all Rexroth drafts (`31`) |
| `technicalAttributes.standards` (explicit standard) | 170 / 456 | 37.3% | Currently placeholder `["مطابق کاتالوگ سازنده"]` on Festo `QS*` (`93`), Norgren (`46`), and Rexroth (`31`) drafts |
| `technicalAttributes.portSize` (specific thread/port) | 116 / 456 | 25.4% | Metric-only push-in (`73`), `QSSF` unverified thread type/gender (`12`), and Rexroth `HF03-LG` placeholder (`31`) |
| `technicalAttributes.pressureRange` (exact model rating) | 60 / 456 | 13.2% | Family-level placeholder on Norgren `V60`/`V61`/`V63` (`29`) and Rexroth `HF03-LG` (`31`) |
| `technicalAttributes.coilVoltage` (confirmed nominal voltage) | 36 / 456 | 7.9% | Voltage range only (`15–30 V DC (LED)`: 14; `12–250 V AC/DC`: 15) on Norgren `V60`/`V61`/`V63` (`29`) and `'بسته به کد بوبین'` on Rexroth `0820055...` (`7`) |
| `technicalAttributes.valveFunction` & `actuationType` | 31 / 456 | 6.8% | `null` across all Rexroth `HF03-LG` drafts (`7` directional valves, `22` manifold/electrical accessories, `2` pneumatic fittings) |
| `crossReferences` (`unverified_candidate` / empty) | 47 / 456 | 10.3% | `31` Rexroth drafts marked `unverified_candidate`; `16` Norgren drafts (`V60`: 8, `T40`: 7, `V63`: 1) have no cross-reference entries |

### JPC & SMC Cross-Reference Status Note
- **JPC Proprietary SKUs:** All **10** JPC SKUs (Rows `491–500`) are already **`published`**. Promoting high-demand Festo and Norgren SKUs directly strengthens bidirectional linking to `JPC-DNC-63-200-PPV-A`, `JPC-4V210-08-24DC`, `JPC-4V330C-10-24DC`, `JPC-AC4010-04-D`, and `JPC-HVFF-ASC-SET`.
- **SMC Equivalents:** There are **0 standalone SMC-branded SKU records** in `data/catalog-500.json`. SMC part numbers appear strictly inside `equivalentTo` / `crossReferences` of published JPC records (`SMC CP96SDB63-200C`, `SMC SY5120-5LZD-02`, `SMC SY5220-5LZD-02`, `SMC SY7320-5LZD-03`, `SMC CA2B80-150`, `SMC CQ2B40-50DM`, `SMC CM2B25-100`, `SMC AC40-04DG-A`, `SMC KQ2 / AS / TU`). Until standalone SMC PIM records are added in a future catalog batch, publishing the **Festo ISO 15552**, **Festo QS**, and **Norgren V61 / BL73** equivalents below captures demand for those shared industrial footprints (`ISO 15552`, `G1/4 5/2`, `G3/8 FRL`, `6–10 mm push-in`).

---

## 4. Top 15 High-Demand Unpublished SKUs Closest to Publication

Selection refreshes the 2026-12-18 list after the promotion of `DSBC-32-50-PPVA-N3`, `DSBC-40-50-PPVA-N3`, `QS-6-100`, and `V61B513A-A213JH`, balancing **minimal missing technical data** and **commercial / cross-reference demand** across **Festo**, **Norgren**, **Bosch Rexroth / AVENTICS**, and **JPC / SMC equivalent footprints**.

| Rank | Row | Site SKU (`sku`) & Model (`modelCode`) | Brand / Series | Article No. | JPC & SMC Equivalent Footprint | Readiness Tier | Exact Missing Technical Fields |
| :---: | :---: | :--- | :--- | :---: | :--- | :--- | :--- |
| **1** | 25 | `FESTO-DSBC-32-200-PPVA-N3`<br>`DSBC-32-200-PPVA-N3` | Festo<br>`DSBC` | `1376429` | JPC: `JPC-DNC` (32×200 mm)<br>SMC eq. series: `SMC CP96SDB32-200` | **Tier 1** (2 fields + QA) | • `media.imageUrl` (product photo; SVG fallback active)<br>• `technicalAttributes.flowRateLMin` (nominal air consumption, optional for cylinders)<br>• Final engineering QA sign-off (`verificationStatus`) |
| **2** | 61 | `FESTO-DSBC-40-200-PPVA-N3`<br>`DSBC-40-200-PPVA-N3` | Festo<br>`DSBC` | `1376663` | JPC: `JPC-DNC` (40×200 mm)<br>SMC eq. series: `SMC CP96SDB40-200` | **Tier 1** (2 fields + QA) | • `media.imageUrl` (product photo)<br>• `technicalAttributes.flowRateLMin` (optional air consumption)<br>• Final engineering QA sign-off (`verificationStatus`) |
| **3** | 195 | `FESTO-DSBC-100-200-PPVA-N3`<br>`DSBC-100-200-PPVA-N3` | Festo<br>`DSBC` | `1384811` | JPC: `JPC-DNC` (100×200 mm)<br>SMC eq. series: `SMC CP96SDB100-200` | **Tier 1** (2 fields + QA) | • `media.imageUrl` (product photo)<br>• `technicalAttributes.flowRateLMin` (optional air consumption)<br>• Final engineering QA sign-off (`verificationStatus`) |
| **4** | 219 | `FESTO-DSBC-125-200-PPVA-N3`<br>`DSBC-125-200-PPVA-N3` | Festo<br>`DSBC` | `1804963` | JPC: `JPC-DNC` (125×200 mm)<br>SMC eq. series: `SMC CP96SDB125-200` | **Tier 1** (2 fields + QA) | • `media.imageUrl` (product photo)<br>• `technicalAttributes.flowRateLMin` (optional air consumption)<br>• Final engineering QA sign-off (`verificationStatus`) |
| **5** | 237 | `FESTO-DSBC-32-50-D3-PPVA-N3`<br>`DSBC-32-50-D3-PPVA-N3` | Festo<br>`DSBC-D3` | `3656515` | JPC: `JPC-DNC` (32×50 mm; 3-slot note)<br>SMC eq. series: `SMC CP96SDB32-50` | **Tier 1** (2 fields + QA) | • `media.imageUrl` (product photo)<br>• `technicalAttributes.flowRateLMin` (optional air consumption)<br>• Final engineering QA sign-off (`verificationStatus`) |
| **6** | 253 | `FESTO-DSBC-32-200-D3-PPVA-N3`<br>`DSBC-32-200-D3-PPVA-N3` | Festo<br>`DSBC-D3` | `3656523` | JPC: `JPC-DNC` (32×200 mm; 3-slot note)<br>SMC eq. series: `SMC CP96SDB32-200` | **Tier 1** (2 fields + QA) | • `media.imageUrl` (product photo)<br>• `technicalAttributes.flowRateLMin` (optional air consumption)<br>• Final engineering QA sign-off (`verificationStatus`) |
| **7** | 306 | `FESTO-QS-8-50`<br>`QS-8-50` | Festo<br>`QS` | `130688` | JPC: `JPC-HVFF-ASC-SET` (PU 8 mm)<br>SMC eq. series: `SMC KQ2H08-00A` | **Tier 1** (2 fields + QA) | • `media.imageUrl` (product photo)<br>• `technicalAttributes.standards` (explicit tube/material standard; currently generic)<br>• Final engineering QA sign-off (`verificationStatus`) |
| **8** | 308 | `FESTO-QS-10-50`<br>`QS-10-50` | Festo<br>`QS` | `130689` | JPC: `JPC-HVFF-ASC-SET` (PU 10 mm)<br>SMC eq. series: `SMC KQ2H10-00A` | **Tier 1** (2 fields + QA) | • `media.imageUrl` (product photo)<br>• `technicalAttributes.standards` (explicit tube/material standard)<br>• Final engineering QA sign-off (`verificationStatus`) |
| **9** | 317 | `FESTO-QS-8-6-50`<br>`QS-8-6-50` | Festo<br>`QS-reducing` | `130692` | JPC: `JPC-HVFF-ASC-SET` (8/6 mm)<br>SMC eq. series: `SMC KQ2H06-08A` | **Tier 1** (2 fields + QA) | • `media.imageUrl` (product photo)<br>• `technicalAttributes.standards` (explicit tube/material standard)<br>• Final engineering QA sign-off (`verificationStatus`) |
| **10** | 325 | `FESTO-QSS-6-100`<br>`QSS-6-100` | Festo<br>`QSS` | `130789` | JPC: `JPC-HVFF-ASC-SET` (6 mm bulkhead)<br>SMC eq. series: `SMC KQ2E06-00A` | **Tier 1** (2 fields + QA) | • `media.imageUrl` (product photo)<br>• `technicalAttributes.standards` (panel cutout / material spec)<br>• Final engineering QA sign-off (`verificationStatus`) |
| **11** | 125 | `FESTO-DSBC-63-100-PPVA-N3`<br>`DSBC-63-100-PPVA-N3` | Festo<br>`DSBC` | *Missing* (`null`) | JPC: `JPC-DNC-63-200-PPV-A` (series)<br>SMC eq. series: `SMC CP96SDB63-100` | **Tier 2** (3 fields + QA) | • `articleNumber` (63 mm bore Festo order code unverified in PIM)<br>• `media.imageUrl` (product photo)<br>• `technicalAttributes.flowRateLMin` (optional air consumption)<br>• Final engineering QA sign-off (`verificationStatus`) |
| **12** | 415 | `NORGREN-V61B513A-A313JH`<br>`V61B513A-A313JH` | Norgren<br>`V61` | *Missing* (`null`) | JPC: `JPC-4V210-08-24DC` (5/2 G1/4)<br>SMC eq. series: `SMC SY5120-5LZD-02` | **Tier 3** (5 fields + QA) | • `articleNumber` (manufacturer order number)<br>• `media.imageUrl` (product photo)<br>• `technicalAttributes.pressureRange` (family-level `'2 – 10 bar (بسته به مدل پایلوت)'`, needs model-exact pilot range)<br>• `technicalAttributes.coilVoltage` (currently range `'15–30 V DC (LED)'`, confirm nominal coil rating)<br>• `technicalAttributes.standards` (ISO 228-1 / DIN 43650 / IP rating)<br>• Final engineering QA sign-off (`verificationStatus`) |
| **13** | 433 | `NORGREN-V61B611A-A213JH`<br>`V61B611A-A213JH` | Norgren<br>`V61` | *Missing* (`null`) | JPC: `JPC-4V330C-10-24DC` (5/3 function note)<br>SMC eq. series: `SMC SY7320` (center note) | **Tier 3** (5 fields + QA) | • `articleNumber` (manufacturer order number)<br>• `media.imageUrl` (product photo)<br>• `technicalAttributes.pressureRange` (model-exact pilot pressure rating)<br>• `technicalAttributes.coilVoltage` (currently range `'15–30 V DC (LED)'`, confirm nominal coil rating)<br>• `technicalAttributes.standards` (coil/connector DIN & IP rating)<br>• Final engineering QA sign-off (`verificationStatus`) |
| **14** | 440 | `NORGREN-BL73-301G`<br>`BL73-301G` | Norgren<br>`BL73` | *Missing* (`null`) | JPC: `JPC-AC4010-04-D` (`AC3010` G3/8)<br>SMC eq. series: `SMC AC30-03DG-A` | **Tier 3** (4 fields + QA) | • `articleNumber` (manufacturer order number)<br>• `media.imageUrl` (product photo)<br>• `technicalAttributes.flowRateLMin` (nominal flow rate in L/min)<br>• `technicalAttributes.standards` (micron grade & mounting bracket spec)<br>• Final engineering QA sign-off (`verificationStatus`) |
| **15** | 457 | `BOSCH-REXROTH-AVENTICS-0820055301`<br>`0820055301` | Bosch Rexroth / AVENTICS<br>`HF03-LG` | *Missing* (`null`) | JPC: Unverified (`JPC-ENGINEERING-REVIEW`; sibling of published `0820055051` / `0820055201`) | **Tier 4** (10 fields + QA) | • `articleNumber` / current AVENTICS active replacement code<br>• `media.imageUrl` (product photo)<br>• `technicalAttributes.portSize` (`'مطابق دیتاشیت سری'`)<br>• `technicalAttributes.pressureRange` (`'مطابق دیتاشیت HF03-LG'`)<br>• `technicalAttributes.valveFunction` (`null`)<br>• `technicalAttributes.coilVoltage` (`'بسته به کد بوبین (تأیید در زمان استعلام)'`)<br>• `technicalAttributes.actuationType` (`null`)<br>• `technicalAttributes.flowRateLMin` (`null`)<br>• `technicalAttributes.standards` (generic placeholder)<br>• Verified `crossReferences` (`unverified_candidate`) + lifecycle status check |

> **Note on Ranks 1–10:** All 10 SKUs in Ranks 1–10 already possess verified `articleNumber` values, exact dimensions (`bore`/`stroke`/`rod` or `tubeOdMm` + `packQuantity`), pressure ratings, and JPC cross-references. Aside from optional air-consumption (`flowRateLMin`) or explicit `standards` strings, they only need verified product photography (`assets/products/<SKU>.webp`) and final engineering QA sign-off to move from `draft` → `approved` → `published`. (Push-in fittings `QS-8-50`, `QS-10-50`, `QS-8-6-50`, `QSS-6-100` are metric tube-to-tube/bulkhead parts where `portSize` is `'متریک / فشاری'` by design.)

---

## 5. Recommended Next Engineering Actions (Before Next Rollout)

1. **Quick-Win Batch (Promote Ranks 1–10 Tier-1 Festo `DSBC` & `QS` SKUs):**
   - Publish `DSBC-32-200`, `DSBC-40-200`, `DSBC-100-200`, `DSBC-125-200`, `DSBC-32-50-D3`, `DSBC-32-200-D3`, `QS-8-50`, `QS-10-50`, `QS-8-6-50`, and `QSS-6-100` alongside verified photos in `assets/products/<SKU>.webp` and explicit material/tube standard notes on `QS*`.
2. **Unblock High-Demand Festo Bores 50 / 63 / 80 mm (`105` `DSBC` draft SKUs):**
   - Backfill verified Festo `articleNumber` values from Festo's official DSBC datasheet for bores 50, 63, and 80 mm (starting with `DSBC-63-100-PPVA-N3` and `DSBC-80-100-PPVA-N3`, highest industrial demand alongside `JPC-DNC` and `SMC CP96SDB`).
3. **Complete Norgren `V61` / `BL73` Datasheet Verification (`46` Norgren draft SKUs):**
   - Confirm exact model pilot pressure range, nominal coil voltage vs `15–30 V DC` / `12–250 V AC/DC` range, `DIN 43650` / `IP65` standards, and order numbers on `V61B513A-A313JH`, `V61B611A-A213JH`, and `BL73-301G` (filling the missing `G3/8` FRL published slot). Also review `16` Norgren drafts (`V60`: 8, `T40`: 7, `V63`: 1) currently lacking `crossReferences`.
4. **Clarify Festo `QSSF` Thread Gender & Standard (`12` draft SKUs):**
   - Verify from Festo's `QSSF` datasheet whether `1/8`, `1/4`, `3/8`, `1/2` ports are female `G` (ISO 228-1) before removing `'نیازمند تأیید نوع رزوه و نر/ماده'`.
5. **Audit Bosch Rexroth / AVENTICS `HF03-LG` & Plan Standalone SMC Batch:**
   - Cross-check directional valve `0820055301` and fitting `2123210000` (row 489, 8 missing fields + QA) against Emerson/AVENTICS active catalogs before promotion; separately, scope an initial PIM batch of high-demand standalone **SMC** SKUs (`CP96SDB`, `SY5120`, `SY7320`, `AC30/AC40`, `KQ2`) so SMC codes become first-class searchable PIM items rather than cross-reference aliases only.
