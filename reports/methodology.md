# Methodology

## 1. Data sources

### Used
| Dataset | Publisher | Table | Units | Years | Accessed |
|---|---|---|---|---|---|
| Per Capita Net State Domestic Product (Constant Prices) | Reserve Bank of India, *Handbook of Statistics on Indian States 2025-26* (released 30 Nov 2026) | Table 20 | ₹ per person, 2011-12 prices | 2011-12 to 2025-26 | 18 Dec 2026 |
| Net State Domestic Product (Constant Prices) | same | Table 24 | ₹ lakh, 2011-12 prices | 2011-12 to 2025-26 | 18 Dec 2026 |

* Handbook page: https://www.rbi.org.in/Scripts/AnnualPublications.aspx?head=Handbook+of+Statistics+on+Indian+States
* Table 20 PDF: https://rbidocs.rbi.org.in/rdocs/Publications/PDFs/20T_HSI30112026AAF6B12A60FA48298743E58EB0C1977B.PDF
* Table 24 PDF: https://rbidocs.rbi.org.in/rdocs/Publications/PDFs/24T_HSI30112026F4E58AE75CB04AC6994A1D254E78314A.PDF
* Original compiler: National Statistics Office (NSO), Ministry of Statistics and Programme Implementation.

### Considered, not used
* **GSDP (Tables 21-22):** gross figures include depreciation. NSDP is the measure from which per capita income is defined, so it was used for consistency with Table 20.
* **Current-price per capita NSDP (Table 19):** mixes inflation with real growth.
* **MoSPI and eSankhyiki portals, data.gov.in:** the same NSO series, but the portals are JavaScript applications without stable direct-download links. The RBI handbook is the most consolidated, citable compilation with a single release date.

### Why the price base matters
All data use the **2011-12 constant-price base**, so growth figures are real (inflation-adjusted) and every year is comparable. No series from different bases were combined.

## 2. Acquisition

The 2025-26 handbook publishes these tables as PDF only. The RBI document server answers scripted requests with a JavaScript browser-check page, which this project did not try to bypass. Instead:

1. Each PDF was opened in an ordinary browser.
2. Its text layer was read with Mozilla's open-source PDF.js (snippet in `src/data_collection.py`). Text items were grouped into rows by vertical position, and cells were joined with `|`.
3. The SHA-256 hash of each extract was computed in the browser and compared with the saved file. They match exactly (recorded in `EXPECTED_SHA256`). **No value was typed by hand.**
4. `data/raw/*.txt` are those untouched extracts, including titles, footnotes and page numbers.

Manual reproduction: download the two PDFs from the links above and compare, or rerun the snippet in a browser console.

## 3. Cleaning (`src/data_cleaning.py`)

| Step | Result |
|---|---|
| Parse Indian digit grouping (`1,06,711` → 106711) | 990 values parsed (33 states/UTs × 15 years × 2 tables) |
| `-` ("Not Available") → NaN | 19 missing per capita values (Table 20) |
| Standardise FY labels to `YYYY-YY`; check end = start + 1 | All 15 labels valid |
| Standardise state names (map for "and"/"&", "Orissa", etc.) | 33 unique names; no changes needed in this edition |
| Duplicate check on (state, FY) | 0 duplicates |
| One-to-one merge of the two tables | validated |
| Classify State / Union Territory, flag North-East, flag the J&K series break | |
| **Derived:** implied population = NSDP × 10⁵ / per capita NSDP | Within 1% of Census 2011 for UP, Bihar, Maharashtra, Kerala and Goa |

Missing data: 18 states/UTs lack 2025-26; Nagaland also lacks 2024-25. No values were imputed.

## 4. Analysis choices (`src/analysis.py`)

**Window, 2011-12 → 2024-25 (13 years).** 2011-12 is the base year and the first year in the table. 2024-25 is the latest year reported by 32 of 33 states/UTs. Using 2025-26 (15 reporters) would bias the comparison towards early publishers.

**Universes.**
* *Core (27 states):* all states with data in both end years (all 28 except Nagaland).
* *Major (18 states):* core states with an implied 2011-12 population of at least 20 million (97% of the core population). Inequality measures are reported for both, because tiny states (Goa 1.6 m, Sikkim 0.7 m people) can dominate max/min statistics.
* *Union Territories* are shown for context only: Delhi and Chandigarh are city-economies, and Jammu & Kashmir has a series break (Ladakh separated in 2019).

**Benchmark.** There is no all-India row in Table 20, so "average" = Σ NSDP ÷ Σ implied population for the 27 states (population-weighted). The unweighted mean of state values is reported alongside it.

**Metrics.**
| Metric | Formula | Limitation |
|---|---|---|
| Growth % | (latest − initial) / initial × 100 | Sensitive to the chosen end points |
| CAGR % | (latest / initial)^(1/13) − 1 | Smooths shocks such as 2020-21; describes the end points only |
| Richest ÷ poorest | max / min | Depends on two states only; volatile with small states |
| Absolute gap | max − min | Rises with general growth even if ratios are flat |
| Top-5 ÷ bottom-5 | mean of top 5 / mean of bottom 5 | Less sensitive to single outliers |
| CV (unweighted / weighted) | SD / mean (weights = implied population) | Unweighted treats Sikkim like UP; weighted is dominated by the largest states |
| β-convergence | OLS of CAGR on ln(initial income); Pearson r | n = 18 or 27; descriptive, not causal; not statistically conclusive |
| High-growth, low-income | CAGR > median (4.73%) and 2024-25 income < average | Threshold choice is a judgement call |
| Years to reach average | ln(avg/state) / ln((1+g_state)/(1+g_avg)) | Illustration assuming past rates continue; not a forecast |
| Growth decomposition | NSDP growth vs implied population growth | Population comes from projections |

## 5. Quality control

Run in Section 6 of the notebook (it fails loudly on any mismatch):
* Raw files match their recorded SHA-256 checksums.
* Every one of the 990 parsed values reconciles with its raw token.
* Growth, CAGR and rankings are recomputed independently from the wide table; ranks run 1-27 with no ties.
* The weighted average equals ΣNSDP / Σpopulation.
* No Union Territory, Nagaland or 2025-26 value enters the core metrics.
* **Every figure quoted in the article** (about 60 statistics) is asserted against the processed data.
* Charts were inspected visually for label collisions, units, FY labels and zero baselines (bar charts start at 0).

## 6. Limitations

* Per capita NSDP is **output produced in a state per resident**, not household income, consumption, or wealth. It excludes remittance inflows (large for Kerala and Bihar) and is silent on inequality within states.
* Population is derived from NSO projections (the 2021 Census was not conducted on schedule).
* 2023-24 and 2024-25 estimates are provisional and are revised in later handbooks.
* Andhra Pradesh and Telangana figures for 2011-12 to 2013-14 are back-estimates for the post-2014 boundaries.
* Small-state figures can swing on single sectors (Goa: mining; Sikkim: hydropower and pharmaceuticals).
* Explanations offered for patterns (such as Goa's mining shutdown) are context, not something this dataset can test.
