"""
Dispatch-only price-shock sensitivity (2026-12-01), Supplemental Note S16.

For each solved network (one planning year), all capacities are fixed at their
optimal values and operation is re-optimised with higher prices of fossil gas,
crude oil, hard coal and lignite (coal and lignite at the same level). The
higher prices apply to all fossil fuels, domestic and imported.
All constraints of the capacity optimisation stay active: the native PyPSA
global constraints stored in the network (per-fuel security limits,
aggregate fossil limit, CO2 storage limit, ...) and the custom ones of
solve_network.py, re-added from the stored GlobalConstraint rows
(CO2 atmosphere limit, like-for-like, total import cap). The other custom
constraints only act on extendable capacity and drop out.

Run on the cluster from the pypsa-eur root (Gurobi, as the capacity runs):
  pixi run python text_docs/energy_independency_paper/scripts/dispatch_price_shock.py \
      --year 2035 --out text_docs/dispatch_price_shock_2035.csv results/main_a1 results/main_bf1 results/main_bt1

Output: one row per run and case: prices, operating cost (total and by
carrier), fossil supply (TWh), and the duals of the climate constraints.
Also <out>_congestion.csv (per run, case and network) and <out>_congestion_lines.csv
(per branch): congestion of the power grid and the gas, H2 and CO2 pipelines in the
re-optimised dispatch, as in grid_congestion.py; <out>_nodal_prices.csv (per run, case and
bus: mean and maximum shadow price, load and its cost). With --save-dir, every solved dispatch
network is exported as <save-dir>/<run>_<year>_<case>.nc (about 18 MB each).
"""
import argparse
import os
import sys

import pandas as pd
import pypsa
import yaml

sys.path.insert(0, os.getcwd())
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from grid_congestion import congestion, nodal_prices  # noqa: E402
from scripts.solve_network import (  # noqa: E402
    add_co2_atmosphere_constraint,
    add_fossil_import_cap_constraint,
    add_like_for_like_constraint,
    add_load_balance_components,
)

# EUR/MWh of fuel; None = keep the model price
CASES = {
    "model": {},
    "shock_60": {"gas": 60.0, "oil primary": 60.0, "coal": 17.0, "lignite": 17.0},
    "shock_120": {"gas": 120.0, "oil primary": 120.0, "coal": 33.0, "lignite": 33.0},
}
# gas x oil grid (2026-12-01): coal and lignite at model prices, so the grid isolates gas and oil;
# run with --cases grid (all 8 points besides "model"); names grid_g<gas>_o<oil>, "m" = model price
for _g in (None, 60.0, 120.0):
    for _o in (None, 60.0, 120.0):
        if _g is None and _o is None:
            continue
        CASES[f"grid_g{int(_g) if _g else 'm'}_o{int(_o) if _o else 'm'}"] = {
            **({"gas": _g} if _g else {}), **({"oil primary": _o} if _o else {})}
DEFAULT_CASES = ["model", "shock_60", "shock_120"]
FUELS = ["gas", "oil primary", "coal", "lignite"]
# Paper v10 (2026-12-03): fuels raised one at a time, and all together, at a low and a high level (EUR/MWh).
#   gas 60 / 120 (about x2 / x4), hard coal linked to gas (17 / 33), oil 60 / 120, lignite never shocked (not traded).
#   Solid biomass: the European supply price of both kinds (sustainable 17.33, unsustainable 15.24) is set to the same price,
#   2.5 x 17.33 = 43.3 (low) or 83.3 (high), and the import (store price) keeps the model-case offset to it
#   (54 - 17.33 = 36.67): 80 (low) / 120 (high). The bus price of the European biomass follows from the balance.
# Run with --cases v10 (model + 8 cases).
STORE_FUELS = ["solid biomass import"]
BIO_DOMESTIC = ["solid biomass", "unsustainable solid biomass"]
BIO_OFFSET = 54.0 - 17.3312


def _bio(p_eu):
    return {"solid biomass": p_eu, "unsustainable solid biomass": p_eu, "solid biomass import": p_eu + BIO_OFFSET}


LEVELS = {"lo": {"gas": 60.0, "coal": 17.0, "oil": 60.0, "bio": 2.5 * 17.3312},
          "hi": {"gas": 120.0, "coal": 33.0, "oil": 120.0, "bio": 120.0 - BIO_OFFSET}}
