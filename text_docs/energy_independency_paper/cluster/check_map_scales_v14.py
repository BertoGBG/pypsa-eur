"""
Check of the v14 2050 balance maps (2026-12-26): recomputes the regional price shown in each map exactly as
scripts/plot_balance_map.py does (snapshot-weighted mean of the bus marginal price, averaged per location; stored CO2
minus the CO2-limit dual) and counts the regions outside the colour scale of maps_scale_2050_v14.yaml (read).
Usage (repo root, pixi): python text_docs/energy_independency_paper/cluster/check_map_scales_v14.py run1 run2 ...
"""
import sys

import pypsa

sys.path.insert(0, ".")
from scripts.co2_budget import co2_limit_name  # noqa: E402

import yaml  # noqa: E402

_bm = yaml.safe_load(open("text_docs/energy_independency_paper/paper_figures/config/maps_scale_2050_v14.yaml"))["plotting"]["balance_map"]
SCALE = {"AC": (_bm["AC"]["vmin"], _bm["AC"]["vmax"]), "H2": (_bm["H2"]["vmin"], _bm["H2"]["vmax"]),
         "co2 stored": (_bm["co2_stored"]["vmin"], _bm["co2_stored"]["vmax"])}   # the scales of the maps themselves
for r in sys.argv[1:]:
    n = pypsa.Network(f"results/{r}/networks/solved_2050.nc")
    w = n.snapshot_weightings.generators
    for c, (lo, hi) in SCALE.items():
        buses = n.buses.query("carrier == @c").index
        p = (w @ n.buses_t.marginal_price[buses] / w.sum()).rename(n.buses.location).groupby(level=0).mean()
        name = co2_limit_name("upper")
        if c == "co2 stored" and name in n.global_constraints.index:
            p = p - n.global_constraints.loc[name, "mu"]
        lo_r = p[p < lo].round(0).sort_values()
        hi_r = p[p > hi].round(0).sort_values()
        print(f"{r} | {c} | n={len(p)} min {p.min():.0f} p5 {p.quantile(.05):.0f} median {p.median():.0f} "
              f"p95 {p.quantile(.95):.0f} max {p.max():.0f} | below {len(lo_r)} above {len(hi_r)}"
              + (f" | below: {dict(lo_r.head(8))}" if len(lo_r) else "") + (f" | above: {dict(hi_r.head(8))}" if len(hi_r) else ""),
              flush=True)
