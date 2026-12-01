"""
Analysis of the core runs of the paper (2026-11-26). Run on the cluster:

    pixi run python text_docs/energy_independency_paper/scripts/analyse_core_runs.py "results/core_*" out.csv

One row per scenario and planning horizon with: system cost, CO2 price, shadow
prices of the security limits and of the like-for-like constraint, fossil use
per carrier (TWh and MtCO2), CO2 stored, removals per technology, and
load-weighted marginal prices of electricity, hydrogen and methane.
"""
import glob
import re
import sys

import pandas as pd
import pypsa

pattern, out = sys.argv[1], sys.argv[2]
FOSSIL = {"gas": ["gas"], "oil": ["oil", "oil primary"], "coal": ["coal"], "lignite": ["lignite"]}
EPS = {"gas": 0.198, "oil": 0.2571, "coal": 0.3361, "lignite": 0.4069}
CDR = {
    "afforestation": "co2 afforestation", "perennials": "co2 perennials",
    "biochar": "co2 biochar", "rock weathering": "co2 rock weathering",
}
rows = []
for f in sorted(glob.glob(f"{pattern}/networks/solved_*.nc")):
    run = f.split("/")[-3]
    year = int(re.search(r"solved_(\d{4})", f).group(1))
    n = pypsa.Network(f)
    w = n.snapshot_weightings.generators
    r = {"run": run, "year": year, "objective_bn": n.objective / 1e9}
    # total annual system cost: annualised capital cost of all capacity in
    # operation (built in this or earlier horizons) plus operating cost
    capex = n.statistics.capex().sum() / 1e9
    opex = n.statistics.opex().sum() / 1e9
    r.update({"capex_bn": capex, "opex_bn": opex, "system_cost_bn": capex + opex})
    capex_c = n.statistics.capex(groupby="carrier").groupby(level="carrier").sum() / 1e9
    opex_c = n.statistics.opex(groupby="carrier").groupby(level="carrier").sum() / 1e9
    for k, v in capex_c.add(opex_c, fill_value=0).items():
        r[f"cost_{k}"] = v
    gc = n.global_constraints
    co2 = [i for i in gc.index if str(i).startswith("CO2Limit")]
    r["co2_price"] = -gc.at[co2[0], "mu"] if co2 else float("nan")
    for name, col in [("fossil_fuel_limit", "mu_aggregate"), ("like_for_like", "mu_like_for_like"),
                      ("co2_sequestration_limit", "mu_sequestration"),
                      ("fossil_import_cap", "mu_import_cap")]:
        r[col] = gc.at[name, "mu"] if name in gc.index else float("nan")
    for c in FOSSIL:
        name = f"energy_limit_security_{c}"
        r[f"mu_{c}"] = gc.at[name, "mu"] if name in gc.index else float("nan")
        gens = n.generators.index[n.generators.carrier.isin(FOSSIL[c])]
        twh = (n.generators_t.p[gens].mul(w, axis=0)).sum().sum() / 1e6
        r[f"{c}_TWh"] = twh
        r[f"{c}_MtCO2"] = twh * EPS[c]
    r["fossil_MtCO2"] = sum(r[f"{c}_MtCO2"] for c in FOSSIL)
    seq = n.links.index[n.links.carrier == "co2 sequestered"]
    r["co2_stored_Mt"] = (n.links_t.p0[seq].mul(w, axis=0)).sum().sum() / 1e6
    for k, carrier in CDR.items():
        L = n.links.index[n.links.carrier == carrier]
        r[f"cdr_{k}_Mt"] = (n.links_t.p0[L].mul(w, axis=0)).sum().sum() / 1e6 if len(L) else 0.0
    dac = n.links.index[n.links.carrier == "DAC"]
    # 2026-12-01 fix: port 0 of a DAC link is its electricity input (TWh), not CO2; the CO2 captured is the
    # injection into the "co2 stored" bus (the port whose bus carrier is "co2 stored")
    r["dac_Mt"] = 0.0
    for k in range(1, 6):
        col, pk = f"bus{k}", f"p{k}"
        if len(dac) and col in n.links.columns and pk in n.links_t:
            ids = dac[(n.links.loc[dac, col].map(n.buses.carrier) == "co2 stored").values].intersection(n.links_t[pk].columns)
            r["dac_Mt"] += float(-(n.links_t[pk][ids].mul(w, axis=0)).sum().sum()) / 1e6
    # solid biomass imports: store "solid biomass import" -> links from the EU import bus
    bio = n.links.index[n.links.bus0 == "EU solid biomass import"]
    r["biomass_import_TWh"] = (n.links_t.p0[bio].mul(w, axis=0)).sum().sum() / 1e6 if len(bio) else 0.0
    for label, carrier in [("electricity", "AC"), ("hydrogen", "H2"), ("methane", "gas")]:
        buses = n.buses.index[n.buses.carrier == carrier]
        mp = n.buses_t.marginal_price.reindex(columns=buses)
        loads = n.loads.index[n.loads.bus.isin(buses)]
        if len(loads):
            ld = n.get_switchable_as_dense("Load", "p_set")[loads].T.groupby(n.loads.loc[loads, "bus"]).sum().T
            ld = ld.reindex(columns=buses).fillna(0).mul(w, axis=0)
            r[f"price_{label}"] = float((mp * ld).sum().sum() / ld.sum().sum()) if ld.sum().sum() > 0 else float(mp.mean().mean())
        else:
            r[f"price_{label}"] = float(mp.mean().mean()) if len(buses) else float("nan")
    rows.append(r)
    print(run, year, f"cost {r['system_cost_bn']:.1f} bn, CO2 price {r['co2_price']:.0f}, fossil {r['fossil_MtCO2']:.0f} Mt", flush=True)
pd.DataFrame(rows).sort_values(["run", "year"]).to_csv(out, index=False)
print("wrote", out)
