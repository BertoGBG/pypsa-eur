"""
Figure: energy and emission cost of ammonia, steel and cement (2026-11-30),
from industry_energy_cost.csv. Rows: products; columns: scenarios a, b, c
with the LULUCF correction. Stacked bars: base runs (core_*1) by stream;
black diamonds: total of the fast land-transport runs (tr_*1).
Colours: PyPSA-Eur tech_colors where available.

Usage: python3 plot_industry_energy_cost.py industry_energy_cost.csv out_dir
"""
import os
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

csv, out = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
TC = yaml.safe_load(open(os.path.join(HERE, "..", "..", "..", "config", "plotting.default.yaml")))["plotting"]["tech_colors"]
d = pd.read_csv(csv)
d = d[(d.category != "internal") & ~d.category.str.startswith("memo")]
Y = [2025, 2030, 2035, 2040, 2045, 2050]
CATS = [("electricity", TC["electricity"]), ("hydrogen", TC["H2"]), ("methane", TC["gas"]),
        ("coal", TC["coal"]), ("solid biomass", TC["solid biomass"]), ("oil", TC["oil"]),
        ("methanol", TC["methanol"]), ("heat", TC.get("urban central heat", "#b22222")),
        ("CO2 emitted (CO2 price)", "#4d4d4d"), ("CO2 captured (disposal)", TC.get("co2 stored", "#f29dae")),
        ("variable operating cost", "#cfcfcf"), ("plant capital cost", "#8c564b")]
PROD = [("ammonia", "Ammonia", "EUR/t NH$_3$"), ("steel", "Steel", "EUR/t steel"), ("cement", "Cement", "EUR/t cement")]
SC = [("a", "a: climate target only"), ("b", "b: imports end with the climate target"), ("c", "c: early independence")]

fig, axes = plt.subplots(3, 3, figsize=(14, 11.5), sharex=True, sharey="row")
for i, (prod, plab, unit) in enumerate(PROD):
    for j, (s, slab) in enumerate(SC):
        ax = axes[i, j]
        base = d[(d["run"] == f"core_{s}1") & (d["product"] == prod)].pivot_table(index="year", columns="category", values="EUR_per_unit", aggfunc="sum").reindex(Y)
        tr = d[(d["run"] == f"tr_{s}1") & (d["product"] == prod)].groupby("year").EUR_per_unit.sum().reindex(Y)
        pos = np.zeros(len(Y)); neg = np.zeros(len(Y))
        for cat, col in CATS:
            if cat not in base:
                continue
            v = base[cat].fillna(0).values
            ax.bar(Y, np.where(v > 0, v, 0), 3.4, bottom=pos, color=col, edgecolor="white", lw=.3)
            ax.bar(Y, np.where(v < 0, v, 0), 3.4, bottom=neg, color=col, edgecolor="white", lw=.3)
            pos += np.where(v > 0, v, 0); neg += np.where(v < 0, v, 0)
        total = base.fillna(0).sum(axis=1).values
        ax.plot(Y, total, ls="", marker="_", ms=16, mew=2.2, color="black")
        ax.plot(Y, tr.values, ls="", marker="D", ms=5, color="black", mfc="white", mew=1.3)
        for x, t in zip(Y, total):
            ax.text(x, max(pos.max(), t) * 1.02 if False else t, "", fontsize=6)
        ax.axhline(0, color="black", lw=.6); ax.grid(alpha=.3, axis="y"); ax.set_xticks(Y)
        if i == 0: ax.set_title(slab, fontsize=10)
        if j == 0: ax.set_ylabel(f"{plab}\n{unit}", fontsize=9)
handles = [Patch(color=c, label=("CO2 captured (disposal or sale)" if l == "CO2 captured (disposal)" else l)) for l, c in CATS if (d.category == l).any()]
handles += [Line2D([], [], ls="", marker="_", ms=16, mew=2.2, color="black", label="total, base"),
            Line2D([], [], ls="", marker="D", ms=5, color="black", mfc="white", label="total, fast land transport")]
fig.legend(handles=handles, loc="lower center", ncol=5, fontsize=8.5, frameon=False)
fig.suptitle("Levelised production cost of industrial products (energy, emissions, operating and plant capital cost), reference path with LULUCF correction",
             fontsize=11.5)
fig.tight_layout(rect=(0, .07, 1, .97))
fig.savefig(f"{out}/industry_energy_cost.png", dpi=170); plt.close(fig)
print("written")
