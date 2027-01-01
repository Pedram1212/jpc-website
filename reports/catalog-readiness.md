# JPC Catalog Hygiene & Publication Readiness Audit (`data/catalog-500.json`)

**Audit Date:** 2027-01-01  
**Repository / Branch:** `Pedram1212/jpc-website` (`main`)  
**Catalog Schema Version:** `2.0.0` (`data/catalog-schema.json`)  
**Scope:** 500 Normalized PIM SKUs (`46 published` + `454 draft` unpublished SKUs)  
**Key Catalog Changes Since Previous Audit (2026-12-26):**
- `fd6aaa3` (2026-12-27): Verified Festo `QSSF` threads (`12` draft SKUs) as `G1/8`–`G1/2 (رزوه ماده / Female BSPP، اتصال دیواری Bulkhead)` and harmonized Bosch Rexroth / AVENTICS brand attribution across records.
- `2a9b945` (2026-12-29): Post-verification equivalence & RFQ repair — removed unverified/mismatched bore-stroke cross-references on drafts; retained `7` `unverified_candidate` JPC cross-references (`1` `DSBC`, `3` `V61`, `3` `BL74`).
- `8501bf2` (2026-12-31): Added `5` `technical_spec_svg` diagrams for published JPC SKUs (`byImageResolution`: `5` `technical_spec_svg` / `495` `svg_schematic_fallback`); all `454` draft SKUs remain `svg_schematic_fallback`.

---

## 1. Executive Summary & Inventory Snapshot

| Brand / Manufacturer | Total SKUs | Published | Draft (Unpublished) | Sourcing & Governance Role |
| :--- | :---: | :---: | :---: | :--- |
| **JPC** (`jpc`) | 10 | 10 | 0 | Proprietary JPC brand (`100%` published; `5` with `technical_spec_svg`) |
| **Festo** (`festo`) | 400 | 23 | 377 | International sourcing & cross-reference (`DSBC`, `DSBC-D3`, `QS*`) |
| **Norgren** (`norgren`) | 55 | 9 | 46 | International sourcing & cross-reference (`V60`, `V61`, `V63`, `BL72–74`, `T40`) |
| **Bosch Rexroth / AVENTICS** (`bosch-rexroth`) | 35 | 4 | 31 | Historical legacy reference (`HF03-LG`) |
| **SMC** (Cross-Reference Only) | 0 standalone | 0 | 0 | Referenced strictly in `equivalentTo` of published JPC SKUs (see Section 3) |
| **Total** | **500** | **46** | **454** | **9.2% Published / 90.8% Draft Searchable in RFQ** |

### Draft Inventory Breakdown by Category (`454` unpublished SKUs)
- `pneumatic-cylinders` (Festo `DSBC`: 214, `DSBC-D3`: 70): **284**
- `pneumatic-fittings` (Festo `QS*`: 93 [`QSSF`: 12, `QS-H`: 12, `QSH`: 11, `QSC`: 10, `QS`: 9, `QSS`: 9, `QSL-H`: 9, `QS-reducing`: 8, `QSLV`: 8, `QSS-F`: 5], Bosch Rexroth `HF03-LG`: 2): **95**
- `directional-control-valves` (Norgren `V60`: 14, `V61`: 14, `V63`: 1; Bosch Rexroth `HF03-LG`: 7): **36**
- `valve-manifold-accessories` (Bosch Rexroth `HF03-LG`): **22**
- `air-preparation-frl` (Norgren `BL73`: 4, `BL72`: 3, `BL74`: 3): **10**
- `silencers-exhaust` (Norgren `T40`): **7**

---

## 2. Weekly Formatting Hygiene Summary (`8 / 454` Draft SKUs Standardized + Full Draft Audit)

All edits were applied strictly to `publicationStatus == "draft"` records in `data/catalog-500.json` and mirrored identically into `assets/js/products-data.js` (`0` diffs across all `500` SKUs keyed by `sku`, leaving all `46` published SKUs untouched) **without inventing or guessing any missing engineering specifications**:

