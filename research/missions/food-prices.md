# Founding mission candidate: Nigeria Staple Price Evidence

Build an evidence-audit workflow for published price claims, not a new price tracker. Start with one official historical report; make comparison and contradiction handling auditable. Actual downstream utility is a hypothesis, not a finding.

## Live pilot receipts (one publisher)

Primary source: [Nigeria National Bureau of Statistics, Selected Food Price Watch, April 2025](https://microdata.nigerianstat.gov.ng/index.php/catalog/162/download/1229/Selected_Food_Report_Apr25.pdf#page=4), cover dated May 2025; observation period is April 2025. Checked Dec 17, 2026. [Catalog](https://microdata.nigerianstat.gov.ng/index.php/catalog/162/related-materials) identifies the report and distinct XLSX. Its footer retains copyright. Preserve only minimum attributed facts, locators and original analysis; do not bundle PDFs, table dumps, workbook or image crops.

| Receipt | Scope and normalized unit | Evidence | Disposition |
|---|---|---|---|
| NG-NBS-2025-04-RICE-EN | Enugu state average; April 2025; loose local short-grained rice; 1 kg; NGN | ₦2,600. Executive summary state profile; National rice panel; second appendix table, Rice Local short-Grained row, Highest column. | Corroborated within source; empirical independence not established. |
| NG-NBS-2025-04-RICE-OY | Oyo state average; April 2025; same item/unit | ₦1,800. Same sections; appendix Lowest column. | Corroborated within source; empirical independence not established. |
| NG-NBS-2025-04-YAM-NG | Nigeria national average; April 2025; yam tuber; 1 kg; NGN | Executive summary ₦2,249.08 versus National yam panel and national appendix table ₦2,240.08. | Conflict; no producer correction checked. |

The national April rice figure is ₦2,144.05, not interchangeable with the two state averages; neither state average is a present-day market quote. The report rebasing note explicitly warns about changed specifications such as eggs per dozen versus per crate of 30. Preserve original labels, geography, edition, unit, aggregation and observation period. For yam the report gives April 2024 ₦1,130.37 and March 2025 ₦2,141.13. Recalculate `100 * (current / baseline - 1)` before rounding to two decimals: ₦2,240.08 implies +98.17% YoY and +4.62% MoM, both matching printed changes; ₦2,249.08 implies +98.97% and +5.04%. This supports a likely reading, not a final correction.

## Independent recheck

First inspect the primary PDF sections by title without seeing proposed values. Browser: open linked report above and search the original item names. The National rice and yam panels are on the same page with printed footer 6; the appendix starts at printed page 15. Physical PDF page numbering may differ. If direct download fails, use official catalog 'Selected Food Price Watch April 2025' entry (resource 1229); separate [XLSX entry](https://microdata.nigerianstat.gov.ng/index.php/catalog/162/download/1231) is cross-checked below. No credentials are needed to use indexed public report text; stop rather than attempting to bypass any access barrier.

```sh
# Fetch locally only; do not commit the source PDF or extracted text.
dir=$(mktemp -d)
curl -fLsS 'https://microdata.nigerianstat.gov.ng/index.php/catalog/162/download/1229/Selected_Food_Report_Apr25.pdf' -o "$dir/april.pdf"
file "$dir/april.pdf"        # expect PDF, not HTML
sha256sum "$dir/april.pdf"  # record when a fetch genuinely succeeds
pdftotext -layout "$dir/april.pdf" "$dir/april.txt"
grep -inE 'executive summary|rice local|short.grained|yam tuber|2,24[09]\.08' "$dir/april.txt"
```

Original binary fetched successfully and validated by Poppler: 5,702,720 bytes, 17 pages, SHA-256 `a1b94aaf30f13d7e25cf78c277672a106439b1dbbfddfd1043ac70de14a7edeb`. PDF page 3 gives the yam summary; page 4 gives the Enugu/Oyo rice summary; page 5 explains methodology; page 16 contains both verified appendix rows. The page 6 national panel is image-based (available in indexed extraction, not ordinary Poppler text extraction). Publisher's second representation checks transcription, not independent observations. A second analyst independently read the primary PDF without first seeing the proposed values: confirmed p4/p6/p16 Enugu ₦2,600, Oyo ₦1,800 and national rice ₦2,144.05; p3 vs p6/p16 yam discrepancy, both baselines and the 98.17% recomputation. This is independent extraction from one source, not independent economic observation.

## Evaluation and alternatives

Randomize representative, non-overlapping claim batches across one-pass vs. blind re-extraction plus adjudication. Use a held-out human adjudicator, include naturally conflicting cases and separately label seeded control errors, record accepted error rate, appropriate holds, missed true facts, evidence completeness and review minutes. Start with cited facts before field collection or aid recommendations. Phone contributor reads a single claim; AI extracts provisional evidence and suggests inconsistencies; analyst adjudicates units and provenance; humans are not required to share credentials. Evaluate analyst reuse before claiming benefit.

[World Bank monthly estimates](https://microdata.worldbank.org/catalog/4503) ([CC BY 4.0 official listing](https://datacatalog.worldbank.org/search/dataset/0060190/nigeria-monthly-food-price-estimates-by-product-and-market)) use partly imputed market data and potentially common inputs; do not treat numerical agreement as independent replication or merge with NBS state aggregates. [HFCP](https://microdata.worldbank.org/catalog/8197) has volunteer and enumerator records; verify exact reuse terms for any redistribution.

Alternatives: [HOT Tasking Manager](https://github.com/hotosm/tasking-manager) already coordinates real mapping contributions, and [ODbL](https://www.openstreetmap.org/copyright) governs OSM data; use, not duplicate it. [Collaborative Lean math](https://github.com/teorth/equational_theories) has stronger deterministic proof checks but harder phone participation. [Open textbook adaptation](https://openstax.org/books/algebra-and-trigonometry/pages/preface) is useful and accessible, but needs education outcomes and edition-specific rights review. This pilot currently wins in practical fit for a cross-role, testable evidence workflow, not proven societal impact.

### Cross-check completed

A separate AI-assisted source reader took a fresh reading before consulting the pilot note. The primary PDF checksum matched, native text confirmed pages 3, 4 and 16, and rendering and OCR of physical page 6 confirmed the national panel. This is an independent extraction from the same source, not a separate survey or human review. Direct links: [yam summary](https://microdata.nigerianstat.gov.ng/index.php/catalog/162/download/1229/Selected_Food_Report_Apr25.pdf#page=3), [rice summary](https://microdata.nigerianstat.gov.ng/index.php/catalog/162/download/1229/Selected_Food_Report_Apr25.pdf#page=4), [national panel](https://microdata.nigerianstat.gov.ng/index.php/catalog/162/download/1229/Selected_Food_Report_Apr25.pdf#page=6), [appendix](https://microdata.nigerianstat.gov.ng/index.php/catalog/162/download/1229/Selected_Food_Report_Apr25.pdf#page=16).


### Companion workbook cross-check

The [official companion workbook](https://microdata.nigerianstat.gov.ng/index.php/catalog/162/download/1231) was fetched separately, read without modifying it, and pinned to SHA-256 `cc3bd768935f01e295043c0812a5ee7380da16b07c6c473a3f376e49cd3017a4` (20,098 bytes). The tab is titled `Selected Food Dec 2024`, but cell D1 explicitly labels the data column `Average of Apr-25`. Verify the header, not the tab name. Row 43 is `Yam Tuber`; D43 rounds to **₦2,240.08**. March (C43) and prior April (B43) are the references used by the formulas in E43 and F43, which round to 4.62% and 98.17%. Rice row 30 confirms the national April value at D30 and Enugu/Oyo extrema at G30/H30. The companion workbook and PDF panel/appendix thus agree; the PDF summary remains contradictory. We flag the likely summary discrepancy without claiming an NBS correction or a new market observation. The workbook is evidence linked here, not a redistributed artifact.