for _k, _L in LEVELS.items():
    CASES[f"v10_gas_{_k}"] = {"gas": _L["gas"], "coal": _L["coal"]}
    CASES[f"v10_oil_{_k}"] = {"oil primary": _L["oil"]}
    CASES[f"v10_bio_{_k}"] = _bio(_L["bio"])
    CASES[f"v10_all_{_k}"] = {"gas": _L["gas"], "coal": _L["coal"], "oil primary": _L["oil"], **_bio(_L["bio"])}
V10_CASES = ["model"] + [f"v10_{f}_{k}" for k in ("lo", "hi") for f in ("gas", "oil", "bio", "all")]

# Paper v11 (2026-12-12): shock map for the response-surface fit dC ~ q'dp + 1/2 dp'H dp (writing/price_shocks/).
# Shocks are relative to each network's own base price and apply to the whole supply (domestic and imported:
# European producers could export, the world price is their opportunity cost). ("x", m): price x m (gas, oil).
# Biomass ("x", m): the same increment on domestic and imported solid biomass, dp = (m - 1) x the import price,
# so the import premium (transport cost and emissions of a low-density fuel) stays constant. ("+", d): price + d
# EUR/MWh, used for the 2022 case at its real historical increments (gas +126, oil +14 EUR/MWh, World Bank Pink
# Sheet annual averages 2022 vs 2018-2019, real 2025 EUR; biomass at base). Coal and lignite at base price.
V11_SPEC = {
    "model": {},
    # 2026-12-13: x2 and x4 for every fuel (wider range for the slopes), pairs and triple at x4, triple at x2
    "v11_g2": {"gas": ("x", 2.0)}, "v11_o2": {"oil": ("x", 2.0)}, "v11_b2": {"bio": ("x", 2.0)},
    "v11_g4": {"gas": ("x", 4.0)}, "v11_o4": {"oil": ("x", 4.0)}, "v11_b4": {"bio": ("x", 4.0)},
    "v11_go4": {"gas": ("x", 4.0), "oil": ("x", 4.0)},
    "v11_gb4": {"gas": ("x", 4.0), "bio": ("x", 4.0)},
    "v11_ob4": {"oil": ("x", 4.0), "bio": ("x", 4.0)},
    "v11_gob2": {"gas": ("x", 2.0), "oil": ("x", 2.0), "bio": ("x", 2.0)},
    "v11_gob4": {"gas": ("x", 4.0), "oil": ("x", 4.0), "bio": ("x", 4.0)},
    "v11_2022": {"gas": ("+", 126.0), "oil": ("+", 14.0)},
}
V11_CASES = list(V11_SPEC)
# v14 (2026-12-26): gas-heavy cases, so that gas is solved over the same range as oil (the x4 cases reach about +125
# EUR/MWh on oil but only about +75 on gas, the model gas price being lower); absolute increments, real 2025 EUR/MWh.
V14_SPEC = {
    "v14_g65": {"gas": ("+", 65.0)},
    "v14_g130": {"gas": ("+", 130.0)},
    "v14_g130o40": {"gas": ("+", 130.0), "oil": ("+", 40.0)},
    "v14_g130b2": {"gas": ("+", 130.0), "bio": ("x", 2.0)},
}
V14_CASES = list(V14_SPEC)
SHOCK_SPEC = {**V11_SPEC, **V14_SPEC}
for _c in V11_CASES + V14_CASES:
    CASES.setdefault(_c, {})


def _shift(mc, rule):
    kind, v = rule
    return mc * v if kind == "x" else mc + v


def apply_v11(n, spec):
    """Apply a v11 shock relative to the network's own prices (see V11_SPEC)."""
    for key, carrier in (("gas", "gas"), ("oil", "oil primary")):
        if key in spec:
            g = n.generators.index[n.generators.carrier == carrier]
            n.generators.loc[g, "marginal_cost"] = _shift(n.generators.loc[g, "marginal_cost"], spec[key])
    if "bio" in spec:
        st = n.stores.index[n.stores.carrier.isin(STORE_FUELS)]
        kind, v = spec["bio"]
        p_imp = float(n.stores.loc[st, "marginal_cost"].mean()) if len(st) else 54.0
        d = (v - 1.0) * p_imp if kind == "x" else v
        g = n.generators.index[n.generators.carrier.isin(BIO_DOMESTIC)]
        n.generators.loc[g, "marginal_cost"] = n.generators.loc[g, "marginal_cost"] + d
        n.stores.loc[st, "marginal_cost"] = n.stores.loc[st, "marginal_cost"] + d


CONFIGS = ("config/config.default.yaml", "config/config.ei_base.yaml",
           "config/config.weekend_batch_50_1095seg.yaml")  # same chain as the capacity runs


