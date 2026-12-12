import sys, pypsa, pandas as pd
yr = sys.argv[1]
rows = {}
for r in ["ui_slow", "lte_regression", "lte_endogenous"]:
    n = pypsa.Network(f"results/{r}/networks/solved_{yr}.nc")
    w = n.snapshot_weightings.generators
    L = n.links
    d = {"objective bn": n.objective / 1e9}
    if "lt_peak" in L.columns and L.lt_peak.notna().any():
        pt = L[L.lt_peak.notna()]
        sh = (pt.p_nom_opt / pt.lt_peak).groupby(pt.carrier).sum() / pt.bus1.nunique()
        for c, v in sh.items(): d[f"share {c}"] = v
        fuel = (n.links_t.p0[pt.index] * w.values[:, None]).sum().groupby(pt.carrier).sum() / 1e6
        for c, v in fuel.items(): d[f"TWh in {c}"] = v
        ch = L[L.carrier == "BEV charger"]; d["BEV charger GW"] = ch.p_nom_opt.sum() / 1e3
        d["charger capex bn"] = (ch.p_nom_opt * ch.capital_cost).sum() / 1e9
        h2 = L[L.carrier == "H2 refuelling"]; d["H2 station GW"] = h2.p_nom_opt.sum() / 1e3
    else:
        for c in ["land transport EV", "land transport fuel cell", "land transport oil"]:
            ld = n.loads[n.loads.carrier == c]
            if len(ld): d[f"TWh load {c}"] = (n.loads_t.p_set.reindex(columns=ld.index).fillna(0).mul(w, axis=0).sum().sum() + (ld.p_set * w.sum()).where(~ld.index.isin(n.loads_t.p_set.columns), 0).sum()) / 1e6
        ev = L[L.carrier == "land transport EV"]
        if len(ev): d["TWh in land transport EV"] = (n.links_t.p0[ev.index] * w.values[:, None]).sum().sum() / 1e6
        ch = L[L.carrier == "BEV charger"]; d["BEV charger GW"] = ch.p_nom_opt.sum() / 1e3
    oil = L[L.carrier == "land transport oil"]
    if len(oil): d["TWh land transport oil supply"] = (n.links_t.p0[oil.index] * w.values[:, None]).sum().sum() / 1e6
    co2p = n.global_constraints.mu.get("CO2Limit", float("nan")); d["CO2 price"] = -co2p
    rows[r] = d
print(pd.DataFrame(rows).round(3).to_string())
