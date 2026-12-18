"""
analysis.py
===========
Metrics for India's Economic Divide.

Comparison window
-----------------
* START_FY = 2011-12: base year of the current national accounts series; all
  33 states/UTs in the RBI table have data.
* END_FY = 2024-25: latest year with data for 32 of 33 states/UTs. 2025-26 is
  available for only 15, so using it would bias comparisons towards states
  that publish early.

Analysis universes
------------------
* CORE    - the 27 states with observed values in both 2011-12 and 2024-25
            (all 28 states except Nagaland, which has no 2024-25 figure).
* MAJOR   - the 18 CORE states with an implied 2011-12 population of at least
            20 million (97% of the population of the 27 core states).
            Small states can swing the extremes (e.g. Goa's mining ban), so
            gap measures are reported for both universes.
* Union Territories are ranked for context but kept out of growth and
  inequality metrics (mostly city-economies; Jammu & Kashmir has a series
  break in 2019-20 when Ladakh was separated).

Every derived number is computed here from data/processed/state_income_long.csv
and saved to data/processed/ so that each figure in the article is traceable.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT / "data" / "processed"

START_FY, END_FY = "2011-12", "2024-25"
N_YEARS = int(END_FY[:4]) - int(START_FY[:4])  # 13
MAJOR_POP_THRESHOLD = 20_000_000


# --------------------------------------------------------------------------- #
# Formulas
# --------------------------------------------------------------------------- #
def growth_pct(initial: float, latest: float) -> float:
    return (latest - initial) / initial * 100


def cagr_pct(initial: float, latest: float, years: int = N_YEARS) -> float:
    return ((latest / initial) ** (1 / years) - 1) * 100


def weighted_mean(values: pd.Series, weights: pd.Series) -> float:
    return float(np.average(values, weights=weights))


def cv(values: pd.Series, weights: pd.Series | None = None) -> float:
    """Coefficient of variation (population SD / mean), optionally population-weighted."""
    if weights is None:
        return float(values.std(ddof=0) / values.mean())
    mu = np.average(values, weights=weights)
    sd = np.sqrt(np.average((values - mu) ** 2, weights=weights))
    return float(sd / mu)


# --------------------------------------------------------------------------- #
# Data
# --------------------------------------------------------------------------- #
def load(path: Path | None = None) -> pd.DataFrame:
    return pd.read_csv(path or PROCESSED_DIR / "state_income_long.csv")


def universes(df: pd.DataFrame) -> dict[str, list[str]]:
    wide = df.pivot(index="state", columns="fy", values="pc_nsdp_rs")
    states = df.loc[df["type"] == "State", "state"].unique()
    core = sorted(s for s in states if wide.loc[s, [START_FY, END_FY]].notna().all())
    pop0 = df[df["fy"] == START_FY].set_index("state")["implied_population"]
    major = sorted(s for s in core if pop0[s] >= MAJOR_POP_THRESHOLD)
    uts = sorted(df.loc[df["type"] == "Union Territory", "state"].unique())
    excluded = sorted(set(states) - set(core))
    return {"core": core, "major": major, "uts": uts, "excluded_states": excluded}


# --------------------------------------------------------------------------- #
# State-level metrics
# --------------------------------------------------------------------------- #
def state_metrics(df: pd.DataFrame, core: list[str], major: list[str]) -> pd.DataFrame:
    wide = df.pivot(index="state", columns="fy", values="pc_nsdp_rs")
    pop = df.pivot(index="state", columns="fy", values="implied_population")
    m = pd.DataFrame({
        "type": df.groupby("state")["type"].first(),
        "pc_start": wide[START_FY],
        "pc_end": wide[END_FY],
        "pop_start_mn": pop[START_FY] / 1e6,
        "pop_end_mn": pop[END_FY] / 1e6,
    })
    m["growth_pct"] = growth_pct(m["pc_start"], m["pc_end"])
    m["cagr_pct"] = cagr_pct(m["pc_start"], m["pc_end"])
    # Decomposition: per capita growth = total economy (NSDP) growth net of population growth.
    nsdp = df.pivot(index="state", columns="fy", values="nsdp_rs_lakh")
    m["nsdp_growth_pct"] = growth_pct(nsdp[START_FY], nsdp[END_FY])
    m["nsdp_cagr_pct"] = cagr_pct(nsdp[START_FY], nsdp[END_FY])
    m["pop_growth_pct"] = growth_pct(m["pop_start_mn"], m["pop_end_mn"])
    m["in_core"] = m.index.isin(core)
    m["in_major"] = m.index.isin(major)

    c = m[m["in_core"]]
    avg_start = weighted_mean(c["pc_start"], c["pop_start_mn"])
    avg_end = weighted_mean(c["pc_end"], c["pop_end_mn"])
    avg_cagr = cagr_pct(avg_start, avg_end)
    m["pct_of_avg_start"] = m["pc_start"] / avg_start * 100
    m["pct_of_avg_end"] = m["pc_end"] / avg_end * 100

    # Rankings among the 27 core states (1 = highest).
    m.loc[c.index, "rank_end"] = c["pc_end"].rank(ascending=False).astype(int)
    m.loc[c.index, "rank_start"] = c["pc_start"].rank(ascending=False).astype(int)
    m.loc[c.index, "rank_change"] = m.loc[c.index, "rank_start"] - m.loc[c.index, "rank_end"]
    m.loc[c.index, "growth_rank"] = c["cagr_pct"].rank(ascending=False).astype(int)

    # High-growth, low-income: CAGR above the core median AND 2024-25 income
    # below the population-weighted core average.
    med_cagr = c["cagr_pct"].median()
    m["high_growth_low_income"] = m["in_core"] & (m["cagr_pct"] > med_cagr) & (m["pc_end"] < avg_end)

    # Years needed to reach the (moving) average if both keep their 2011-12..2024-25 CAGR.
    def years_to_catch_up(row):
        if not row["in_core"] or row["pc_end"] >= avg_end:
            return np.nan
        if row["cagr_pct"] <= avg_cagr:
            return np.inf  # gap never closes at current rates
        return np.log(avg_end / row["pc_end"]) / np.log((1 + row["cagr_pct"] / 100) / (1 + avg_cagr / 100))
    m["years_to_reach_avg"] = m.apply(years_to_catch_up, axis=1)

    m.attrs.update(avg_start=avg_start, avg_end=avg_end, avg_cagr=avg_cagr, median_cagr=med_cagr)
    return m.sort_values("pc_end", ascending=False)


# --------------------------------------------------------------------------- #
# Inequality over time
# --------------------------------------------------------------------------- #
def inequality_by_year(df: pd.DataFrame, group: list[str], label: str) -> pd.DataFrame:
    rows = []
    for fy, g in df[df["state"].isin(group)].groupby("fy"):
        g = g.dropna(subset=["pc_nsdp_rs"])
        if len(g) < len(group):  # only years where every state in the group reports
            continue
        g = g.sort_values("pc_nsdp_rs", ascending=False)
        top5, bot5 = g.head(5)["pc_nsdp_rs"].mean(), g.tail(5)["pc_nsdp_rs"].mean()
        rows.append({
            "universe": label, "fy": fy, "n_states": len(g),
            "richest": g["state"].iat[0], "richest_pc": g["pc_nsdp_rs"].iat[0],
            "poorest": g["state"].iat[-1], "poorest_pc": g["pc_nsdp_rs"].iat[-1],
            "rich_poor_ratio": g["pc_nsdp_rs"].iat[0] / g["pc_nsdp_rs"].iat[-1],
            "abs_gap_rs": g["pc_nsdp_rs"].iat[0] - g["pc_nsdp_rs"].iat[-1],
            "top5_bottom5_ratio": top5 / bot5,
            "top5_bottom5_gap_rs": top5 - bot5,
            "mean_unweighted": g["pc_nsdp_rs"].mean(),
            "mean_weighted": weighted_mean(g["pc_nsdp_rs"], g["implied_population"]),
            "cv_unweighted": cv(g["pc_nsdp_rs"]),
            "cv_weighted": cv(g["pc_nsdp_rs"], g["implied_population"]),
        })
    return pd.DataFrame(rows)


def beta_convergence(metrics: pd.DataFrame, mask: pd.Series) -> dict:
    """Slope of CAGR on ln(initial income). Negative slope = poorer states grew faster."""
    d = metrics[mask]
    x, y = np.log(d["pc_start"]), d["cagr_pct"]
    slope, intercept = np.polyfit(x, y, 1)
    r = float(np.corrcoef(x, y)[0, 1])
    return {"n": int(len(d)), "slope_pp_per_log_unit": float(slope), "intercept": float(intercept),
            "pearson_r_log_initial_vs_cagr": r, "r_squared": r ** 2,
            "pearson_r_initial_vs_cagr": float(np.corrcoef(d["pc_start"], y)[0, 1])}


def export_excel(df: pd.DataFrame, metrics: pd.DataFrame, ineq: pd.DataFrame) -> Path:
    """Write the cleaned data and metrics to one workbook for non-Python readers."""
    path = PROCESSED_DIR / "india_state_income_clean.xlsx"
    notes = pd.DataFrame({"note": [
        "Source: RBI Handbook of Statistics on Indian States 2025-26, Tables 20 & 24 (NSO, MoSPI). Accessed 2026-12-18.",
        "Units: pc_nsdp_rs = Rs per person; nsdp_rs_lakh = Rs lakh; constant 2011-12 prices.",
        "OBSERVED columns: pc_nsdp_rs, nsdp_rs_lakh. Everything else is DERIVED (see reports/methodology.md).",
        f"Comparison window: {START_FY} to {END_FY} ({N_YEARS} years). Average = population-weighted, 27 states.",
        "Jammu & Kashmir: series break in 2019-20 (Ladakh separated). Nagaland: no 2024-25 value.",
    ]})
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        notes.to_excel(xw, sheet_name="README", index=False)
        df.to_excel(xw, sheet_name="state_income_long", index=False)
        df.pivot(index="state", columns="fy", values="pc_nsdp_rs").to_excel(xw, sheet_name="pc_nsdp_wide")
        metrics.to_excel(xw, sheet_name="state_metrics", index_label="state")
        ineq.to_excel(xw, sheet_name="inequality_by_year", index=False)
    return path


# --------------------------------------------------------------------------- #
# Pipeline
# --------------------------------------------------------------------------- #
def run() -> dict:
    df = load()
    u = universes(df)
    metrics = state_metrics(df, u["core"], u["major"])
    ineq = pd.concat([inequality_by_year(df, u["core"], "core_27_states"),
                      inequality_by_year(df, u["major"], "major_18_states")], ignore_index=True)

    beta_core = beta_convergence(metrics, metrics["in_core"])
    beta_major = beta_convergence(metrics, metrics["in_major"])

    metrics.to_csv(PROCESSED_DIR / "state_metrics.csv", index_label="state")
    ineq.to_csv(PROCESSED_DIR / "inequality_by_year.csv", index=False)

    def yr(universe, fy):
        return ineq[(ineq["universe"] == universe) & (ineq["fy"] == fy)].iloc[0].to_dict()

    core = metrics[metrics["in_core"]]
    key = {
        "window": {"start": START_FY, "end": END_FY, "years": N_YEARS},
        "universes": u,
        "weighted_avg_core": {"start": metrics.attrs["avg_start"], "end": metrics.attrs["avg_end"],
                              "cagr_pct": metrics.attrs["avg_cagr"]},
        "median_cagr_core": metrics.attrs["median_cagr"],
        "core_start": yr("core_27_states", START_FY), "core_end": yr("core_27_states", END_FY),
        "major_start": yr("major_18_states", START_FY), "major_end": yr("major_18_states", END_FY),
        "beta_core": beta_core, "beta_major": beta_major,
        "top_growth": core.nlargest(5, "cagr_pct")[["cagr_pct", "growth_pct"]].round(2).to_dict("index"),
        "bottom_growth": core.nsmallest(5, "cagr_pct")[["cagr_pct", "growth_pct"]].round(2).to_dict("index"),
        "high_growth_low_income": core.index[core["high_growth_low_income"]].tolist(),
        "states_above_avg_cagr": int((core["cagr_pct"] > metrics.attrs["avg_cagr"]).sum()),
        "core_pop_end_mn": float(core["pop_end_mn"].sum()),
        "pop_share_below_avg_end_pct": float(core.loc[core["pc_end"] < metrics.attrs["avg_end"], "pop_end_mn"].sum()
                                             / core["pop_end_mn"].sum() * 100),
        "pop_share_below_60pct_avg_end_pct": float(core.loc[core["pct_of_avg_end"] < 60, "pop_end_mn"].sum()
                                                   / core["pop_end_mn"].sum() * 100),
        "states_below_60pct_avg_end": core.index[core["pct_of_avg_end"] < 60].tolist(),
    }
    with open(PROCESSED_DIR / "key_stats.json", "w", encoding="utf-8") as f:
        json.dump(key, f, indent=2, default=float)
    export_excel(df, metrics, ineq)
    return {"df": df, "universes": u, "metrics": metrics, "inequality": ineq, "key": key}


if __name__ == "__main__":
    res = run()
    print(json.dumps(res["key"], indent=2, default=float)[:4000])