1. **Bore / Stroke `mm` Spacing Fix (`1` Festo `DSBC` draft SKU):**
   - `FESTO-DSBC-63-200-PPSA-N3` (Row 134): normalized `'قطر اسمی 63mm، کورس 200mm'` → `'قطر اسمی 63 mm، کورس 200 mm'` in `crossReferences[0].engineeringNoteFa` (re-introduced in `2a9b945`), bringing draft `mm` unit spacing back to **0** unspaced occurrences across all `454` draft records (excluding model codes/IDs/aliases).
2. **Persian ZWNJ Normalization in Search Metadata (`7` Norgren `T40` draft SKUs):**
   - Normalized `'صداخفه کن'` → `'صداخفه‌کن'` across `keywords` and `synonyms` (`14` entries) on `NORGREN-T40C1800`, `NORGREN-T40C3800`, `NORGREN-T40C4800`, `NORGREN-T40B1800`, `NORGREN-T40B2800`, `NORGREN-T40B3800`, and `NORGREN-T40B4800`, matching their `shortDescriptionFa`/`descriptionFa`/`seo.metaDescription` and the ZWNJ convention from `277ccdf`. Search recall is unchanged because `normalizeSearchText()` in `assets/js/app.js` converts `\u200c` to space.
3. **Full Thread, Pressure, Bore/Stroke, Title & Schema Verification (`454` draft SKUs):**
   - **Thread sizes (`portSize` / prose):** **0** spacing or casing errors. `portSize` tokens verified across drafts: `G1/4` (`125`), `G1/8` (`89`), `G3/8` (`79`), `G1/2` (`53`), `R1/8` (`1`), `R1/4` (`1`), `R3/8` (`1`), `R1/2` (`1`). Across all non-ID/non-URL draft fields: `G1/4` (`588`), `G1/8` (`508`), `G3/8` (`288`), `G1/2` (`210`), `R1/8` (`17`), `R1/4` (`17`), `R3/8` (`17`), `R1/2` (`17`).
   - **Pressure units (`bar`):** **0** spacing, capitalization, or hyphen-vs-en-dash anomalies. Exact `pressureRange` distribution: `0.6 – 12 bar` (`284`), `-0.95 – 14 bar` (`93`), `مطابق دیتاشیت HF03-LG` (`31`), `2 – 10 bar (بسته به مدل پایلوت)` (`29`), `0.3 – 10 bar` (`10`), `0 – 10 bar` (`7`).
   - **Bore/stroke & dimensions (`mm`):** All `284` `DSBC` / `DSBC-D3` drafts match `قطر <bore> mm × کورس <stroke> mm` with **0** mismatches between `technicalAttributes`, `titleFa`, `boreStrokeSpec`, `shortDescriptionFa`, and `descriptionFa`.
   - **Flow & voltage units:** `flowRate` / `specs[].value` consistently use `L/min` (`29` Norgren drafts); Persian prose uses `لیتر/دقیقه` (matching all `6` published Norgren valves). Voltage ranges consistently use en-dash with spaces (`15–30 V DC`, `12–250 V AC/DC`).
   - **Persian titles & metadata:** **0** `titleFa` ≠ `nameFa` mismatches, **0** `seoTitle` or `metaDescription` prefix mismatches, **0** trailing/double spaces, **0** Arabic `ي`/`ك`/`ة`/`ى`, **0** missing ending periods, **0** duplicate entries inside `keywords`/`synonyms`/`aliases`/`equivalentTo`, and **0** `keywords` ≠ `synonyms` diffs.
   - **Schema & summary parity:** `company` fields match `data/catalog-schema.json` `const` constraints; `summary` counts (`500` total, `46` published, `454` draft, `5` `technical_spec_svg`, `495` `svg_schematic_fallback`) match actual records.
   - **Intentionally preserved:** `'فیلتر رگلاتور'` in `NORGREN-BL72/73/74` `keywords`/`synonyms` (`20` entries) was intentionally kept alongside `'ست فیلتر رگولاتور روغن‌زن'` because Iranian market users actively search both spellings (also used on published `JPC-AC4010-04-D`). Model-code strings inside `aliases` (e.g., `QSLV-G1/8-4`) were preserved as-is.