def solver_options():
    opts = {}
    for f in CONFIGS:
        c = yaml.safe_load(open(f)) or {}
        opts.update(((c.get("solving") or {}).get("solver_options") or {}).get("gurobi-default", {}) or {})
    return opts


def model_options():
    """Operation-model options of the capacity runs, as solve_network.collect_kwargs passes them
    (grid losses as secants, linearised unit commitment). Without them the dispatch moves power
    without losses and is cheaper than the capacity run (tested 2026-12-01: tr_a1 2035, -1.8 %)."""
    o = {}
    for f in CONFIGS:
        c = yaml.safe_load(open(f)) or {}
        o.update(((c.get("solving") or {}).get("options") or {}))
    return {"transmission_losses": o.get("transmission_losses", False),
            "linearized_unit_commitment": o.get("linearized_unit_commitment", False)}


# Slack instead of cleaning residual capacities (2026-12-01). Fixing the capacities of a barrier solution
# (no crossover, tolerance ~1e-5) exactly can leave numerical hairlines: must-run links fixed at ~1e-6 MW
# at buses without demand (GB industrial heat, tr_a1) or a demand short by ~4e-6 (ME0 steel, imp_b1).
# No cleanup threshold fits every network (1e-2 removed needed capacities, 1e-4 still left hairlines).
# Instead every bus gets load shedding and a load sink at PyPSA-Eur's default cost, with PyPSA-Eur's own
# add_load_balance_components; their use is reported and must stay at numerical-dust level.
SLACK = {"enable": True, "all_carriers": True, "carriers": {}, "default_cost": 1e5}
# No slack on land buses (unit "ha"): their outgoing links convert land into fuel with factors up to
# 638 092 MWh/ha (NO0 "1G land", a data artefact of a near-zero land area), so slack land at 1e5 EUR/ha
# would create fuel at ~0.2 EUR/MWh (93 TWh of bioliquids in Norway at 120/120 in a first test).
# All other bus types convert with factors <= 7.7 (checked 2026-12-01).
NO_SLACK_UNITS = ("ha",)
CAP_TOL = 1e-4  # only used by the (no longer called) zero_residual_capacities


def zero_residual_capacities(n):
    """Set optimal capacities below CAP_TOL to zero before fixing them. Links with a must-run
    minimum (p_min_pu > 0, e.g. industrial heat) built at ~1e-6 MW would otherwise have to run
    at 80 % of that residue at buses without demand, which makes the dispatch infeasible."""
    count = 0
    for c, attr in [("Generator", "p_nom"), ("Link", "p_nom"), ("Line", "s_nom"),
                    ("StorageUnit", "p_nom"), ("Store", "e_nom")]:
        df = n.static(c)
        ext = df[f"{attr}_extendable"]
        small = ext & (df[f"{attr}_opt"].abs() < CAP_TOL)
        df.loc[small, f"{attr}_opt"] = 0.0
        count += int(small.sum())
    return count


def extra_functionality(n, sns):
    # Grid losses: PyPSA bounds the loss of a branch from above by r * (s_max_pu * s_nom_max)^2, with
    # s_nom instead of s_nom_max for non-extendable branches. The secant approximation overestimates
    # the losses, so with fixed lines the upper bound derates every line near full loading. In the
    # capacity run the lines are extendable and the bound (with s_nom_max) never binds; removing it
    # here reproduces the loss model of the capacity run (found 2026-12-01: b-fuel/b-total 2035 had
    # 0.4-0.7 TWh of shedding in importing regions SK, HU, IT, PL with it).
    for name in ("Line-loss_upper", "Transformer-loss_upper"):
        if name in getattr(n.model.constraints, "data", {}):
            n.model.remove_constraints(name)
    add_co2_atmosphere_constraint(n, sns)
    add_like_for_like_constraint(n, sns)
    add_fossil_import_cap_constraint(n, sns)


CUSTOM_TYPES = ("co2_atmosphere", "like_for_like", "fossil_import_cap")


def check_custom_constraints(n, ref_mu):
    """For every custom GlobalConstraint stored in the network, record whether it is in the linopy
    model of the dispatch and its dual, next to the dual of the capacity run (ref_mu)."""
    out = {}
    cons = n.model.constraints
    names = set(getattr(cons, "data", {}).keys()) or set(cons)
    for name, t in n.global_constraints.type.items():
        if t not in CUSTOM_TYPES:
            continue
        key = f"GlobalConstraint-{name}"
        out[f"in_model_{name}"] = key in names
        out[f"mu_capacity_run_{name}"] = float(ref_mu.get(name, float("nan")))
        if key in names:
            dual = n.model.constraints[key].dual
            out[f"mu_dispatch_{name}"] = float(dual.values.sum()) if dual is not None else float("nan")
    return out


