"""
Congestion of the energy networks of solved networks (2026-12-01).

Networks: electricity (AC lines and DC links), gas pipelines (existing and new), H2 pipelines
(new and retrofitted), CO2 pipelines. For every branch, the loading is |flow| / limit:
  AC lines: s_max_pu * s_nom_opt (s_max_pu = 0.7 approximates N-1 security in PyPSA-Eur);
  DC links: p_max_pu * p_nom_opt;
  pipelines: links with a capacity in each direction, p_max_pu * p_nom_opt forwards and
    -p_min_pu * p_nom_opt backwards; reversed duplicates of lossy links are separate branches,
    each with its own flow.
Per network:
  energy transmitted at the limit: energy carried (|flow| x hours) in time steps with loading
    >= 0.99, as a share of all energy transmitted on that network;
  time at / near the limit: share of the year with loading >= 0.99 / >= 0.90, averaged over
    branches with weights capacity x length;
  congestion rent: sum over time of |flow| x |price(bus1) - price(bus0)| x hours, bn EUR.
With the 336-hour averaging of the runs, "at limit" means the two-week average flow is at the
limit, so hourly congestion is understated. For CO2 pipelines, "TWh" columns are Mt of CO2.

congestion(n) is also used by dispatch_price_shock.py on the re-optimised dispatch.

Usage (cluster, pypsa-eur root):
  pixi run python text_docs/energy_independency_paper/scripts/grid_congestion.py out_dir results/main_a1 ...
Writes out_dir/grid_congestion.csv (per run, year and network) and out_dir/grid_congestion_lines.csv
(per branch).
"""
import os
import sys

import numpy as np
import pandas as pd

PIPES = {"gas pipelines": ["gas pipeline", "gas pipeline new"],
         "H2 pipelines": ["H2 pipeline", "H2 pipeline retrofitted"], "CO2 pipelines": ["CO2 pipeline"]}


def _branches(n):
    parts = []
    L = n.lines
    if len(L):
        lim = n.get_switchable_as_dense("Line", "s_max_pu").mul(L.s_nom_opt, axis=1)
        parts.append(("AC", L.index, n.lines_t.p0[L.index], lim, L.bus0, L.bus1, L.length, L.s_nom_opt))
    D = n.links[n.links.carrier == "DC"]
    if len(D):
        lim = n.get_switchable_as_dense("Link", "p_max_pu")[D.index].mul(D.p_nom_opt, axis=1)
        parts.append(("DC", D.index, n.links_t.p0[D.index], lim, D.bus0, D.bus1, D.length, D.p_nom_opt))
    for grp, cars in PIPES.items():
        P = n.links[n.links.carrier.isin(cars)]
        if len(P):
            pmax = n.get_switchable_as_dense("Link", "p_max_pu")[P.index]
            pmin = n.get_switchable_as_dense("Link", "p_min_pu")[P.index]
            fl = n.links_t.p0[P.index]
            lim = pmax.mul(P.p_nom_opt, axis=1).where(fl >= 0, (-pmin).mul(P.p_nom_opt, axis=1))
            parts.append((grp, P.index, fl, lim, P.bus0, P.bus1, P.length, P.p_nom_opt))
    return parts


