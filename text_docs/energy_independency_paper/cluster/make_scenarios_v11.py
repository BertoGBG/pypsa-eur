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
# - land transport: zero-emission share of new vehicles in Europe pinned (floor = ceiling) at the CO2 standards in force
#   (42 % of the 2026-30 sales, 82 % of 2031-35, 100 % after); the fleet follows from the planned renewal (5 %/yr);
# - aviation (ReFuelEU), shipping (FuelEU), industrial hydrogen (RED III): policy_mandates, three constraints on the
#   production of non-fossil fuels and electrolytic hydrogen (add_policy_mandates in solve_network), shares from
#   config.default.yaml, none in 2025 so that all runs share the base year.
cp = copy.deepcopy(out["ui_v11"])
lte = cp.setdefault("sector", {}).setdefault("land_transport_endogenous", {})
# 2026-12-14 (land transport after Zeyen et al. 2025 / PyPSA-Eur PR #960, adjusted): the law is a Europe-wide minimum
# zero-emission share of new vehicles in all runs (config default); here the market follows it exactly (floor =
# ceiling), the fleet path follows from the planned renewal of 5 %/yr. Replaces the fleet pin of the first attempts.
defaults = yaml.safe_load(open("config/config.default.yaml"))
lte["max_zero_emission_sales_share"] = dict(defaults["sector"]["land_transport_endogenous"]["min_zero_emission_sales_share"])
# no early scrapping: current EU policy has no scrappage scheme; vehicles leave only at the end of their life
lte["early_retirement"] = False
cp["policy_mandates"] = {"enable": True} | {k: {**v, 2025: 0.0} for k, v in defaults["policy_mandates"].items() if k.endswith("_share")}
out["ui_current_policies"] = cp
# 2026-12-14: test of the adjusted land transport (planned renewal 5 %/yr, cap 6 %/yr, Europe-wide sales floor) on
# independence by 2036 under its own name, so that the v11 results stay as they are
out["early_v12test"] = copy.deepcopy(out["early_v11"])
# 2026-12-14 night: the final land-transport design (retirement between 10 and 20 years, residual value zero at 20) in
# parallel to the test with zero value at 15 years (early_v12test, ui_current_policies, job 13035492)
out["early_v12r20"] = copy.deepcopy(out["early_v11"])
out["ui_current_policies_r20"] = copy.deepcopy(out["ui_current_policies"])
# 2026-12-14 late: final design (leave at 20, early scrapping at residual value, market cap 6.7 %/yr = 20 M cars/yr)
out["early_v12cap"] = copy.deepcopy(out["early_v11"])
# 2026-12-14: v12 production runs (final land transport, defaults of config.default.yaml): reference with unlimited
# imports incl. biomass (ui_v12), independence by 2050/2045/2040/2036, and ui_current_policies as the second reference.
# Not run in v12: unlimited imports without biomass imports, no-cap sensitivity; per-fuel case later.
for imp in ("ui", "late", "ind2045", "ind2040", "early"):
    out[f"{imp}_v12"] = copy.deepcopy(out[f"{imp}_v11"])


def lt_current_policies(x):
    """Land transport at current policies: zero-emission share of new vehicles exactly the EU standards, no early
    scrapping (no scrappage scheme), vehicles leave at 20 years."""
    lte = x.setdefault("sector", {}).setdefault("land_transport_endogenous", {})
    lte["max_zero_emission_sales_share"] = dict(defaults["sector"]["land_transport_endogenous"]["min_zero_emission_sales_share"])
    lte["early_retirement"] = False
    return x


def sector_mandates(x):
    """Aviation, shipping and industrial-hydrogen mandates (policy_mandates), none in 2025."""
    x["policy_mandates"] = {"enable": True} | {k: {**v, 2025: 0.0} for k, v in defaults["policy_mandates"].items() if k.endswith("_share")}
    return x


