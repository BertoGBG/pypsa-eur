"""
Introductory figure and table of the security limits (2026-11-25).

Scenarios of the paper (one climate path at a time):
  b  climate target + carrier-specific energy security: curve B (tight),
     same pace per carrier
  c  climate target + early energy security: curve D (limit case, kappa = 1),
     same pace per carrier
each without and with the LULUCF correction (EEA 2026 projections). With the
correction, B and D are re-derived from the corrected CO2 limit.

Figure (MtCO2/yr): per-carrier limits stacked (oil, gas, hard coal, lignite)
with the biomass import limit on top (CO2-equivalent, carbon content of solid
biomass), the sum of the fossil limits (aggregate limit), the CO2 limit with
the LULUCF correction, and the same minus the process CO2 of industry.

Table (TWh/yr): limit per carrier and horizon, and its share of the imports
(energy, imports = limit minus European-safe production; biomass: imports).

Usage: python3 build_intro_limits_figure.py out_dir [ref|19]
"""
import contextlib
import io
import os
import sys

import matplotlib.pyplot as plt
import numpy as np

out_dir = sys.argv[1]
path = sys.argv[2] if len(sys.argv) > 2 else "ref"
os.makedirs(out_dir, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))

_argv = sys.argv
sys.argv = ["build_limit_options.py", os.path.join(out_dir, "_lo")]
g = {"__file__": os.path.join(HERE, "build_limit_options.py"), "__name__": "lo"}
with contextlib.redirect_stdout(io.StringIO()):
    exec(open(g["__file__"]).read(), g)
sys.argv = _argv

P, SEC, SIGMA0, INT, PROC = g["P"], g["SEC"], g["SIGMA0"], g["INT"], g["PROC"]
cum, ratio_curve, C_PROC, YEARS, YF = g["cum"], g["ratio_curve"], g["C_PROC"], g["YEARS"], g["YF"]
FOSSIL = ["oil", "gas", "coal", "lignite"]
NAME = {"oil": "Oil", "gas": "Natural gas", "coal": "Hard coal", "lignite": "Lignite"}
import yaml
_TC = yaml.safe_load(open(os.path.join(HERE, "..", "..", "..", "config", "plotting.default.yaml")))["plotting"]["tech_colors"]
# PyPSA-Eur colours (config/plotting.default.yaml, tech_colors)
sys.path.insert(0, HERE)
from paper_style import CARRIER_COLORS as _CC
# paper carrier colours (paper_style); lignite a lighter brown to stay distinguishable from hard coal
COL = {"oil": _CC["oil"], "gas": _CC["gas"], "coal": _CC["coal"], "lignite": "#c49c94",
       "bio": _CC["biomass"]}
BIO_IMP_2024 = 21.5   # TWh, extra-EU wood pellet imports 2024
BIO_CO2 = 0.3667      # tCO2/MWh, carbon content of solid biomass (PyPSA-Eur)
dlt = g["dlt"]  # LULUCF shortfall, EEA (2026) projections (see build_limit_options.py)

E = g["eu"] if path == "ref" else g["e19"]
PLAB = "reference path (about 1.7 °C)" if path == "ref" else "1.9 °C path"


def curves_for(lulucf):
    Ec = (lambda y: E(y) - dlt(y)) if lulucf else E
    B = lambda y: max(Ec(y) - PROC(y), P(y))
    D, a = ratio_curve(cum(Ec) - C_PROC)
    return Ec, {"b": B, "c": D}, a


def caps(L):
    M = lambda y: max(L(y) - P(y), 0.0)
    out = {c: (lambda c: (lambda y: SEC[c](y) + SIGMA0[c] * M(y)))(c) for c in FOSSIL}
    out["bio"] = lambda y: BIO_IMP_2024 * M(y) / M(2025)  # TWh
    return out, M


CB, CD = ("B", "D1") if path == "ref" else ("C", "D2")
ROWS = [("b", f"Scenario b: imports end with the climate target ({CB}, same pace)"),
        ("c", f"Scenario c: early independence ({CD}, same pace)")]
COLS = [(False, "without LULUCF correction"), (True, "with LULUCF correction (EEA projections)")]

