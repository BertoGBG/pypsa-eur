"""Early retirement and market cap per run and horizon (endogenous land transport tests)."""
import sys
import pandas as pd
import pypsa
rows = []
for run in sys.argv[2:]:
    for y in [2025, 2030, 2035, 2040, 2045, 2050]:
        try:
            n = pypsa.Network(f"results/{run}/networks/solved_{y}.nc")
        except Exception:
            continue
        L = n.links
        pt = L[L.lt_peak.notna()].copy()
        ice_new = pt[(pt.carrier == "land transport ICE") & (pt.build_year == pt.build_year.max())]
        wt = n.links_t.p_max_pu[ice_new.index].mul(n.snapshot_weightings.generators, axis=0).sum() * ice_new.lt_peak
        wt.index = ice_new.bus1.values; wt = wt / wt.sum()
        def eu(series):  # distance-weighted European total of a per-link share
            return float((series.groupby(pt.loc[series.index, "bus1"]).sum() * wt).sum())
        cur = pt.build_year == pt.build_year.max()
        share = pt.p_nom_opt / pt.lt_peak
        r = {"run": run, "year": y}
        for c, lab in (("land transport EV", "BEV"), ("land transport fuel cell", "FCEV"), ("land transport ICE", "ICE")):
            r[lab] = eu(share[pt.carrier == c])
        r["new (all types)"] = eu(share[cur])
        for col, lab in (("lt_renew_min_share", "floor"), ("lt_renew_max_share", "cap")):
            if col in pt.columns and pt.loc[cur, col].notna().any():
                r[lab] = float(pt.loc[cur, col].dropna().iloc[0])
        ret = pt[pt.get("lt_retire_now").notna()] if "lt_retire_now" in pt.columns else pt.iloc[:0]
        if len(ret):
            retired = (ret.p_nom_max - ret.p_nom_opt).clip(lower=0)
            r["retired"] = eu(retired / ret.lt_peak)
            r["retired ICE"] = eu((retired / ret.lt_peak)[ret.carrier == "land transport ICE"])
            r["retire cost bn"] = float((retired * ret.lt_retire_now).sum() / 1e9)
            r["max age reached"] = None
        r["objective bn"] = n.objective / 1e9
        oil = L[L.carrier == "land transport oil"]
        r["oil TWh"] = float(n.links_t.p0[oil.index].mul(n.snapshot_weightings.generators, axis=0).sum().sum() / 1e6) if len(oil) else 0.0
        rows.append(r)
df = pd.DataFrame(rows).drop(columns=["max age reached"], errors="ignore")
df.to_csv(sys.argv[1], index=False)
pd.set_option("display.width", 250)
print((df.set_index(["run", "year"]) * 1).round(3).to_string())
