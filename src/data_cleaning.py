"""
data_cleaning.py
================
Parse the RBI raw extracts into tidy, validated tables.

Outputs (data/processed/)
-------------------------
* state_income_long.csv  - one row per state-year: per capita NSDP, NSDP, implied population
* pc_nsdp_wide.csv       - per capita NSDP, states x financial years (observed values only)
* data_quality_report.csv - missing values per state

All values in the processed files are either observed RBI/NSO figures
(``pc_nsdp_rs``, ``nsdp_rs_lakh``) or clearly labelled derived values
(``implied_population``).
"""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"

PC_FILE = RAW_DIR / "rbi_hsis_2025-26_table20_pc_nsdp_constant.txt"
NSDP_FILE = RAW_DIR / "rbi_hsis_2025-26_table24_nsdp_constant.txt"

# Canonical names (the RBI names are already clean; the map catches variants
# such as "&" vs "and" if other editions are added later).
NAME_MAP = {
    "Andaman and Nicobar Islands": "Andaman & Nicobar Islands",
    "Jammu and Kashmir": "Jammu & Kashmir",
    "NCT of Delhi": "Delhi",
    "Orissa": "Odisha",
    "Pondicherry": "Puducherry",
}

UNION_TERRITORIES = {
    "Andaman & Nicobar Islands", "Chandigarh", "Delhi",
    "Jammu & Kashmir", "Puducherry",
}

NORTH_EAST = {
    "Arunachal Pradesh", "Assam", "Manipur", "Meghalaya",
    "Mizoram", "Nagaland", "Sikkim", "Tripura",
}

FY_PATTERN = re.compile(r"^(\d{4})[-–](\d{2})$")


def parse_indian_number(token: str) -> float:
    """'1,06,711' -> 106711.0 ; '-' (RBI 'Not Available') -> NaN."""
    token = token.strip()
    if token in {"-", "–", "NA", ""}:
        return np.nan
    return float(token.replace(",", ""))


def standardise_fy(label: str) -> str:
    """Normalise financial-year labels to 'YYYY-YY' (e.g. '2011–12' -> '2011-12')."""
    m = FY_PATTERN.match(label.strip())
    if not m:
        raise ValueError(f"Unrecognised financial-year label: {label!r}")
    start, end = m.groups()
    if (int(start) + 1) % 100 != int(end):
        raise ValueError(f"Inconsistent financial year: {label!r}")
    return f"{start}-{end}"


def parse_rbi_table(path: Path, value_name: str) -> pd.DataFrame:
    """Parse a two-page RBI handbook extract into a long DataFrame.

    Each page has a header row of financial years followed by one row per
    state. Rows whose first cell is not followed by the right number of values
    (titles, notes, page numbers) are ignored.
    """
    records = []
    years: list[str] | None = None
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.split("|")]
        if all(FY_PATTERN.match(c) for c in cells) and len(cells) > 1:
            years = [standardise_fy(c) for c in cells]
            continue
        if years is None or len(cells) != len(years) + 1:
            continue
        name, values = cells[0], cells[1:]
        if not all(re.fullmatch(r"[\d,]+|-", v) for v in values):
            continue
        for fy, v in zip(years, values):
            records.append({"state": name, "fy": fy, value_name: parse_indian_number(v)})
    df = pd.DataFrame(records)
    if df.empty:
        raise ValueError(f"No data rows parsed from {path.name}")
    return df


def fy_start_year(fy: str) -> int:
    return int(fy[:4])


def build_clean_dataset() -> pd.DataFrame:
    pc = parse_rbi_table(PC_FILE, "pc_nsdp_rs")
    nsdp = parse_rbi_table(NSDP_FILE, "nsdp_rs_lakh")

    for df in (pc, nsdp):
        df["state"] = df["state"].replace(NAME_MAP).str.strip()

    # Duplicates check: each (state, fy) must appear exactly once per table.
    for label, df in (("per capita", pc), ("NSDP", nsdp)):
        dups = df.duplicated(["state", "fy"]).sum()
        if dups:
            raise ValueError(f"{dups} duplicate state-year rows in {label} table")

    df = pc.merge(nsdp, on=["state", "fy"], how="outer", validate="one_to_one")

    # Derived (not observed): population implied by the two RBI tables.
    # NSDP (Rs lakh) * 1e5 / per capita NSDP (Rs) = persons.
    df["implied_population"] = df["nsdp_rs_lakh"] * 1e5 / df["pc_nsdp_rs"]

    df["year"] = df["fy"].map(fy_start_year)
    df["type"] = np.where(df["state"].isin(UNION_TERRITORIES), "Union Territory", "State")
    df["region_ne"] = df["state"].isin(NORTH_EAST)
    # J&K: 2011-12..2018-19 = erstwhile state incl. Ladakh; 2019-20 on = UT only.
    df["series_break"] = (df["state"] == "Jammu & Kashmir")

    df = df.sort_values(["state", "year"]).reset_index(drop=True)
    return df[["state", "type", "region_ne", "fy", "year", "pc_nsdp_rs",
               "nsdp_rs_lakh", "implied_population", "series_break"]]


def quality_report(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for state, g in df.groupby("state"):
        missing = g.loc[g["pc_nsdp_rs"].isna(), "fy"].tolist()
        rows.append({
            "state": state,
            "type": g["type"].iat[0],
            "years_available": int(g["pc_nsdp_rs"].notna().sum()),
            "first_fy": g.loc[g["pc_nsdp_rs"].notna(), "fy"].min(),
            "last_fy": g.loc[g["pc_nsdp_rs"].notna(), "fy"].max(),
            "missing_fy": ", ".join(missing) if missing else "",
        })
    return pd.DataFrame(rows)


def run() -> pd.DataFrame:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    df = build_clean_dataset()

    df.to_csv(PROCESSED_DIR / "state_income_long.csv", index=False)
    wide = df.pivot(index="state", columns="fy", values="pc_nsdp_rs")
    wide.to_csv(PROCESSED_DIR / "pc_nsdp_wide.csv")
    quality_report(df).to_csv(PROCESSED_DIR / "data_quality_report.csv", index=False)
    return df


if __name__ == "__main__":
    out = run()
    print(f"{out['state'].nunique()} states/UTs, {out['fy'].nunique()} financial years, "
          f"{out['pc_nsdp_rs'].notna().sum()} per capita observations")