fig, axes = plt.subplots(2, 2, figsize=(13, 9), sharex=True, sharey=True)
tables = {}
for j, (lu, clab) in enumerate(COLS):
    Ec, cv, a = curves_for(lu)
    for i, (sk, rlab) in enumerate(ROWS):
        ax = axes[i, j]
        L = cv[sk]
        if L is None:
            ax.text(.5, .5, "not defined:\nfossil budget below the\ncumulative secure production",
                    ha="center", va="center", transform=ax.transAxes)
            tables[(sk, lu)] = None
            continue
        cp, M = caps(L)
        stack = [np.array([cp[c](y) for y in YF]) for c in FOSSIL]
        stack.append(np.array([cp["bio"](y) * BIO_CO2 for y in YF]))
        ax.stackplot(YF, *stack, colors=[COL[c] for c in FOSSIL] + [COL["bio"]], alpha=1, edgecolor="white", linewidth=.4,
                     labels=[NAME[c] for c in FOSSIL] + ["Solid biomass imports (CO2-eq)"])
        ax.plot(YF, [L(y) for y in YF], color="black", lw=1.8, label="Sum of fossil limits (aggregate)")
        ax.plot(YF, [Ec(y) for y in YF], color="tab:red", lw=1.8, ls="--",
                label="CO2 limit (with the LULUCF correction in the right column)")
        ax.plot(YF, [Ec(y) - PROC(y) for y in YF], color="tab:red", lw=1.2, ls=":",
                label="CO2 limit minus process CO2 of industry")
        if path != "ref":  # reference path (about 1.7 C) for comparison
            ax.plot(YF, [g["eu"](y) - (dlt(y) if lu else 0) for y in YF], color="dimgray", lw=1.4,
                    ls=(0, (6, 2, 1, 2)), label="CO2 limit of the reference path (about 1.7 °C), for comparison")
        ax.axhline(0, color="grey", lw=.6)
        ax.set_xlim(2025, 2050); ax.set_ylim(-200, 3200); ax.grid(alpha=.25)
        cum_f = cum(L)
        ax.text(.98, .97, f"fossil carbon 2025-50: {cum_f:.1f} Gt\nCO2 budget: {cum(Ec):.1f} Gt",
                transform=ax.transAxes, ha="right", va="top", fontsize=8,
                bbox=dict(facecolor="white", alpha=.8, lw=0))
        if i == 0: ax.set_title(clab, fontsize=11)
        if j == 0: ax.set_ylabel(f"{rlab}\n\nMtCO2/yr", fontsize=9)
        tables[(sk, lu)] = (cp, M)
h, l = axes[0, 0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=4, fontsize=8.5, frameon=False)
fig.suptitle(f"Security limits per carrier and climate limits, {PLAB}", fontsize=12)
fig.tight_layout(rect=(0, .07, 1, .97))
fig.savefig(f"{out_dir}/intro_limits_{path}.png", dpi=170); plt.close(fig)

# ------------------------------------------------------------------ table
YT = [2025, 2030, 2035, 2040, 2045, 2050]
lines = []
for sk, rlab in ROWS:
    for lu, clab in COLS:
        t = tables[(sk, lu)]
        head = f"\\multicolumn{{8}}{{l}}{{\\textit{{Scenario {sk}, {'with' if lu else 'without'} LULUCF correction}}}} \\\\"
        lines.append(head)
        if t is None:
            lines.append("\\multicolumn{8}{l}{not defined} \\\\"); continue
        cp, M = t
        imp_e = {c: SIGMA0[c] * M(2025) / INT[c] for c in FOSSIL}  # TWh, at 2025
        imp_e["bio"] = BIO_IMP_2024
        tot = sum(imp_e.values())
        for c in FOSSIL + ["bio"]:
            nm = NAME.get(c, "Solid biomass imports")
            vals = [cp[c](y) / INT[c] if c != "bio" else cp[c](y) for y in YT]
            lines.append(f"{nm} & " + " & ".join(f"{v:.0f}" for v in vals) + f" & {100 * imp_e[c] / tot:.1f}\\% \\\\")
        lines.append("\\addlinespace")
with open(f"{out_dir}/intro_limits_table_{path}.tex", "w") as f:
    f.write("\n".join(lines[:-1]) + "\n")
print(open(f"{out_dir}/intro_limits_table_{path}.tex").read())
for lu in (False, True):
    Ec, cv, a = curves_for(lu)
    print(path, "LULUCF" if lu else "no LULUCF", "budget", round(cum(Ec), 1), "D a =", None if a is None else round(a, 1))
