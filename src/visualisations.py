"""
visualisations.py
=================
Publication-quality static charts (PNG, 200 dpi) for India's Economic Divide.

Every chart answers one research question; titles state the finding,
subtitles give the measure, units and years, and every chart carries a source
note. Bar charts start at zero.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import seaborn as sns

ROOT = Path(__file__).resolve().parents[1]
CHART_DIR = ROOT / "charts"

# Palette (validated reference palette, light mode)
BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN = "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"
SERIES = [BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN]
LIGHT_BLUE = "#9dc8f7"
GREY, GREY_LIGHT = "#8c8c8c", "#cfcfcf"
TEXT, TEXT_2 = "#191919", "#666666"

SOURCE = ("Source: RBI, Handbook of Statistics on Indian States 2025-26 (Tables 20 & 24); "
          "NSO, MoSPI. Constant 2011-12 prices.")


def setup_style() -> None:
    sns.set_theme(style="white")
    plt.rcParams.update({
        "font.family": ["Segoe UI", "DejaVu Sans"],
        "font.size": 10.5,
        "text.color": TEXT, "axes.labelcolor": TEXT_2,
        "xtick.color": TEXT_2, "ytick.color": TEXT,
        "axes.edgecolor": GREY_LIGHT, "axes.linewidth": 0.8,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": False, "grid.color": "#ececec", "grid.linewidth": 0.8,
        "figure.dpi": 100, "savefig.dpi": 200, "savefig.bbox": "tight",
        "savefig.facecolor": "white",
    })


def inr(x: float, decimals: int = 0) -> str:
    """Indian digit grouping: 342404 -> '3,42,404'."""
    neg = x < 0
    s = f"{abs(x):.{decimals}f}"
    whole, _, frac = s.partition(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        whole = ",".join(groups + [tail])
    out = whole + (f".{frac}" if frac else "")
    return ("-" if neg else "") + out


def lakh_axis(ax, axis: str = "x") -> None:
    fmt = mticker.FuncFormatter(lambda v, _: f"₹{v/1e5:.1f}L" if v else "0")
    (ax.xaxis if axis == "x" else ax.yaxis).set_major_formatter(fmt)


def titles(fig, title: str, subtitle: str, source: str = SOURCE, note: str | None = None) -> None:
    top = max(a.get_position().y1 for a in fig.axes)
    h = fig.get_figheight()
    fig.text(0.0, top + 0.75 / h, title, fontsize=15, fontweight="bold", ha="left", va="bottom", color=TEXT)
    fig.text(0.0, top + 0.42 / h, subtitle, fontsize=10.5, ha="left", va="bottom", color=TEXT_2)
    foot = source if note is None else f"{note}\n{source}"
    fig.text(0.0, -0.04, foot, fontsize=8, ha="left", va="top", color=TEXT_2)


def _save(fig, name: str) -> Path:
    CHART_DIR.mkdir(exist_ok=True)
    path = CHART_DIR / name
    fig.savefig(path)
    plt.close(fig)
    return path


def _hbar(ranked: pd.DataFrame, value_col: str, avg: float, title: str, subtitle: str,
          note: str, name: str, color: str, label_fn, avg_label: str, xmax: float) -> Path:
    fig, ax = plt.subplots(figsize=(9, 5.6))
    d = ranked.iloc[::-1]
    ax.barh(d.index, d[value_col], color=color, height=0.62, edgecolor="white", linewidth=2)
    for i, (state, row) in enumerate(d.iterrows()):
        ax.text(row[value_col] + xmax * 0.008, i, label_fn(row), va="center", fontsize=9.5, color=TEXT,
                zorder=4, bbox=dict(fc="white", ec="none", pad=1))
    ax.axvline(avg, color=TEXT_2, lw=1, ls=(0, (4, 3)), zorder=1)
    ax.text(avg, len(d) - 0.35, avg_label, fontsize=8.5, color=TEXT_2, ha="left", va="bottom",
            bbox=dict(fc="white", ec="none", pad=1.5))
    ax.set_xlim(0, xmax)
    lakh_axis(ax, "x")
    ax.set_ylim(-0.6, len(d) - 0.1)
    ax.xaxis.grid(True)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    titles(fig, title, subtitle, note=note)
    return _save(fig, name)


# --------------------------------------------------------------------------- #
# Chart 1 & 2 - RQ1/RQ2: richest and poorest states
# --------------------------------------------------------------------------- #
def chart_income_ranking(m: pd.DataFrame, avg_end: float, end_fy: str) -> Path:
    core = m[m["in_core"]].sort_values("pc_end", ascending=False)
    top = core.head(10)
    return _hbar(
        top, "pc_end", avg_end,
        title="Goa and Sikkim lead, Gujarat and Karnataka top the big states",
        subtitle=f"Top 10 states by per capita Net State Domestic Product, {end_fy} (₹ per person, constant 2011-12 prices; L = lakh)",
        note="Union Territories excluded from the ranking: Chandigarh (₹2,88,392) and Delhi (₹2,85,207) would rank 3rd and 4th. "
             "Nagaland excluded (no 2024-25 data).",
        name="income_ranking.png", color=BLUE,
        label_fn=lambda r: f"₹{inr(r['pc_end'])}  ({r['pct_of_avg_end']:.0f}% of avg.)",
        avg_label=f"Population-weighted average of 27 states: ₹{inr(avg_end)}",
        xmax=core["pc_end"].max() * 1.32,
    )


def chart_bottom_ranking(m: pd.DataFrame, avg_end: float, end_fy: str) -> Path:
    core = m[m["in_core"]].sort_values("pc_end", ascending=False)
    bottom = core.tail(10)
    return _hbar(
        bottom, "pc_end", avg_end,
        title="Bihar's average income is less than a third of the all-state average",
        subtitle=f"Bottom 10 states by per capita Net State Domestic Product, {end_fy} (₹ per person, constant 2011-12 prices; L = lakh)",
        note="Nagaland excluded (no 2024-25 data). Average = total NSDP of 27 states / their combined implied population.",
        name="bottom_income_ranking.png", color=ORANGE,
        label_fn=lambda r: f"₹{inr(r['pc_end'])}  ({r['pct_of_avg_end']:.0f}% of avg.)",
        avg_label=f"Average: ₹{inr(avg_end)}",
        xmax=avg_end * 1.25,
    )


# --------------------------------------------------------------------------- #
# Chart 3 - RQ3: fastest growth
# --------------------------------------------------------------------------- #
def chart_growth_ranking(m: pd.DataFrame, avg_cagr: float, start_fy: str, end_fy: str, n_years: int) -> Path:
    core = m[m["in_core"]].sort_values("cagr_pct", ascending=False)
    top = core.head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 5.6))
    colors = [BLUE if major else LIGHT_BLUE for major in top["in_major"]]
    ax.barh(top.index, top["cagr_pct"], color=colors, height=0.62, edgecolor="white", linewidth=2)
    for i, (s, r) in enumerate(top.iterrows()):
        ax.text(r["cagr_pct"] + 0.08, i, f"{r['cagr_pct']:.1f}% a year  (+{r['growth_pct']:.0f}% in total)",
                va="center", fontsize=9.5)
    ax.axvline(avg_cagr, color=TEXT_2, lw=1, ls=(0, (4, 3)))
    ax.text(avg_cagr, 9.65, f"27-state average: {avg_cagr:.1f}% a year", fontsize=8.5, color=TEXT_2,
            bbox=dict(fc="white", ec="none", pad=1.5))
    ax.set_xlim(0, 12)
    ax.set_ylim(-0.6, 9.9)
    ax.xaxis.set_major_formatter(mticker.PercentFormatter(decimals=0))
    ax.xaxis.grid(True)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    handles = [plt.Rectangle((0, 0), 1, 1, color=BLUE), plt.Rectangle((0, 0), 1, 1, color=LIGHT_BLUE)]
    ax.legend(handles, ["Major state (20 million+ people)", "Smaller state"], loc="lower right",
              frameon=False, fontsize=9)
    titles(fig, "Mizoram grew fastest, but rich Gujarat and Karnataka were close behind",
           f"Top 10 states by compound annual growth in real per capita NSDP, {start_fy} to {end_fy} ({n_years} years)",
           note="CAGR = (income 2024-25 / income 2011-12)^(1/13) - 1. Average = growth of the population-weighted 27-state average.")
    return _save(fig, "growth_ranking.png")


# --------------------------------------------------------------------------- #
# Chart 4 - RQ5: is the gap widening? (dumbbell, 18 major states)
# --------------------------------------------------------------------------- #
def chart_income_gap(m: pd.DataFrame, start_fy: str, end_fy: str) -> Path:
    d = m[m["in_major"]].sort_values("pc_end")
    fig, ax = plt.subplots(figsize=(9, 7))
    y = np.arange(len(d))
    ax.hlines(y, d["pc_start"], d["pc_end"], color=GREY_LIGHT, lw=2.2, zorder=1)
    ax.scatter(d["pc_start"], y, s=60, color=GREY, zorder=2, label=start_fy, edgecolor="white", linewidth=1.5)
    ax.scatter(d["pc_end"], y, s=70, color=BLUE, zorder=3, label=end_fy, edgecolor="white", linewidth=1.5)
    for yi, (s, r) in zip(y, d.iterrows()):
        ax.text(r["pc_end"] + 3500, yi, f"₹{inr(r['pc_end'])}", va="center", fontsize=8.5, color=TEXT)
    ax.set_yticks(y, d.index)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    lakh_axis(ax, "x")
    ax.set_xlim(0, d["pc_end"].max() * 1.15)
    ax.xaxis.grid(True)
    ax.set_axisbelow(True)
    ax.legend(loc="lower right", frameon=False, fontsize=9.5, title="Financial year", title_fontsize=9)

    gj, bh = m.loc["Gujarat"], m.loc["Bihar"]
    gap0 = m.loc[m["in_major"], "pc_start"].max() - m.loc[m["in_major"], "pc_start"].min()
    gap1 = gj["pc_end"] - bh["pc_end"]
    ax.annotate(f"Gap between the richest and poorest\nmajor state: ₹{inr(gap0)} in {start_fy}\n"
                f"→ ₹{inr(gap1)} in {end_fy} (Gujarat vs Bihar)",
                xy=(bh["pc_end"], 0), xytext=(105000, 3.2), fontsize=9, color=TEXT,
                arrowprops=dict(arrowstyle="-", color=TEXT_2, lw=0.8))
    titles(fig, "The richest big states pulled away, Bihar and UP barely moved",
           f"Per capita NSDP of the 18 major states, {start_fy} vs {end_fy} (₹ per person, constant 2011-12 prices; L = lakh)",
           note="Major states = population above 20 million in 2011-12. In 2011-12 the richest major state was Haryana (₹1,06,085).")
    return _save(fig, "income_gap.png")


# --------------------------------------------------------------------------- #
# Chart 5 - RQ5/RQ6: initial income vs growth (beta convergence)
# --------------------------------------------------------------------------- #
def chart_scatter(m: pd.DataFrame, avg_cagr: float, beta_major: dict, beta_core: dict,
                  start_fy: str, end_fy: str) -> Path:
    core = m[m["in_core"]]
    major, small = core[core["in_major"]], core[~core["in_major"]]
    fig, ax = plt.subplots(figsize=(9.5, 6.2))
    ax.scatter(small["pc_start"], small["cagr_pct"], s=small["pop_start_mn"].clip(lower=1) * 3.5 + 30,
               color=GREY_LIGHT, edgecolor="white", linewidth=1.5, label="Smaller state", zorder=2)
    ax.scatter(major["pc_start"], major["cagr_pct"], s=major["pop_start_mn"] * 3.5 + 30, color=BLUE,
               alpha=0.9, edgecolor="white", linewidth=1.5, label="Major state (bubble = population)", zorder=3)

    # Fitted line for major states on log(initial income)
    xs = np.linspace(major["pc_start"].min(), major["pc_start"].max(), 50)
    ax.plot(xs, beta_major["intercept"] + beta_major["slope_pp_per_log_unit"] * np.log(xs),
            color=BLUE, lw=1.5, ls=(0, (5, 3)), zorder=1)
    ax.axhline(avg_cagr, color=TEXT_2, lw=0.9, ls=":")
    ax.text(262000, avg_cagr + 0.12, f"Average growth {avg_cagr:.1f}%", fontsize=8.5, color=TEXT_2, ha="right")

    # Label positions (x in Rs thousand, y in %), placed by hand to avoid collisions.
    label_pos = {"Gujarat": (102, 7.25, "left"), "Karnataka": (106, 6.8, "left"),
                 "Tamil Nadu": (110, 6.25, "left"), "Telangana": (110, 5.75, "left"),
                 "Andhra Pradesh": (66, 6.45, "center"), "Assam": (22, 6.25, "center"),
                 "Odisha": (50, 5.22, "center"), "Tripura": (36, 6.8, "center"), "Mizoram": (63, 8.5, "left"),
                 "Madhya Pradesh": (14, 5.4, "center"), "Uttar Pradesh": (10, 4.85, "center"),
                 "Bihar": (12, 3.45, "center"), "Jharkhand": (32, 3.35, "center"),
                 "West Bengal": (52, 3.25, "center"), "Rajasthan": (67, 3.75, "left"),
                 "Chhattisgarh": (63, 4.55, "left"), "Himachal Pradesh": (80, 5.32, "center"),
                 "Arunachal Pradesh": (76, 3.95, "left"), "Maharashtra": (116, 4.45, "left"),
                 "Haryana": (116, 4.95, "left"), "Kerala": (110, 4.05, "left"),
                 "Punjab": (84, 3.2, "center"), "Uttarakhand": (106, 3.3, "left"),
                 "Meghalaya": (66, 2.7, "left"), "Sikkim": (166, 5.1, "left"), "Goa": (252, 2.6, "center")}
    for s, r in core.iterrows():
        if s not in label_pos:
            continue
        lx, ly, ha = label_pos[s]
        ax.annotate(s, (r["pc_start"], r["cagr_pct"]), xytext=(lx * 1000, ly), textcoords="data",
                    fontsize=8.3, color=TEXT if r["in_major"] else TEXT_2, ha=ha, va="center",
                    arrowprops=dict(arrowstyle="-", color="#b5b5b5", lw=0.6, shrinkA=1, shrinkB=4))
    lakh_axis(ax, "x")
    ax.xaxis.set_major_locator(mticker.MultipleLocator(50000))
    ax.yaxis.set_major_formatter(mticker.PercentFormatter(decimals=0))
    ax.set_xlim(0, 285000)
    ax.set_ylim(0, 10)
    ax.set_xlabel(f"Per capita NSDP in {start_fy} (₹, constant prices; L = lakh)")
    ax.set_ylabel(f"Annual real growth, {start_fy} to {end_fy}")
    ax.grid(True)
    ax.set_axisbelow(True)
    from matplotlib.lines import Line2D
    handles = [Line2D([], [], marker="o", ls="", ms=10, color=BLUE, mec="white"),
               Line2D([], [], marker="o", ls="", ms=7, color=GREY_LIGHT, mec="white")]
    ax.legend(handles, ["Major state (bubble size = population)", "Smaller state"],
              loc="upper right", frameon=False, fontsize=9)
    titles(fig, "Among big states, the rich grew faster: no sign of catch-up",
           f"Starting income vs compound annual growth of per capita NSDP, {start_fy} to {end_fy}",
           note=(f"Dashed line: least-squares fit for the 18 major states on log starting income "
                 f"(correlation r = {beta_major['pearson_r_log_initial_vs_cagr']:+.2f}). "
                 f"Across all 27 states r = {beta_core['pearson_r_log_initial_vs_cagr']:+.2f}: no meaningful relationship.\n"
                 "Manipur (₹39,762; 4.1%) sits behind the Uttar Pradesh bubble."))
    return _save(fig, "income_growth_scatter.png")


# --------------------------------------------------------------------------- #
# Chart 6 - trends over time for selected states
# --------------------------------------------------------------------------- #
TREND_STATES = ["Gujarat", "Karnataka", "Maharashtra", "Odisha", "Uttar Pradesh", "Bihar"]


def chart_trends(df: pd.DataFrame, ineq: pd.DataFrame, start_fy: str, end_fy: str) -> Path:
    fig, ax = plt.subplots(figsize=(9.5, 6))
    d = df[(df["fy"] >= start_fy) & (df["fy"] <= end_fy)]
    fys = sorted(d["fy"].unique())
    x = np.arange(len(fys))
    avg = ineq[ineq["universe"] == "core_27_states"].set_index("fy").loc[fys, "mean_weighted"]
    ax.plot(x, avg.values, color=GREY, lw=2, ls=(0, (4, 2)), zorder=1)
    ax.text(x[-1] + 0.2, avg.values[-1], "27-state average", color=TEXT_2, fontsize=9, va="center")
    end_vals = {}
    for s, c in zip(TREND_STATES, SERIES):
        v = d[d["state"] == s].set_index("fy").loc[fys, "pc_nsdp_rs"]
        ax.plot(x, v.values, color=c, lw=2, zorder=2)
        ax.scatter([x[-1]], [v.values[-1]], color=c, s=28, zorder=3, edgecolor="white", linewidth=1)
        end_vals[s] = v.values[-1]
    # direct labels, nudged to avoid overlap
    placed = []
    for s, val in sorted(end_vals.items(), key=lambda kv: kv[1]):
        yl = val
        for p in placed:
            if abs(yl - p) < 9000:
                yl = p + 9000
        placed.append(yl)
        ax.text(x[-1] + 0.2, yl, f"{s}  ₹{inr(val)}", fontsize=9, va="center", color=TEXT)
    covid = fys.index("2020-21")
    ax.axvspan(covid - 0.5, covid + 0.5, color="#f3f3f3", zorder=0)
    ax.text(covid, 222000, "COVID-19\n2020-21", ha="center", fontsize=8.5, color=TEXT_2)
    ax.set_xticks(x, [f if i % 2 == 0 else "" for i, f in enumerate(fys)], fontsize=9)
    ax.set_xlim(-0.3, len(fys) - 1 + 0.3)
    ax.set_ylim(0, 240000)
    lakh_axis(ax, "y")
    ax.yaxis.grid(True)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", colors=TEXT_2)
    titles(fig, "Gujarat's income more than doubled; Bihar's rose by two-thirds from a far lower base",
           f"Per capita NSDP of selected states, {start_fy} to {end_fy} (₹ per person, constant 2011-12 prices; L = lakh)",
           note="Labels show 2024-25 values. Average = population-weighted average of 27 states with complete data.")
    return _save(fig, "income_trends.png")


# --------------------------------------------------------------------------- #
# Supplementary chart - inequality measures over time
# --------------------------------------------------------------------------- #
def chart_gap_measures(ineq: pd.DataFrame) -> Path:
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6))
    specs = [("cv_weighted", "Population-weighted coefficient of variation", "{:.2f}"),
             ("rich_poor_ratio", "Richest ÷ poorest state (times)", "{:.1f}x")]
    labels = {"core_27_states": ("All 27 states", ORANGE, 1), "major_18_states": ("18 major states", BLUE, -1)}
    for k, (ax, (col, ttl, fmt)) in enumerate(zip(axes, specs)):
        for uni, (lab, c, sign) in labels.items():
            g = ineq[ineq["universe"] == uni]
            x = np.arange(len(g))
            ax.plot(x, g[col], color=c, lw=2, label=lab)
            other = ineq[(ineq["universe"] != uni)][col].to_numpy()
            for xi, idx in ((x[-1] + 0.3, -1), (-0.3, 0)):
                v = g[col].iat[idx]
                # separate near-identical labels: the higher series' label goes above
                nudge = (0.014 if v >= other[idx] else -0.014) if k == 0 else 0
                ax.text(xi, v + nudge, fmt.format(v), va="center", ha="left" if idx == -1 else "right",
                        fontsize=9, color=TEXT)
        fys = ineq["fy"].unique()
        ax.set_xticks(range(len(fys)), [f if i % 3 == 0 else "" for i, f in enumerate(fys)], fontsize=8.5)
        ax.set_xlim(-1.6, len(fys) + 0.6)
        ax.set_ylim(0, None)
        ax.set_title(ttl, fontsize=10.5, loc="left", color=TEXT)
        ax.yaxis.grid(True)
        ax.tick_params(axis="y", colors=TEXT_2)
    axes[0].legend(frameon=False, fontsize=9, loc="lower left")
    titles(fig, "Weighted by people, the gap between states widened",
           "Two measures of inter-state disparity in real per capita NSDP, 2011-12 to 2024-25",
           note=("The all-state richest/poorest ratio (Goa vs Bihar) fell mainly because Goa's per capita income dropped 27% between 2011-12 and 2013-14,\n"
                 "the years of the state's mining shutdown, not because Bihar caught up. CV = standard deviation / mean; higher = more unequal."))
    return _save(fig, "gap_measures.png")


def make_all(res: dict) -> list[Path]:
    from analysis import START_FY, END_FY, N_YEARS
    setup_style()
    m, ineq, key, df = res["metrics"], res["inequality"], res["key"], res["df"]
    avg = key["weighted_avg_core"]
    return [
        chart_income_ranking(m, avg["end"], END_FY),
        chart_bottom_ranking(m, avg["end"], END_FY),
        chart_growth_ranking(m, avg["cagr_pct"], START_FY, END_FY, N_YEARS),
        chart_income_gap(m, START_FY, END_FY),
        chart_scatter(m, avg["cagr_pct"], key["beta_major"], key["beta_core"], START_FY, END_FY),
        chart_trends(df, ineq, START_FY, END_FY),
        chart_gap_measures(ineq),
    ]


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).parent))
    import analysis
    for p in make_all(analysis.run()):
        print("saved", p.relative_to(ROOT))
