"""
Non-fossil share of the pooled fuels (2026-12-29): oil (liquid hydrocarbons), gas (methane) and methanol, per run and
horizon, for the uniform attribution of the policy-profile figure: every user of a pool gets the pool's non-fossil
share, so no sector can exceed 100 %.

Same method as final_demand_by_sector.bus_share: the share of the bus supply, weighted by the snapshot weightings.
- oil: fossil = oil refining (fossil crude); Fischer-Tropsch, biomass-to-liquid, electrobiofuels and bioliquids are
  non-fossil.
- gas: fossil = the gas generators (fossil supply); biogas upgrading and Sabatier are non-fossil.
- methanol: fossil = grey methanol (from gas) times the fossil share of gas; methanolisation (hydrogen and captured
  CO2) and biomass-to-methanol are non-fossil, as synthetic and biogenic oil are.

    pixi run python text_docs/energy_independency_paper/scripts/pool_shares_v14.py out.csv results/early_v12 ...
"""
import sys

import pandas as pd
import pypsa


def supply_by_carrier(n, w, fuel):
    """Annual supply into the buses of a fuel, by the carrier of the supplying link or generator (MWh)."""
    buses = n.buses.index[n.buses.carrier == fuel]
    out = {}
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
        for c, x in v.groupby(n.links.loc[v.index, "carrier"]).sum().items():
            out[c] = out.get(c, 0.0) + x
    G = n.generators.index[n.generators.bus.isin(buses)]
    gv = (n.generators_t.p[G].mul(w, axis=0)).sum()
    for c, x in gv.groupby(n.generators.loc[G, "carrier"]).sum().items():
        out[f"generator {c}"] = out.get(f"generator {c}", 0.0) + x
    return pd.Series(out, dtype=float)


out, runs = sys.argv[1], sys.argv[2:]
rows = []
for r in runs:
    run = r.rstrip("/").split("/")[-1]
    for y in [2025, 2030, 2035, 2040, 2045, 2050]:
        n = pypsa.Network(f"{r}/networks/solved_{y}.nc")
        w = n.snapshot_weightings.generators
        oil, gas, meoh = (supply_by_carrier(n, w, f) for f in ("oil", "gas", "methanol"))
        f_oil = oil.get("oil refining", 0.0) / oil.sum() if oil.sum() > 0 else 1.0
        f_gas = gas.get("generator gas", 0.0) / gas.sum() if gas.sum() > 0 else 1.0   # as bus_share: generators of carrier gas
        f_meoh = meoh.get("grey methanol", 0.0) * f_gas / meoh.sum() if meoh.sum() > 0 else 1.0
        rows.append({"run": run, "year": y, "nonfossil_oil": 1 - f_oil, "nonfossil_gas": 1 - f_gas, "nonfossil_methanol": 1 - f_meoh,
                     "oil_TWh": oil.sum() / 1e6, "gas_TWh": gas.sum() / 1e6, "methanol_TWh": meoh.sum() / 1e6,
                     "methanol_by_route": "; ".join(f"{c} {v / 1e6:.1f}" for c, v in meoh.sort_values(ascending=False).items() if v > 1e3)})
        print(rows[-1], flush=True)
pd.DataFrame(rows).to_csv(out, index=False)
print("wrote", out)
