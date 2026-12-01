"""
Capacity (GW) and transmission volume (TWkm = capacity x length) of the networks of the solved
runs (2026-12-01): AC lines, DC links, existing and new gas pipelines, H2 pipelines (new and
retrofitted), CO2 pipelines. Reversed duplicates of lossy bidirectional links are excluded.

Usage (cluster, pypsa-eur root):
  pixi run python text_docs/energy_independency_paper/scripts/network_volumes.py out.csv results/main_a1 ...
"""
import os
import sys

import pandas as pd
import pypsa

out, runs = sys.argv[1], sys.argv[2:]
YEARS = [2025, 2030, 2035, 2040, 2045, 2050]
GROUPS = {"DC": ["DC"], "gas pipeline (existing)": ["gas pipeline"], "gas pipeline (new)": ["gas pipeline new"],
          "H2 pipeline (new)": ["H2 pipeline"], "H2 pipeline (retrofitted)": ["H2 pipeline retrofitted"],
          "CO2 pipeline": ["CO2 pipeline"]}
rows = []
for r in runs:
    run = r.rstrip("/").split("/")[-1]
    for y in YEARS:
        f = f"{r}/networks/solved_{y}.nc"
        if not os.path.exists(f):
            continue
        n = pypsa.Network(f)
        L = n.lines
        rows.append({"run": run, "year": y, "network": "AC lines", "GW": L.s_nom_opt.sum() / 1e3,
                     "TWkm": (L.s_nom_opt * L.length).sum() / 1e6,
                     "GW_2025_base": L.s_nom.sum() / 1e3})
        links = n.links
        if "reversed" in links.columns:
            links = links[~links.reversed.fillna(False).astype(bool)]
        for grp, cars in GROUPS.items():
            x = links[links.carrier.isin(cars)]
            rows.append({"run": run, "year": y, "network": grp, "GW": x.p_nom_opt.sum() / 1e3,
                         "TWkm": (x.p_nom_opt * x.length).sum() / 1e6})
        print(run, y, flush=True)
        pd.DataFrame(rows).to_csv(out, index=False)
print("wrote", out)
