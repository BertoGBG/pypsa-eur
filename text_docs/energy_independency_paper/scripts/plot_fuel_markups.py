"""
Price of one MWh of each fuel, split into the market price and the mark-ups
set by each binding constraint (2026-11-27).

All constraints in the model are in tCO2 (CO2 limit, like-for-like, the
per-carrier security limits on carbon content), so their shadow prices
(EUR/tCO2) convert exactly to EUR/MWh with the CO2 intensity of each fuel.
Two uses per fuel:
  unabated   : the carbon reaches the atmosphere -> pays CO2 price and
               like-for-like price in full, plus the security limit
  90% capture: 90% of the carbon is stored -> only 10% pays the CO2 and
               like-for-like prices; the security limit counts the carbon
               content and applies in full. For solid biomass the stored
               biogenic carbon earns both prices (negative mark-up).
Solid biomass: the scarcity mark-up is its demand-weighted price minus its
cost (17.3 EUR/MWh); it includes some biomass transport cost.

Usage: python3 plot_fuel_markups.py core_results_dir out_dir [lulucf]
"""
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

src, out = sys.argv[1], sys.argv[2]
lu = "1" if len(sys.argv) > 3 and sys.argv[3] == "lulucf" else "0"
SUF = "_lulucf" if lu == "1" else ""
summ = pd.read_csv(f"{src}/core_summary.csv").set_index(["run", "year"])
# technology-data fuel prices (costs_{year}_processed.csv, column "fuel") and CO2 intensities
PRICE = {"gas": {2030: 28.4, 2040: 25.6, 2050: 22.8}, "oil": {2030: 43.6, 2040: 42.2, 2050: 40.9},
         "coal": {2030: 7.8, 2040: 7.2, 2050: 6.7}, "solid biomass": {2030: 17.3, 2040: 17.3, 2050: 17.3}}
EF = {"gas": 0.198, "oil": 0.2571, "coal": 0.3361, "solid biomass": 0.3667}
CAP = 0.9
YEARS = [2030, 2040, 2050]
SC = [("a", "a"), ("b", "b"), ("c", "c")]
FUELS = [("gas", "Fossil gas"), ("oil", "Fossil oil"), ("coal", "Hard coal"), ("solid biomass", "Solid biomass")]
COL = {"market": "#bdbdbd", "co2": "#4d4d4d", "lfl": "#9e9ac8", "sec": "#e6550d", "bio": "#8c6d31"}


def wp(run):
    w = pd.read_csv(f"{src}/official/{run}/weighted_prices.csv", index_col=0)
    w.columns = w.columns.astype(int)
    return w


fig, axes = plt.subplots(len(FUELS), len(YEARS), figsize=(12.5, 12), sharey="row")
for i, (fuel, flab) in enumerate(FUELS):
    for j, y in enumerate(YEARS):
        ax = axes[i, j]
        for k, (s, slab) in enumerate(SC):
            r = f"core_{s}{lu}"
            m = summ.loc[(r, y)]
            co2 = max(0, m.co2_price); lfl = max(0, -m.mu_like_for_like)
            w = wp(r)
            stored = w.at["co2 stored", y] if "co2 stored" in w.index else 0.0   # EUR/t, negative = disposal cost
            disposal = -stored
            base = PRICE[fuel][y]
            if fuel == "solid biomass":
                bio = max(0, w.at["solid biomass", y] - base) if "solid biomass" in w.index else 0.0
                parts = [("market", base), ("bio", bio)]
                cc = base + bio - CAP * EF[fuel] * (co2 + lfl) + CAP * EF[fuel] * disposal
            else:
                mu = m.get(f"mu_{fuel}", np.nan); sec = 0.0 if pd.isna(mu) else max(0, -mu)
                parts = [("market", base), ("co2", co2 * EF[fuel]), ("lfl", lfl * EF[fuel]), ("sec", sec * EF[fuel])]
                cc = base + sec * EF[fuel] + (1 - CAP) * EF[fuel] * (co2 + lfl) + CAP * EF[fuel] * disposal
            bottom = 0.0
            for key, v in parts:
                if v > 0:
                    ax.bar(k, v, 0.6, bottom=bottom, color=COL[key], edgecolor="white", lw=.4)
                    bottom += v
            ax.text(k, bottom + 2, f"{bottom:.0f}", ha="center", fontsize=7)
            ax.plot(k, cc, ls="", marker="D", ms=7, color="black", mfc="white", mew=1.4, zorder=5)
        ax.set_xticks(range(3)); ax.set_xticklabels([s for s, _ in SC]); ax.axhline(0, color="black", lw=.6)
        ax.grid(alpha=.3, axis="y")
        if i == 0: ax.set_title(str(y), fontsize=11)
        if j == 0: ax.set_ylabel(f"{flab}\nEUR/MWh", fontsize=9)
handles = [Patch(color=COL["market"], label="market price (technology-data)"),
           Patch(color=COL["co2"], label="CO$_2$ limit"), Patch(color=COL["lfl"], label="like-for-like"),
           Patch(color=COL["sec"], label="security limit of the fuel"),
           Patch(color=COL["bio"], label="scarcity of domestic solid biomass (incl. transport)"),
           Line2D([], [], ls="", marker="D", ms=7, color="black", mfc="white", mew=1.4,
                  label="total with 90% capture (incl. disposal of the captured CO$_2$, excl. capture plant)")]
fig.legend(handles=handles, loc="lower center", ncol=3, fontsize=8.5, frameon=False)
fig.suptitle("Price of one MWh of fuel: market price and mark-ups of the binding constraints, reference path"
             + (", with LULUCF correction" if lu == "1" else ""), fontsize=11.5)
fig.text(0.5, 0.065, "Bars: fuel burned without capture. Scenarios a: climate target only, b-fuel: imports end with the climate target, "
         "c-fuel: early independence.", ha="center", fontsize=8)
fig.tight_layout(rect=(0, .08, 1, .97))
fig.savefig(f"{out}/fuel_markups{SUF}.png", dpi=170); plt.close(fig)
print("written")
