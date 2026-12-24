"""
Note S15, Table tab:cp_bind (2026-12-24): the three policy-mandate constraints of add_policy_mandates (solve_network.py),
evaluated on solved networks. For each run and horizon: left-hand side (production) and right-hand side (minimum) of
  (1) E >= q (H_ind + H2-for-industry load) + H_syn
  (2) B_L >= s_av K
  (3) B_L + B_G + B_M >= s_av K + s_sh S
with the shares of the policy_mandates config of the current-policy run (the reference has none, so its minimum is
computed with the same shares for comparison). Annual energies, snapshot-weighted, TWh.
Usage (cluster, repo root): pixi run python text_docs/energy_independency_paper/scripts/policy_mandate_check_v12.py out.csv cp_run ref_run [cp_run2 ...]
"""
import sys

import pandas as pd
import pypsa

YEARS = [2030, 2035, 2040, 2045, 2050]
out, cp_runs, ref = sys.argv[1], [sys.argv[2]] + sys.argv[4:], sys.argv[3]


def shares(cfg, year):
    pm = cfg.get("policy_mandates", {}) or {}
    g = lambda k: float((pm.get(k) or {}).get(year, (pm.get(k) or {}).get(str(year), 0.0)))
    return g("aviation_sustainable_share"), g("shipping_non_fossil_share"), g("industry_rfnbo_share")


def quantities(n):
    w = n.snapshot_weightings.generators
    L = n.links

    def flow(carriers, port):
        idx = L.index[L.carrier.isin(carriers)]
        if idx.empty:
            return 0.0
        p = getattr(n.links_t, f"p{port}")[idx]
        v = p.mul(w, axis=0).sum().sum()
        return float(-v if port == 1 else v) / 1e6   # outputs at port 1 are negative in PyPSA; inputs positive

    def load(carriers):
        idx = n.loads.index[n.loads.carrier.isin(carriers)]
        if idx.empty:
            return 0.0
        return float(n.get_switchable_as_dense("Load", "p_set")[idx].mul(w, axis=0).sum().sum()) / 1e6

    return {
        "B_L": flow(["Fischer-Tropsch"], 1) + flow(["biomass to liquid", "biomass to liquid CC"], 1) + flow(["electrobiofuels"], 1),
        "B_G": flow(["biogas to gas", "biogas to gas CC", "BioSNG", "BioSNG CC", "Sabatier"], 1),
        "B_M": flow(["methanolisation", "biomass-to-methanol", "biomass-to-methanol CC"], 1),
        "E": flow(["H2 Electrolysis"], 1),
        "H_syn": flow(["Fischer-Tropsch", "methanolisation", "Sabatier"], 0) + flow(["electrobiofuels"], 2),
        "H_ind": flow(["H2 DRI", "heat500+ industry hydrogen", "heat200-500 industry hydrogen", "heat100-200 industry hydrogen"], 0)
                 + flow(["Haber-Bosch"], 2) + max(0.0, load(["H2 for industry"])),
        "K": load(["kerosene for aviation"]),
        "S": load(["shipping"]),
    }


rows = []
for cp in cp_runs:
    for y in YEARS:
        nc = pypsa.Network(f"results/{cp}/networks/solved_{y}.nc")
        s_av, s_sh, q = shares(nc.meta["snakemake_config"], y)
        for run, n in ((cp, nc), (ref, pypsa.Network(f"results/{ref}/networks/solved_{y}.nc") if cp == cp_runs[0] else None)):
            if n is None:
                continue
            Q = quantities(n)
            rows.append({"run": run, "year": y, "s_av": s_av, "s_sh": s_sh, "q": q, **Q,
                         "lhs1": Q["E"], "rhs1": q * Q["H_ind"] + Q["H_syn"],
                         "lhs2": Q["B_L"], "rhs2": s_av * Q["K"],
                         "lhs3": Q["B_L"] + Q["B_G"] + Q["B_M"], "rhs3": s_av * Q["K"] + s_sh * Q["S"]})
        print(cp, y, "done", flush=True)
df = pd.DataFrame(rows).drop_duplicates(["run", "year"])
df.round(2).to_csv(out, index=False)
print(df.round(0).to_string())
