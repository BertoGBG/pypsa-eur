"""
Diagnose why the fixed-capacity dispatch of a solved myopic network is
infeasible (2026-12-01). One network, original prices, three variants:
  A: as dispatch_price_shock.py, DualReductions=0 (infeasible vs unbounded), IIS printed if infeasible
  B: without the custom constraints (CO2 atmosphere, like-for-like, import cap)
  C: as A, with all fixed capacities raised by a relative 1e-4
Usage (cluster, pypsa-eur root):
  pixi run python text_docs/energy_independency_paper/scripts/debug_dispatch_fixed.py results/tr_a1 2035
"""
import os
import sys

import pypsa

sys.path.insert(0, os.getcwd())
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dispatch_price_shock import extra_functionality, model_options, solver_options, zero_residual_capacities  # noqa: E402
import dispatch_price_shock as dps  # noqa: E402

run, year = sys.argv[1], int(sys.argv[2])
base = solver_options()
print("solver options", base, flush=True)


def load(scale=1.0, tol=None):
    n = pypsa.Network(f"{run}/networks/solved_{year}.nc")
    if tol is not None:
        dps.CAP_TOL = tol
        print("zeroed", zero_residual_capacities(n), "capacities below", tol, flush=True)
    n.optimize.fix_optimal_capacities()
    if scale != 1.0:
        for c, attr in [("Generator", "p_nom"), ("Link", "p_nom"), ("Line", "s_nom"), ("StorageUnit", "p_nom"),
                        ("Store", "e_nom")]:
            df = n.static(c)
            df[attr] = df[attr] * scale
    return n


# F: as dispatch_price_shock.py (zeroing at 1e-4, model options), IIS if infeasible
# G: as F without the custom constraints (isolates the import cap / like-for-like / CO2 atmosphere)
# H: as the capacity run in operation: no cleanup, no slack, all constraints, model options; IIS if infeasible
for label, scale, extra, tol in [("H", 1.0, True, None)]:
    n = load(scale, tol)
    opts = dict(base, DualReductions=0)
    status, cond = n.optimize(solver_name="gurobi", solver_options=opts, **model_options(),
                              extra_functionality=extra_functionality if extra else None)
    print(f"VARIANT {label}: status={status} condition={cond}", flush=True)
    if cond == "infeasible":
        try:
            n.model.print_infeasibilities()
        except Exception as e:  # noqa: BLE001
            print("IIS failed:", e, flush=True)
    if status == "ok":
        print(f"VARIANT {label} solves: opex {float(n.statistics.opex().sum() / 1e9):.1f} bn", flush=True)
        break
