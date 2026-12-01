"""
Grid congestion of the solved networks (2026-12-01).

For every AC line and DC link, the loading is |flow| / limit, with limit = s_max_pu * s_nom_opt
for lines (s_max_pu = 0.7 approximates N-1 security in PyPSA-Eur) and p_max_pu * p_nom_opt for
DC links. Per run and year:
  congestion time: share of the year (hour-weighted) with loading >= 0.99 ("at limit") and
    >= 0.90 ("near limit"), averaged over branches with weights capacity x length;
  congested energy: energy transmitted (sum of |flow| x hours) while at the limit, TWh, and its
    share of all transmitted energy;
  congestion rent: sum over time of |flow| x |price(bus1) - price(bus0)| x hours, bn EUR.
With the 336-hour averaging of the runs, "at limit" means the two-week average flow is at the
limit, so hourly congestion is understated.

Usage (cluster, pypsa-eur root):
  pixi run python text_docs/energy_independency_paper/scripts/grid_congestion.py out_dir results/main_a1 ...
Writes out_dir/grid_congestion.csv (per run and year) and out_dir/grid_congestion_lines.csv (per branch).
"""
import os
import sys

import numpy as np
import pandas as pd
import pypsa

out_dir, runs = sys.argv[1], sys.argv[2:]
YEARS = [2030, 2035, 2040, 2045, 2050]
rows, line_rows = [], []
for r in runs:
    run = r.rstrip("/").split("/")[-1]
    for y in YEARS:
        f = f"{r}/networks/solved_{y}.nc"
        if not os.path.exists(f):
            continue
        n = pypsa.Network(f)
        w = n.snapshot_weightings.generators
        price = n.buses_t.marginal_price
        parts = []
        L = n.lines
        if len(L):
            smax = n.get_switchable_as_dense("Line", "s_max_pu")
            lim = smax.mul(L.s_nom_opt, axis=1)
            parts.append(("AC", L.index, n.lines_t.p0[L.index], lim, L.bus0, L.bus1, L.length, L.s_nom_opt))
        D = n.links[n.links.carrier == "DC"]
        if len(D):
            pmax = n.get_switchable_as_dense("Link", "p_max_pu")[D.index]
            lim = pmax.mul(D.p_nom_opt, axis=1)
            parts.append(("DC", D.index, n.links_t.p0[D.index], lim, D.bus0, D.bus1, D.length, D.p_nom_opt))
        tot = {"run": run, "year": y}
        acc = {"energy": 0.0, "energy_at": 0.0, "rent": 0.0, "wt": 0.0, "at": 0.0, "near": 0.0}
        for kind, idx, flow, lim, b0, b1, length, cap in parts:
            fl = flow.abs()
            load = (fl / lim.replace(0, np.nan)).fillna(0)
            at = load >= 0.99
            near = load >= 0.90
            hours = w.sum()
            dp = (price[b1.values].values - price[b0.values].values)
            rent = (fl.values * np.abs(dp)).T @ w.values  # per branch, EUR
            energy = fl.mul(w, axis=0).sum()
            energy_at = fl.where(at, 0).mul(w, axis=0).sum()
            share_at = at.mul(w, axis=0).sum() / hours
            share_near = near.mul(w, axis=0).sum() / hours
            weight = (cap * length).fillna(0)
            for i, b in enumerate(idx):
                line_rows.append({"run": run, "year": y, "type": kind, "branch": b, "bus0": b0[b], "bus1": b1[b],
                                  "capacity_MW": cap[b], "length_km": length[b],
                                  "share_time_at_limit": share_at[b], "share_time_near_limit": share_near[b],
                                  "energy_TWh": energy[b] / 1e6, "energy_at_limit_TWh": energy_at[b] / 1e6,
                                  "congestion_rent_bn": rent[i] / 1e9})
            acc["energy"] += energy.sum(); acc["energy_at"] += energy_at.sum(); acc["rent"] += rent.sum()
            acc["wt"] += weight.sum(); acc["at"] += (share_at * weight).sum(); acc["near"] += (share_near * weight).sum()
        tot.update({"transmitted_TWh": acc["energy"] / 1e6, "energy_at_limit_TWh": acc["energy_at"] / 1e6,
                    "share_energy_at_limit": acc["energy_at"] / acc["energy"] if acc["energy"] else np.nan,
                    "share_time_at_limit_capkm": acc["at"] / acc["wt"] if acc["wt"] else np.nan,
                    "share_time_near_limit_capkm": acc["near"] / acc["wt"] if acc["wt"] else np.nan,
                    "congestion_rent_bn": acc["rent"] / 1e9})
        rows.append(tot)
        print(run, y, {k: round(v, 3) for k, v in tot.items() if isinstance(v, float)}, flush=True)
        pd.DataFrame(rows).to_csv(f"{out_dir}/grid_congestion.csv", index=False)
        pd.DataFrame(line_rows).to_csv(f"{out_dir}/grid_congestion_lines.csv", index=False)
print("wrote", out_dir)
