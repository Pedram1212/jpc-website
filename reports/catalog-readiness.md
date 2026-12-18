# JPC Catalog Hygiene & Publication Readiness Audit (`data/catalog-500.json`)

**Audit Date:** 2026-12-18 (Weekly Audit)  
**Repository / Branch:** `Pedram1212/jpc-website` (`main`)  
**Catalog Schema Version:** `2.0.0` (`data/catalog-schema.json`)  
**Scope:** 500 Normalized PIM SKUs (`40 published` pilot SKUs + `460 draft` unpublished SKUs)

---

## 1. Executive Summary & Inventory Snapshot

| Brand / Manufacturer | Total SKUs | Published | Draft (Unpublished) | Sourcing & Governance Role |
| :--- | :---: | :---: | :---: | :--- |
| **JPC** (`jpc`) | 10 | 10 | 0 | Proprietary JPC brand (100% published) |
| **Festo** (`festo`) | 400 | 18 | 382 | International sourcing & cross-reference (`DSBC`, `DSBC-D3`, `QS*`) |
| **Norgren** (`norgren`) | 55 | 8 | 47 | International sourcing & cross-reference (`V60`, `V61`, `V63`, `BL72–74`, `T40`) |
| **Bosch Rexroth / AVENTICS** (`bosch-rexroth`) | 35 | 4 | 31 | Historical legacy reference (`HF03-LG`) |
| **SMC** (Cross-Reference Only) | 0 standalone | 0 | 0 | Referenced as cross-reference equivalents on published JPC SKUs (see Section 3) |
| **Total** | **500** | **40** | **460** | **8% Published / 92% Draft Searchable in RFQ** |

### Draft Inventory Breakdown by Category (`460` unpublished SKUs)
- `pneumatic-cylinders` (Festo `DSBC` & `DSBC-D3`): **288**
- `pneumatic-fittings` (Festo `QS*` & Rexroth `2123210000` / `2123212000`): **96**
- `directional-control-valves` (Norgren `V60`/`V61`/`V63` & Rexroth `0820055...`): **37**
- `valve-manifold-accessories` (Rexroth `HF03-LG` `R412...` / `R422...` / `R419...`): **22**
- `air-preparation-frl` (Norgren `BL72`, `BL73`, `BL74`): **10**
- `silencers-exhaust` (Norgren `T40`): **7**

---

## 2. Weekly Formatting Hygiene Summary (`423 / 460` Draft SKUs Standardized)

All formatting standardizations were applied strictly across `publicationStatus == "draft"` records in `data/catalog-500.json` (and synced to `assets/js/products-data.js`) **without inventing or guessing any missing engineering specifications**:

1. **Bore, Stroke & Tube `mm` Spacing (`382` draft SKUs):**
   - Standardized `<number>mm` to `<number> mm` across `boreStrokeSpec`, `supportedBores`, `flowRate`, `accessoryType`, `shortDescriptionFa`, `descriptionFa`, `specs`, and `crossReferences[].engineeringNoteFa` (e.g., `32mm` → `32 mm`, `20mm` → `20 mm`, `6/4mm` → `6/4 mm`).
2. **Thread Size & Port Notation (`12` `QSSF` draft SKUs + uniform `G`/`R` verification):**
   - Verified uniform spacing with zero gaps in `G1/8`, `G1/4`, `G3/8`, `G1/2`, `R1/8`, `R1/4`, `R3/8`, `R1/2`.
   - Replaced raw English import leakage `'1/8 (thread; verify female/male)'` (and `1/4`, `3/8`, `1/2`) in Festo `QSSF` drafts (`portSize`, `technicalAttributes.portSize`, `specs`, `flowRate`, `descriptionFa`) with clean Persian `'1/8 (نیازمند تأیید نوع رزوه و نر/ماده)'` without assuming unverified `G` vs `Rp` or male/female thread gender.
3. **Cushioning & Nested Parentheses Cleanup (`288` `DSBC` / `DSBC-D3` draft SKUs):**
   - Unified `technicalAttributes.cushioning` and `specs["نوع ضربه‌گیر (Cushioning)"]` across `DSBC` and `DSBC-D3` to `'پنوماتیک خودتنظیم PPS'` / `'پنوماتیک قابل تنظیم PPV'`, eliminating nested double parentheses `((PPS))` / `((PPV))` in `boreStrokeSpec` and rendered `/series/festo-dsbc/` matrices.
