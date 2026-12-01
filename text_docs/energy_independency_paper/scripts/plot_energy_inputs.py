"""
Figures from energy_inputs.csv (energy_inputs_by_sector.py), 2026-11-27.

  fuels_by_sector[_lulucf].png  fossil fuels and biomass by sector (TWh), rows a/b/c,
                                columns reference path / 1.9 C path
  inputs_by_sector[_lulucf].png energy inputs per sector by carrier, 2035 and 2050,
                                for a/b/c on both paths

Usage: python3 plot_energy_inputs.py energy_inputs.csv out_dir [lulucf]
Colours: PyPSA-Eur tech_colors (config/plotting.default.yaml) where available.
"""
import os
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml

csv, out = sys.argv[1], sys.argv[2]
lu = "1" if len(sys.argv) > 3 and sys.argv[3] == "lulucf" else "0"
SUF = "_lulucf" if lu == "1" else ""
HERE = os.path.dirname(os.path.abspath(__file__))
TC = yaml.safe_load(open(os.path.join(HERE, "..", "..", "..", "config", "plotting.default.yaml")))["plotting"]["tech_colors"]
df = pd.read_csv(csv)
df = df[df.run.str.endswith(lu)]
Y = [2025, 2030, 2035, 2040, 2045, 2050]
ROWS = [("a", "a: climate target only"), ("b", "b: imports end with the climate target"), ("c", "c: early independence")]
COLS = [("core", "reference path (about 1.7 °C)", {"b": "B", "c": "D1"}), ("c19", "1.9 °C path", {"b": "C", "c": "D2"})]

# ---------------- figure 1: fossil fuels and biomass by sector
TRANSPORT = {"Land transport", "Aviation", "Shipping", "Agriculture"}


def group(row):
    i, s = row.input, row.sector
    if i == "fossil oil":
        return "Oil: transport" if s in TRANSPORT else "Oil: industry (chemicals)" if s == "Industry" else "Oil: other"
    if i == "fossil gas":
        return {"Power and CHP": "Gas: power and CHP", "Buildings and district heat": "Gas: buildings and district heat",
                "Industry": "Gas: industry", "Shipping": "Gas: shipping (LNG)",
                "Fuel and hydrogen production": "Gas: hydrogen and fuels"}.get(s, "Gas: other")
    if i in ("coal", "lignite"):
        return "Coal and lignite: power" if s == "Power and CHP" else "Coal: industry and steel"
    if i in ("solid biomass", "biogas"):
        return {"Power and CHP": "Biomass: power and CHP", "Buildings and district heat": "Biomass: buildings and district heat",
                "Industry": "Biomass: industry", "Fuel and hydrogen production": "Biomass: fuel production",
                "Carbon dioxide removal": "Biomass: CO2 removal"}.get(s, "Biomass: other")
    return None


ORDER1 = [
    ("Oil: transport", "#8f8f8f"), ("Oil: industry (chemicals)", "#5f6b78"), ("Oil: other", "#d6d6d6"),
    ("Gas: power and CHP", "#e05b09"), ("Gas: buildings and district heat", "#f28b4c"), ("Gas: industry", "#a84306"),
    ("Gas: shipping (LNG)", "#f7b88f"), ("Gas: hydrogen and fuels", "#fbdcc6"), ("Gas: other", "#fdeee3"),
    ("Coal: industry and steel", "#2b2b2b"), ("Coal and lignite: power", TC["lignite"]),
    ("Biomass: power and CHP", "#6f6320"), ("Biomass: buildings and district heat", TC["solid biomass"]),
    ("Biomass: industry", "#998622"), ("Biomass: fuel production", "#d5ca8d"), ("Biomass: CO2 removal", "#e8e0b5"),
    ("Biomass: other", "#f2eed8"),
]
f1 = df.copy()
f1["group"] = f1.apply(group, axis=1)
f1 = f1.dropna(subset=["group"])
fig, axes = plt.subplots(3, 2, figsize=(13, 11.5), sharex=True, sharey=True)
for j, (pre, clab, curve) in enumerate(COLS):
    for i, (s, rlab) in enumerate(ROWS):
        ax = axes[i, j]
        d = f1[f1.run == f"{pre}_{s}{lu}"].groupby(["year", "group"]).TWh.sum().unstack(fill_value=0).reindex(Y, fill_value=0)
        bottom = np.zeros(len(Y))
        for g, col in ORDER1:
            v = d[g].values if g in d else np.zeros(len(Y))
            ax.bar(Y, v, 3.3, bottom=bottom, color=col, edgecolor="white", lw=.3, label=g)
            bottom += v
        for x, t in zip(Y, bottom):
            ax.text(x, t + 80, f"{t:.0f}", ha="center", fontsize=7.5)
        ax.set_title(rlab + (f" ({curve[s]})" if s in curve else "") + f", {clab}", fontsize=9.5)
        ax.set_xticks(Y); ax.grid(alpha=.3, axis="y")
        if j == 0: ax.set_ylabel("TWh/yr")
