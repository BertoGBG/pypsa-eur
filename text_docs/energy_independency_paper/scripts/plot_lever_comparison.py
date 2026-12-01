"""
Comparison of the policy levers on the reference path (2026-11-30).

Run sets (same six scenarios each: a, b, c without/with LULUCF correction):
  core  base settings (CO2 storage 400 Mt/yr, default land transport, grid x1.25)
  s250  CO2 storage 250 Mt/yr
  tr    fast electrification of land transport (Zeyen et al. 2025 "Fast")
  gr    power grid x1.5 by 2050

Panels:
  (a) total system cost 2025-2050 per scenario and lever (bars: without LULUCF
      correction; markers: with)
  (b) extra cost of energy security (b and c against a), % of scenario a
  (c) annual extra cost of scenario b against a, per lever (bn EUR/yr)
  (d) annual extra cost of scenario c against a, per lever (bn EUR/yr)

Usage: python3 plot_lever_comparison.py core_results_dir out_dir
"""
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

src, out = sys.argv[1], sys.argv[2]
SETS = [("core", "base: limits per fuel (-fuel)", "#4d4d4d"),
        ("imp", "total import cap (-total)", "#b07aa1"),
        ("tr", "fast electrification\nof land transport", "#17becf"),
        ("s250", "CO$_2$ storage 250 Mt/yr", "#9467bd"),
        ("gr", "power grid x1.5", "#ff7f0e")]
d = pd.concat([pd.read_csv(f"{src}/{p}_summary.csv") for p, _, _ in SETS])
Y = [2025, 2030, 2035, 2040, 2045, 2050]
ann = d.pivot_table(index="run", columns="year", values="system_cost_bn")
cum = ann[Y].sum(axis=1) * 5 / 1000  # trillion EUR, 5-year steps
# the total-cap runs have no scenario a of their own: compare with the core scenario a
for lu in "01":
    ann.loc[f"imp_a{lu}"] = ann.loc[f"core_a{lu}"]; cum[f"imp_a{lu}"] = cum[f"core_a{lu}"]
SC = [("a", "a: climate\ntarget only"), ("b", "b: imports end with\nthe climate target"), ("c", "c: early\nindependence")]

fig, axes = plt.subplots(2, 2, figsize=(13, 10))
ax = axes[0, 0]
w = 0.16
for k, (p, lab, col) in enumerate(SETS):
    xs = np.arange(3) + (k - 2) * w
    for x, s in zip(xs, "abc"):
        if p == "imp" and s == "a":
            continue
        ax.bar(x, cum[f"{p}_{s}0"], w * 0.95, color=col, label=lab if s == "b" else None)
        ax.plot(x, cum[f"{p}_{s}1"], ls="", marker="_", ms=11, mew=2.3, color="black")
        ax.text(x, cum[f"{p}_{s}0"] - 1.2, f"{cum[f'{p}_{s}0']:.1f}", ha="center", va="top", fontsize=6.5,
                color="white", rotation=90)
ax.set_xticks(range(3)); ax.set_xticklabels([l for _, l in SC], fontsize=9)
ax.set_ylim(20, None); ax.set_ylabel("trillion EUR (2025-2050)")
ax.set_title("Total system cost", fontsize=10); ax.grid(alpha=.3, axis="y")

ax = axes[0, 1]
for k, (p, lab, col) in enumerate(SETS):
    xs = np.arange(2) + (k - 2) * w
    v0 = [100 * (cum[f"{p}_{s}0"] / cum[f"{p}_a0"] - 1) for s in "bc"]
    v1 = [100 * (cum[f"{p}_{s}1"] / cum[f"{p}_a1"] - 1) for s in "bc"]
    ax.bar(xs, v0, w * 0.95, color=col)
    ax.plot(xs, v1, ls="", marker="_", ms=14, mew=2.5, color="black")
    for x, v in zip(xs, v0):
        ax.text(x, v - 0.6, f"{v:.0f}", ha="center", va="top", fontsize=8, color="white", fontweight="bold")
ax.set_xticks(range(2)); ax.set_xticklabels([l for _, l in SC[1:]], fontsize=9)
ax.set_ylabel("% of the cost of scenario a"); ax.set_title("Extra cost of energy security", fontsize=10)
ax.grid(alpha=.3, axis="y")

for ax, s in [(axes[1, 0], "b"), (axes[1, 1], "c")]:
    for p, lab, col in SETS:
        for lu, ls in [("0", "-"), ("1", "--")]:
            v = ann.loc[f"{p}_{s}{lu}", Y] - ann.loc[f"{p}_a{lu}", Y]
            ax.plot(Y, v.values, color=col, ls=ls, lw=1.6, marker="o", ms=3.5, mfc="white" if lu == "1" else col)
    ax.axhline(0, color="black", lw=.6)
    ax.set_xticks(Y); ax.grid(alpha=.3); ax.set_ylabel("bn EUR/yr")
    ax.set_title(f"Annual extra cost of scenario {s} against scenario a", fontsize=10)

handles = [Patch(color=c, label=l.replace("\n", " ")) for _, l, c in SETS]
handles += [Line2D([], [], color="black", ls="", marker="_", ms=14, mew=2.5, label="with LULUCF correction (top panels)"),
            Line2D([], [], color="gray", ls="-", label="without LULUCF correction"),
            Line2D([], [], color="gray", ls="--", label="with LULUCF correction")]
fig.legend(handles=handles, loc="lower center", ncol=4, fontsize=8.5, frameon=False)
fig.suptitle("Cost of independence: import policy and levers, reference path", fontsize=12)
fig.tight_layout(rect=(0, .07, 1, .97))
fig.savefig(f"{out}/lever_comparison.png", dpi=170); plt.close(fig)
for p, _, _ in SETS:
    print(p, {s + l: round(cum[f"{p}_{s}{l}"], 2) for s in "abc" for l in "01"})
print("written")
