"""
Figure 2 of paper v14 (2026-12-27): the cost of the transition and its exposure to a price shock.
(a) Annual system cost of the four systems, 2025-2050, absolute: capital costs (annualised investment and fixed
    operation and maintenance, darker) and operating costs (fuels and variable costs, lighter); cumulative 2025-2050 in
    the legend.
(b) Trade-off path: cumulative system cost against current policies (without the land-sink correction) since 2025 (x)
    and the extra system cost of a 2022-type shock in that year (y: gas +126, oil +14 EUR/MWh, real 2025, applied to
    the whole supply with all capacities fixed and the operation re-optimised; solved, dispatch_price_shock.py), 2025-2050
    from the common starting point; the vertical axis is broken because a shock costs far more in 2025-2030.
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
       ("early_v12", "Independent by 2036 + land-sink correction", "#008300", "-"),
       ("ind2045_v12", "Independent by 2045 + land-sink correction", "#e69f00", "-"),
       # 2026-12-27: independence by 2045 imposed on current policies (with the correction), shown in this figure only
       ("cp_ind2045_v12", "Current policies + land-sink correction, independent by 2045", "#e69f00", "-.")]
HATCH = {"cp_ind2045_v12": "////"}
BASE = SYS[0][0]
YEARS = [2025, 2030, 2035, 2040, 2045, 2050]
SHOCK_YEARS = [2025, 2030, 2035, 2040, 2045, 2050]   # 2025 added 2026-12-30 (run_dispatch_2025_v14.sh)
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


fig = plt.figure(figsize=(12.4, 5.0), facecolor="white")
gs = fig.add_gridspec(1, 2, width_ratios=[1.15, 1.0], wspace=0.2)
a = fig.add_subplot(gs[0])
# ---------------------------------------------------------------- (a) absolute annual cost
w = 0.84 / len(SYS)
for k, (r, lab, c, _) in enumerate(SYS):
    x = np.arange(len(YEARS)) + (k - (len(SYS) - 1) / 2) * w
    a.bar(x, capex.loc[YEARS, r], w * 0.92, color=c, edgecolor="white", lw=0.6, zorder=2, hatch=HATCH.get(r))
    a.bar(x, opex.loc[YEARS, r], w * 0.92, bottom=capex.loc[YEARS, r], color=lighten(c, 0.55), edgecolor="white", lw=0.6, zorder=2,
          hatch=HATCH.get(r))
a.set_xticks(np.arange(len(YEARS)))
a.set_xticklabels([str(y) for y in YEARS])
a.set_ylim(0, 1200)
a.set_ylabel("Annual system cost, bn EUR")
a.set_title("a   Annual system cost (darker: capital; lighter: fuels and operation)", loc="left", color=INK, fontweight="bold")
style(a)
# ---------------------------------------------------------------- (b) trade-off path 2025-2050; year shown by marker shape
PATH_YEARS = [2025, 2030, 2035, 2040, 2045, 2050]
MARK = {2025: "*", 2030: "v", 2035: "o", 2040: "s", 2045: "^", 2050: "D"}
MS = {"*": 11, "D": 6.5}
early = shock.loc[[(r, y) for r, *_ in SYS for y in (2025, 2030)]]
late = shock.loc[[(r, y) for r, *_ in SYS for y in PATH_YEARS[2:]]]
lo_top = 10 * np.ceil((late.max() + 10) / 10)                 # top of the lower band
broken = early.min() - lo_top > 40                              # break the axis only if 2025-2030 sit far above
if broken:
    gsb = gs[1].subgridspec(2, 1, height_ratios=[1.25, 2.7], hspace=0.07)
    bt = fig.add_subplot(gsb[0])
    b = fig.add_subplot(gsb[1], sharex=bt)
    axes_b = (bt, b)
else:
    b = fig.add_subplot(gs[1])
    bt, axes_b = b, (b,)
for ax in axes_b:
    for r, lab, c, ls in SYS:
        xs = cumd.loc[PATH_YEARS, r].values
        ys = shock.loc[[(r, y) for y in PATH_YEARS]].values
        ax.plot(xs, ys, color=c, ls=ls, lw=1.8, zorder=3)
        for y, xv, yv in zip(PATH_YEARS, xs, ys):
            ax.plot(xv, yv, MARK[y], ms=MS.get(MARK[y], 7.5), color=c, mec="white", mew=1.0, zorder=4)
    ax.axvline(0, color=MUTED, lw=0.7, zorder=1)
    style(ax, grid="both")
if broken:
    bt.set_ylim(5 * np.floor((early.min() - 4) / 5), 5 * np.ceil((early.max() + 4) / 5))
    e25 = shock.loc[[(r, 2025) for r, *_ in SYS]]
    e30 = shock.loc[[(r, 2030) for r, *_ in SYS]]
    bt.text(0.33, 0.5, f"2025 (\u2605): {e25.min():.0f}\u2013{e25.max():.0f} bn EUR in every system\n"
                       f"2030 (\u25bc): {e30.min():.0f}\u2013{e30.max():.0f} bn EUR", transform=bt.transAxes, fontsize=7.6,
            color=INK2, ha="left", va="center", linespacing=1.5)
    b.set_ylim(30, lo_top)
    bt.spines["bottom"].set_visible(False)
    b.spines["top"].set_visible(False)
    bt.tick_params(axis="x", bottom=False, labelbottom=False)
    for ax, y0, k in ((bt, 0.0, 2.7 / 1.25), (b, 1.0, 1.0)):        # break marks on the vertical axis
        ax.plot((-0.012, 0.012), (y0 - 0.012 * k, y0 + 0.012 * k), transform=ax.transAxes, color=MUTED, lw=0.9, clip_on=False)
else:
    b.set_ylim(30, 10 * np.ceil((shock.max() + 10) / 10))
b.text(0.02, 0.03, "left and down: cheaper than current policies, less exposed", transform=b.transAxes, fontsize=7.4,
       color=INK2, ha="left")
b.set_xlabel("Cumulative cost against current policies since 2025, trn EUR")
b.set_ylabel("Extra cost of a 2022-type price shock in that year, bn EUR")
if broken:
    b.yaxis.set_label_coords(-0.085, (1.25 + 2.7 + 0.07) / 2 / 2.7)  # centred on both bands
b.set_xlim(-0.5, 1.25)
bt.set_title("b   Cost against exposure along the transition", loc="left", color=INK, fontweight="bold")
b.legend(handles=[Line2D([], [], ls="", marker=MARK[y], ms=MS.get(MARK[y], 7) * 0.92, color=INK2, mec="white", label=str(y))
                  for y in PATH_YEARS], loc="upper right", frameon=False, fontsize=7.6, title="year", title_fontsize=7.6,
          ncol=3, handletextpad=0.2, columnspacing=0.8)
# ---------------------------------------------------------------- one legend for both panels
from matplotlib.legend_handler import HandlerTuple  # noqa: E402
hh = [(Patch(facecolor=c, edgecolor="white", hatch=HATCH.get(r)), Line2D([], [], color=c, ls=ls, lw=2.0)) for r, lab, c, ls in SYS]
ll = [f"{lab}  ({cum[r]:.1f} trn EUR 2025-2050)" for r, lab, c, ls in SYS]
fig.legend(hh, ll, handler_map={tuple: HandlerTuple(ndivide=None, pad=0.6)}, loc="lower center", ncol=2, frameon=False,
           fontsize=7.8, handlelength=3.6, bbox_to_anchor=(0.5, 0.0))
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
