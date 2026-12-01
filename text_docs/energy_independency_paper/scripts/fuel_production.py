"""
Production of synthetic and biogenic fuels by technology (2026-11-27).
Run on the cluster:

    pixi run python text_docs/energy_independency_paper/scripts/fuel_production.py "results/core_*" "results/c19_*" out.csv

Output (TWh/yr of fuel delivered to its bus) for the links that make liquid
fuels, methanol and methane from non-fossil sources.
"""
import glob
import re
import sys

import pandas as pd
import pypsa

out = sys.argv[-1]
patterns = sys.argv[1:-1]
GROUP = {  # link carrier (prefix) -> (group, product)
    "Fischer-Tropsch": ("liquids", "e-fuels (Fischer-Tropsch)"),
    "biomass to liquid": ("liquids", "biomass to liquid"),
    "electrobiofuels": ("liquids", "electrobiofuels"),
    "unsustainable bioliquids": ("liquids", "first-generation biofuels"),
    "methanolisation": ("liquids", "e-methanol"),
    "biomass-to-methanol": ("liquids", "biomethanol"),
    "biomass to methanol": ("liquids", "biomethanol"),
    "Sabatier": ("methane", "synthetic methane (Sabatier)"),
    "biogas to gas": ("methane", "biomethane"),
    "biomethanation": ("methane", "biomethanation"),
}
rows = []
files = sorted(f for p in patterns for f in glob.glob(f"{p}/networks/solved_*.nc"))
for f in files:
    run = f.split("/")[-3]
    year = int(re.search(r"solved_(\d{4})", f).group(1))
    n = pypsa.Network(f)
    w = n.snapshot_weightings.generators
    acc = {}
    keys = n.links.carrier.map(lambda c: next((k for k in GROUP if c.startswith(k)), None)).dropna()
    cols = keys.index.intersection(n.links_t.p1.columns)
    if len(cols):
        tot = (-n.links_t.p1[cols]).clip(lower=0).mul(w, axis=0).sum() / 1e6
        for key, v in tot.groupby(keys[cols]).sum().items():
            if v > 0:
                g, prod = GROUP[key]
                acc[(g, prod)] = acc.get((g, prod), 0.0) + float(v)
    for (g, prod), v in acc.items():
        rows.append({"run": run, "year": year, "group": g, "product": prod, "TWh": v})
    print(run, year, flush=True)
pd.DataFrame(rows).to_csv(out, index=False)
print("wrote", out)