4. **Pressure Unit Consistency (`429` draft SKUs with rated pressure):**
   - Verified uniform en-dash spacing and `bar` unit formatting (`0.6 – 12 bar`, `-0.95 – 14 bar`, `0.3 – 10 bar`, `0 – 10 bar`, `2 – 10 bar (بسته به مدل پایلوت)`).
5. **Clean Persian Technical Titles, Descriptions & Aliases (`423` draft SKUs):**
   - Fixed `DSBC` vs `DSBC-D3` title inconsistency (`مدل PPSA` mislabeling cushioning as model, missing `mm` units) to uniform `جک پنوماتیک فستو DSBC قطر <bore> mm کورس <stroke> mm (PPSA/PPVA)`.
   - Standardized Festo `QS*` fitting titles (`رابط ... فستو مدل <CODE>`), removing redundant `سری QSSF ... QSSF-...` / `سری QSLV ... QSLV-...` repetition.
   - Standardized Bosch Rexroth / AVENTICS `HF03-LG` titles with `مدل <CODE>`, and removed broken `BOSCH-REXROTH-/-AVENTICS-...` slug artifacts from `aliases` and `equivalentTo`.
   - Fixed Persian orthography and duplicated wording in `Norgren BL72/BL73/BL74` (`نوع تخلیه تخلیه` → `نوع تخلیه:`, `قطع کن` → `قطع‌کن`), `DSBC-D3` (`سه شیار` → `سه‌شیار`), and `QSS-F` descriptions, and synchronized `seo.seoTitle` and `seo.metaDescription`.

---

## 3. Readiness Gap Distribution & JPC / SMC Equivalent Coverage

### Missing Field Prevalence Across All `460` Draft SKUs
| Missing / Unverified Field | Draft SKUs Affected | Impact on Publication Readiness |
| :--- | :---: | :--- |
| `media.imageUrl` (`hasProductPhoto: false`) | 460 / 460 (100%) | Currently uses ISO 1219 SVG schematic fallback; real product photos in `assets/products/<SKU>.webp` recommended for PDP quality |
| `verificationStatus` final engineering QA sign-off | 460 / 460 (100%) | All drafts remain `manufacturer_catalog_verified_pending_final_qa` or `historical_catalog_reference_only` |
| `technicalAttributes.flowRateLMin` | 430 / 460 (93.5%) | Critical for Norgren FRLs (`BL72/73/74`), silencers (`T40`), and Rexroth valves; optional (air consumption) for DSBC cylinders & QS fittings |
| `technicalAttributes.packQuantity` | 425 / 460 (92.4%) | Required clarification on non-bulk Festo fittings (`QS`, `QSS`, `QSH`, `QSLV`, `QSSF`, `QSC`) before quoting unit vs pack price |
| `articleNumber` (Manufacturer Order No.) | 250 / 460 (54.3%) | Missing on Festo `DSBC` bores 50/63/80 (105 SKUs), non-`QS`/`QSS`/`QS-reducing` fittings (67 SKUs), all Norgren drafts (47 SKUs), and all Rexroth drafts (31 SKUs) |
| `technicalAttributes.standards` (explicit standard) | 172 / 460 (37.4%) | Currently placeholder `["مطابق کاتالوگ سازنده"]` on Festo fittings, Norgren, and Rexroth drafts |
| `technicalAttributes.portSize` (specific thread/port) | 117 / 460 (25.4%) | Missing/generic on metric-only fittings (`74`), `QSSF` unverified thread type/gender (`12`), and Rexroth `HF03-LG` (`31`) |
| `technicalAttributes.pressureRange` (exact model rating) | 61 / 460 (13.3%) | Family-level placeholder on Norgren `V60`/`V61`/`V63` (`30`) and Rexroth `HF03-LG` (`31`) |
| `technicalAttributes.coilVoltage` (nominal voltage) | 44 / 460 (9.6%) | Range/unconfirmed (`12–250 V AC/DC` on Norgren `-JB` / `-L7` coils; `'بسته به کد بوبین'` on Rexroth `0820055...`) |
| `technicalAttributes.valveFunction` & `actuationType` | 29 / 460 (6.3%) | Missing on all Rexroth `HF03-LG` valve/manifold drafts (`29` SKUs) |

