"""
Figure 2 of paper v14 (2026-12-27): the cost of the transition and its exposure to a price shock.
(a) Annual system cost of the four systems, 2025-2050, absolute: capital costs (annualised investment and fixed
    operation and maintenance, darker) and operating costs (fuels and variable costs, lighter); cumulative 2025-2050 in
    the legend.
(b) Trade-off path: cumulative system cost against current policies (without the land-sink correction) since 2025 (x)
    and the extra system cost of a 2022-type shock in that year (y: gas +126, oil +14 EUR/MWh, real 2025, applied to
    the whole supply with all capacities fixed and the operation re-optimised; solved, dispatch_price_shock.py).
Inputs: data/v14/summary_v14.csv, ../dispatch_v12/<run>_<year>.csv.
Usage (from text_docs/energy_independency_paper): python3 paper_figures/scripts/plot_fig2_v14.py <out_dir>
"""
import os
import sys

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else "figures_v14"
os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({"font.family": ["Helvetica", "DejaVu Sans"], "font.size": 9, "axes.titlesize": 9.5,
                     "axes.labelsize": 8.8, "xtick.labelsize": 8.2, "ytick.labelsize": 8.2})
INK, INK2, MUTED, GRID = "#1a1a1a", "#52514e", "#8a8984", "#e6e5e1"
SYS = [("lulucfoff_ui_current_policies", "Current policies", "#5f6b73", "--"),
       ("ui_current_policies", "Current policies + land-sink correction", "#17a2b8", "-"),
       ("early_v12", "Independent by 2036", "#008300", "-"),
       ("ind2045_v12", "Independent by 2045", "#e69f00", "-")]
BASE = SYS[0][0]
YEARS = [2025, 2030, 2035, 2040, 2045, 2050]
SHOCK_YEARS = [2030, 2035, 2040, 2045, 2050]
s = pd.read_csv("data/v14/summary_v14.csv").set_index(["run", "year"])
cost = s.system_cost_bn.unstack("run")
capex = s.capex_bn.unstack("run")
opex = s.opex_bn.unstack("run")
assert (cost - capex - opex).abs().max().max() < 1e-6
cum = (cost * 5).sum() / 1e3                                   # trn EUR 2025-2050, each horizon five years
cumd = ((cost.sub(cost[BASE], axis=0)) * 5).cumsum() / 1e3    # trn EUR against the baseline, to date
shock = {}
for r, *_ in SYS:
    for y in SHOCK_YEARS:
        d = pd.read_csv(f"../dispatch_v12/{r}_{y}.csv").set_index("case")
        assert d.loc["v11_2022", "condition"] == "optimal" and d.loc["model", "condition"] == "optimal", (r, y)
        shock[(r, y)] = float(d.loc["v11_2022", "opex_bn"]) - float(d.loc["model", "opex_bn"])
shock = pd.Series(shock)


def style(ax, grid="y"):
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(MUTED)
    ax.tick_params(colors=INK2, length=3)
    if grid:
        ax.grid(axis=grid, color=GRID, lw=0.7)
    ax.set_axisbelow(True)


def lighten(hexc, f):
    c = np.array([int(hexc[i:i + 2], 16) for i in (1, 3, 5)]) / 255
    return tuple(1 - (1 - c) * (1 - f))


fig, (a, b) = plt.subplots(1, 2, figsize=(12.4, 4.9), facecolor="white", gridspec_kw={"width_ratios": [1.15, 1.0], "wspace": 0.22})
# ---------------------------------------------------------------- (a) absolute annual cost
w = 0.82 / len(SYS)
for k, (r, lab, c, _) in enumerate(SYS):
    x = np.arange(len(YEARS)) + (k - (len(SYS) - 1) / 2) * w
    a.bar(x, capex.loc[YEARS, r], w * 0.92, color=c, edgecolor="white", lw=0.6, zorder=2)
    a.bar(x, opex.loc[YEARS, r], w * 0.92, bottom=capex.loc[YEARS, r], color=lighten(c, 0.55), edgecolor="white", lw=0.6, zorder=2)
