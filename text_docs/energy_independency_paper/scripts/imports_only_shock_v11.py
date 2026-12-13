"""
Imports-only view of the v11 price shocks (2026-12-13): the extra price paid on fuels produced in Europe is a transfer
to European producers, so only imported volumes count. First-order cost of a shock = sum_f dp_f * imports_f, with
imports_f = use_f - European secure production_f (fossil_import_cap_domestic of the v11 scenarios, MtCO2 / emission
factor) and, for biomass, the imported solid biomass. Compared with the whole-supply cost of the solved dispatch.
Usage: python3 imports_only_shock_v11.py <dispatch_dir> <data_dir> <out_csv>
"""
import glob
import os
import sys

import pandas as pd

EPS = {"gas": 0.198, "oil": 0.2571}
DOM_MT = {"gas": {2030: 230.3, 2035: 186.9, 2040: 151.0, 2045: 115.9, 2050: 92.4},
          "oil": {2030: 310.3, 2035: 244.4, 2040: 189.2, 2045: 138.8, 2050: 105.2}}
SHOCKS = {"2022": {"gas": 126.0, "oil": 14.0, "bio": 0.0}}
ddir, data, out = sys.argv[1:4]
rows = []
for f in sorted(glob.glob(os.path.join(ddir, "*_20[0-9][0-9].csv"))):
    d = pd.read_csv(f).set_index("case")
    m = d.loc["model"]
    y = int(m.year)
    imp = {k: max(float(m[f"{'oil primary' if k == 'oil' else k}_TWh"]) - DOM_MT[k][y] / EPS[k], 0.0) for k in ("gas", "oil")}
    imp["bio"] = float(m.get("solid biomass import_TWh", 0) or 0)
    p0 = {"gas": float(m.price_gas), "oil": float(m["price_oil primary"]), "bio": 54.01}
    r = {"system": m.run, "year": y, "imports_gas_TWh": imp["gas"], "imports_oil_TWh": imp["oil"], "imports_bio_TWh": imp["bio"]}
    for lab, dp in (("gas x2", {"gas": p0["gas"]}), ("oil x2", {"oil": p0["oil"]}), ("bio x2", {"bio": p0["bio"]}),
                    ("all x2", p0), ("2022", SHOCKS["2022"])):
        r[f"imports-only {lab} bn"] = sum(dp.get(k, 0.0) * imp[k] for k in imp) / 1e3
    for c, lab in (("v11_gob2", "all x2"), ("v11_2022", "2022")):
        r[f"whole-supply {lab} bn"] = float(d.loc[c, "opex_bn"] - m.opex_bn)
    rows.append(r)
t = pd.DataFrame(rows).sort_values(["system", "year"])
s = pd.concat([pd.read_csv(f) for f in glob.glob(os.path.join(data, "summary_v11_*.csv"))])
cost = s.pivot_table(index="year", columns="run", values="system_cost_bn")
t["premium_bn"] = [cost.at[y, sy] - cost.at[y, "ui_v11"] for sy, y in zip(t.system, t.year)]
ref = t[t.system == "ui_v11"].set_index("year")
for lab in ("imports-only 2022", "whole-supply 2022", "imports-only all x2", "whole-supply all x2"):
    t[f"avoided {lab} bn"] = [ref.at[y, f"{lab} bn"] - v for y, v in zip(t.year, t[f"{lab} bn"])]
    t[f"break-even {lab} per yr"] = t.premium_bn / t[f"avoided {lab} bn"].where(t[f"avoided {lab} bn"] > 0)
t.to_csv(out, index=False)
pd.set_option("display.width", 250)
show = ["system", "year", "imports_gas_TWh", "imports_oil_TWh", "imports_bio_TWh", "premium_bn",
        "avoided imports-only 2022 bn", "avoided whole-supply 2022 bn", "break-even imports-only 2022 per yr",
        "break-even whole-supply 2022 per yr", "avoided imports-only all x2 bn", "avoided whole-supply all x2 bn"]
print(t[show].round(2).to_string(index=False))
