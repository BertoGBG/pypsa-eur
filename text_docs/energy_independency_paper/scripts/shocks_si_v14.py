"""
Supplement figures and tables of the price shocks for paper v14 (2026-12-27), with the v14 response surface
(fit_shock_surface_v14.py) and the systems of v14: the functions of analyse_shocks_v12.py (ternary of one price doubling,
historical shocks replayed, shares of the system cost) run on the four main systems and the two independence cases
without the land-sink correction.
Usage (from text_docs/energy_independency_paper): python3 scripts/shocks_si_v14.py <out_dir>
"""
import importlib.util
import os
import sys

import pandas as pd

OUT = sys.argv[1] if len(sys.argv) > 1 else "figures_v14/si_shocks"
os.makedirs(OUT, exist_ok=True)
spec = importlib.util.spec_from_file_location("ash", "scripts/analyse_shocks_v12.py")
ash = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ash)
V14 = {"lulucfoff_ui_current_policies": ("current policies", "#5f6b73"),
       "ui_current_policies": ("current policies + land-sink correction", "#17a2b8"),
       "early_v12": ("independent by 2036 + land-sink correction", "#008300"),
       "ind2045_v12": ("independent by 2045 + land-sink correction", "#e69f00")}
ash.SYS.clear()
ash.SYS.update(V14)
d = ash.load("../dispatch_v12")
fit = pd.read_csv("data/shock_fit_v14.csv")
hist = pd.read_csv("data/historical_shocks_real2025.csv")
ash.fig_ternary(fit, OUT)
ash.fig_hist(fit, hist, d, OUT)
t = ash.share_table(fit, d, OUT)
t = t[t.system.isin(V14)]
t.to_csv(os.path.join(OUT, "shock_share_of_system_cost_v14.csv"), index=False)
pd.set_option("display.width", 250)
print(t[["system", "year"] + [c for c in t.columns if c.endswith(" %")]].round(1).to_string(index=False))
for f in ("shock_ternary.png", "shock_historical.png"):
    print("wrote", os.path.join(OUT, f))