### JPC & SMC Cross-Reference Status Note
- **JPC Proprietary SKUs:** All **10** JPC SKUs (Rows `491–500`) are already **`published`**. Promoting high-demand Festo and Norgren SKUs directly strengthens bidirectional linking to `JPC-DNC-63-200-PPV-A`, `JPC-4V210-08-24DC`, `JPC-4V330C-10-24DC`, `JPC-AC4010-04-D`, and `JPC-HVFF-ASC-SET`.
- **SMC Equivalents:** There are **0 standalone SMC-branded SKU records** in `data/catalog-500.json`. SMC part numbers appear strictly inside `equivalentTo` / `crossReferences` of published JPC records (`SMC CP96SDB63-200C`, `SMC SY5120-5LZD-02`, `SMC SY5220-5LZD-02`, `SMC SY7320-5LZD-03`, `SMC CA2B80-150`, `SMC CQ2B40-50DM`, `SMC CM2B25-100`, `SMC AC40-04DG-A`, `SMC KQ2 / AS / TU`). Until standalone SMC PIM records are added in a future catalog batch, publishing the **Festo ISO 15552**, **Festo QS**, and **Norgren V61 / BL73** equivalents below captures demand for those shared industrial footprints (`ISO 15552`, `G1/4 5/2`, `G3/8 FRL`, `6–10 mm push-in`).

---

## 4. Top 15 High-Demand Unpublished SKUs Closest to Publication

Selection balances **minimal missing technical data** (closest to publication) and **commercial / cross-reference demand** across **Festo**, **Norgren**, **Bosch Rexroth / AVENTICS**, and **JPC / SMC equivalent footprints**.

