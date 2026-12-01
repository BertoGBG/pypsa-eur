"""
Shadow prices (duals) of the fuel limits, 2026-11-27.

Rows: oil, gas, hard coal, lignite limits (security limits on carbon content,
duals in EUR/tCO2, shown in EUR/MWh of fuel = dual x CO2 intensity, with the
EUR/tCO2 scale on the right axis), and solid biomass: scarcity of the
domestic potential (demand-weighted price minus cost 17.3 EUR/MWh, includes
some transport cost) and the import limit (price of imported solid biomass
minus its cost 54 EUR/MWh).
Columns: scenarios a, b, c. Lines: reference / 1.9 C path, without / with the
LULUCF correction.

Usage: python3 plot_fuel_limit_duals.py core_results_dir out_dir
"""
import sys

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D

src, out = sys.argv[1], sys.argv[2]
summ = pd.concat([pd.read_csv(f"{src}/core_summary.csv"), pd.read_csv(f"{src}/c19_summary.csv")]).set_index(["run", "year"])
Y = [2025, 2030, 2035, 2040, 2045, 2050]
SC = [("a", "a: climate target only"), ("b", "b: imports end with the climate target"), ("c", "c: early independence")]
VAR = [("core", "0", "1.7 °C, no LULUCF corr.", "black", "-"), ("core", "1", "1.7 °C, LULUCF corr.", "black", "--"),
       ("c19", "0", "1.9 °C, no LULUCF corr.", "tab:red", "-"), ("c19", "1", "1.9 °C, LULUCF corr.", "tab:red", "--")]
EF = {"oil": 0.2571, "gas": 0.198, "coal": 0.3361, "lignite": 0.4069}
ROWS = [("oil", "Oil limit"), ("gas", "Gas limit"), ("coal", "Hard coal limit"), ("lignite", "Lignite limit"),
        ("bio", "Solid biomass")]


def wp(run):
    w = pd.read_csv(f"{src}/official/{run}/weighted_prices.csv", index_col=0)
    w.columns = w.columns.astype(int)
    return w


fig, axes = plt.subplots(len(ROWS), 3, figsize=(13, 14), sharex=True, sharey="row")
for i, (key, rlab) in enumerate(ROWS):
    for j, (s, slab) in enumerate(SC):
        ax = axes[i, j]
        for pre, lu, vlab, col, ls in VAR:
            r = f"{pre}_{s}{lu}"
            if key == "bio":
                w = wp(r)
                dom = (w.loc["solid biomass"].reindex(Y) - 17.3).clip(lower=0) if "solid biomass" in w.index else None
                imp = (w.loc["solid biomass import"].reindex(Y) - 54.0).clip(lower=0) if "solid biomass import" in w.index else None
                if dom is not None:
                    ax.plot(Y, dom.values, color=col, ls=ls, lw=1.4, marker="h", ms=4, mfc="white" if lu == "1" else col)
                if imp is not None and (imp.fillna(0) > 0.5).any():
                    ax.plot(Y, imp.values, color=col, ls=ls, lw=1.0, marker="v", ms=5, alpha=.6,
                            mfc="white" if lu == "1" else col)
            else:
                mu = summ.loc[r][f"mu_{key}"].reindex(Y)
                if mu.isna().all():
                    continue
                v = mu.abs().fillna(0) * EF[key]
                ax.plot(Y, v.values, color=col, ls=ls, lw=1.4, marker="o", ms=3.5, mfc="white" if lu == "1" else col)
        if key != "bio" and s == "a":
            ax.text(0.5, 0.5, "no security limits", transform=ax.transAxes, ha="center", va="center",
                    fontsize=9, color="gray")
        ax.set_xticks(Y); ax.grid(alpha=.3)
        if i == 0: ax.set_title(slab, fontsize=10)
        if j == 0: ax.set_ylabel(f"{rlab}\nEUR/MWh", fontsize=9)
        if j == 2 and key != "bio":
            sec = ax.secondary_yaxis("right", functions=(lambda x, e=EF[key]: x / e, lambda x, e=EF[key]: x * e))
            sec.set_ylabel("EUR/tCO$_2$", fontsize=8)
handles = [Line2D([], [], color=c, ls=ls, marker="o", ms=4, mfc="white" if lu == "1" else c, label=l) for _, lu, l, c, ls in VAR]
handles += [Line2D([], [], color="gray", marker="h", ls="-", label="solid biomass: scarcity of the domestic potential"),
            Line2D([], [], color="gray", marker="v", ls="-", alpha=.6, label="solid biomass: import limit")]
fig.legend(handles=handles, loc="lower center", ncol=3, fontsize=8.5, frameon=False)
fig.suptitle("Shadow prices of the limits on fossil fuels and solid biomass, per MWh of fuel", fontsize=12)
fig.tight_layout(rect=(0, .05, 1, .97))
fig.savefig(f"{out}/fuel_limit_duals.png", dpi=170); plt.close(fig)
print("written")