def congestion(n):
    """Return (rows per network, rows per branch) for a solved network."""
    w = n.snapshot_weightings.generators
    hours = w.sum()
    price = n.buses_t.marginal_price
    accs, line_rows = {}, []
    for kind, idx, flow, lim, b0, b1, length, cap in _branches(n):
        net = "electricity" if kind in ("AC", "DC") else kind
        acc = accs.setdefault(net, {"energy": 0.0, "energy_at": 0.0, "rent": 0.0, "wt": 0.0, "at": 0.0, "near": 0.0})
        fl = flow.abs()
        load = (fl / lim.replace(0, np.nan)).fillna(0)
        at = load >= 0.99
        near = load >= 0.90
        dp = price[b1.values].values - price[b0.values].values
        rent = (fl.values * np.abs(dp)).T @ w.values  # per branch, EUR
        energy = fl.mul(w, axis=0).sum()
        energy_at = fl.where(at, 0).mul(w, axis=0).sum()
        share_at = at.mul(w, axis=0).sum() / hours
        share_near = near.mul(w, axis=0).sum() / hours
        weight = (cap * length).fillna(0)
        for i, b in enumerate(idx):
            line_rows.append({"network": net, "type": kind, "branch": b, "bus0": b0[b], "bus1": b1[b],
                              "capacity_MW": cap[b], "length_km": length[b],
                              "share_time_at_limit": share_at[b], "share_time_near_limit": share_near[b],
                              "energy_TWh": energy[b] / 1e6, "energy_at_limit_TWh": energy_at[b] / 1e6,
                              "congestion_rent_bn": rent[i] / 1e9})
        acc["energy"] += energy.sum(); acc["energy_at"] += energy_at.sum(); acc["rent"] += rent.sum()
        acc["wt"] += weight.sum(); acc["at"] += (share_at * weight).sum(); acc["near"] += (share_near * weight).sum()
    rows = []
    for net, acc in accs.items():
        rows.append({"network": net,
                     "transmitted_TWh": acc["energy"] / 1e6, "energy_at_limit_TWh": acc["energy_at"] / 1e6,
                     "share_energy_at_limit": acc["energy_at"] / acc["energy"] if acc["energy"] else np.nan,
                     "share_time_at_limit_capkm": acc["at"] / acc["wt"] if acc["wt"] else np.nan,
                     "share_time_near_limit_capkm": acc["near"] / acc["wt"] if acc["wt"] else np.nan,
                     "congestion_rent_bn": acc["rent"] / 1e9})
    return rows, line_rows


def nodal_prices(n):
    """Per bus: time-weighted mean and maximum shadow price (EUR/MWh, EUR/t for CO2 buses), the
    load attached (TWh) and its cost at the shadow price (bn EUR). Oil, methanol, coal, lignite and
    NH3 are single European buses in these runs, so only electricity, gas, H2 and heat vary by node."""
    w = n.snapshot_weightings.generators
    mp = n.buses_t.marginal_price
    pset = n.get_switchable_as_dense("Load", "p_set")
    load = pset.T.groupby(n.loads.bus).sum().T.reindex(columns=mp.columns, fill_value=0.0)
    b = n.buses.loc[mp.columns]
    return pd.DataFrame({"bus": mp.columns, "carrier": b.carrier.values, "location": b.location.values,
                         "price_mean": ((mp.mul(w, axis=0)).sum() / w.sum()).values,
                         "price_max": mp.max().values,
                         "load_TWh": (load.mul(w, axis=0).sum() / 1e6).values,
                         "load_cost_bn": ((mp * load).mul(w, axis=0).sum() / 1e9).values})


def main():
    import pypsa

    out_dir, runs = sys.argv[1], sys.argv[2:]
    rows, line_rows = [], []
    for r in runs:
        run = r.rstrip("/").split("/")[-1]
        for y in [2030, 2035, 2040, 2045, 2050]:
            f = f"{r}/networks/solved_{y}.nc"
            if not os.path.exists(f):
                continue
            tot, lines = congestion(pypsa.Network(f))
            key = {"run": run, "year": y}
            rows += [{**key, **t} for t in tot]
            line_rows += [{**key, **x} for x in lines]
            for t in tot:
                print(run, y, t["network"], {k: round(v, 3) for k, v in t.items() if isinstance(v, float)}, flush=True)
            pd.DataFrame(rows).to_csv(f"{out_dir}/grid_congestion.csv", index=False)
            pd.DataFrame(line_rows).to_csv(f"{out_dir}/grid_congestion_lines.csv", index=False)
    print("wrote", out_dir)


if __name__ == "__main__":
    main()
