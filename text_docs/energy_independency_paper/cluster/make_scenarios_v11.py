"""
Paper v11 (2026-12-12): the main capacity runs with endogenous land transport, written to config/test_ei/scenarios_v11.yaml.

Decided with Marta (2026-12-12): the main reference is unlimited imports; compared with independence by 2036 (earliest),
2040, 2045 and 2050. Land transport is no longer a policy choice: the model chooses BEV / FCEV / ICE
(sector.land_transport_endogenous, defaults since 2026-12-13: soft maximum age 20 years with existing cars 20+ retired
in 2025, market cap 6 %/yr, early retirement at the residual value, chargers with a 30-year lifetime sized for all
cohorts, ACEA fleet ages as in PR #960). The only exogenous pace constraint left is the
hydrogen production ramp of the fast policy set (h2_production_growth_limit). The current-policy unlimited-import run
(ui_slow, v10, 50 nodes, exogenous transport) is kept as a sensitivity and not rerun.

Built from the v10 scenarios with the European-safe production of 2026-12-07 (make_scenarios_v10_secure2026.py, names
<imp>_fast_s26): the land_transport_*_share keys are removed and endogenous land transport is switched on. Resolution:
90 nodes, 336 h (config/test_ei/v11.yaml), to test the code before the production runs.
Names: ui_v11, early_v11, ind2040_v11, ind2045_v11, late_v11, ui_current_policies (2026-12-14), and ui_nobio_v11 (2026-12-13): the reference without solid
biomass imports, as default PyPSA-Eur (sector.solid_biomass_import.enable: false), to compare the shock exposure, and
perfuel_early_v11: independence by 2036 at the same pace for every fuel (limits per fuel, from perfuel_early_s26).
Usage (cluster, pypsa-eur root):
  pixi run python text_docs/energy_independency_paper/cluster/make_scenarios_v10_secure2026.py
  pixi run python text_docs/energy_independency_paper/cluster/make_scenarios_v11.py
"""
import copy

import yaml

T = "config/test_ei"
AGES = "text_docs/land_transport_endogenous/car_ages.csv"
s26 = yaml.safe_load(open(f"{T}/scenarios_v10_secure2026.yaml"))
out = {}
for imp in ("ui", "early", "ind2040", "ind2045", "late"):
    x = copy.deepcopy(s26[f"{imp}_fast_s26"])
    sector = x.setdefault("sector", {})
    for k in ("land_transport_electric_share", "land_transport_ice_share", "land_transport_fuel_cell_share"):
        sector.pop(k, None)
    sector["land_transport_endogenous"] = {"enable": True, "car_ages_file": AGES}
    out[f"{imp}_v11"] = x
# reference without solid biomass imports (default PyPSA-Eur); fossil imports unlimited as in ui_v11
nobio = copy.deepcopy(out["ui_v11"])
nobio.setdefault("sector", {}).setdefault("solid_biomass_import", {})["enable"] = False
out["ui_nobio_v11"] = nobio
# independence by 2036 with the same pace for every fuel (limits per fuel), from perfuel_early_s26
pf = copy.deepcopy(s26["perfuel_early_s26"])
sector = pf.setdefault("sector", {})
for k in ("land_transport_electric_share", "land_transport_ice_share", "land_transport_fuel_cell_share"):
    sector.pop(k, None)
sector["land_transport_endogenous"] = {"enable": True, "car_ages_file": AGES}
out["perfuel_early_v11"] = pf
# 2026-12-14: unlimited imports with current policies (ui_current_policies): the reference ui_v11 with the same
# endogenous options (industry heat, steel and cement routes, shipping fuels), plus the EU sector mandates in force
# (Supplemental Note on the current-policy scenario). Used ONLY in this scenario:
# - land transport: zero-emission share of the European fleet pinned (min = max, fleet average) at the path of the car CO2 standards in force
#   (zero-emission sales ~15 % in 2024, 55 % in 2030, 100 % from 2035), from a cohort model with the ACEA fleet ages
#   and the 20-year maximum age of the model: 5/15/33/57/84 %, and 100 % in 2050 like all other runs (the law alone
#   gives 96 %: the last combustion cars, sold 2031-35, retire early at their residual value); BEV vs FCEV endogenous;
# - aviation (ReFuelEU), shipping (FuelEU), industrial hydrogen (RED III): policy_mandates, three constraints on the
#   production of non-fossil fuels and electrolytic hydrogen (add_policy_mandates in solve_network), shares from
#   config.default.yaml, none in 2025 so that all runs share the base year.
ZEV_CURRENT_LAW = {2020: 0.0, 2025: 0.05, 2030: 0.15, 2035: 0.33, 2040: 0.57, 2045: 0.84, 2050: 1.0}
cp = copy.deepcopy(out["ui_v11"])
lte = cp.setdefault("sector", {}).setdefault("land_transport_endogenous", {})
lte["min_zero_emission_share"] = dict(ZEV_CURRENT_LAW)
lte["max_zero_emission_share"] = dict(ZEV_CURRENT_LAW)
# for Europe as a whole, a fleet average like the CO2 standards (2026-12-14: the per-node pin was infeasible in 2045 in
# Slovenia, whose old fleet retires in waves); 2025 stays per node as in all runs
lte["zero_emission_share_scope"] = "europe"
defaults = yaml.safe_load(open("config/config.default.yaml"))["policy_mandates"]
cp["policy_mandates"] = {"enable": True} | {k: {**v, 2025: 0.0} for k, v in defaults.items() if k.endswith("_share")}
out["ui_current_policies"] = cp
open(f"{T}/scenarios_v11.yaml", "w").write(
    "# Generated by make_scenarios_v11.py (2026-12-12)\n"
    + yaml.safe_dump(out, sort_keys=False, default_flow_style=None, width=140)
)
print("wrote", f"{T}/scenarios_v11.yaml", list(out))