| Rank | Row | Site SKU (`sku`) & Model (`modelCode`) | Brand / Series | Article No. | JPC & SMC Equivalent Footprint | Readiness Tier | Exact Missing Technical Fields |
| :---: | :---: | :--- | :--- | :---: | :--- | :--- | :--- |
| **1** | 9 | `FESTO-DSBC-32-50-PPVA-N3`<br>`DSBC-32-50-PPVA-N3` | Festo<br>`DSBC` | `1376424` | JPC: `JPC-DNC` (32×50 mm)<br>SMC eq. series: `SMC CP96SDB32-50` | **Tier 1** (2 fields + QA) | • `media.imageUrl` (product photo; SVG fallback active)<br>• `technicalAttributes.flowRateLMin` (nominal air consumption, optional for cylinders)<br>• Final engineering QA sign-off (`verificationStatus`) |
| **2** | 25 | `FESTO-DSBC-32-200-PPVA-N3`<br>`DSBC-32-200-PPVA-N3` | Festo<br>`DSBC` | `1376429` | JPC: `JPC-DNC` (32×200 mm)<br>SMC eq. series: `SMC CP96SDB32-200` | **Tier 1** (2 fields + QA) | • `media.imageUrl` (product photo)<br>• `technicalAttributes.flowRateLMin` (optional air consumption)<br>• Final engineering QA sign-off (`verificationStatus`) |
| **3** | 61 | `FESTO-DSBC-40-200-PPVA-N3`<br>`DSBC-40-200-PPVA-N3` | Festo<br>`DSBC` | `1376663` | JPC: `JPC-DNC` (40×200 mm)<br>SMC eq. series: `SMC CP96SDB40-200` | **Tier 1** (2 fields + QA) | • `media.imageUrl` (product photo)<br>• `technicalAttributes.flowRateLMin` (optional air consumption)<br>• Final engineering QA sign-off (`verificationStatus`) |
| **4** | 195 | `FESTO-DSBC-100-200-PPVA-N3`<br>`DSBC-100-200-PPVA-N3` | Festo<br>`DSBC` | `1384811` | JPC: `JPC-DNC` (100×200 mm)<br>SMC eq. series: `SMC CP96SDB100-200` | **Tier 1** (2 fields + QA) | • `media.imageUrl` (product photo)<br>• `technicalAttributes.flowRateLMin` (optional air consumption)<br>• Final engineering QA sign-off (`verificationStatus`) |
| **5** | 253 | `FESTO-DSBC-32-200-D3-PPVA-N3`<br>`DSBC-32-200-D3-PPVA-N3` | Festo<br>`DSBC-D3` | `3656523` | JPC: `JPC-DNC` (32×200 mm; 3-slot note)<br>SMC eq. series: `SMC CP96SDB32-200` | **Tier 1** (2 fields + QA) | • `media.imageUrl` (product photo)<br>• `technicalAttributes.flowRateLMin` (optional air consumption)<br>• Final engineering QA sign-off (`verificationStatus`) |
| **6** | 304 | `FESTO-QS-6-100`<br>`QS-6-100` | Festo<br>`QS` | `130687` | JPC: `JPC-HVFF-ASC-SET` (PU 6 mm)<br>SMC eq. series: `SMC KQ2H06-00A` | **Tier 1** (2 fields + QA) | • `media.imageUrl` (product photo)<br>• `technicalAttributes.standards` (explicit body material / ISO tube spec; currently generic)<br>• Final engineering QA sign-off (`verificationStatus`) |
| **7** | 306 | `FESTO-QS-8-50`<br>`QS-8-50` | Festo<br>`QS` | `130688` | JPC: `JPC-HVFF-ASC-SET` (PU 8 mm)<br>SMC eq. series: `SMC KQ2H08-00A` | **Tier 1** (2 fields + QA) | • `media.imageUrl` (product photo)<br>• `technicalAttributes.standards` (explicit tube/material standard)<br>• Final engineering QA sign-off (`verificationStatus`) |
| **8** | 317 | `FESTO-QS-8-6-50`<br>`QS-8-6-50` | Festo<br>`QS-reducing` | `130692` | JPC: `JPC-HVFF-ASC-SET` (8/6 mm)<br>SMC eq. series: `SMC KQ2H06-08A` | **Tier 1** (2 fields + QA) | • `media.imageUrl` (product photo)<br>• `technicalAttributes.standards` (explicit tube/material standard)<br>• Final engineering QA sign-off (`verificationStatus`) |
| **9** | 325 | `FESTO-QSS-6-100`<br>`QSS-6-100` | Festo<br>`QSS` | `130789` | JPC: `JPC-HVFF-ASC-SET` (6 mm bulkhead)<br>SMC eq. series: `SMC KQ2E06-00A` | **Tier 1** (2 fields + QA) | • `media.imageUrl` (product photo)<br>• `technicalAttributes.standards` (panel cutout / thread & material spec)<br>• Final engineering QA sign-off (`verificationStatus`) |
| **10** | 125 | `FESTO-DSBC-63-100-PPVA-N3`<br>`DSBC-63-100-PPVA-N3` | Festo<br>`DSBC` | *Missing* (`null`) | JPC: `JPC-DNC-63-200-PPV-A` (series)<br>SMC eq. series: `SMC CP96SDB63-100` | **Tier 2** (3 fields + QA) | • `articleNumber` (63 mm bore Festo order code unverified in PIM)<br>• `media.imageUrl` (product photo)<br>• `technicalAttributes.flowRateLMin` (optional air consumption)<br>• Final engineering QA sign-off (`verificationStatus`) |
| **11** | 413 | `NORGREN-V61B513A-A213JH`<br>`V61B513A-A213JH` | Norgren<br>`V61` | *Missing* (`null`) | JPC: `JPC-4V210-08-24DC` (5/2 G1/4)<br>SMC eq. series: `SMC SY5120-5LZD-02` | **Tier 3** (4 fields + QA) | • `articleNumber` (manufacturer order number)<br>• `media.imageUrl` (product photo)<br>• `technicalAttributes.pressureRange` (currently family-level `'2 – 10 bar (بسته به مدل پایلوت)'`, needs model-exact pilot range)<br>• `technicalAttributes.standards` (ISO 228-1 / DIN 43650 / IP rating)<br>• Final engineering QA sign-off (`verificationStatus`) |
| **12** | 433 | `NORGREN-V61B611A-A213JH`<br>`V61B611A-A213JH` | Norgren<br>`V61` | *Missing* (`null`) | JPC: `JPC-4V330C-10-24DC` (5/3 function note)<br>SMC eq. series: `SMC SY7320` (center note) | **Tier 3** (4 fields + QA) | • `articleNumber` (manufacturer order number)<br>• `media.imageUrl` (product photo)<br>• `technicalAttributes.pressureRange` (model-exact pilot pressure rating)<br>• `technicalAttributes.standards` (coil/connector DIN & IP rating)<br>• Final engineering QA sign-off (`verificationStatus`) |
| **13** | 440 | `NORGREN-BL73-301G`<br>`BL73-301G` | Norgren<br>`BL73` | *Missing* (`null`) | JPC: `JPC-AC4010-04-D` (`AC3010` G3/8)<br>SMC eq. series: `SMC AC30-03DG-A` | **Tier 3** (4 fields + QA) | • `articleNumber` (manufacturer order number)<br>• `media.imageUrl` (product photo)<br>• `technicalAttributes.flowRateLMin` (nominal flow rate in L/min)<br>• `technicalAttributes.standards` (micron grade e.g. 5/40 µm & mounting bracket spec)<br>• Final engineering QA sign-off (`verificationStatus`) |
| **14** | 457 | `BOSCH-REXROTH-AVENTICS-0820055301`<br>`0820055301` | Bosch Rexroth / AVENTICS<br>`HF03-LG` | *Missing* (`null`) | JPC: Unverified (`JPC-ENGINEERING-REVIEW`; sibling of published `0820055051` / `0820055201`) | **Tier 4** (10 fields + QA) | • `articleNumber` / current AVENTICS active replacement code<br>• `media.imageUrl` (product photo)<br>• `technicalAttributes.portSize` (`'مطابق دیتاشیت سری'`)<br>• `technicalAttributes.pressureRange` (`'مطابق دیتاشیت HF03-LG'`)<br>• `technicalAttributes.valveFunction` (`null`)<br>• `technicalAttributes.coilVoltage` (`'بسته به کد بوبین (تأیید در زمان استعلام)'`)<br>• `technicalAttributes.actuationType` (`null`)<br>• `technicalAttributes.flowRateLMin` (`null`)<br>• `technicalAttributes.standards` (generic placeholder)<br>• Verified `crossReferences` (`unverified_candidate`) + lifecycle status check |
| **15** | 489 | `BOSCH-REXROTH-AVENTICS-2123210000`<br>`2123210000` | Bosch Rexroth / AVENTICS<br>`HF03-LG` | *Missing* (`null`) | JPC: Unverified (`JPC-ENGINEERING-REVIEW`; sibling of published `2123208000`) | **Tier 4** (8 fields + QA) | • `articleNumber` / current AVENTICS order attribution<br>• `media.imageUrl` (product photo)<br>• `technicalAttributes.portSize` (`'مطابق دیتاشیت سری'`)<br>• `technicalAttributes.pressureRange` (`'مطابق دیتاشیت HF03-LG'`)<br>• `technicalAttributes.tubeOdMm` (`null`)<br>• `technicalAttributes.packQuantity` (`null`)<br>• `technicalAttributes.standards` (generic placeholder)<br>• Verified `crossReferences` (`unverified_candidate`) + lifecycle status check |

