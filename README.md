# India's Economic Divide
### Which states are growing richer, and which are falling behind?

> **Finding:** Between 2011-12 and 2024-25, the income gap between India's large states **widened**. Richer states such as Gujarat and Karnataka grew fastest, while Bihar and Uttar Pradesh slipped further behind the average. A popular "gap is narrowing" reading of the same data is an artefact of one small state, Goa.

A data journalism project built from official RBI/NSO statistics with Python, pandas and matplotlib. It covers the raw data, a reproducible pipeline and notebook, seven charts and a published-style article.

📰 **Read the story:** [`article/data_story.md`](article/data_story.md)

![Dumbbell chart: per capita income of 18 major states in 2011-12 and 2024-25](charts/income_gap.png)

---

## Research question

**Are India's states becoming economically more equal, or is the income gap between richer and poorer states increasing?**

Sub-questions: which states are richest and poorest, which grew fastest and slowest, whether the gap is widening, which poor states are growing fast, and what this means for regional inequality.

## Why this matters

India's national growth rate is one number for 1.4 billion people living in economies as different as Goa and Bihar. Where growth happens shapes migration, fiscal transfers through the Finance Commission, and political debates over regional fairness. Whether poorer states are catching up is one of the most important questions in Indian economic policy, and it can be answered with public data.

## Key findings

| | 2011-12 | 2024-25 |
|---|---|---|
| Richest ÷ poorest **major** state | 4.9x | **5.8x** |
| Absolute gap, richest − poorest major state | ₹84,335 | **₹1,72,631** |
| Population-weighted coefficient of variation (27 states) | 0.47 | **0.52** |
| Bihar's income as % of the 27-state average | 35% | **31%** |
| Richest ÷ poorest, all 27 states (Goa ÷ Bihar) | 11.9x | 9.4x ⚠️ falls only because Goa's income dipped |

1. **The gap widened among the big states.** Every disparity measure for the 18 major states (97% of the population) rose.
2. **The all-state ratio is misleading.** It fell because Goa's income dropped 27% in 2011-14, not because Bihar caught up.
3. **No catch-up.** Gujarat (6.9% a year) and Karnataka (6.6%) were the 2nd and 3rd fastest growers. Among major states, starting income is *positively* correlated with growth (r = +0.37).
4. **Bihar's economy doubled (+106%), but per capita income rose only 67%**, because its implied population grew 23%, the most of any major state.
5. **Some poorer states are converging slowly.** Tripura, Odisha and Assam would take about 9, 27 and 39 years to reach the average at current rates.

Full list: [`reports/key_findings.md`](reports/key_findings.md) · Summary: [`reports/executive_summary.md`](reports/executive_summary.md)

## Visualisations

| Chart | Research question |
|---|---|
| ![](charts/income_ranking.png) **1. Top 10 states by income** | Which states are richest? |
| ![](charts/bottom_income_ranking.png) **2. Bottom 10 states** | Which states are poorest? |
| ![](charts/growth_ranking.png) **3. Fastest real growth** | Who grew fastest? |
| ![](charts/income_gap.png) **4. 2011-12 vs 2024-25, major states** | Is the gap widening? |
| ![](charts/income_growth_scatter.png) **5. Starting income vs growth** | Are poorer states catching up? |
| ![](charts/income_trends.png) **6. Trends for selected states** | How did incomes evolve? |
| ![](charts/gap_measures.png) **7. (Supplementary) Disparity measures over time** | Does the answer depend on the measure? |

## Data

| Source | Table | Units |
|---|---|---|
| Reserve Bank of India, [*Handbook of Statistics on Indian States 2025-26*](https://www.rbi.org.in/Scripts/AnnualPublications.aspx?head=Handbook+of+Statistics+on+Indian+States) | Table 20: Per Capita NSDP, constant prices | ₹ per person, 2011-12 prices |
| same | Table 24: NSDP, constant prices | ₹ lakh, 2011-12 prices |

Original data: National Statistics Office, MoSPI. Accessed 18 Dec 2026. The RBI server blocks scripted downloads, so the PDF text layers were extracted in a browser with PDF.js and verified by SHA-256 checksum; no values were typed by hand. See [`data/raw/SOURCES.md`](data/raw/SOURCES.md).

## Methodology (short)

* **Window:** 2011-12 (base year) to 2024-25 (latest year with 32 of 33 states reporting); 13 years.
* **Universe:** 27 states with both end-years (Nagaland excluded: no 2024-25 data). Union Territories are shown for context only. Inequality is also measured for the 18 major states (≥ 20 million people).
* **Benchmark:** population-weighted 27-state average (no all-India row in the table).
* **Metrics:** growth %, CAGR, rankings, richest/poorest ratio and gap, top-5/bottom-5 ratio, weighted and unweighted coefficient of variation, β-convergence, a growth decomposition (economy vs population) and a high-growth/low-income classification.
* **QC:** 990 raw cells reconciled; growth and rankings recomputed independently; all 60 article statistics asserted in the notebook.

Full detail: [`reports/methodology.md`](reports/methodology.md)

## Limitations

Per capita NSDP measures **output per resident**, not household income, consumption or wealth. It excludes remittances and ignores inequality within states. Population is implied from NSO projections. Recent years are provisional. Small states are volatile. The convergence test is descriptive and based on 18-27 data points.

## Project structure

```
india-economic-divide/
├── data/
│   ├── raw/          # verified text extracts of RBI Tables 20 & 24 + SOURCES.md
│   └── processed/    # tidy dataset, metrics, inequality series, key_stats.json
├── notebooks/
│   └── economic_analysis.ipynb   # end-to-end, executed, with QC assertions
├── src/
│   ├── data_collection.py   # provenance, checksums, manual-download procedure
│   ├── data_cleaning.py     # parsing, validation, implied population
│   ├── analysis.py          # all metrics
│   └── visualisations.py    # all charts
├── charts/           # 7 PNG charts (200 dpi)
├── article/data_story.md
├── reports/          # executive_summary, methodology, key_findings
├── requirements.txt
└── README.md
```

## Reproduce

```bash
git clone <this-repo> && cd india-economic-divide
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python src/data_collection.py    # verify raw data checksums
python src/data_cleaning.py      # -> data/processed/state_income_long.csv
python src/analysis.py           # -> metrics, inequality series, key_stats.json
python src/visualisations.py     # -> charts/*.png

# or run everything, including QC, in the notebook:
cd notebooks && jupyter nbconvert --to notebook --execute --inplace economic_analysis.ipynb
```

## Tools

Python 3.13 · pandas · NumPy · Matplotlib · Seaborn · Jupyter · openpyxl

---
*Data analysis and writing sample. All figures come from official statistics; no data were imputed or estimated beyond the documented derived measures.*
