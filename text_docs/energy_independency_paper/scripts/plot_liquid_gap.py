"""
Main-text figure: the liquid-fuel gap (2026-12-01).

Supply of liquid hydrocarbons in Europe (stacked bars: fossil oil and the
synthetic and biogenic routes) and the liquid fuel that land transport needs
(lines: default fleet, and fast electrification of land transport), in the
scenarios a, b-fuel, b-fuel with fast land transport and c-fuel, all with the
LULUCF correction.

Inputs (data/): core_summary.csv, tr_summary.csv (fossil oil, oil_TWh),
fuel_production.csv, fuel_production_tr.csv (liquids), grid_transport.csv,
grid_transport_tr.csv (land-transport oil, lt_oil_TWh).
The panel with fast transport is drawn only when fuel_production_tr.csv exists.
Usage: python3 plot_liquid_gap.py data_dir out.png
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

Y = [2025, 2030, 2035, 2040, 2045, 2050]
ROUTES = [  # (label, products in fuel_production.csv, colour)
    ("first-generation biofuels", ["first-generation biofuels"], "#c2b280"),
    ("electrobiofuels", ["electrobiofuels"], "#2ca02c"),
    ("biomass to liquid", ["biomass to liquid"], CC["biomass"]),
    ("Fischer-Tropsch e-fuels", ["e-fuels (Fischer-Tropsch)"], "#1f77b4"),
    ("methanol (bio and e-)", ["biomethanol", "e-methanol"], "#9ecae1"),
]


def read(name):
    p = f"{src}/{name}"
    return pd.read_csv(p) if os.path.exists(p) else None


summ = pd.concat([d for d in (read("core_summary.csv"), read("tr_summary.csv"), read("imp_summary.csv")) if d is not None])
summ = summ.set_index(["run", "year"])
fp = pd.concat([d for d in (read("fuel_production.csv"), read("fuel_production_tr.csv"), read("fuel_production_imp.csv"))
                if d is not None])
fp = fp[fp.group == "liquids"]
gt = pd.concat([d for d in (read("grid_transport.csv"), read("grid_transport_tr.csv")) if d is not None])
gt = gt.set_index(["run", "year"])

panels = [("core_a1", "a: climate target only"), ("core_b1", "b-fuel"), ("imp_b1", "b-total"),
          ("tr_b1", "b-fuel, fast electrification\nof land transport")]
panels = [(r, t) for r, t in panels if (fp.run == r).any()]
# drop routes that are never used in the panels shown
ROUTES = [x for x in ROUTES if fp[fp.run.isin([r for r, _ in panels]) & fp["product"].isin(x[1])].TWh.sum() > 1]

fig, axes = plt.subplots(1, len(panels), figsize=(3.3 * len(panels), 5.6), sharey=True)
for ax, (r, title) in zip(np.atleast_1d(axes), panels):
    bottom = np.array([summ.loc[(r, y), "oil_TWh"] for y in Y], dtype=float)
    ax.bar(Y, bottom, 3.6, color=CC["oil"], edgecolor="white", lw=.4)
    for lab, prods, col in ROUTES:
        v = np.array([fp[(fp.run == r) & (fp.year == y) & fp["product"].isin(prods)].TWh.sum() for y in Y])
        ax.bar(Y, v, 3.6, bottom=bottom, color=col, edgecolor="white", lw=.4)
        bottom += v
    sc = r.split("_")[1]
    ax.plot(Y, [gt.loc[(f"core_{sc}", y), "lt_oil_TWh"] for y in Y], color="black", lw=1.8, marker="o", ms=3.5)
    if (f"tr_{sc}", 2025) in gt.index:
        ax.plot(Y, [gt.loc[(f"tr_{sc}", y), "lt_oil_TWh"] for y in Y], color="black", ls="--", lw=1.6, marker="o",
                ms=3.5, mfc="white")
    ax.set_title(title, fontsize=10.5)
    ax.set_xticks(Y); ax.set_xticklabels(Y, fontsize=8.5); ax.grid(alpha=.3, axis="y")
    ax.axvspan(2032.5, 2047.5, color="grey", alpha=.07, lw=0)
np.atleast_1d(axes)[0].set_ylabel("Liquid hydrocarbons, TWh/yr")
handles = [Patch(color=CC["oil"], label="fossil oil")] + [Patch(color=c, label=l) for l, _, c in ROUTES]
handles += [Line2D([], [], color="black", lw=1.8, marker="o", ms=3.5, label="land-transport liquid demand, default fleet"),
            Line2D([], [], color="black", ls="--", lw=1.6, marker="o", ms=3.5, mfc="white",
                   label="land-transport liquid demand, fast electrification")]
fig.legend(handles=handles, loc="lower center", ncol=4, fontsize=8.5, frameon=False, bbox_to_anchor=(.5, .01))
fig.suptitle("Supply of liquid fuels and the demand of land transport, reference path with LULUCF correction "
             "(shaded: 2035-2045)", fontsize=11)
fig.subplots_adjust(bottom=.2, top=.85, left=.07, right=.99, wspace=.08)
fig.savefig(outfile, dpi=170); plt.close(fig)
print("written", [r for r, _ in panels])
