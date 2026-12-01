"""
Levelised cost of industrial products (2026-11-30): energy and emission
streams at local marginal prices, variable operating cost, and the
annualised capital cost of the plants, following Neumann, Hampp and Brown
(2025, Nat. Commun., Fig. 4: production-weighted cost split into cost and
revenue components at the marginal prices of inputs and outputs, capital
expenditure distributed in proportion to production). The capital cost is
that of all plants of the chain present in the horizon (capital_cost x
p_nom_opt, including plants built in earlier horizons), so it is
comparable between years.

For each product, the production chain is the set of links with a port on
one of its chain buses:
  ammonia: Haber-Bosch (product bus NH3)
  steel:   BOF, DRI, EAF, H2 DRI, gas DRI, steel emission (CC)
           (chain buses: steel, hbi, DRI reduction agent, steel emission)
  cement:  cement heat (gas / biomass ...), cement kiln, cement finishing,
           cement emission (CC)
           (chain buses: cement, clinker, cement heat, cement emission)

  cost = sum over chain links, ports (except the product bus) and snapshots of
         p_i,t * lambda_i,t * w_t            (energy and emission streams)
       + sum over chain links of marginal_cost * p0,t * w_t   (VOM)
       + sum over chain links of capital_cost * p_nom_opt     (plant capital cost)
  energy cost of product = cost / output of product

p_i > 0 is a withdrawal (paid at the bus price), p_i < 0 an injection
(earns the bus price; emission buses have negative prices, so emitting or
capturing CO2 is a cost). Ports on intermediate chain buses (hbi, DRI
reduction agent, clinker, cement heat, steel/cement emission) cancel
between the links that produce and consume them; they are reported as
"internal" and should be close to zero.

Run on the cluster:
  pixi run python text_docs/energy_independency_paper/scripts/industry_energy_cost.py "results/core_*1" "results/tr_*1" out.csv
Output: run, year, product, unit, output, category, EUR (total), EUR_per_unit
"""
import glob
import re
import sys

import pandas as pd
import pypsa

out = sys.argv[-1]
patterns = sys.argv[1:-1]

PRODUCTS = {
    "ammonia": {"product": "NH3", "chain": {"NH3"}, "unit": "t NH3", "per_unit": 1 / 5.166},  # MWh -> t (LHV 5.166 MWh/t)
    "steel": {"product": "steel", "chain": {"steel", "hbi", "DRI reduction agent", "steel emission"},
              "unit": "t steel", "per_unit": 1.0},
    "cement": {"product": "cement", "chain": {"cement", "clinker", "cement heat", "cement emission"},
               "unit": "t cement", "per_unit": 1.0},
}
CATEGORY = {
    "AC": "electricity", "low voltage": "electricity", "H2": "hydrogen", "gas": "methane",
    "coal": "coal", "lignite": "coal", "solid biomass": "solid biomass", "oil": "oil",
    "methanol": "methanol", "urban central heat": "heat",
    "co2": "CO2 emitted (CO2 price)", "co2 stored": "CO2 captured (disposal)",
}


def chain_links(n, chain):
    bc = n.buses.carrier
    mask = pd.Series(False, index=n.links.index)
    for i in range(6):
        col = f"bus{i}"
        if col in n.links.columns:
            mask |= n.links[col].map(bc).isin(chain)
    return n.links.index[mask]


rows = []
files = sorted(f for p in patterns for f in glob.glob(f"{p}/networks/solved_*.nc"))
for f in files:
    run = f.split("/")[-3]
    year = int(re.search(r"solved_(\d{4})", f).group(1))
    n = pypsa.Network(f)
    w = n.snapshot_weightings.objective
    mp = n.buses_t.marginal_price
    bc = n.buses.carrier
    for prod, spec in PRODUCTS.items():
        L = chain_links(n, spec["chain"])
        if L.empty:
            continue
        acc = {}
        output = 0.0
        for i in range(6):
            col = f"bus{i}"
            if col not in n.links.columns or f"p{i}" not in n.links_t:
                continue
            pt = n.links_t[f"p{i}"]
            for l in L:
                bus = n.links.at[l, col]
                if not isinstance(bus, str) or not bus or l not in pt.columns:
                    continue
                car = bc.get(bus, "")
                flow = pt[l]
                if car == spec["product"]:
                    output += float((-flow).clip(lower=0).mul(w).sum())
                    continue
                if bus not in mp.columns:
                    continue
                if car == "co2":  # 2026-12-01: split emissions (cost) from biogenic carbon uptake (credit)
                    for cat, part in (("CO2 emitted (CO2 price)", flow.clip(upper=0)),
                                      ("biogenic carbon taken up (credit at CO2 price)", flow.clip(lower=0))):
                        acc[cat] = acc.get(cat, 0.0) + float((part * mp[bus] * w).sum())
                    continue
                eur = float((flow * mp[bus] * w).sum())
                cat = "internal" if car in spec["chain"] else CATEGORY.get(car, f"other ({car})")
                acc[cat] = acc.get(cat, 0.0) + eur
        vom = float((n.links.loc[L, "marginal_cost"] * n.links_t.p0[L.intersection(n.links_t.p0.columns)]).mul(w, axis=0).sum().sum())
        acc["variable operating cost"] = acc.get("variable operating cost", 0.0) + vom
        # capital_cost is per unit of bus0 capacity (p_nom is at bus0), so
        # capital_cost x capacity is EUR/yr whatever bus0 is; the EUR are summed
        # over the chain and divided by the output at the product bus.
        #   installed: capital_cost x p_nom_opt (all plants present, incl. idle)
        #   used:      capital_cost x mean bus0 flow over the year (capacity in
        #              use, as if run at full load; removes idle capacity)
        capex_inst = float((n.links.loc[L, "capital_cost"] * n.links.loc[L, "p_nom_opt"]).sum())
        Lp = L.intersection(n.links_t.p0.columns)
        mean_p0 = n.links_t.p0[Lp].clip(lower=0).mul(w, axis=0).sum() / w.sum()
        capex_used = float((n.links.loc[Lp, "capital_cost"] * mean_p0).sum())
        acc["plant capital cost"] = acc.get("plant capital cost", 0.0) + capex_used
        acc["memo: plant capital cost installed"] = capex_inst
        units = output * spec["per_unit"] if prod == "ammonia" else output
        for cat, eur in acc.items():
            rows.append({"run": run, "year": year, "product": prod, "unit": spec["unit"], "output": units,
                         "category": cat, "EUR": eur, "EUR_per_unit": eur / units if units > 0 else float("nan")})
        tot = sum(v for k, v in acc.items() if k != "internal" and not k.startswith("memo"))
        print(run, year, prod, f"output {units/1e6:.1f} M{spec['unit']}, energy cost {tot/units if units else float('nan'):.0f} EUR/{spec['unit']}, internal {acc.get('internal',0)/units if units else 0:.1f}", flush=True)
pd.DataFrame(rows).to_csv(out, index=False)
print("wrote", out)