a.set_xticks(np.arange(len(YEARS)))
a.set_xticklabels([str(y) for y in YEARS])
a.set_ylim(0, 1200)
a.set_ylabel("Annual system cost, bn EUR")
a.set_title("a   Annual system cost", loc="left", color=INK, fontweight="bold")
style(a)
h = [Patch(color=c, label=f"{lab}  ({cum[r]:.1f} trn)") for r, lab, c, _ in SYS]
h += [Patch(facecolor=MUTED, label="capital (darker)"), Patch(facecolor=lighten(MUTED, 0.55), label="fuels and operation (lighter)")]
a.legend(handles=h, loc="upper center", bbox_to_anchor=(0.5, -0.08), ncol=2, frameon=False, fontsize=7.8,
         title="2025-2050 in brackets", title_fontsize=7.6)
# ---------------------------------------------------------------- (b) trade-off path
# year labels placed by hand (offset in points, alignment), so that none overlaps a line or another label
LABEL_OFF = {("lulucfoff_ui_current_policies", 2030): (-8, 0, "right"), ("lulucfoff_ui_current_policies", 2035): (-8, 0, "right"),
             ("lulucfoff_ui_current_policies", 2040): (-8, -5, "right"), ("lulucfoff_ui_current_policies", 2045): (-8, 2, "right"),
             ("lulucfoff_ui_current_policies", 2050): (8, 0, "left"),
             ("ui_current_policies", 2035): (8, 2, "left"), ("ui_current_policies", 2040): (0, -11, "center"),
             ("ui_current_policies", 2045): (-8, 7, "right"), ("ui_current_policies", 2050): (0, -11, "center"),
             ("early_v12", 2035): (8, 2, "left"), ("early_v12", 2040): (8, 2, "left"), ("early_v12", 2045): (6, 9, "left"),
             ("early_v12", 2050): (8, 0, "left"),
             ("ind2045_v12", 2035): (-8, 2, "right"), ("ind2045_v12", 2040): (-8, 0, "right"), ("ind2045_v12", 2045): (-8, 0, "right"),
             ("ind2045_v12", 2050): (-8, 0, "right")}
for r, lab, c, ls in SYS:
    xs = cumd.loc[SHOCK_YEARS, r].values
    ys = shock.loc[[(r, y) for y in SHOCK_YEARS]].values
    b.plot(xs, ys, color=c, ls=ls, lw=2.0, zorder=3)
    b.plot(xs, ys, "o", ms=6.5, color=c, mec="white", mew=1.0, zorder=4)
    for y, xv, yv in zip(SHOCK_YEARS, xs, ys):
        off = LABEL_OFF.get((r, y))
        if off is None:
            continue
        b.annotate(str(y), (xv, yv), xytext=off[:2], textcoords="offset points", fontsize=7.2, color=c, ha=off[2], va="center")
b.axvline(0, color=MUTED, lw=0.7, zorder=1)
b.annotate("2030: all near here", (0, shock[(BASE, 2030)]), xytext=(10, 10), textcoords="offset points", fontsize=7.4, color=INK2)
b.text(0.02, 0.03, "cheaper than current policies, less exposed", transform=b.transAxes, fontsize=7.4, color=INK2, ha="left")
b.set_xlabel("Cumulative cost against current policies since 2025, trn EUR")
b.set_ylabel("Extra cost of a 2022-type price shock in that year, bn EUR")
b.set_xlim(-0.55, 1.05)
b.set_ylim(0, 380)
b.set_title("b   Cost against exposure along the transition", loc="left", color=INK, fontweight="bold")
style(b, grid="both")
h2 = [Line2D([], [], color=c, ls=ls, lw=2.0, marker="o", ms=5.5, mec="white", label=lab) for _, lab, c, ls in SYS]
b.legend(handles=h2, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, frameon=False, fontsize=7.8)
fig.subplots_adjust(left=0.06, right=0.99, top=0.93, bottom=0.27)
fig.savefig(f"{OUT}/main_v14_fig2_cost_exposure.png", dpi=220, facecolor="white")
fig.savefig(f"{OUT}/main_v14_fig2_cost_exposure.pdf", facecolor="white")
tab = pd.DataFrame({"cum_trn": cum[[r for r, *_ in SYS]]})
for y in YEARS:
    tab[f"cost_{y}"] = cost.loc[y, [r for r, *_ in SYS]].values
for y in SHOCK_YEARS:
    tab[f"cumd_{y}"] = cumd.loc[y, [r for r, *_ in SYS]].values
    tab[f"shock2022_{y}"] = [shock[(r, y)] for r, *_ in SYS]
tab.round(3).to_csv(f"{OUT}/main_v14_fig2_data.csv")
print(tab.round(2).T.to_string())
