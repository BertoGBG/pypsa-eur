"""
Main-text figure: structure of the remaining imports under the two rules for
splitting the import allowance (2026-12-01).

Top row: imports per fuel (TWh/yr, stacked, paper carrier colours) for
b-fuel, b-total, c-fuel, c-total with the LULUCF correction; scenario a as a
grey line for reference.
Bottom row: share of each sector's energy that is imported fossil fuel, for
the two largest exposures (aviation-oil, land transport-oil) and
shipping-gas, in 2030 and 2035.

Inputs (data): import_dependency.csv, sector_fuel_exposure.csv
Usage: python3 plot_import_structure.py core_results_dir out.png
"""
import os
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

src, outfile = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from paper_style import CARRIER_COLORS as CC

dep = pd.read_csv(f"{src}/import_dependency.csv").set_index(["run", "year"])
sx = pd.read_csv(f"{src}/sector_fuel_exposure.csv")
Y = [2025, 2030, 2035, 2040]
FUELS = [("oil", "Oil"), ("gas", "Natural gas"), ("coal", "Hard coal")]
COLS = [("core_b1", "b-fuel"), ("imp_b1", "b-total"), ("core_c1", "c-fuel"), ("imp_c1", "c-total")]

fig = plt.figure(figsize=(13, 8.2))
gs = fig.add_gridspec(2, 4, height_ratios=[1.25, 1], hspace=.38, wspace=.12)
ax0 = None
for j, (r, lab) in enumerate(COLS):
    ax = fig.add_subplot(gs[0, j], sharey=ax0); ax0 = ax0 or ax
    bottom = np.zeros(len(Y))
    for f, fl in FUELS:
        v = np.array([dep.loc[(r, y), f"imp_{f}"] for y in Y])
        ax.bar(Y, v, 3.6, bottom=bottom, color=CC[f], edgecolor="white", lw=.4)
        bottom += v
    ax.plot(Y, [dep.loc[("core_a1", y), "imports_TWh"] for y in Y], color="grey", ls="--", lw=1.4, marker="o", ms=3)
    for x, t in zip(Y, bottom):
        if t > 0:
            ax.text(x, t + 60, f"{t:.0f}", ha="center", fontsize=7.5)
    ax.set_title(lab, fontsize=11); ax.set_xticks(Y); ax.grid(alpha=.3, axis="y")
    if j == 0:
        ax.set_ylabel("Imports, TWh/yr")
    else:
        plt.setp(ax.get_yticklabels(), visible=False)

PAIRS = [("Aviation", "oil", "aviation - oil"), ("Land transport", "oil", "land transport - oil"),
         ("Shipping", "gas", "shipping - LNG")]
for j, (yr, sc) in enumerate([(2035, "a"), (2030, "b"), (2035, "b"), (2030, "c")]):
    ax = fig.add_subplot(gs[1, j])
    xs = np.arange(len(PAIRS))
    for k, (pre, hatch) in enumerate([("core", None), ("imp", "///")]):
        if sc == "a" and pre == "imp":
            continue
        r = f"{pre}_{sc}1"
        vals = []
        for sec, f, _ in PAIRS:
            m = sx[(sx.run == r) & (sx.year == yr) & (sx.sector == sec) & (sx.fuel == f)].exposure
            vals.append(100 * float(m.iloc[0]) if len(m) else 0.0)
        ax.bar(xs + (k - .5) * .38, vals, .36, color=[CC[f] for _, f, _ in PAIRS], edgecolor="black", lw=.4,
               hatch=hatch, alpha=1 if k == 0 else .75)
    ax.set_xticks(xs); ax.set_xticklabels([p for _, _, p in PAIRS], fontsize=7.5, rotation=15)
    ax.set_title(f"{sc}, {yr}" + (" (no import limit)" if sc == "a" else ""), fontsize=10); ax.set_ylim(0, 80); ax.grid(alpha=.3, axis="y")
    if j == 0:
        ax.set_ylabel("Share of the sector's energy\nthat is imported fuel, %")
handles = [Patch(color=CC[f], label=fl) for f, fl in FUELS]
handles += [Line2D([], [], color="grey", ls="--", marker="o", ms=3, label="imports in scenario a"),
            Patch(facecolor="white", edgecolor="black", label="-fuel (bottom row)"),
            Patch(facecolor="white", edgecolor="black", hatch="///", label="-total (bottom row)")]
fig.legend(handles=handles, loc="lower center", ncol=6, fontsize=8.5, frameon=False)
fig.suptitle("Remaining fossil imports under per-fuel limits (-fuel) and a total import cap (-total), "
             "reference path with LULUCF correction", fontsize=11)
fig.subplots_adjust(bottom=.13, top=.9, left=.07, right=.98)
fig.savefig(outfile, dpi=170); plt.close(fig)
print("written")
