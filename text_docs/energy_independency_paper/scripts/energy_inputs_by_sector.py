"""
Energy inputs by sector and carrier (2026-11-27). Run on the cluster:

    pixi run python text_docs/energy_independency_paper/scripts/energy_inputs_by_sector.py "results/core_*" "results/c19_*" out.csv

Every link input (a port whose flow is withdrawn from its bus) and every
exogenous load on a final-energy bus is assigned to a sector (from the link or
load carrier) and an input carrier (from the bus carrier). Gas and oil inputs
are split into fossil and non-fossil parts by the fossil share of the bus
supply in that year (fossil gas generators; oil refining). Inputs from
intermediate buses (EV batteries, heat, CO2, stores) are not counted, to avoid
double counting; transport links (pipelines, grids) are excluded.
Output: run, year, sector, input, TWh.
"""
import glob
import re
import sys

import pandas as pd
import pypsa

out = sys.argv[-1]
patterns = sys.argv[1:-1]
INPUT = {  # bus carrier -> input label
    "AC": "electricity", "low voltage": "electricity", "H2": "hydrogen", "gas": "gas",
    "oil": "oil", "methanol": "methanol", "solid biomass": "solid biomass", "biogas": "biogas",
    "coal": "coal", "lignite": "lignite", "uranium": "uranium",
    "NH3": "ammonia", "unsustainable bioliquids": "non-fossil liquids",
}
SKIP = ("pipeline", "DC", "distribution", "electricity distribution grid", "AC", "co2", "battery",
        "home battery", "storage", "liquefaction", "evaporation", "compression", "expansion",
        "oil refining", "import", "water tank", "discharger", "charger", "V2G")


def sector(c):
    k = c.lower()
    if "bev charger" in k: return "Land transport"
    if k == "dc" or k.startswith("co2 sequestered") or k.startswith("co2 pipeline"):
        return None
    if any(s in k for s in ["pipeline", "distribution", "battery", "storage", "refining",
                            "water", "discharger", "v2g", "evaporation", "expansion", "compression"]):
        return None
    if "liquefaction" in k: return "Shipping"
    if "process emissions" in k: return "Industry"
    if "h2 turbine" in k: return "Power and CHP"
    if "bioliquids" in k: return "Fuel and hydrogen production"
    if "land transport" in k or "fuel cell" in k and "transport" in k: return "Land transport"
    if "kerosene" in k or "aviation" in k: return "Aviation"
    if "shipping" in k: return "Shipping"
    if "agriculture" in k: return "Agriculture"
    if any(s in k for s in ["industry", "bof", "dri", "eaf", "cement", "clinker", "naphtha", "steel",
                            "haber", "ammonia", "hvc"]): return "Industry"
    if any(s in k for s in ["boiler", "heat pump", "resistive heater", "solar thermal", "ptes"]):
        return "Buildings and district heat"
    if any(s in k for s in ["electrolysis", "smr", "sabatier", "fischer", "methanolisation",
                            "biomass to liquid", "electrobiofuels", "biogas to gas", "biomass to methanol",
                            "biomass-to-methanol", "methanol", "h2 fuel cell"]):
        return "Fuel and hydrogen production"
    if any(s in k for s in ["dac", "biochar", "afforestation", "perennials", "rock weathering", "co2 "]):
        return "Carbon dioxide removal"
    if any(s in k for s in ["ccgt", "ocgt", "chp", "coal", "lignite", "nuclear", "oil", "biomass",
                            "allam", "geothermal"]):
        return "Power and CHP"
    return "Other"


rows = []
files = sorted(f for p in patterns for f in glob.glob(f"{p}/networks/solved_*.nc"))
for f in files:
    run = f.split("/")[-3]
    year = int(re.search(r"solved_(\d{4})", f).group(1))
    n = pypsa.Network(f)
    w = n.snapshot_weightings.generators
    bc = n.buses.carrier
    # fossil shares of gas and oil buses
    share = {}
    for fuel, fossil_tag in [("gas", "gen"), ("oil", "oil refining")]:
        buses = n.buses.index[bc == fuel]
        sup = fos = 0.0
        for k in range(1, 6):
            col = f"bus{k}"
            if col not in n.links.columns: break
            L = n.links.index[n.links[col].isin(buses) & ~n.links.carrier.str.contains("pipeline")]
            if L.empty: continue
            eff = n.links.loc[L, "efficiency" if k == 1 else f"efficiency{k}"]
            v = (n.links_t.p0[L].mul(w, axis=0)).sum() * eff
            v = v[v > 0]; sup += v.sum()
            if fossil_tag != "gen": fos += v[n.links.loc[v.index, "carrier"] == fossil_tag].sum()
        G = n.generators.index[n.generators.bus.isin(buses)]
        gv = (n.generators_t.p[G].mul(w, axis=0)).sum(); sup += gv.sum()
        if fossil_tag == "gen": fos += gv[n.generators.loc[G, "carrier"] == fuel].sum()
        share[fuel] = fos / sup if sup > 0 else 1.0
    acc = {}

    def add(sec, inp, twh):
        if twh <= 0 or sec is None: return
        if inp in ("gas", "oil"):
            s = share[inp]
            add_(sec, f"fossil {inp}", twh * s)
            add_(sec, "biogas and synthetic methane" if inp == "gas" else "non-fossil liquids", twh * (1 - s))
        else:
            add_(sec, inp, twh)

    def add_(sec, inp, twh):
        acc[(sec, inp)] = acc.get((sec, inp), 0.0) + twh

    for k in range(0, 6):
        col = f"bus{k}"
        if col not in n.links.columns: break
        pk = f"p{k}"
        if pk not in n.links_t or n.links_t[pk].empty: continue
        L = n.links.index[n.links[col].astype(str) != ""]
        L = L.intersection(n.links_t[pk].columns)
        flows = n.links_t[pk][L].clip(lower=0).mul(w, axis=0).sum() / 1e6
        for l, twh in flows.items():
            if twh <= 0: continue
            inp = INPUT.get(bc.get(n.links.at[l, col]))
            if inp is None: continue
            sec = sector(n.links.at[l, "carrier"])
            if sec is None or (inp == "electricity" and sec == "Power and CHP"): continue
            add(sec, inp, twh)
    # exogenous loads on final-energy buses
    pset = n.get_switchable_as_dense("Load", "p_set")
    for l in n.loads.index:
        inp = INPUT.get(bc.get(n.loads.at[l, "bus"]))
        if inp is None: continue
        twh = float((pset[l] * w).sum() / 1e6)
        c = n.loads.at[l, "carrier"].lower()
        sec = ("Industry" if "industry" in c else "Agriculture" if "agriculture" in c else
               "Land transport" if "transport" in c else "Aviation" if "kerosene" in c or "aviation" in c else
               "Shipping" if "shipping" in c else "Buildings and other electricity" if inp == "electricity" else
               "Industry" if inp in ("hydrogen", "methanol", "ammonia") else "Other")
        add(sec, inp, twh)
    for (sec, inp), v in acc.items():
        rows.append({"run": run, "year": year, "sector": sec, "input": inp, "TWh": v})
    print(run, year, flush=True)
pd.DataFrame(rows).to_csv(out, index=False)
print("wrote", out)
