import sys, pypsa, pandas as pd
r, yr = sys.argv[1], sys.argv[2]
n = pypsa.Network(f"results/{r}/networks/solved_{yr}.nc")
pt = n.links[n.links.lt_peak.notna()]
s = (pt.p_nom_opt / pt.lt_peak).groupby([pt.bus1, pt.carrier]).sum().unstack(fill_value=0)
s["sum"] = s.sum(axis=1)
fx = pt[~pt.p_nom_extendable]
s["existing ICE"] = (fx.p_nom / fx.lt_peak).groupby(fx.bus1).sum().reindex(s.index).fillna(0)
ice_new = pt[pt.p_nom_extendable & (pt.carrier == "land transport ICE")]
s["new ICE min"] = (ice_new.p_nom_min / ice_new.lt_peak).groupby(ice_new.bus1).sum()
s["new ICE max"] = (ice_new.p_nom_max / ice_new.lt_peak).groupby(ice_new.bus1).sum()
print(s.round(3).describe().loc[["min", "mean", "max"]].to_string())
print(s.sort_values("land transport EV", ascending=False).head(4).round(3).to_string())
