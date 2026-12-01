"""
Comparison of the phase-out of fossil fuels by sector between the reference
path (about 1.7 C) and the 1.9 C path (2026-11-26).

Usage: python3 plot_phaseout_by_sector.py fossil_by_sector.csv out_dir [lulucf]
Six panels: rows scenario a, b, c; columns reference path, 1.9 C path; stacked
fossil use per sector (MtCO2 of carbon content) per planning horizon.
"""
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

csv, out = sys.argv[1], sys.argv[2]
lu = "1" if len(sys.argv) > 3 and sys.argv[3] == "lulucf" else "0"
df = pd.read_csv(csv)
ORDER = [
    ("Oil: land transport", "#6b6b6b"), ("Oil: aviation", "#8f8f8f"), ("Oil: shipping", "#b3b3b3"),
    ("Oil: chemicals (naphtha)", "#5f6b78"), ("Oil: other (agriculture, heating, power)", "#d6d6d6"),
    ("Gas: power and CHP", "#e05b09"), ("Gas: buildings heat", "#f28b4c"), ("Gas: industry", "#a84306"),
    ("Gas: shipping (LNG)", "#f7b88f"), ("Gas: hydrogen (SMR)", "#fbdcc6"),
    ("Coal: steel", "#2b2b2b"), ("Coal: industry", "#454545"), ("Coal and lignite: power", "#826837"),
]
ROWS = [("a", "a: climate target only"), ("b", "b: imports end with the climate target"), ("c", "c: early independence")]
COLS = [("core", "reference path (about 1.7 °C)", {"b": "B", "c": "D1"}),
        ("c19", "1.9 °C path", {"b": "C", "c": "D2"})]
Y = [2025, 2030, 2035, 2040, 2045, 2050]
fig, axes = plt.subplots(3, 2, figsize=(13, 11), sharex=True, sharey=True)
for j, (pre, clab, curve) in enumerate(COLS):
    for i, (s, rlab) in enumerate(ROWS):
        ax = axes[i, j]
        d = df[df.run == f"{pre}_{s}{lu}"].groupby(["year", "sector"]).MtCO2.sum().unstack(fill_value=0).reindex(Y, fill_value=0)
        bottom = np.zeros(len(Y))
        for sec, col in ORDER:
            v = d[sec].values if sec in d else np.zeros(len(Y))
            ax.bar(Y, v, 3.3, bottom=bottom, color=col, edgecolor="white", lw=.3, label=sec)
            bottom += v
        for x, t in zip(Y, bottom):
            ax.text(x, t + 25, f"{t:.0f}", ha="center", fontsize=7.5)
        name = rlab + (f" ({curve[s]})" if s in curve else "")
        ax.set_title(f"{name}, {clab}", fontsize=9.5)
        ax.set_xticks(Y); ax.grid(alpha=.3, axis="y")
        if j == 0: ax.set_ylabel("MtCO2/yr (carbon content)")
h, l = axes[0, 0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=4, fontsize=8, frameon=False)
fig.suptitle("Fossil fuel use by sector" + (", with LULUCF correction" if lu == "1" else ", without LULUCF correction"), fontsize=12)
fig.tight_layout(rect=(0, .09, 1, .97))
fig.savefig(f"{out}/phaseout_by_sector{'_lulucf' if lu == '1' else ''}.png", dpi=170); plt.close(fig)
print("written")
