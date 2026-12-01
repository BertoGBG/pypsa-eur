"""
Supplemental figure: supply of each final demand by technology (2026-11-30),
reference path with the LULUCF correction, scenarios a, b-fuel, c-fuel in
2030, 2040 and 2050 (from sector_supply.csv). Technologies are grouped;
fossil carriers use the paper colours (paper_style), others PyPSA-Eur
tech_colors. Storage discharge is excluded.

Usage: python3 plot_sector_supply.py sector_supply.csv out.png [prefix]
"""
import os
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml
from matplotlib.patches import Patch

csv, outfile = sys.argv[1], sys.argv[2]
pre = sys.argv[3] if len(sys.argv) > 3 else "core"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from paper_style import CARRIER_COLORS as CC

TC = yaml.safe_load(open(os.path.join(HERE, "..", "..", "..", "config", "plotting.default.yaml")))["plotting"]["tech_colors"]
d = pd.read_csv(csv)
d = d[~d.carrier.str.contains("discharger")]

CAT = {  # group -> list of (category, matcher, colour)
    "Electricity": [("solar", lambda c: c.lower().startswith("solar"), TC["solar"]),
                    ("wind", lambda c: "Wind" in c, TC["onwind"]),
                    ("hydro", lambda c: c in ("Reservoir & Dam", "Run of River"), TC["hydro"]),
                    ("nuclear", lambda c: c == "nuclear", TC["nuclear"]),
                    ("gas", lambda c: "Gas" in c or "gas" in c, CC["gas"]),
                    ("coal and lignite", lambda c: c in ("coal", "lignite"), CC["coal"]),
                    ("biomass", lambda c: "biomass" in c, CC["biomass"]),
                    ("hydrogen", lambda c: c.startswith("H2"), TC["H2"]),
                    ("other", lambda c: True, "#cccccc")],
    "Heat (buildings and district heating)": [
        ("heat pumps", lambda c: "heat pump" in c, TC.get("air heat pump", "#2fb537")),
        ("resistive heaters", lambda c: "resistive" in c, TC.get("resistive heater", "#d8f9b8")),
        ("gas boilers and CHP", lambda c: "gas" in c, CC["gas"]),
        ("biomass boilers and CHP", lambda c: "biomass" in c, CC["biomass"]),
        ("oil boilers", lambda c: "oil" in c, CC["oil"]),
        ("waste heat of fuel production", lambda c: True, "#b6b6e0")],
    "Industrial process heat": [
        ("heat pumps", lambda c: "heat pump" in c, TC.get("air heat pump", "#2fb537")),
        ("solid biomass", lambda c: "biomass" in c, CC["biomass"]),
        ("methane", lambda c: "gas" in c, CC["gas"]),
        ("hydrogen", lambda c: "hydrogen" in c, TC["H2"]),
        ("other", lambda c: True, "#cccccc")],
    "Hydrogen": [("electrolysis", lambda c: "Electrolysis" in c, TC.get("H2 Electrolysis", "#ff29d9")),
                 ("steam methane reforming", lambda c: c.startswith("SMR"), CC["gas"]),
                 ("other", lambda c: True, "#cccccc")],
    "Liquid fuels": [("fossil oil", lambda c: c == "oil refining", CC["oil"]),
                     ("Fischer-Tropsch (e-fuels)", lambda c: c == "Fischer-Tropsch", TC.get("Fischer-Tropsch", "#25c49a")),
                     ("electrobiofuels", lambda c: c == "electrobiofuels", "#9ad0a8"),
                     ("biomass to liquid", lambda c: c == "biomass to liquid", CC["biomass"]),
                     ("first-generation biofuels", lambda c: "bioliquids" in c, "#c7b37a"),
                     ("other", lambda c: True, "#cccccc")],
    "Methane": [("fossil gas", lambda c: c == "gas", CC["gas"]),
                ("biomethane", lambda c: "biogas" in c, TC.get("biogas", "#e3d37d")),
                ("other", lambda c: True, "#cccccc")],
    "Land transport": [("electric vehicles", lambda c: c == "EV", TC.get("land transport EV", "#baf238")),
                       ("combustion vehicles", lambda c: c == "oil", CC["oil"]),
                       ("fuel cell vehicles", lambda c: True, TC["H2"])],
}
UNIT = {"Land transport": "billion vehicle-km"}
SC = [("a", "a"), ("b", "b-fuel"), ("c", "c-fuel")]
Y = [2030, 2040, 2050]

fig, axes = plt.subplots(4, 2, figsize=(13, 15))
for ax, (grp, cats) in zip(axes.flat, CAT.items()):
    g = d[d.group == grp].copy()
    g["cat"] = g.carrier.map(lambda c: next(name for name, f, _ in cats if f(c)))
    xs, labels = [], []
    for k, y in enumerate(Y):
        for j, (s, slab) in enumerate(SC):
            x = k * 3.6 + j
            xs.append(x); labels.append(slab)
            sub = g[(g.run == f"{pre}_{s}1") & (g.year == y)].groupby("cat").value.sum()
            bottom = 0.0
            for name, _, col in cats:
                v = float(sub.get(name, 0.0))
                if v > 0:
                    ax.bar(x, v, 0.85, bottom=bottom, color=col, edgecolor="white", lw=.3)
                    bottom += v
        ax.text(k * 3.6 + 1, -0.13, str(y), transform=ax.get_xaxis_transform(), ha="center", fontsize=9)
    ax.set_xticks(xs); ax.set_xticklabels(labels, fontsize=7.5)
    ax.set_title(grp, fontsize=10); ax.set_ylabel(UNIT.get(grp, "TWh/yr")); ax.grid(alpha=.3, axis="y")
    present = [n for n, _, _ in cats if n in set(g.cat)]
    ax.legend(handles=[Patch(color=c, label=n) for n, _, c in cats if n in present], fontsize=7, loc="upper left",
              bbox_to_anchor=(1.0, 1.0), frameon=False)
axes.flat[-1].axis("off")
fig.suptitle("Supply of each final demand, reference path with LULUCF correction", fontsize=12)
fig.tight_layout(rect=(0, 0, 1, .97), h_pad=2.5)
fig.savefig(outfile, dpi=160); plt.close(fig)
print("written")
