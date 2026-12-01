"""
Import dependency measures (2026-11-30) for the question: does an aggregate
import limit (model chooses the order) leave Europe dependent on a single
fuel and a single sector, compared with the same-pace limits per carrier?

Inputs (text_docs/energy_independency_paper/data/): core_summary.csv, agg_summary.csv
(fossil use per carrier, TWh), energy_inputs.csv, energy_inputs_agg.csv
(inputs per sector and fuel, TWh). European-safe production per carrier
P_c(t) from build_energy_limit_per_carrier.SECURE_TWH.

Measures per run and year:
  imports_c   = max(0, use_c - P_c)                    [TWh]
  D_c         = imports_c / use_c                       import dependency of fuel c
  share_c     = imports_c / sum_c imports_c             share in total imports
  HHI         = sum_c share_c^2                          concentration of imports (1 = one fuel)
  E_{s,c}     = input_{s,c} / input_s * D_c             share of sector s's energy that is
                                                        imported fuel c (sector-fuel exposure)
  M_{s,c}     = input_{s,c} * D_c                       imported fuel c used by sector s [TWh]
(fossil carriers only; the imported part of a fuel is assumed to be spread
over its uses in proportion.)

Usage: python3 import_dependency.py core_results_dir out_dir
"""
import os
import sys

import pandas as pd

src, out = sys.argv[1], sys.argv[2]
_g = {"__file__": os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_energy_limit_per_carrier.py"), "__name__": "lim"}
_argv = sys.argv; sys.argv = [_g["__file__"], os.path.join(out, "_lim")]
try:
    exec(open(_g["__file__"]).read(), _g)
finally:
    sys.argv = _argv
SEC = _g["SECURE_TWH"]
FUELS = {"gas": "fossil gas", "oil": "fossil oil", "coal": "coal", "lignite": "lignite"}
Y = [2025, 2030, 2035, 2040, 2045, 2050]

summ = pd.concat([pd.read_csv(f"{src}/{f}") for f in ["core_summary.csv", "agg_summary.csv", "imp_summary.csv"] if os.path.exists(f"{src}/{f}")])
ei = pd.concat([pd.read_csv(f"{src}/{f}") for f in ["energy_inputs.csv", "energy_inputs_agg.csv", "energy_inputs_imp.csv"] if os.path.exists(f"{src}/{f}")])
summ = summ[summ.run.str.match(r"(core|agg|imp)_")]
ei = ei[ei.run.str.match(r"(core|agg|imp)_")]

rows, srows = [], []
for (run, year), g in summ.groupby(["run", "year"]):
    imp, use, dep = {}, {}, {}
    for c in FUELS:
        u = float(g[f"{c}_TWh"].iloc[0])
        p = float(SEC[c](year))
        use[c] = u; imp[c] = max(0.0, u - p); dep[c] = imp[c] / u if u > 0 else 0.0
    tot = sum(imp.values())
    share = {c: imp[c] / tot if tot > 0 else 0.0 for c in FUELS}
    hhi = sum(v * v for v in share.values())
    top = max(share, key=share.get)
    rows.append({"run": run, "year": year, "imports_TWh": tot, "HHI": hhi, "largest": top,
                 "largest_share": share[top], **{f"imp_{c}": imp[c] for c in FUELS},
                 **{f"D_{c}": dep[c] for c in FUELS}})
    e = ei[(ei.run == run) & (ei.year == year)]
    sec_tot = e.groupby("sector").TWh.sum()
    for (sec, inp), v in e.groupby(["sector", "input"]).TWh.sum().items():
        c = next((k for k, f in FUELS.items() if f == inp), None)
        if c is None or sec_tot.get(sec, 0) <= 0:
            continue
        srows.append({"run": run, "year": year, "sector": sec, "fuel": c, "input_TWh": v,
                      "imported_TWh": v * dep[c], "exposure": v / sec_tot[sec] * dep[c]})
dep = pd.DataFrame(rows); sx = pd.DataFrame(srows)
dep.to_csv(f"{out}/import_dependency.csv", index=False); sx.to_csv(f"{out}/sector_fuel_exposure.csv", index=False)

RUNS = ["core_a1", "core_b1", "imp_b1", "core_c1", "imp_c1", "core_a0", "core_b0", "imp_b0", "core_c0", "imp_c0"]
pd.set_option("display.width", 200)
d = dep.set_index(["run", "year"])
for col in ["imports_TWh", "imp_gas", "imp_oil", "imp_coal", "HHI", "largest_share"]:
    t = d[col].unstack("year").reindex([r for r in RUNS if r in d.index.get_level_values(0)]).round(2 if col in ("HHI", "largest_share") else 0)
    print(col); print(t.to_string()); print()
print("largest imported fuel:"); print(d["largest"].unstack("year").reindex([r for r in RUNS if r in d.index.get_level_values(0)]).to_string())
top = sx.sort_values("exposure", ascending=False).groupby(["run", "year"]).head(3)
print("\nthree largest sector-fuel exposures (share of sector energy that is imported fuel):")
for r in [x for x in RUNS if x in sx.run.unique()]:
    for y in [2030, 2035, 2040]:
        t = top[(top.run == r) & (top.year == y)]
        print(r, y, "; ".join(f"{a}-{b} {e:.0%} ({m:.0f} TWh)" for a, b, e, m in zip(t.sector, t.fuel, t.exposure, t.imported_TWh)))