# 2026-12-15: (1) everything endogenous but land transport at current policies, no sector mandates: separates the
# effect of the land-transport path from that of independence; (2) current policies (mandates + land transport) with
# independence by 2050, 2045, 2040 and 2036, to see how far independence is reachable under current policies
out["ui_v12_ltcp"] = lt_current_policies(copy.deepcopy(out["ui_v12"]))
for imp, name in (("late", "cp_late_v12"), ("ind2045", "cp_ind2045_v12"), ("ind2040", "cp_ind2040_v12"), ("early", "cp_early_v12")):
    out[name] = sector_mandates(lt_current_policies(copy.deepcopy(out[f"{imp}_v12"])))


# 2026-12-15: car standards as voted by the European Parliament on 15 Dec 2026 (87.5 % CO2 cut from 2035 instead of
# 100 %; Commission proposal 90 %, Council 90 %; final law after trilogue). Zero-emission share of new vehicles: 42 % of
# the 2026-30 sales (2030 target unchanged), 55 % (2030) rising linearly to 87.5 % (2035) = 74.5 % of 2031-35, 87.5 %
# after. Variants ("_ep875") of the three current-policy runs; the 100 % runs stay.
SALES_EP875 = {2030: 0.42, 2035: 0.745, 2040: 0.875, 2045: 0.875, 2050: 0.875}


def lt_proposed(x, sales):
    lte = x.setdefault("sector", {}).setdefault("land_transport_endogenous", {})
    lte["min_zero_emission_sales_share"] = dict(sales)
    lte["max_zero_emission_sales_share"] = dict(sales)
    lte["early_retirement"] = False
    return x


out["ui_current_policies_ep875"] = sector_mandates(lt_proposed(copy.deepcopy(out["ui_v12"]), SALES_EP875))
out["ui_v12_ltcp_ep875"] = lt_proposed(copy.deepcopy(out["ui_v12"]), SALES_EP875)
out["cp_ind2045_v12_ep875"] = sector_mandates(lt_proposed(copy.deepcopy(out["ind2045_v12"]), SALES_EP875))

# 2026-12-15: v12 sensitivities (Note S11) on the two independence years of the paper, 2036 (earliest on the least-cost
# path) and 2045 (earliest under current policies): no novel CDR (afforestation, perennials, rock weathering, biochar off;
# DAC and BECCS stay), CO2 storage up to 400 Mt/yr, no LULUCF correction of the climate path, power grid x1.5 by 2050
# (the grid limit binds from 2035 in every system)
S400 = {2020: 0, 2025: 0, 2030: 64, 2035: 160, 2040: 288, 2045: 400, 2050: 400}
YEARS_S = [2025, 2030, 2035, 2040, 2045, 2050]
for imp in ("early", "ind2045"):
    base = out[f"{imp}_v12"]
    x = copy.deepcopy(base)
    x["sector"].update({"afforestation": False, "perennials": False, "rock_weathering": False, "biochar": {"enable": False}})
    out[f"cdroff_{imp}_v12"] = x
    x = copy.deepcopy(base); x["sector"]["co2_sequestration_potential"] = dict(S400)
    out[f"s400_{imp}_v12"] = x
    x = copy.deepcopy(base); x["lulucf_deviation"] = False
    out[f"lulucfoff_{imp}_v12"] = x
    x = copy.deepcopy(base); x.setdefault("electricity", {})["transmission_limit"] = {y: ("v1.0" if y == 2025 else "v1.085") for y in YEARS_S}
    out[f"grid15_{imp}_v12"] = x
# 2026-12-26: land-sink (LULUCF) correction off for the two references too, so that all four systems of the paper can be
# compared with and without it (does the oil-free, biomass-importing reference of 2050 depend on the correction?)
for base in ("ui_v12", "ui_current_policies"):
    assert out[base].get("lulucf_deviation") is True, base
    x = copy.deepcopy(out[base]); x["lulucf_deviation"] = False
    out[f"lulucfoff_{base}"] = x
open(f"{T}/scenarios_v11.yaml", "w").write(
    "# Generated by make_scenarios_v11.py (2026-12-12)\n"
    + yaml.safe_dump(out, sort_keys=False, default_flow_style=None, width=140)
)
print("wrote", f"{T}/scenarios_v11.yaml", list(out))
