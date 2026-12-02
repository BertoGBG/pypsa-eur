"""
Supplemental figure (version 2, 2026-12-02): price of one MWh of fossil fuel burned without capture in
the three main scenarios, split into
  cost of supply   : the demand-weighted price of the fuel bus with unlimited imports in the same year
                     (no security limit; for hard coal shown only while it is used),
  security mark-up : the price of the fuel bus in the scenario minus the cost of supply (>= 0); it is the
                     effect of the per-fuel limit or of the total import cap at the margin,
  CO2 price        : the CO2 price times the carbon content of the fuel (gas 0.198, oil 0.257, hard coal
                     0.336 tCO2/MWh); the like-for-like constraint does not bind in these runs.
The fuel bus prices exclude the CO2 cost, which is paid where the fuel is burned.
Inputs: data/main/nodal_prices_main_carriers.csv, main_summary.csv.
Usage: python3 plot_fuel_markups.py data_dir out_dir
"""
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

src, out = sys.argv[1], sys.argv[2]
st = pd.read_csv(f"{src}/main/nodal_prices_main_carriers.csv").set_index(["run", "carrier", "year"])
summ = pd.read_csv(f"{src}/main/main_summary.csv").set_index(["run", "year"])
Y = [2025, 2030, 2035, 2040, 2045, 2050]
BASE = "main_a1"
SC = [("main_a1", "Unlimited imports"), ("main_bt1", "Energy security"), ("main_bf1", "Energy security per fuel")]
FUELS = [("gas", "Fossil gas", 0.198), ("oil", "Fossil oil", 0.2571), ("coal", "Hard coal", 0.3361)]
COL = {"supply": "#bdbdbd", "sec": "#e6550d", "co2": "#4d4d4d"}
INK, GRID = "#333333", "#e6e6e6"


def price(run, carrier, y):
    k = (run, carrier, y)
    if k not in st.index:
        return np.nan
    r = st.loc[k]
    if carrier == "coal" and r.consumption_TWh < 1:  # unused: shadow price not determined
        return np.nan
    return float(r["mean"])


rows = []
plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#777777", "text.color": INK, "axes.labelcolor": INK})
fig, axes = plt.subplots(len(FUELS), len(SC), figsize=(11.5, 9.5), sharex=True, sharey="row")
for i, (fuel, flab, ef) in enumerate(FUELS):
    for j, (run, slab) in enumerate(SC):
        ax = axes[i, j]
        for y in Y:
            sup = price(BASE, fuel, y)
            own = price(run, fuel, y)
            if np.isnan(own):
                continue
            if np.isnan(sup):
                sup = own
            sec = max(0.0, own - sup)
            co2 = max(0.0, float(summ.loc[(run, y)].co2_price)) * ef
            b = 0.0
            for key, v in (("supply", min(sup, own)), ("sec", sec), ("co2", co2)):
                ax.bar(y, v, 3.6, bottom=b, color=COL[key], edgecolor="white", lw=.4)
                b += v
            ax.text(y, b + 3, f"{b:.0f}", ha="center", va="bottom", fontsize=7.5)
            rows.append({"run": run, "fuel": fuel, "year": y, "supply": min(sup, own), "security": sec, "co2": co2, "total": b})
        if i == 0:
            ax.set_title(slab, fontsize=10.5, fontweight="bold")
        if j == 0:
            ax.set_ylabel(f"{flab}\nEUR/MWh", fontsize=9)
        ax.set_xticks(Y); ax.grid(axis="y", color=GRID, lw=.6); ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
fig.legend(handles=[Patch(color=COL["supply"], label="cost of supply (price with unlimited imports)"),
                    Patch(color=COL["sec"], label="security mark-up (per-fuel limit or total import cap)"),
                    Patch(color=COL["co2"], label="CO$_2$ price on the carbon content")],
           loc="lower center", ncol=3, fontsize=8.5, frameon=False)
fig.tight_layout(rect=(0, .045, 1, 1))
fig.savefig(f"{out}/fuel_markups.png", dpi=200); plt.close(fig)
pd.DataFrame(rows).round(1).to_csv(f"{src}/main/fuel_markups_main.csv", index=False)
print("wrote", f"{out}/fuel_markups.png")
print(pd.DataFrame(rows).set_index(["fuel", "run", "year"])[["supply", "security", "co2", "total"]].round(0).unstack("year")["total"].to_string())
