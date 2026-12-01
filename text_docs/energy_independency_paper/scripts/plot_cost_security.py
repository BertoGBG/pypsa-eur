"""
Fig. 2 of the restructured paper (2026-12-01): the cost of energy security.

(a) total system cost 2025-2050 of the three scenarios (sum of the annual costs x 5 years,
    undiscounted, as in the earlier lever figure), with the extra cost against unlimited imports;
(b) annual extra cost of the two energy-security scenarios against unlimited imports, split into
    capital cost (investment, annualised) and operating cost (fuel and other variable costs);
    the marker is the net extra cost.
Input: data/main/costs_<run>.csv (results/<run>/csvs/costs.csv of the PyPSA-Eur summary).
Usage: python3 plot_cost_security.py data_dir out_dir
"""
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

src, out = sys.argv[1], sys.argv[2]
Y = ["2025", "2030", "2035", "2040", "2045", "2050"]
SC = [("main_a1", "unlimited imports", "#59a14f"), ("main_bt1", "energy security", "#b07aa1"),
      ("main_bf1", "energy security\nper fuel", "#4d4d4d")]
INK, GRID = "#333333", "#e6e6e6"
c = {r: pd.read_csv(f"{src}/main/costs_{r}.csv", index_col=[0, 1, 2]) for r, _, _ in SC}
tot = {r: d[Y].sum() / 1e9 for r, d in c.items()}
cap = {r: d.xs("capital", level=0)[Y].sum() / 1e9 for r, d in c.items()}
cum = {r: tot[r].sum() * 5 / 1e3 for r in c}  # trillion EUR

plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#777777", "text.color": INK, "axes.labelcolor": INK})
fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), gridspec_kw={"width_ratios": [1, 2.1]})
ax = axes[0]
for k, (r, lab, col) in enumerate(SC):
    ax.bar(k, cum[r], 0.62, color=col)
    extra = "" if k == 0 else f"\n+{100 * (cum[r] / cum['main_a1'] - 1):.1f}%"
    ax.text(k, cum[r] + 0.15, f"{cum[r]:.1f}{extra}", ha="center", va="bottom", fontsize=8.5)
ax.set_xticks(range(len(SC))); ax.set_xticklabels([l for _, l, _ in SC], fontsize=8.5)
ax.set_ylim(0, 33); ax.set_ylabel("trillion EUR, 2025-2050")
ax.set_title("(a) Total system cost", fontsize=10, loc="left", fontweight="bold")

ax = axes[1]
x = np.arange(len(Y)); w = 0.36
for k, (r, lab, col) in enumerate(SC[1:]):
    xs = x + (k - 0.5) * w
    dcap = (cap[r] - cap["main_a1"]).values
    dop = ((tot[r] - cap[r]) - (tot["main_a1"] - cap["main_a1"])).values
    ax.bar(xs, dcap, w * 0.92, color=col)
    ax.bar(xs, dop, w * 0.92, color=col, alpha=0.45, hatch="///", edgecolor="white", lw=0)
    ax.plot(xs, dcap + dop, ls="", marker="o", ms=5, mfc="white", mec=INK, mew=1.2, zorder=4)
ax.axhline(0, color="#777777", lw=.8)
ax.set_xticks(x); ax.set_xticklabels(Y)
ax.set_ylabel("bn EUR/yr, against unlimited imports")
ax.set_title("(b) Annual extra cost of energy security", fontsize=10, loc="left", fontweight="bold")
handles = [Patch(color=col, label=lab.replace("\n", " ")) for _, lab, col in SC[1:]]
handles += [Patch(facecolor="#999999", label="capital cost"),
            Patch(facecolor="#999999", alpha=0.45, hatch="///", edgecolor="white",
                  label="operating cost (below zero: savings,\nmainly on oil and gas)"),
            Line2D([], [], ls="", marker="o", ms=5, mfc="white", mec=INK, label="net extra cost")]
ax.legend(handles=handles, fontsize=8, frameon=False, loc="upper right", ncol=2)
for a in axes:
    a.grid(axis="y", color=GRID, lw=.6); a.set_axisbelow(True)
    for s in ("top", "right"):
        a.spines[s].set_visible(False)
fig.tight_layout()
fig.savefig(f"{out}/main_fig2_cost.png", dpi=200); fig.savefig(f"{out}/main_fig2_cost.pdf")
print("wrote", f"{out}/main_fig2_cost.png")
for r, lab, _ in SC:
    print(lab.replace("\n", " "), f"{cum[r]:.2f} trillion EUR;", "annual bn:", tot[r].round(0).astype(int).tolist())
