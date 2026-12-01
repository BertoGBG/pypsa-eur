"""
Supplemental table: price of fossil CO2 (CO2 price + like-for-like price),
its two parts and the land-based removals, for all run sets on the
reference path (2026-12-01). Writes a LaTeX longtable body.

Usage: python3 table_co2_lfl.py core_results_dir out.tex
"""
import os
import sys

import pandas as pd

src, out = sys.argv[1], sys.argv[2]
SETS = [("core", "Core", "core_summary.csv"), ("imp", "Total import cap", "imp_summary.csv"),
        ("tr", "Fast land transport", "tr_summary.csv"), ("gr", "Power grid $\\times$1.5", "gr_summary.csv"),
        ("s250", "\\co{} storage 250~\\mtco/yr", "s250_summary.csv")]
NAME = {"a": "a", "b": "b-fuel", "c": "c-fuel"}
NAME_IMP = {"b": "b-total", "c": "c-total"}
Y = [2030, 2035, 2040, 2045, 2050]
lines = []
for pre, lab, f in SETS:
    p = os.path.join(src, f)
    if not os.path.exists(p):
        continue
    d = pd.read_csv(p)
    d["N"] = d[["cdr_afforestation_Mt", "cdr_perennials_Mt", "cdr_biochar_Mt"]].sum(axis=1)
    d = d.set_index(["run", "year"])
    first = True
    for s in "abc":
        for lu, ll in [("0", "no corr."), ("1", "LULUCF corr.")]:
            r = f"{pre}_{s}{lu}"
            if r not in d.index.get_level_values(0):
                continue
            nm = (NAME_IMP if pre == "imp" else NAME)[s]
            cells = []
            for y in Y:
                cp = max(0.0, d.loc[(r, y), "co2_price"]); lf = max(0.0, -d.loc[(r, y), "mu_like_for_like"])
                n = d.loc[(r, y), "N"]
                star = "$^{*}$" if cp > 0.5 and lf > 0.5 else ""
                cells.append("\\shortstack{\\textbf{%.0f}%s\\\\{\\scriptsize %.0f + %.0f; %.0f}}" % (cp + lf, star, cp, lf, n))
            lines.append(f"{lab if first else ''} & {nm}, {ll} & " + " & ".join(cells) + " \\\\[2pt]")
            first = False
    lines.append("\\midrule")
if lines and lines[-1] == "\\midrule":
    lines.pop()
open(out, "w").write("\n".join(lines) + "\n")
print("rows:", sum(1 for l in lines if l != "\\midrule"))
