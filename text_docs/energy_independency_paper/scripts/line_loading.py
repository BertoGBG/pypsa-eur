"""
Loading of every power line in every time step (2026-12-02), for the distribution plot of grid use.
Loading = |flow| / usable capacity: AC lines s_max_pu * s_nom_opt (s_max_pu = 0.7, the N-1
approximation of PyPSA-Eur), DC links p_max_pu * p_nom_opt (forward) or -p_min_pu * p_nom_opt
(backward). Weight = capacity x length x snapshot weight (MW km h), so long and large corridors count
more than short small lines.

Usage (cluster, pypsa-eur root):
  pixi run python text_docs/energy_independency_paper/scripts/line_loading.py out.csv results/main_a1 ...
Output columns: run, year, type, branch, snapshot, loading, weight.
"""
import os
import sys

import numpy as np
import pandas as pd
import pypsa

out, runs = sys.argv[1], sys.argv[2:]
rows = []
for r in runs:
    run = r.rstrip("/").split("/")[-1]
    for y in [2030, 2035, 2040, 2045, 2050]:
        f = f"{r}/networks/solved_{y}.nc"
        if not os.path.exists(f):
            continue
        n = pypsa.Network(f)
        w = n.snapshot_weightings.generators
        L = n.lines
        lim = n.get_switchable_as_dense("Line", "s_max_pu").mul(L.s_nom_opt, axis=1)
        fl = n.lines_t.p0[L.index]
        parts = [("AC", fl.abs() / lim.replace(0, np.nan), L.s_nom_opt * L.length)]
        D = n.links[n.links.carrier == "DC"]
        if len(D):
            fl = n.links_t.p0[D.index]
            pmax = n.get_switchable_as_dense("Link", "p_max_pu")[D.index].mul(D.p_nom_opt, axis=1)
            pmin = n.get_switchable_as_dense("Link", "p_min_pu")[D.index].mul(D.p_nom_opt, axis=1)
            lim = pmax.where(fl >= 0, -pmin)
            parts.append(("DC", fl.abs() / lim.replace(0, np.nan), D.p_nom_opt * D.length))
        for kind, load, capkm in parts:
            df = load.stack().rename("loading").reset_index()
            df.columns = ["snapshot", "branch", "loading"]
            df["weight"] = df.branch.map(capkm).values * df.snapshot.map(w).values
            df["run"], df["year"], df["type"] = run, y, kind
            rows.append(df.dropna())
        print(run, y, flush=True)
pd.concat(rows)[["run", "year", "type", "branch", "snapshot", "loading", "weight"]].to_csv(out, index=False)
print("wrote", out)
