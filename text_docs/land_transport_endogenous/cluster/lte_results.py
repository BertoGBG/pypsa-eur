"""
Results table for the endogenous land transport review document: per run and horizon, the Europe-wide powertrain
shares (weighted by distance driven), system cost, fuel use and charger capacity, plus per-node checks.
Distance weights: the full-fleet ICE fuel of each node, sum_t F_ICE(t) * w(t) = lt_peak * sum_t p_max_pu(t) * w(t),
is proportional to the distance driven up to the temperature dependence of the ICE efficiency.
Usage (cluster, repo root): pixi run python text_docs/land_transport_endogenous/cluster/lte_results.py out.csv
"""
import sys

import pandas as pd
import pypsa

YEARS = [2025, 2030, 2035, 2040, 2045, 2050]
SLOW = {2025: 0.05, 2030: 0.2, 2035: 0.45, 2040: 0.7, 2045: 0.85, 2050: 1.0}
rows = []
for run in ["ui_slow", "early_fast", "lte_regression", "lte_endogenous", "lte_early"]:
    for y in YEARS:
        try:
            n = pypsa.Network(f"results/{run}/networks/solved_{y}.nc")
        except Exception as e:  # missing horizon
            print(run, y, "missing:", e)
            continue
        w = n.snapshot_weightings.generators
        L = n.links
        r = {"run": run, "year": y, "objective bn": n.objective / 1e9, "ZEV slow path": SLOW[y]}
        ch = L[L.carrier == "BEV charger"]
        r["BEV charger GW"] = ch.p_nom_opt.sum() / 1e3
        oil = L[L.carrier == "land transport oil"]
        r["land transport oil TWh"] = (n.links_t.p0[oil.index].mul(w, axis=0)).sum().sum() / 1e6 if len(oil) else 0.0
        if "lt_peak" in L.columns and L.lt_peak.notna().any():
            pt = L[L.lt_peak.notna()].copy()
            pt["share"] = pt.p_nom_opt / pt.lt_peak
            ice_new = pt[(pt.carrier == "land transport ICE") & pt.p_nom_extendable]
            wt = (n.links_t.p_max_pu[ice_new.index].mul(w, axis=0).sum() * ice_new.lt_peak)
            wt.index = ice_new.bus1.values
            wt = wt / wt.sum()
            cat = pd.Series("BEV", index=pt.index)
            cat[pt.carrier == "land transport fuel cell"] = "FCEV"
            cat[(pt.carrier == "land transport ICE") & pt.p_nom_extendable] = "ICE new"
            cat[(pt.carrier == "land transport ICE") & ~pt.p_nom_extendable] = "ICE existing"
            node = pt.groupby([pt.bus1, cat]).share.sum().unstack(fill_value=0.0)
            for c in ["BEV", "FCEV", "ICE new", "ICE existing"]:
                r[c] = float((node.get(c, 0.0) * wt.reindex(node.index)).sum()) if c in node else 0.0
            tot = node.sum(axis=1)
            r["max |sum of shares - 1|"] = float((tot - 1).abs().max())
            ice = node.get("ICE new", 0.0) + node.get("ICE existing", 0.0)
            r["ICE share min over nodes"] = float(ice.min())
            r["ICE share max over nodes"] = float(ice.max())
            fuel = (n.links_t.p0[pt.index].mul(w, axis=0)).sum().groupby(cat).sum() / 1e6
            for c, v in fuel.items():
                r[f"{c} fuel TWh"] = v
            r["charger capex bn"] = (ch.p_nom_opt * ch.capital_cost).sum() / 1e9
        else:
            ev = L[L.carrier == "land transport EV"]
            r["BEV fuel TWh"] = (n.links_t.p0[ev.index].mul(w, axis=0)).sum().sum() / 1e6 if len(ev) else 0.0
        rows.append(r)
df = pd.DataFrame(rows)
df.to_csv(sys.argv[1], index=False)
pd.set_option("display.width", 250)
print(df.round(3).to_string())
