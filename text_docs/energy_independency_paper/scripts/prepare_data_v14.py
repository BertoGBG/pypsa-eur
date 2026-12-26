"""
Data of paper v14 (2026-12-27): one set of tables for the systems of v14, gathered from the v12 extraction rounds
(main runs: v12; sensitivities: v12sens; no land-sink correction: v12lulucf; current policies with independence: v12cp).
Main systems: current policies without and with the land-sink correction, independence by 2036 and by 2045 (with the
correction). Supplement: the two independence cases without the correction, the least-cost references with and
without it, current policies with independence by 2045.
A run is taken from one round; where it appears in two, their sums must agree (checked); industrial products without carbon credits are derived as in
industry_cost_no_credit.py and checked against industry_energy_cost_v12_nocredit.csv where both exist.
Usage (from text_docs/energy_independency_paper): python3 scripts/prepare_data_v14.py
"""
import glob
import os

import numpy as np
import pandas as pd

S, D = "data/v12", "data/v14"
os.makedirs(D, exist_ok=True)
MAIN = ["lulucfoff_ui_current_policies", "ui_current_policies", "early_v12", "ind2045_v12"]
SI = ["lulucfoff_early_v12", "lulucfoff_ind2045_v12", "ui_v12", "lulucfoff_ui_v12", "cp_ind2045_v12"]
RUNS = MAIN + SI
TAGS = ["v12", "v12sens", "v12lulucf", "v12cp"]


def gather(name, pattern, key, files=None):
    """Each run from the first file (in round order) that holds it; tables may have several rows per key (summed by
    the figures), so a run is never stacked from two rounds. Where a run is in two rounds, their sums per key must agree."""
    files = files or [f for t in TAGS for f in glob.glob(f"{S}/{pattern.format(t=t)}")]
    tabs = []
    for f in files:
        d = pd.read_csv(f)
        if "run" in d:
            tabs.append((os.path.basename(f), d[d.run.isin(RUNS)]))
    parts, seen = [], {}
    for fn, d in tabs:
        for r, g in d.groupby("run"):
            if r not in seen:
                seen[r] = (fn, g)
                parts.append(g)
                continue
            num = [c for c in g.columns if c not in key and pd.api.types.is_numeric_dtype(g[c])]
            a = seen[r][1].groupby(key)[num].sum()
            b = g.groupby(key)[num].sum()
            idx = a.index.intersection(b.index)
            diff = float((a.loc[idx] - b.loc[idx]).abs().max().max()) if len(idx) else 0.0
            assert diff < 1e-6 and len(idx) == len(a) == len(b), f"{name}: run {r} differs between {seen[r][0]} and {fn} ({diff})"
    d = pd.concat(parts, ignore_index=True)
    missing = sorted(set(RUNS) - set(d.run))
    d.to_csv(f"{D}/{name}.csv", index=False)
    print(f"{name}: {len(d)} rows, runs {d.run.nunique()}" + (f", missing {missing}" if missing else ""))
    return d


summ = gather("summary_v14", "summary_{t}*.csv", ["run", "year"],
              files=sorted(set(glob.glob(f"{S}/summary_v12_*.csv") + glob.glob(f"{S}/summary_v12sens_*.csv")
                               + glob.glob(f"{S}/summary_v12lulucf_*.csv") + glob.glob(f"{S}/summary_v12cp_*.csv"))
                           - {f"{S}/summary_v12sens_all.csv"}))
gather("nodal_prices_v14_carriers", "nodal_prices_{t}_carriers.csv", ["run", "year", "carrier"])
gather("nodal_prices_v14_buses", "nodal_prices_{t}_buses.csv", ["run", "year", "bus"])
gather("network_volumes_v14", "network_volumes_{t}.csv", ["run", "year", "network"])
gather("final_demand_v14", "final_demand_{t}.csv", ["run", "year", "sector", "input"],
       files=[f"{S}/final_demand_v12_all.csv"] + [f"{S}/final_demand_{t}.csv" for t in TAGS[1:]])
gather("energy_inputs_v14", "energy_inputs_{t}.csv", None or ["run", "year"] + [c for c in pd.read_csv(f"{S}/energy_inputs_v12.csv").columns if c not in ("run", "year") and not pd.api.types.is_numeric_dtype(pd.read_csv(f"{S}/energy_inputs_v12.csv")[c])])
gather("co2_flows_v14", "co2_flows_{t}.csv", ["run", "year", "kind", "group", "carrier"])
gather("line_loading_v14", "line_loading_{t}.csv", ["run", "year"] + [c for c in pd.read_csv(f"{S}/line_loading_v12.csv").columns if c not in ("run", "year") and not pd.api.types.is_numeric_dtype(pd.read_csv(f"{S}/line_loading_v12.csv")[c])])
gather("lte_results_v14", "lte_results_{t}.csv", ["run", "year"] + [c for c in pd.read_csv(f"{S}/lte_results_v12.csv").columns if c not in ("run", "year") and not pd.api.types.is_numeric_dtype(pd.read_csv(f"{S}/lte_results_v12.csv")[c])])

# industrial products: with credits as extracted, then without credits (industry_cost_no_credit.py)
key = ["run", "year", "product", "unit", "output"]
ic = gather("industry_energy_cost_v14_credit", "industry_energy_cost_{t}.csv", key + ["category"])
emit = ic.category.isin(["CO2 emitted (CO2 price)", "biogenic carbon taken up (credit at CO2 price)"])
net = ic[emit].groupby(key, as_index=False)[["EUR", "EUR_per_unit"]].sum()
net[["EUR", "EUR_per_unit"]] = net[["EUR", "EUR_per_unit"]].clip(lower=0)
net["category"] = "CO2 emitted, net (CO2 price)"
nc = ic.copy()
cap = nc.category == "CO2 captured (disposal)"
nc.loc[cap, ["EUR", "EUR_per_unit"]] = nc.loc[cap, ["EUR", "EUR_per_unit"]].clip(lower=0)
nc = pd.concat([nc[~emit], net[nc.columns]], ignore_index=True)
nc.to_csv(f"{D}/industry_energy_cost_v14_nocredit.csv", index=False)
old = pd.read_csv(f"{S}/industry_energy_cost_v12_nocredit.csv")
f = lambda x: x[(x.category != "internal") & ~x.category.str.startswith("memo")].groupby(["run", "year", "product"]).EUR_per_unit.sum()
a, b = f(nc), f(old[old.run.isin(RUNS)])
both = a.index.intersection(b.index)
print(f"industry no credit: {len(nc)} rows; check against v12_nocredit on {len(both)} rows, max diff "
      f"{(a[both] - b[both]).abs().max():.2e} EUR/unit; runs {sorted(nc.run.unique())}")

# capacities of the main systems (results/*/csvs/capacities.csv, copied as data/v12/capacities_<run>.csv)
for r in RUNS:
    p = f"{S}/capacities_{r}.csv"
    if os.path.exists(p):
        pd.read_csv(p).to_csv(f"{D}/capacities_{r}.csv", index=False)
    else:
        print("no capacities for", r)
