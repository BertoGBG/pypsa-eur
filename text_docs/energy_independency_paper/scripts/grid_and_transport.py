"""
Networks built and the constraints on the grid and land transport (2026-11-28).
Run on the cluster:

    pixi run python text_docs/energy_independency_paper/scripts/grid_and_transport.py "results/core_*" "results/c19_*" "results/s250_*" out.csv

Per run and horizon:
  - transmission volume of the power grid (AC lines + DC links, TWkm) and
    the shadow price of the grid-expansion limit (global constraint lv_limit,
    EUR/MWkm), with its constant (the allowed volume)
  - built capacity x length of H2, gas, CO2 pipelines (TWkm)
  - land transport: energy delivered to the land transport demand by carrier
    (EV, fuel cell, oil; TWh) -- the fleet split is exogenous, so these follow
    the land_transport_*_share settings
"""
import glob
import re
import sys

import pandas as pd
import pypsa

out = sys.argv[-1]
patterns = sys.argv[1:-1]
rows = []
files = sorted(f for p in patterns for f in glob.glob(f"{p}/networks/solved_*.nc"))
for f in files:
    run = f.split("/")[-3]
    year = int(re.search(r"solved_(\d{4})", f).group(1))
    n = pypsa.Network(f)
    w = n.snapshot_weightings.generators
    r = {"run": run, "year": year}
    # power grid volume
    ac = (n.lines.s_nom_opt * n.lines.length).sum() / 1e6
    dc_i = n.links.index[n.links.carrier == "DC"]
    dc = (n.links.loc[dc_i, "p_nom_opt"] * n.links.loc[dc_i, "length"]).sum() / 1e6
    r["grid_TWkm"] = ac + dc
    gc = n.global_constraints
    lv = [i for i in gc.index if str(i).startswith("lv_limit")]
    r["lv_limit_TWkm"] = gc.at[lv[0], "constant"] / 1e6 if lv else float("nan")
    r["mu_lv_limit"] = gc.at[lv[0], "mu"] if lv else float("nan")
    for car, key in [("H2 pipeline", "h2_pipe_TWkm"), ("gas pipeline", "gas_pipe_TWkm"), ("CO2 pipeline", "co2_pipe_TWkm")]:
        i = n.links.index[n.links.carrier.str.startswith(car)]
        r[key] = (n.links.loc[i, "p_nom_opt"] * n.links.loc[i, "length"]).sum() / 1e6 if len(i) else 0.0
    # land transport energy by carrier
    for car, key in [("land transport EV", "lt_EV_TWh"), ("land transport fuel cell", "lt_FC_TWh"), ("land transport oil", "lt_oil_TWh")]:
        i = n.links.index[n.links.carrier == car]
        if len(i):
            r[key] = float((-n.links_t.p1[i]).clip(lower=0).mul(w, axis=0).sum().sum() / 1e6)
        else:
            L = n.loads.index[n.loads.carrier == car]
            r[key] = float(n.get_switchable_as_dense("Load", "p_set")[L].mul(w, axis=0).sum().sum() / 1e6) if len(L) else 0.0
    rows.append(r)
    print(run, year, f"grid {r['grid_TWkm']:.0f} TWkm (limit {r['lv_limit_TWkm']:.0f}, mu {r['mu_lv_limit']:.1f})", flush=True)
pd.DataFrame(rows).to_csv(out, index=False)
print("wrote", out)
