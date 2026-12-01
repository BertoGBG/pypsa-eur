"""
Captured CO2 by origin and by use, and CO2 removal by type (2026-12-01), for the figure on CO2
removal and storage.

For every bus with carrier "co2 stored" (captured CO2), each link port connected to it either
injects CO2 (capture) or withdraws it (use). Injections are grouped by origin:
  air       DAC
  biomass   carriers containing "biomass", "biogas", "bioliquid" or "biochar"
  process   cement emission CC, process emissions CC
  fossil    all other capture (gas, SMR and steel CC; the methane may include biomethane)
Withdrawals are grouped by use: geological storage ("co2 sequestered"), synthetic fuels and
chemicals (Fischer-Tropsch, methanolisation, Sabatier and other), and transport between nodes is
left out (CO2 pipelines connect two "co2 stored" buses). Removals not via captured CO2: the stores
of afforestation, perennials, biochar and rock weathering (net inflow over the year).
All in MtCO2/yr (snapshot-weighted).

Usage (cluster, pypsa-eur root):
  pixi run python text_docs/energy_independency_paper/scripts/co2_flows.py out.csv results/main_a1 ...
"""
import os
import sys

import pandas as pd
import pypsa

out, runs = sys.argv[1], sys.argv[2:]
YEARS = [2025, 2030, 2035, 2040, 2045, 2050]


def origin(c):
    k = c.lower()
    if k == "dac":
        return "air (DAC)"
    if any(s in k for s in ("biomass", "biogas", "bioliquid", "biochar")):
        return "biomass"
    if k in ("cement emission cc", "process emissions cc"):
        return "process"
    return "fossil"


def use(c):
    k = c.lower()
    if k == "co2 sequestered":
        return "geological storage"
    return "synthetic fuels and chemicals"


rows = []
for r in runs:
    run = r.rstrip("/").split("/")[-1]
    for y in YEARS:
        f = f"{r}/networks/solved_{y}.nc"
        if not os.path.exists(f):
            continue
        n = pypsa.Network(f)
        w = n.snapshot_weightings.generators
        bc = n.buses.carrier
        L = n.links
        acc = {}
        for k in range(0, 6):
            col, pk = f"bus{k}", f"p{k}"
            if col not in L.columns or pk not in n.links_t:
                continue
            idx = L.index[L[col].map(bc) == "co2 stored"].intersection(n.links_t[pk].columns)
            for l in idx:
                c = L.at[l, "carrier"]
                if c == "CO2 pipeline":
                    continue
                flow = -(n.links_t[pk][l] * w).sum() / 1e6  # >0: injected into captured CO2
                key = ("capture", origin(c), c) if flow > 0 else ("use", use(c), c)
                acc[key] = acc.get(key, 0.0) + abs(flow)
        for c in ("co2 afforestation", "co2 perennials", "co2 biochar", "co2 rock weathering"):
            st = n.stores.index[n.stores.carrier == c]
            if len(st):
                e = n.stores_t.e[st].sum(axis=1)
                acc[("removal", c.replace("co2 ", ""), c)] = float(e.iloc[-1] - e.iloc[0]) / 1e6 if len(e) else 0.0
        for (kind, group, carrier), v in acc.items():
            rows.append({"run": run, "year": y, "kind": kind, "group": group, "carrier": carrier, "MtCO2": v})
        print(run, y, flush=True)
        pd.DataFrame(rows).to_csv(out, index=False)
print("wrote", out)
