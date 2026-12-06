"""
Merge the extractions of the 2040/2045 runs (TAG v10years: ind2040_fast, ind2045_fast, ind2045_slow, ind2040_h2slow;
data/v10years/) into the combined v10 files read by the figure scripts (data/v10/). 2026-12-06, when the paper moved
its main slow-policy case from independence by 2050 to independence by 2045.
Rows of the merged runs already in a v10 file are replaced. Industry costs: the no-credit transform of
industry_cost_no_credit.py is applied before appending to industry_energy_cost_v10_nocredit.csv.
Usage: python3 merge_v10years.py data_dir
"""
import glob
import os
import sys

import pandas as pd

src = sys.argv[1]
A, B = f"{src}/v10", f"{src}/v10years"
PAIRS = {"final_demand_v10_all.csv": "final_demand_v10years.csv", "line_loading_v10.csv": "line_loading_v10years.csv",
         "network_volumes_v10.csv": "network_volumes_v10years.csv", "nodal_prices_v10_carriers.csv": "nodal_prices_v10years_carriers.csv",
         "nodal_prices_v10_buses.csv": "nodal_prices_v10years_buses.csv", "co2_flows_v10.csv": "co2_flows_v10years.csv",
         "industry_energy_cost_v10.csv": "industry_energy_cost_v10years.csv"}


def merge(old_f, new):
    old = pd.read_csv(old_f) if os.path.exists(old_f) else new.iloc[:0]
    out = pd.concat([old[~old.run.isin(new.run.unique())], new], ignore_index=True)
    out.to_csv(old_f, index=False)
    print(f"{os.path.basename(old_f)}: +{len(new)} rows ({sorted(new.run.unique())}) -> {len(out)}")


for a, b in PAIRS.items():
    merge(f"{A}/{a}", pd.read_csv(f"{B}/{b}"))
# industry costs without carbon credits (same transform as industry_cost_no_credit.py)
d = pd.read_csv(f"{B}/industry_energy_cost_v10years.csv")
key = ["run", "year", "product", "unit", "output"]
emit = d.category.isin(["CO2 emitted (CO2 price)", "biogenic carbon taken up (credit at CO2 price)"])
net = d[emit].groupby(key, as_index=False)[["EUR", "EUR_per_unit"]].sum()
net[["EUR", "EUR_per_unit"]] = net[["EUR", "EUR_per_unit"]].clip(lower=0)
net["category"] = "CO2 emitted, net (CO2 price)"
cap = d.category == "CO2 captured (disposal)"
d.loc[cap, ["EUR", "EUR_per_unit"]] = d.loc[cap, ["EUR", "EUR_per_unit"]].clip(lower=0)
merge(f"{A}/industry_energy_cost_v10_nocredit.csv", pd.concat([d[~emit], net[d.columns]], ignore_index=True))
# run summaries
new = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f"{B}/summary_v10years_*.csv"))], ignore_index=True)
merge(f"{A}/summary_v10.csv", new)
