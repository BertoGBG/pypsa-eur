"""
Supply of each final demand by technology (2026-11-30), for the revised
Supplemental figure on sectors (replaces the input-based view, in which
solar and wind did not appear and transport and heat fell with efficiency).

For each bus carrier group, the positive terms of
n.statistics.energy_balance(bus_carrier=..., groupby="carrier") are the
supply by technology (TWh/yr); transmission, storage charging/discharging and
distribution are excluded. Land transport is given in vehicle-km from the
loads of each drive and the PyPSA-Eur efficiencies (100 km per MWh: EV 53.19,
ICE 16.07), so its total is constant over time.

Run on the cluster:
  pixi run python text_docs/energy_independency_paper/scripts/sector_supply.py out.csv results/core_a1 results/core_b1 ...
Years: 2030, 2040, 2050.
"""
import sys

import pandas as pd
import pypsa

out = sys.argv[1]
runs = sys.argv[2:]
GROUPS = {
    "Electricity": ["AC"],
    "Heat (buildings and district heating)": ["rural heat", "urban central heat", "urban decentral heat"],
    "Industrial process heat": ["heat100-200 industry", "heat200-500 industry", "heat500+ industry"],
    "Hydrogen": ["H2"],
    "Liquid fuels": ["oil"],
    "Methane": ["gas"],
}
SKIP = ("AC", "DC", "H2 pipeline", "gas pipeline", "gas pipeline new", "electricity distribution grid",
        "battery discharger", "battery charger", "home battery discharger", "home battery charger",
        "Pumped Hydro Storage", "H2 Store", "water tanks", "water pits", "V2G", "BEV charger",
        "CO2 pipeline", "solid biomass transport")
EFF = {"land transport EV": 53.19, "land transport oil": 16.07, "land transport fuel cell": 30.003}
rows = []
for r in runs:
    run = r.rstrip("/").split("/")[-1]
    for y in [2030, 2040, 2050]:
        n = pypsa.Network(f"{r}/networks/solved_{y}.nc")
        for grp, bcs in GROUPS.items():
            bcs = [b for b in bcs if b in n.buses.carrier.unique()]
            if not bcs:
                continue
            eb = n.statistics.energy_balance(bus_carrier=bcs, groupby="carrier")
            eb = eb.groupby(level="carrier").sum() / 1e6
            for car, v in eb.items():
                if v <= 0.05 or any(car == s or car.endswith(s) for s in SKIP):
                    continue
                rows.append({"run": run, "year": y, "group": grp, "carrier": car, "value": v, "unit": "TWh"})
        w = n.snapshot_weightings.generators
        pset = n.get_switchable_as_dense("Load", "p_set")
        for car, eff in EFF.items():
            L = n.loads.index[n.loads.carrier == car]
            if len(L):
                mwh = float(pset[L].mul(w, axis=0).sum().sum())
                rows.append({"run": run, "year": y, "group": "Land transport", "carrier": car.replace("land transport ", ""),
                             "value": mwh * eff * 100 / 1e9, "unit": "billion vkm"})
        print(run, y, flush=True)
pd.DataFrame(rows).to_csv(out, index=False)
print("wrote", out)
