"""
Levelised cost of industrial products without carbon credits (2026-12-02, user convention):
the product pays for its net CO2 emissions and for the disposal of the CO2 it captures, but earns
nothing from removals or from selling captured CO2 (as in a levelised cost of CO2 removal, the captured
CO2 is a waste stream, not a product).
Per product, run and year (annual sums, EUR per unit of product):
  "CO2 emitted, net (CO2 price)" = max(0, CO2 emitted + biogenic carbon taken up)
      (biogenic carbon stays neutral: its uptake offsets its own emissions, but a net removal earns nothing)
  "CO2 captured (disposal)"      = max(0, CO2 captured (disposal))
Input: data/main/industry_energy_cost_main_v2.csv (industry_energy_cost.py with the CO2 split).
Output: data/main/industry_energy_cost_main_v3.csv.  Usage: python3 industry_cost_no_credit.py data_dir
"""
import sys

import pandas as pd

src = sys.argv[1]
d = pd.read_csv(f"{src}/main/industry_energy_cost_main_v2.csv")
key = ["run", "year", "product", "unit", "output"]
emit = d.category.isin(["CO2 emitted (CO2 price)", "biogenic carbon taken up (credit at CO2 price)"])
net = d[emit].groupby(key, as_index=False)[["EUR", "EUR_per_unit"]].sum()
net[["EUR", "EUR_per_unit"]] = net[["EUR", "EUR_per_unit"]].clip(lower=0)
net["category"] = "CO2 emitted, net (CO2 price)"
cap = d.category == "CO2 captured (disposal)"
d.loc[cap, ["EUR", "EUR_per_unit"]] = d.loc[cap, ["EUR", "EUR_per_unit"]].clip(lower=0)
out = pd.concat([d[~emit], net[d.columns]], ignore_index=True)
out.to_csv(f"{src}/main/industry_energy_cost_main_v3.csv", index=False)
x = lambda f: f[(f.category != "internal") & ~f.category.str.startswith("memo")].groupby(["product", "run", "year"]).EUR_per_unit.sum().unstack()[[2035, 2040, 2050]]
print("old (with credits) -> new (no credits), EUR per unit:")
print(pd.concat({"with credits": x(d.assign(EUR_per_unit=pd.read_csv(f"{src}/main/industry_energy_cost_main_v2.csv").EUR_per_unit)), "no credits": x(out)}, axis=1).round(0).to_string())