---

## 3. Readiness Gap Distribution & JPC / SMC Equivalent Coverage

### Missing / Unverified Field Prevalence Across All `454` Draft SKUs

| Missing / Unverified Field | Draft SKUs Affected | Share | Impact on Publication Readiness |
| :--- | :---: | :---: | :--- |
| `media.imageUrl` (`imageStatus: "svg_schematic_fallback"`) | 454 / 454 | 100.0% | No real product photo or `technical_spec_svg` diagram yet (`hasProductPhoto: false`) |
| `verificationStatus` final engineering QA sign-off | 454 / 454 | 100.0% | `423` remain `manufacturer_catalog_verified_pending_final_qa`; `31` remain `historical_catalog_reference_only` |
| `crossReferences` empty (`[]`) | 447 / 454 | 98.5% | Only `7` drafts currently carry an `unverified_candidate` link (`DSBC-63-200-PPSA-N3`, `3` `V61`, `3` `BL74`) after `2a9b945` stripped mismatched equivalents |
| `technicalAttributes.flowRateLMin` (`null`) | 425 / 454 | 93.6% | Critical for Norgren FRLs (`BL72/73/74`), silencers (`T40`), and Rexroth valves; optional (air consumption) for `DSBC` cylinders & `QS*` fittings |
| `technicalAttributes.packQuantity` (`null`) | 420 / 454 | 92.5% | `34` Festo pack-suffix drafts (`-100`/`-50`/`-20`) are populated; remaining SKUs need unit-vs-pack confirmation before quoting |
| `articleNumber` (`null` / empty) | 249 / 454 | 54.8% | Missing on Festo `DSBC` bores `50/63/80` (`105`), `7` Festo fitting sub-families (`67`), all Norgren drafts (`46`), and all Rexroth drafts (`31`) |
| `technicalAttributes.standards` (placeholder) | 170 / 454 | 37.4% | Currently `["مطابق کاتالوگ سازنده"]` on Festo `QS*` (`93`), Norgren (`46`), and Rexroth (`31`) drafts |
| `technicalAttributes.portSize` (non-specific) | 104 / 454 | 22.9% | `73` Festo push-in metric-only (`'متریک / فشاری'`, expected by design) + `31` Rexroth placeholder (`'مطابق دیتاشیت سری'`). All `12` Festo `QSSF` drafts are now resolved to `G1/8`–`G1/2` Female BSPP. |
| `technicalAttributes.pressureRange` (family/placeholder) | 60 / 454 | 13.2% | Family-level `'2 – 10 bar (بسته به مدل پایلوت)'` on Norgren `V60`/`V61`/`V63` (`29`) and `'مطابق دیتاشیت HF03-LG'` on Rexroth (`31`) |
| `technicalAttributes.coilVoltage` (range / TBD, valves) | 36 / 454 | 7.9% | `14` Norgren `15–30 V DC (LED)`, `15` Norgren `12–250 V AC/DC`, and `7` Rexroth `'بسته به کد بوبین (تأیید در زمان استعلام)'` |
| `technicalAttributes.valveFunction` (`null`, Rexroth) | 31 / 454 | 6.8% | Missing across all `31` Bosch Rexroth / AVENTICS `HF03-LG` drafts (`7` directional valves, `22` manifold accessories, `2` fittings) |
| `technicalAttributes.actuationType` (`null`, Rexroth) | 31 / 454 | 6.8% | Missing across all `31` Bosch Rexroth / AVENTICS `HF03-LG` drafts |

