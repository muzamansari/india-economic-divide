"""
data_collection.py
==================
Acquire and verify the raw source data for the India's Economic Divide project.

Source
------
Reserve Bank of India, *Handbook of Statistics on Indian States 2025-26*
(released 30 November 2026), section "State Domestic Product":

* Table 20 - Per Capita Net State Domestic Product (Constant Prices), Rs, base 2011-12
* Table 24 - Net State Domestic Product (Constant Prices), Rs lakh, base 2011-12

Both tables are compiled by RBI from National Statistics Office (NSO), MoSPI data.

Why the raw files are text extracts and not the PDFs
----------------------------------------------------
The 2025-26 edition is published as PDF only (no XLSX), and the RBI document
server (rbidocs.rbi.org.in) protects files behind a JavaScript browser check, so
scripted downloads (requests / urllib / curl) receive an HTML challenge page
instead of the PDF. We do not try to get around that check.

The PDFs were therefore opened in an ordinary web browser on 18 December 2026,
and their text layer was read with Mozilla's open-source PDF.js library
(``PDFJS_EXTRACTION_SNIPPET`` below). Text items were grouped into rows by their
vertical position and cells were joined with "|". No number was typed by hand.
Each extract's SHA-256 checksum was computed in the browser and matched against
the file on disk (``EXPECTED_SHA256``), so the files are exact copies of the
PDF text layer.

Manual reproduction procedure
-----------------------------
1. Open https://www.rbi.org.in/Scripts/AnnualPublications.aspx?head=Handbook+of+Statistics+on+Indian+States
2. Under "STATE DOMESTIC PRODUCT", open Table 20 and Table 24 (PDF links are in
   ``SOURCES`` below) and save them to ``data/raw/``.
3. Either compare the PDFs visually with the .txt extracts, or open the PDF in a
   browser tab, paste ``PDFJS_EXTRACTION_SNIPPET`` into the developer console and
   compare its output with the .txt files.
4. Run ``python src/data_collection.py`` to verify the checksums.
"""

from __future__ import annotations

import hashlib
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"

HANDBOOK_PAGE = (
    "https://www.rbi.org.in/Scripts/AnnualPublications.aspx?"
    "head=Handbook+of+Statistics+on+Indian+States"
)

SOURCES = {
    "rbi_hsis_2025-26_table20_pc_nsdp_constant.txt": {
        "table": "Table 20: Per Capita Net State Domestic Product (Constant Prices)",
        "units": "Rupees per person, constant 2011-12 prices",
        "years": "2011-12 to 2025-26",
        "pdf_url": "https://rbidocs.rbi.org.in/rdocs/Publications/PDFs/"
                   "20T_HSI30112026AAF6B12A60FA48298743E58EB0C1977B.PDF",
    },
    "rbi_hsis_2025-26_table24_nsdp_constant.txt": {
        "table": "Table 24: Net State Domestic Product (Constant Prices)",
        "units": "Rupees lakh (1 lakh = 100,000), constant 2011-12 prices",
        "years": "2011-12 to 2025-26",
        "pdf_url": "https://rbidocs.rbi.org.in/rdocs/Publications/PDFs/"
                   "24T_HSI30112026F4E58AE75CB04AC6994A1D254E78314A.PDF",
    },
}

# Checksums computed in the browser from the PDF.js text layer
# (tabs replaced by "|", trailing newline added) on 18 Dec 2026.
EXPECTED_SHA256 = {
    "rbi_hsis_2025-26_table20_pc_nsdp_constant.txt":
        "b62567039668fdad31df81935ec0e11965f964b6cf71f8673cc98d391676b9d8",
    "rbi_hsis_2025-26_table24_nsdp_constant.txt":
        "92b547a29c3706cda4220ffe534e6f396880dea90dd64228c79e867819659419",
}

DOWNLOAD_DATE = "2026-12-18"

PDFJS_EXTRACTION_SNIPPET = r"""
// Run in the browser console on a tab showing the RBI PDF.
const pdfjs = await import('https://cdnjs.cloudflare.com/ajax/libs/pdf.js/4.4.168/pdf.min.mjs');
pdfjs.GlobalWorkerOptions.workerSrc = 'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/4.4.168/pdf.worker.min.mjs';
const doc = await pdfjs.getDocument({data: await (await fetch(location.href)).arrayBuffer()}).promise;
const out = [];
for (let p = 1; p <= doc.numPages; p++) {
  const tc = await (await doc.getPage(p)).getTextContent();
  const rows = {};
  for (const i of tc.items) {
    if (!i.str.trim()) continue;
    const y = Math.round(i.transform[5]);
    const k = Object.keys(rows).find(r => Math.abs(r - y) <= 2) ?? y;
    (rows[k] = rows[k] || []).push([i.transform[4], i.str.trim()]);
  }
  out.push('### PAGE ' + p);
  for (const y of Object.keys(rows).map(Number).sort((a, b) => b - a))
    out.push(rows[y].sort((a, b) => a[0] - b[0]).map(c => c[1]).join('|'));
}
console.log(out.join('\n') + '\n');
"""


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_raw_files() -> bool:
    """Check that every raw extract exists and matches its recorded checksum."""
    ok = True
    for name, expected in EXPECTED_SHA256.items():
        path = RAW_DIR / name
        if not path.exists():
            print(f"MISSING  {name}  -> follow the manual procedure in this module's docstring")
            ok = False
            continue
        actual = sha256(path)
        status = "OK      " if actual == expected else "MISMATCH"
        ok &= actual == expected
        print(f"{status} {name}")
    return ok


def try_direct_download(timeout: int = 20) -> None:
    """Attempt a scripted download of each PDF and report what the server returns.

    Kept for transparency: at the time of writing the server answers with an
    HTML JavaScript challenge, which this function detects and reports instead
    of saving.
    """
    for name, meta in SOURCES.items():
        req = urllib.request.Request(meta["pdf_url"], headers={"User-Agent": "Mozilla/5.0"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                head = resp.read(8)
        except Exception as exc:  # network errors are reported, not raised
            print(f"{meta['table']}: download failed ({exc})")
            continue
        if head.startswith(b"%PDF"):
            target = RAW_DIR / name.replace(".txt", ".pdf")
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                target.write_bytes(resp.read())
            print(f"{meta['table']}: saved PDF to {target.name}")
        else:
            print(f"{meta['table']}: server returned a browser challenge, not a PDF. "
                  "Use the manual procedure.")


if __name__ == "__main__":
    print("Verifying raw extracts against recorded checksums...")
    all_ok = verify_raw_files()
    print("All raw files verified." if all_ok else "Raw data incomplete - see messages above.")