def summarise(n, run, year, case, prices):
    w = n.snapshot_weightings.generators
    row = {"run": run, "year": year, "case": case, **{f"price_{k}": v for k, v in prices.items()}}
    opex = n.statistics.opex(groupby="carrier").groupby(level="carrier").sum() / 1e9
    row["opex_bn"] = float(opex.drop("load", errors="ignore").sum())  # without the slack
    sl = n.generators.index[n.generators.carrier == "load"]
    if len(sl):
        e = n.generators_t.p[sl].mul(w, axis=0).abs().sum()
        row["slack_shedding_MWh"] = float(e[n.generators.loc[sl, "sign"] > 0].sum())
        row["slack_sink_MWh"] = float(e[n.generators.loc[sl, "sign"] < 0].sum())
        row["slack_cost_bn"] = float(opex.get("load", 0.0))
        used = e[e > 1e-3].sort_values(ascending=False)
        row["slack_top"] = "; ".join(f"{k}: {v:.3g}" for k, v in used.head(5).items())
    row["capex_bn"] = float(n.statistics.capex().sum() / 1e9)
    for f in FUELS:
        g = n.generators.index[n.generators.carrier == f]
        twh = float(n.generators_t.p[g].mul(w, axis=0).sum().sum() / 1e6) if len(g) else 0.0
        row[f"{f}_TWh"] = twh
        row[f"{f}_cost_bn"] = float((n.generators_t.p[g].mul(w, axis=0) * n.generators.loc[g, "marginal_cost"]).sum().sum() / 1e9) if len(g) else 0.0
    for f in STORE_FUELS:  # imported solid biomass: use and cost at the store price
        st = n.stores.index[n.stores.carrier == f]
        if len(st):
            pst = n.stores_t.p[st].clip(lower=0).mul(w, axis=0)
            row[f"{f}_TWh"] = float(pst.sum().sum() / 1e6)
            row[f"{f}_cost_bn"] = float((pst * n.stores.loc[st, "marginal_cost"]).sum().sum() / 1e9)
    gb = n.generators.index[n.generators.carrier.isin(["solid biomass", "unsustainable solid biomass"])]
    row["solid biomass domestic_TWh"] = float(n.generators_t.p[gb].mul(w, axis=0).sum().sum() / 1e6) if len(gb) else 0.0
    row["solid biomass domestic_cost_bn"] = float((n.generators_t.p[gb].mul(w, axis=0) * n.generators.loc[gb, "marginal_cost"]).sum().sum() / 1e9) if len(gb) else 0.0
    bb = n.buses.index[n.buses.carrier == "solid biomass"]
    if len(bb) and len(n.buses_t.marginal_price.columns):
        mp = n.buses_t.marginal_price.reindex(columns=bb).dropna(axis=1, how="all")
        row["price_biomass_bus"] = float(mp.mul(w, axis=0).sum().sum() / (w.sum() * max(len(mp.columns), 1)))
    gc = n.global_constraints
    for name in gc.index:
        if str(name).startswith(("CO2Limit", "like_for_like", "fossil_import_cap", "energy_limit_security", "co2_sequestration")):
            row[f"mu_{name}"] = float(gc.at[name, "mu"])
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", type=int, default=2035)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cases", nargs="*", default=DEFAULT_CASES,
                    help='case names, "grid" for the 8 gas x oil grid points, "v10", "v11" or "v14" for the paper cases')
    ap.add_argument("--save-dir", default=None, help="export each solved dispatch network here")
    ap.add_argument("runs", nargs="+")
    a = ap.parse_args()
    if a.cases == ["grid"]:
        a.cases = [c for c in CASES if c.startswith("grid_")]
    elif a.cases == ["v10"]:
        a.cases = V10_CASES
    elif a.cases == ["v11"]:
        a.cases = V11_CASES
    elif a.cases == ["v14"]:
        a.cases = V14_CASES
    opts = solver_options()
    mopts = model_options()
    print("model options", mopts, flush=True)
    rows, cong_rows, cong_lines, nodal = [], [], [], []
    if a.save_dir:
        os.makedirs(a.save_dir, exist_ok=True)
    cong_out = a.out.replace(".csv", "_congestion.csv")
    for r in a.runs:
        run = r.rstrip("/").split("/")[-1]
        for case in a.cases:
            n = pypsa.Network(f"{r}/networks/solved_{a.year}.nc")
            ref_opex = float(n.statistics.opex().sum() / 1e9)  # as solved in the capacity optimisation
            ref_by_carrier = n.statistics.opex(groupby="carrier").groupby(level="carrier").sum() / 1e9
            ref_mu = n.global_constraints.mu.copy()
            n.optimize.fix_optimal_capacities()
            add_load_balance_components(n, SLACK, sign=1)   # load shedding
            add_load_balance_components(n, SLACK, sign=-1)  # load sinks
            sl = n.generators.index[(n.generators.carrier == "load")
                                    & n.generators.bus.map(n.buses.unit).isin(NO_SLACK_UNITS)]
            n.remove("Generator", sl)
            prices = {}
            if case in SHOCK_SPEC:
                apply_v11(n, SHOCK_SPEC[case])
            for f in FUELS:
                g = n.generators.index[n.generators.carrier == f]
                if f in CASES[case]:
                    n.generators.loc[g, "marginal_cost"] = CASES[case][f]
                prices[f] = float(n.generators.loc[g, "marginal_cost"].mean()) if len(g) else float("nan")
            for f in BIO_DOMESTIC:  # European biomass supply price (both kinds set to the same price)
                g = n.generators.index[n.generators.carrier == f]
                if f in CASES[case] and len(g):
                    n.generators.loc[g, "marginal_cost"] = CASES[case][f]
            prices["solid biomass domestic"] = float(n.generators.loc[n.generators.index[n.generators.carrier == "solid biomass"],
                                                                       "marginal_cost"].mean())
            for f in STORE_FUELS:
                st = n.stores.index[n.stores.carrier == f]
                if f in CASES[case]:
                    n.stores.loc[st, "marginal_cost"] = CASES[case][f]
                prices[f] = float(n.stores.loc[st, "marginal_cost"].mean()) if len(st) else float("nan")
            # include_objective_constant=False: with all capacities fixed, the investment cost is one large
            # constant; as a variable it worsens the numerics (tr_b1 2035 stopped "suboptimal" with it)
            status, cond = n.optimize(solver_name="gurobi", solver_options=opts, **mopts,
                                      extra_functionality=extra_functionality, assign_all_duals=True,
                                      include_objective_constant=False)
            row = summarise(n, run, a.year, case, prices)
            chk = check_custom_constraints(n, ref_mu)
            row.update(chk)
            print("custom constraints:", {k: (round(v, 2) if isinstance(v, float) else v) for k, v in chk.items()}, flush=True)
            row.update({"status": status, "condition": cond, "opex_capacity_run_bn": ref_opex})
            rows.append(row)
            if status == "ok":
                tot, lines = congestion(n)
                key = {"run": run, "year": a.year, "case": case}
                cong_rows += [{**key, **t} for t in tot]
                cong_lines += [{**key, **x} for x in lines]
                pd.DataFrame(cong_rows).to_csv(cong_out, index=False)
                pd.DataFrame(cong_lines).to_csv(cong_out.replace(".csv", "_lines.csv"), index=False)
                nodal.append(nodal_prices(n).assign(run=run, year=a.year, case=case))
                pd.concat(nodal).to_csv(a.out.replace(".csv", "_nodal_prices.csv"), index=False)
                if a.save_dir:
                    n.export_to_netcdf(f"{a.save_dir}/{run}_{a.year}_{case}.nc")
                print("congestion:", {t["network"]: (round(100 * t["share_energy_at_limit"], 1), round(t["congestion_rent_bn"], 2))
                                      for t in tot}, flush=True)
            if case == "model" and status == "ok":  # where does the dispatch differ from the capacity run?
                new_by_carrier = n.statistics.opex(groupby="carrier").groupby(level="carrier").sum() / 1e9
                d = pd.concat({"capacity_run": ref_by_carrier, "dispatch": new_by_carrier}, axis=1).fillna(0)
                d["diff"] = d.dispatch - d.capacity_run
                d = d.reindex(d["diff"].abs().sort_values(ascending=False).index)
                d.round(3).to_csv(a.out.replace(".csv", f"_opexdiff_{run}.csv"))
                print(d.head(12).round(2).to_string(), flush=True)
            print(run, a.year, case, status, cond, f"opex {row['opex_bn']:.1f} bn (capacity run {ref_opex:.1f})",
                  f"| slack shedding {row.get('slack_shedding_MWh', 0):.3g} MWh, sink {row.get('slack_sink_MWh', 0):.3g} MWh,"
                  f" top: {row.get('slack_top', '')}", flush=True)
            pd.DataFrame(rows).to_csv(a.out, index=False)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