### JPC & SMC Cross-Reference Status Note
- **JPC Proprietary SKUs:** All **10** JPC SKUs (Rows `491–500`) are **`published`**, and `5` now have `technical_spec_svg` diagrams (`JPC-3V210-06-24DC`, `JPC-4V210-08-24DC`, `JPC-4V220-08-220AC`, `JPC-4V330C-10-24DC`, `JPC-DNC-63-200-PPV-A`).
- **SMC Equivalents:** There are **0 standalone SMC-branded SKU records** in `data/catalog-500.json`. Exact SMC codes recorded in the catalog appear strictly in `equivalentTo` on published JPC SKUs:
  - `SMC CP96SDB63-200C` (`JPC-DNC-63-200-PPV-A`)
  - `SMC SY5120-5LZD-02` (`JPC-4V210-08-24DC`)
  - `SMC SY5220-5LZD-02` (`JPC-4V220-08-220AC`)
  - `SMC SY7320-5LZD-03` (`JPC-4V330C-10-24DC`)
  - `SMC CA2B80-150` (`JPC-SC-80x150-S`)
  - `SMC CQ2B40-50DM` (`JPC-ADVU-40-50-PA`)
  - `SMC CM2B25-100` (`JPC-MAL-25x100-CA`)
  - `SMC AC40-04DG-A` (`JPC-AC4010-04-D`)
  - `SMC KQ2 / AS / TU` (`JPC-HVFF-ASC-SET`)

---

## 4. Top 15 High-Demand Unpublished SKUs Closest to Publication

Ranked by **minimal missing technical fields** paired with **commercial demand & cross-reference coverage** across **Festo**, **Norgren**, **Bosch Rexroth / AVENTICS**, and **JPC / SMC equivalent footprints**. Only verified catalog codes are cited; SMC references marked *series footprint* are not standalone records in `data/catalog-500.json`.

