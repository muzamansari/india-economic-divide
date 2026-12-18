# Raw data sources (verified)

| File | Source table | Units | Financial years | Original URL | Accessed |
|---|---|---|---|---|---|
| `rbi_hsis_2025-26_table20_pc_nsdp_constant.txt` | RBI, Handbook of Statistics on Indian States 2025-26, **Table 20: Per Capita Net State Domestic Product (Constant Prices)**, base 2011-12 | ₹ per person | 2011-12 to 2025-26 | https://rbidocs.rbi.org.in/rdocs/Publications/PDFs/20T_HSI30112026AAF6B12A60FA48298743E58EB0C1977B.PDF | 2026-12-18 |
| `rbi_hsis_2025-26_table24_nsdp_constant.txt` | same, **Table 24: Net State Domestic Product (Constant Prices)**, base 2011-12 | ₹ lakh | 2011-12 to 2025-26 | https://rbidocs.rbi.org.in/rdocs/Publications/PDFs/24T_HSI30112026F4E58AE75CB04AC6994A1D254E78314A.PDF | 2026-12-18 |

* Publication landing page: https://www.rbi.org.in/Scripts/AnnualPublications.aspx?head=Handbook+of+Statistics+on+Indian+States (edition dated 30 November 2026)
* Data compiled by RBI from the National Statistics Office (NSO), Ministry of Statistics and Programme Implementation (https://www.mospi.gov.in/).
* RBI footnotes preserved in the files: `-` = Not Available. Jammu & Kashmir figures for 2011-12 to 2018-19 cover the erstwhile state including Ladakh; from 2019-20 they cover the UT of J&K only.

## Format

Each file is the PDF's text layer extracted with PDF.js: one line per printed row, cells separated by `|`, page markers `### PAGE n`. The files are kept exactly as extracted. Do not edit them; `src/data_collection.py` verifies their SHA-256 checksums:

```
b62567039668fdad31df81935ec0e11965f964b6cf71f8673cc98d391676b9d8  rbi_hsis_2025-26_table20_pc_nsdp_constant.txt
92b547a29c3706cda4220ffe534e6f396880dea90dd64228c79e867819659419  rbi_hsis_2025-26_table24_nsdp_constant.txt
```

## Why not the original PDF/XLSX?

The 2025-26 edition is published as PDF only, and `rbidocs.rbi.org.in` returns a JavaScript browser-check page to scripted clients. To reproduce manually, open the URLs above in a browser, save the PDFs here, and compare. Alternatively, run the snippet in `src/data_collection.py` in the browser console on the PDF tab, which regenerates the extract exactly.