h, l = axes[0, 0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=4, fontsize=8, frameon=False)
fig.suptitle("Fossil fuels and biomass by sector" + (", with LULUCF correction" if lu == "1" else ", without LULUCF correction"), fontsize=12)
fig.tight_layout(rect=(0, .1, 1, .97))
fig.savefig(f"{out}/fuels_by_sector{SUF}.png", dpi=170); plt.close(fig)

# ---------------- figure 2: energy inputs per sector by carrier
INP = [
    ("electricity", TC["electricity"]), ("hydrogen", TC["H2"]), ("fossil gas", TC["gas"]),
    ("biogas and synthetic methane", TC["Sabatier"]), ("biogas", TC["biogas"]), ("fossil oil", TC["oil"]),
    ("non-fossil liquids", TC["Fischer-Tropsch"]), ("methanol", TC["methanol"]), ("ammonia", TC["NH3"]),
    ("solid biomass", TC["solid biomass"]), ("coal", TC["coal"]), ("lignite", TC["lignite"]), ("uranium", TC["uranium"]),
]
SECTORS = [("Land transport", ["Land transport"]), ("Aviation and shipping", ["Aviation", "Shipping"]),
           ("Industry", ["Industry"]), ("Buildings and district heat", ["Buildings and district heat"]),
           ("Power and CHP", ["Power and CHP"]), ("Fuel and hydrogen production", ["Fuel and hydrogen production"])]
BARS = [(pre, s, yr) for yr in (2035, 2050) for pre in ("core", "c19") for s in ("a", "b", "c")]
fig, axes = plt.subplots(2, 3, figsize=(16, 9.5))
for ax, (title, secs) in zip(axes.flat, SECTORS):
    xs = np.arange(len(BARS)) + np.repeat([0, 0.6, 1.2, 1.8], 3)
    bottom = np.zeros(len(BARS))
    for inp, col in INP:
        v = np.array([df[(df.run == f"{pre}_{s}{lu}") & (df.year == yr) & df.sector.isin(secs) & (df.input == inp)].TWh.sum()
                      for pre, s, yr in BARS])
        ax.bar(xs, v, 0.85, bottom=bottom, color=col, edgecolor="#333333" if inp == "methanol" else "white",
               lw=.6 if inp == "methanol" else .3, label=inp)
        bottom += v
    ax.set_xticks(xs); ax.set_xticklabels([s for _, s, _ in BARS], fontsize=8)
    for k, lab in enumerate(["2035\n1.7 °C", "2035\n1.9 °C", "2050\n1.7 °C", "2050\n1.9 °C"]):
        ax.text(xs[3 * k + 1], -0.16, lab, transform=ax.get_xaxis_transform(), ha="center", fontsize=8)
    ax.set_title(title, fontsize=10); ax.set_ylabel("TWh/yr"); ax.grid(alpha=.3, axis="y"); ax.margins(y=0.08)
h, l = axes[0, 0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=7, fontsize=8, frameon=False)
fig.suptitle("Energy inputs per sector, scenarios a, b, c on the reference (1.7 °C) and 1.9 °C paths" +
             (", with LULUCF correction" if lu == "1" else ""), fontsize=12)
fig.tight_layout(rect=(0, .07, 1, .96), h_pad=3)
fig.savefig(f"{out}/inputs_by_sector{SUF}.png", dpi=170); plt.close(fig)
print("written")