| Rank | Row | Site SKU (`sku`) & Model (`modelCode`) | Brand / Series | Article No. | JPC & SMC Equivalent Footprint | Readiness Tier | Exact Missing / Unverified Technical Fields |
| :---: | :---: | :--- | :--- | :---: | :--- | :--- | :--- |
| **1** | 195 | `FESTO-DSBC-100-200-PPVA-N3`<br>`DSBC-100-200-PPVA-N3` | Festo<br>`DSBC` | `1384811` | JPC: `JPC-DNC` family (`100×200 mm`, G1/2)<br>SMC: `CP96SDB` series footprint *(not in PIM)* | **Tier 1** | • `media.imageUrl` (`svg_schematic_fallback`)<br>• `technicalAttributes.flowRateLMin` (`null`, optional air consumption)<br>• `technicalAttributes.packQuantity` (`null`)<br>• `crossReferences` (`[]`)<br>• Final QA (`verificationStatus`) |
| **2** | 219 | `FESTO-DSBC-125-200-PPVA-N3`<br>`DSBC-125-200-PPVA-N3` | Festo<br>`DSBC` | `1804963` | JPC: `JPC-DNC` family (`125×200 mm`, G1/2)<br>SMC: `CP96SDB` series footprint *(not in PIM)* | **Tier 1** | • `media.imageUrl` (`svg_schematic_fallback`)<br>• `technicalAttributes.flowRateLMin` (`null`, optional air consumption)<br>• `technicalAttributes.packQuantity` (`null`)<br>• `crossReferences` (`[]`)<br>• Final QA (`verificationStatus`) |
| **3** | 237 | `FESTO-DSBC-32-50-D3-PPVA-N3`<br>`DSBC-32-50-D3-PPVA-N3` | Festo<br>`DSBC-D3` | `3656515` | JPC: `JPC-DNC` family (`32×50 mm`, G1/8, 3-slot)<br>SMC: `CP96SDB` series footprint *(not in PIM)* | **Tier 1** | • `media.imageUrl` (`svg_schematic_fallback`)<br>• `technicalAttributes.flowRateLMin` (`null`, optional air consumption)<br>• `technicalAttributes.packQuantity` (`null`)<br>• `crossReferences` (`[]`)<br>• Final QA (`verificationStatus`) |
| **4** | 253 | `FESTO-DSBC-32-200-D3-PPVA-N3`<br>`DSBC-32-200-D3-PPVA-N3` | Festo<br>`DSBC-D3` | `3656523` | JPC: `JPC-DNC` family (`32×200 mm`, G1/8, 3-slot)<br>SMC: `CP96SDB` series footprint *(not in PIM)* | **Tier 1** | • `media.imageUrl` (`svg_schematic_fallback`)<br>• `technicalAttributes.flowRateLMin` (`null`, optional air consumption)<br>• `technicalAttributes.packQuantity` (`null`)<br>• `crossReferences` (`[]`)<br>• Final QA (`verificationStatus`) |
| **5** | 273 | `FESTO-DSBC-40-50-D3-PPVA-N3`<br>`DSBC-40-50-D3-PPVA-N3` | Festo<br>`DSBC-D3` | `3660619` | JPC: `JPC-DNC` family (`40×50 mm`, G1/4, 3-slot)<br>SMC: `CP96SDB` series footprint *(not in PIM)* | **Tier 1** | • `media.imageUrl` (`svg_schematic_fallback`)<br>• `technicalAttributes.flowRateLMin` (`null`, optional air consumption)<br>• `technicalAttributes.packQuantity` (`null`)<br>• `crossReferences` (`[]`)<br>• Final QA (`verificationStatus`) |
| **6** | 306 | `FESTO-QS-8-50`<br>`QS-8-50` | Festo<br>`QS` | `130688` | JPC: `JPC-HVFF-ASC-SET` (`8 mm` push-in, pack `50`)<br>SMC: `SMC KQ2 / AS / TU` *(PIM alias on JPC-HVFF)* | **Tier 1** | • `media.imageUrl` (`svg_schematic_fallback`)<br>• `technicalAttributes.standards` (placeholder `["مطابق کاتالوگ سازنده"]`)<br>• `technicalAttributes.flowRateLMin` (`null`, optional for fitting)<br>• `technicalAttributes.portSize` (`'متریک / فشاری'`, expected by design)<br>• `crossReferences` (`[]`) + Final QA |
| **7** | 308 | `FESTO-QS-10-50`<br>`QS-10-50` | Festo<br>`QS` | `130689` | JPC: `JPC-HVFF-ASC-SET` (`10 mm` push-in, pack `50`)<br>SMC: `SMC KQ2 / AS / TU` *(PIM alias on JPC-HVFF)* | **Tier 1** | • `media.imageUrl` (`svg_schematic_fallback`)<br>• `technicalAttributes.standards` (placeholder)<br>• `technicalAttributes.flowRateLMin` (`null`, optional for fitting)<br>• `technicalAttributes.portSize` (`'متریک / فشاری'`, expected by design)<br>• `crossReferences` (`[]`) + Final QA |
| **8** | 317 | `FESTO-QS-8-6-50`<br>`QS-8-6-50` | Festo<br>`QS-reducing` | `130692` | JPC: `JPC-HVFF-ASC-SET` (`8/6 mm` reducer, pack `50`)<br>SMC: `SMC KQ2 / AS / TU` *(PIM alias on JPC-HVFF)* | **Tier 1** | • `media.imageUrl` (`svg_schematic_fallback`)<br>• `technicalAttributes.standards` (placeholder)<br>• `technicalAttributes.flowRateLMin` (`null`, optional for fitting)<br>• `technicalAttributes.portSize` (`'متریک / فشاری'`, expected by design)<br>• `crossReferences` (`[]`) + Final QA |
| **9** | 325 | `FESTO-QSS-6-100`<br>`QSS-6-100` | Festo<br>`QSS` | `130789` | JPC: `JPC-HVFF-ASC-SET` (`6 mm` bulkhead, pack `100`)<br>SMC: `SMC KQ2 / AS / TU` *(PIM alias on JPC-HVFF)* | **Tier 1** | • `media.imageUrl` (`svg_schematic_fallback`)<br>• `technicalAttributes.standards` (placeholder)<br>• `technicalAttributes.flowRateLMin` (`null`, optional for fitting)<br>• `technicalAttributes.portSize` (`'متریک / فشاری'`, expected by design)<br>• `crossReferences` (`[]`) + Final QA |
| **10** | 327 | `FESTO-QSS-8-50`<br>`QSS-8-50` | Festo<br>`QSS` | `130790` | JPC: `JPC-HVFF-ASC-SET` (`8 mm` bulkhead, pack `50`)<br>SMC: `SMC KQ2 / AS / TU` *(PIM alias on JPC-HVFF)* | **Tier 1** | • `media.imageUrl` (`svg_schematic_fallback`)<br>• `technicalAttributes.standards` (placeholder)<br>• `technicalAttributes.flowRateLMin` (`null`, optional for fitting)<br>• `technicalAttributes.portSize` (`'متریک / فشاری'`, expected by design)<br>• `crossReferences` (`[]`) + Final QA |
| **11** | 134 | `FESTO-DSBC-63-200-PPSA-N3`<br>`DSBC-63-200-PPSA-N3` | Festo<br>`DSBC` | *Missing* (`null`) | JPC: `JPC-DNC-63-200-PPV-A` *(linked `unverified_candidate`, note PPS vs PPV)*<br>SMC: `SMC CP96SDB63-200C` *(exact code on JPC-DNC)* | **Tier 2** | • `articleNumber` (`null` — bore `63 mm` unverified)<br>• `media.imageUrl` (`svg_schematic_fallback`)<br>• `technicalAttributes.flowRateLMin` (`null`)<br>• `technicalAttributes.packQuantity` (`null`)<br>• `crossReferences` verification (`unverified_candidate`) + Final QA |
| **12** | 415 | `NORGREN-V61B513A-A313JH`<br>`V61B513A-A313JH` | Norgren<br>`V61` | *Missing* (`null`) | JPC: `JPC-4V210-08-24DC` *(linked `unverified_candidate`, 5/2 G1/4)*<br>SMC: `SMC SY5120-5LZD-02` *(exact code on JPC-4V210)* | **Tier 3** | • `articleNumber` (`null`)<br>• `media.imageUrl` (`svg_schematic_fallback`)<br>• `technicalAttributes.pressureRange` (`'2 – 10 bar (بسته به مدل پایلوت)'`, needs model-exact range)<br>• `technicalAttributes.coilVoltage` (`'15–30 V DC (LED)'`, confirm nominal voltage)<br>• `technicalAttributes.packQuantity` (`null`)<br>• `technicalAttributes.standards` (placeholder)<br>• `crossReferences` verification (`unverified_candidate`) + Final QA |
| **13** | 445 | `NORGREN-BL74-421G`<br>`BL74-421G` | Norgren<br>`BL74` | *Missing* (`null`) | JPC: `JPC-AC4010-04-D` *(linked `unverified_candidate`, G1/2 FRL)*<br>SMC: `SMC AC40-04DG-A` *(exact code on JPC-AC4010)* | **Tier 3** | • `articleNumber` (`null`)<br>• `media.imageUrl` (`svg_schematic_fallback`)<br>• `technicalAttributes.flowRateLMin` (`null`)<br>• `technicalAttributes.packQuantity` (`null`)<br>• `technicalAttributes.standards` (placeholder)<br>• `crossReferences` verification (`unverified_candidate`) + Final QA |
| **14** | 440 | `NORGREN-BL73-301G`<br>`BL73-301G` | Norgren<br>`BL73` | *Missing* (`null`) | JPC: `JPC-AC4010-04-D` family *(G3/8 slot gap vs published G1/4 & G1/2)*<br>SMC: `AC30` series footprint *(not in PIM)* | **Tier 3** | • `articleNumber` (`null`)<br>• `media.imageUrl` (`svg_schematic_fallback`)<br>• `technicalAttributes.flowRateLMin` (`null`)<br>• `technicalAttributes.packQuantity` (`null`)<br>• `technicalAttributes.standards` (placeholder)<br>• `crossReferences` (`[]`) + Final QA |
| **15** | 457 | `BOSCH-REXROTH-AVENTICS-0820055301`<br>`0820055301` | Bosch Rexroth / AVENTICS<br>`HF03-LG` | *Missing* (`null`) | JPC: None *(sibling of published `0820055051` / `0820055201`)*<br>SMC: None recorded | **Tier 4** | • `articleNumber` / active AVENTICS code (`null`)<br>• `media.imageUrl` (`svg_schematic_fallback`)<br>• `technicalAttributes.portSize` (`'مطابق دیتاشیت سری'`)<br>• `technicalAttributes.pressureRange` (`'مطابق دیتاشیت HF03-LG'`)<br>• `technicalAttributes.valveFunction` (`null`)<br>• `technicalAttributes.actuationType` (`null`)<br>• `technicalAttributes.coilVoltage` (`'بسته به کد بوبین (تأیید در زمان استعلام)'`)<br>• `technicalAttributes.flowRateLMin` (`null`)<br>• `technicalAttributes.packQuantity` (`null`)<br>• `technicalAttributes.standards` (placeholder)<br>• `crossReferences` (`[]`) + lifecycle check + Final QA |

