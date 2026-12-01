"""
Fossil fuel use by fuel and end-use sector (2026-11-26), for the comparison of
the phase-out between the climate paths. Run on the cluster:

    pixi run python text_docs/energy_independency_paper/scripts/fossil_use_by_sector.py "results/core_*" "results/c19_*" out.csv

For each fuel bus (gas, oil, coal, lignite) the consumption of every link is
summed per sector. Gas and oil buses also receive non-fossil supply (biogas,
synthetic methane, e-fuels, biofuels), so each use is scaled by the fossil
share of the bus supply in that year (fossil gas generators; oil refining).
Pipelines are excluded (transport, not use). Output in TWh and MtCO2.
"""
import glob
import re
import sys

import pandas as pd
import pypsa

out = sys.argv[-1]
patterns = sys.argv[1:-1]
EPS = {"gas": 0.198, "oil": 0.2571, "coal": 0.3361, "lignite": 0.4069}


def sector(fuel, c):
    c = c.lower()
    if "pipeline" in c:
        return None
    if fuel == "oil":
        if "land transport" in c: return "Oil: land transport"
        if "kerosene" in c or "aviation" in c: return "Oil: aviation"
        if "shipping" in c: return "Oil: shipping"
        if "naphtha" in c: return "Oil: chemicals (naphtha)"
        return "Oil: other (agriculture, heating, power)"
    if fuel == "gas":
        if "liquefaction" in c or "lng" in c or "shipping" in c: return "Gas: shipping (LNG)"
        if "smr" in c: return "Gas: hydrogen (SMR)"
        if "boiler" in c and "industry" not in c: return "Gas: buildings heat"
        if "ccgt" in c or "ocgt" in c or "chp" in c or "allam" in c: return "Gas: power and CHP"
        return "Gas: industry"
    if fuel == "coal":
        if c in ("bof", "bf-bof") or "bof" in c or "steel" in c: return "Coal: steel"
        if c == "coal": return "Coal and lignite: power"
        return "Coal: industry"
    if fuel == "lignite":
        return "Coal and lignite: power"
    return f"{fuel}: other"


rows = []
files = sorted(f for p in patterns for f in glob.glob(f"{p}/networks/solved_*.nc"))
for f in files:
    run = f.split("/")[-3]
    year = int(re.search(r"solved_(\d{4})", f).group(1))
    n = pypsa.Network(f)
    w = n.snapshot_weightings.generators
    for fuel in EPS:
        buses = n.buses.index[n.buses.carrier == fuel]
        if buses.empty:
            continue
        # supply into the fuel buses
        sup, fos = 0.0, 0.0
        for k in range(1, 6):
            col = f"bus{k}"
            if col not in n.links.columns:
                break
            L = n.links.index[n.links[col].isin(buses) & ~n.links.carrier.str.contains("pipeline")]
            if L.empty:
                continue
            eff = n.links.loc[L, "efficiency" if k == 1 else f"efficiency{k}"]
            v = (n.links_t.p0[L].mul(w, axis=0)).sum() * eff
            v = v[v > 0]
            sup += v.sum()
            if fuel == "oil":
                fos += v[n.links.loc[v.index, "carrier"] == "oil refining"].sum()
        G = n.generators.index[n.generators.bus.isin(buses)]
        gv = (n.generators_t.p[G].mul(w, axis=0)).sum()
        sup += gv.sum()
        fos += gv[n.generators.loc[G, "carrier"].isin([fuel])].sum()
        share = fos / sup if sup > 0 else 1.0
        # uses
        U = n.links.index[n.links.bus0.isin(buses)]
        use = (n.links_t.p0[U].mul(w, axis=0)).sum().groupby(n.links.loc[U, "carrier"]).sum()
        for c, twh in use.items():
            s = sector(fuel, c)
            if s is None or twh <= 0:
                continue
            fossil_twh = twh * share / 1e6
            rows.append({"run": run, "year": year, "fuel": fuel, "carrier": c, "sector": s,
                         "fossil_share": share, "fossil_TWh": fossil_twh, "MtCO2": fossil_twh * EPS[fuel]})
    print(run, year, flush=True)
pd.DataFrame(rows).to_csv(out, index=False)
print("wrote", out)