> **Note on Ranks 1–9:** All 9 SKUs in Ranks 1–9 already possess verified `articleNumber` values, exact dimensions/ports, pressure ratings, and JPC cross-references. Aside from optional air-consumption (`flowRateLMin`) or explicit `standards` strings, they only need verified product photography (`assets/products/<SKU>.webp`) and final engineering QA sign-off to move from `draft` → `approved` → `published`.

---

## 5. Recommended Next Engineering Actions (Before Next Rollout)

1. **Quick-Win Batch (Promote 20–30 Tier-1 Festo `DSBC` & `QS` SKUs):**
   - Prioritize Ranks 1–9 (`DSBC-32-*`, `DSBC-40-*`, `DSBC-100-*`, `DSBC-32-200-D3-*`, `QS-*-100`/`-50`, `QSS-6-100`), add verified photos in `assets/products/<SKU>.webp`, and confirm `packQuantity` display in UI cards.
2. **Unblock High-Demand Festo Bores 50 / 63 / 80 mm (`105` `DSBC` draft SKUs):**
   - Backfill verified Festo `articleNumber` values from Festo's official DSBC datasheet for bores 50, 63, and 80 mm (highest industrial demand in Iran alongside `JPC-DNC` and `SMC CP96SDB`).
3. **Complete Norgren `V61` / `BL73` Datasheet Verification (`47` Norgren draft SKUs):**
   - Confirm exact model pilot pressure range, `DIN 43650` / `IP65` standards, and order numbers on `-JH` (24V DC LED) valves (`V61B513A-A213JH`, `V61B611A-A213JH`) and `BL73-301G` (filling the missing `G3/8` FRL published slot).
4. **Clarify Festo `QSSF` Thread Gender & Standard (`12` draft SKUs):**
   - Verify from Festo's `QSSF` datasheet whether `1/8`, `1/4`, `3/8`, `1/2` ports are female `G` (ISO 228-1) before removing `'نیازمند تأیید نوع رزوه و نر/ماده'`.
5. **Audit Bosch Rexroth / AVENTICS `HF03-LG` & Plan Standalone SMC Batch:**
   - Cross-check `0820055301` and `2123210000` against Emerson/AVENTICS active catalogs before promotion; separately, scope an initial PIM batch of high-demand standalone **SMC** SKUs (`CP96SDB`, `SY5120`, `SY7320`, `AC30/AC40`, `KQ2`) so SMC codes become first-class searchable PIM items rather than cross-reference aliases only.