> **Note on Ranks 1–10 (Tier 1):** All `10` SKUs already hold verified Festo `articleNumber` values, exact core engineering dimensions (`bore`/`stroke`/`rod`/`port`/`ISO 15552` on cylinders, `tubeOdMm`/`packQuantity` on fittings), and numeric `pressureRange` strings. Generating `technical_spec_svg` diagrams (following `8501bf2`) or adding verified product photos, explicitly recording material/tube standards on `QS*`, and signing off engineering QA unlocks immediate promotion from `draft` → `approved` → `published`.

---

## 5. Recommended Next Engineering Actions

1. **Promote Tier-1 Quick-Win Batch (Ranks 1–10):**
   - Generate verified `technical_spec_svg` visuals (or upload real photos) and complete final engineering QA for `DSBC-100-200`, `DSBC-125-200`, `DSBC-32-50-D3`, `DSBC-32-200-D3`, `DSBC-40-50-D3`, `QS-8-50`, `QS-10-50`, `QS-8-6-50`, `QSS-6-100`, and `QSS-8-50`.
2. **Backfill Festo `DSBC` Bore `50 / 63 / 80 mm` Article Numbers (`105` drafts):**
   - Start with `FESTO-DSBC-63-200-PPSA-N3` (Rank 11, already cross-referenced to `JPC-DNC-63-200-PPV-A`), `FESTO-DSBC-63-100-PPVA-N3`, and `FESTO-DSBC-80-100-PPVA-N3` from Festo's official `DSBC` datasheet.
3. **Complete Norgren `V61` / `BL74` / `BL73` Datasheet Verification (`46` drafts):**
   - Verify exact order numbers, model-exact pilot pressure ranges, nominal coil voltages (`15–30 V DC` / `12–250 V AC/DC`), `flowRateLMin` (for `BL72/73/74` & `T40`), and `standards` on Ranks 12–14 first, then upgrade verified `crossReferences` from `unverified_candidate`.
4. **Verify Bosch Rexroth / AVENTICS `HF03-LG` Lifecycle Status (`31` drafts):**
   - Cross-check Rank 15 (`0820055301`) and directional-valve/fitting siblings against active AVENTICS/Emerson catalogs before populating `valveFunction`, `actuationType`, `portSize`, `pressureRange`, and `coilVoltage`.
5. **Scope Standalone SMC PIM Batch:**
   - Currently `0` standalone SMC SKUs exist in `data/catalog-500.json`; adding a verified batch aligned with the JPC-linked codes (`CP96SDB63-200C`, `SY5120-5LZD-02`, `SY7320-5LZD-03`, `AC40-04DG-A`, `KQ2`) will turn SMC equivalents into first-class searchable catalog records.
