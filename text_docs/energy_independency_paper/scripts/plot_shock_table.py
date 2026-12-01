"""
Fig. 5 of the restructured paper (2026-12-01): exposure to fossil price shocks, as a table with
heat-map colours. Dispatch with all capacities fixed (dispatch_price_shock.py), per scenario and
year: extra operating cost (bn EUR/yr) against the dispatch at model prices when
  gas only, oil only, gas and oil: 60 or 120 EUR/MWh (gas x oil grid; coal and lignite at model prices)
  all fossil fuels: gas and oil 120, hard coal and lignite 33 EUR/MWh (shock_120).
Cells still running are left blank. Colour: one hue, light to dark with the value.
Inputs: data/dispatch/dispatch_grid_<year>.csv, dispatch_main_<year>*.csv.
Usage: python3 plot_shock_table.py data_dir out_dir
"""
import glob
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

src, out = sys.argv[1], sys.argv[2]
D = f"{src}/dispatch"
YEARS = [2030, 2035, 2040, 2045, 2050]
SC = [("main_a1", "Unlimited imports"), ("main_bt1", "Energy security"), ("main_bf1", "Energy security per fuel")]
COLS = [("grid_g60_om", "gas\n60"), ("grid_g120_om", "gas\n120"), ("grid_gm_o60", "oil\n60"), ("grid_gm_o120", "oil\n120"),
        ("grid_g60_o60", "gas + oil\n60"), ("grid_g120_o60", "gas 120\noil 60"), ("grid_g60_o120", "gas 60\noil 120"),
        ("grid_g120_o120", "gas + oil\n120"), ("shock_120", "all fossil\n120 (coal 33)")]
MAIN = {2030: "dispatch_main_2030_v3.csv", 2035: "dispatch_main_2035_v4.csv"}

rows = []
for y in YEARS:
    f = os.path.join(D, MAIN.get(y, f"dispatch_main_{y}.csv"))
    if os.path.exists(f):
        rows.append(pd.read_csv(f).assign(year=y))
    g = os.path.join(D, f"dispatch_grid_{y}.csv")
    if os.path.exists(g):
        rows.append(pd.read_csv(g).assign(year=y))
d = pd.concat(rows)
d = d[d.condition == "optimal"].drop_duplicates(["run", "year", "case"], keep="last").set_index(["run", "year", "case"]).opex_bn

M = np.full((len(SC) * len(YEARS), len(COLS)), np.nan)
base = np.full(len(SC) * len(YEARS), np.nan)
labels = []
for i, (run, lab) in enumerate(SC):
    for k, y in enumerate(YEARS):
        r = i * len(YEARS) + k
        labels.append(str(y))
        m = d.get((run, y, "model"))
        if m is None:
            continue
        base[r] = m
        for j, (case, _) in enumerate(COLS):
            v = d.get((run, y, case))
            if v is not None:
                M[r, j] = v - m

cmap = LinearSegmentedColormap.from_list("shock", ["#fff5eb", "#fdae6b", "#e6550d", "#7f2704"])
vmax = np.nanmax(M)
INK = "#333333"
fig, ax = plt.subplots(figsize=(10.6, 0.33 * len(labels) + 1.9))
ax.imshow(np.ma.masked_invalid(M), cmap=cmap, vmin=0, vmax=vmax, aspect="auto")
for r in range(M.shape[0]):
    for j in range(M.shape[1]):
        v = M[r, j]
        txt, col = ("...", "#999999") if np.isnan(v) else (f"{v:+.0f}", "white" if v > 0.55 * vmax else INK)
        ax.text(j, r, txt, ha="center", va="center", fontsize=8, color=col)
    ax.text(len(COLS) - 0.3, r, "" if np.isnan(base[r]) else f"{base[r]:.0f}", ha="left", va="center", fontsize=8,
            color="#777777")
for i in range(1, len(SC)):
    ax.axhline(i * len(YEARS) - 0.5, color="white", lw=4)
ax.set_xticks(range(len(COLS))); ax.set_xticklabels([c for _, c in COLS], fontsize=8)
ax.xaxis.tick_top()
ax.set_yticks(range(len(labels))); ax.set_yticklabels(labels, fontsize=8)
ax.tick_params(length=0)
for s in ax.spines.values():
    s.set_visible(False)
for i, (_, lab) in enumerate(SC):
    ax.text(-1.25, i * len(YEARS) + (len(YEARS) - 1) / 2, lab.replace(" per fuel", "\nper fuel"), ha="right", va="center", fontsize=9, fontweight="bold",
            rotation=0)
ax.text(len(COLS) - 0.3, -0.95, "opex at\nmodel prices", ha="left", va="bottom", fontsize=7.5, color="#777777")
ax.set_xlim(-0.5, len(COLS) + 0.6)
fig.text(0.5, 0.01, "Extra operating cost against model prices, bn EUR/yr (fuel prices in EUR/MWh; capacities fixed)",
         ha="center", fontsize=8.5, color=INK)
fig.tight_layout(rect=(0.2, 0.03, 1, 1))
fig.savefig(f"{out}/si_shock_table.png", dpi=200); fig.savefig(f"{out}/si_shock_table.pdf")
print("wrote", f"{out}/si_shock_table.png", "| blank cells:", int(np.isnan(M).sum()))
