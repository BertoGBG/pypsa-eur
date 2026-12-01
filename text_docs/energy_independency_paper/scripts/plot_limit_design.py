"""
Supplemental figures of the security limits, reference path only
(2026-11-30; 1.9 C moved to its own sensitivity note).

  limits_aggregate.png  left: aggregate curves B and D1, without and with the
                        LULUCF correction, European-safe production, CO2
                        limit; right: cumulative fossil carbon allowed, with
                        the cumulative CO2 limit and the fossil budget
  limits_split.png      per carrier, curve B: limit with the same pace
                        (-fuel) and the upper bound under the total import
                        cap (-total, P_c + M), European-safe production, use
                        in 2024; carrier colours from paper_style

Curves and data are taken from build_limit_options.py (executed into a
temporary folder) and the LULUCF variants from config/scenarios.limits_split.yaml.

Usage: python3 plot_limit_design.py out_dir
"""
import contextlib
import io
import os
import sys
import tempfile

import matplotlib.pyplot as plt
import numpy as np
import yaml

out = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from paper_style import CARRIER_COLORS, CARRIER_LABELS

_lo = {"__file__": os.path.join(HERE, "build_limit_options.py"), "__name__": "lo"}
_argv = sys.argv
sys.argv = [_lo["__file__"], tempfile.mkdtemp()]
with open(_lo["__file__"]) as f, contextlib.redirect_stdout(io.StringIO()):
    exec(compile(f.read(), _lo["__file__"], "exec"), _lo)
sys.argv = _argv

YF, YEARS, cum = _lo["YF"], _lo["YEARS"], _lo["cum"]
eu, P, PROC, dlt = _lo["eu"], _lo["P"], _lo["PROC"], _lo["dlt"]
curves = _lo["curves"]
B = curves["B  tight: max(reference path - process CO2, secure)"]
D1 = next(fn for k, fn in curves.items() if k.startswith("D  D1"))
# LULUCF-corrected curves from the same formulas, with the corrected CO2 limit
eu_lu = lambda y: eu(y) - dlt(y)
B_lu = lambda y: max(eu_lu(y) - PROC(y), P(y))
_fn, A_LU = _lo["ratio_curve"](cum(eu_lu) - cum(PROC))
D1_lu = _fn

# ------------------------------------------------------------- aggregate curves
fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 5.6))
SER = [("B (scenario b)", B, "black", "-"), ("D1 (scenario c)", D1, "tab:blue", "-"),
       ("B, LULUCF correction", B_lu, "black", "--"), ("D1, LULUCF correction", D1_lu, "tab:blue", "--")]
for lab, fn, col, ls in SER:
    a1.plot(YF, [fn(y) for y in YF], color=col, ls=ls, lw=2, label=lab)
    a2.plot(YF, [cum(fn, 2025, y) for y in YF], color=col, ls=ls, lw=2, label=lab)
a1.plot(YF, [P(y) for y in YF], color="tab:green", ls=":", lw=2, label="European-safe production")
a1.plot(YF, [eu(y) for y in YF], color="grey", lw=1.4, ls=(0, (4, 2)), label="CO2 limit")
a1.plot(YF, [eu_lu(y) for y in YF], color="grey", lw=1.4, ls=(0, (1, 2)), label="CO2 limit with LULUCF correction")
a1.set_ylabel("MtCO$_2$/yr (CO$_2$ content of fossil fuels)"); a1.set_title("Limit on fossil carbon")
B_EU, C_PROC = cum(eu), cum(PROC)
B_LU = cum(eu_lu)
for v, ls, lab in [(B_EU, ":", "cumulative CO2 limit"), (B_EU - C_PROC, "--", "fossil budget (minus process CO2)"),
                   (B_LU - C_PROC, "-.", "fossil budget with LULUCF correction")]:
    a2.axhline(v, color="grey", lw=.9, ls=ls); a2.text(2025.3, v + .4, f"{lab}: {v:.1f} Gt", fontsize=7.5, color="dimgray")
a2.set_ylabel("Gt CO$_2$ from 2025"); a2.set_title("Cumulative fossil carbon allowed")
for a in (a1, a2):
    a.set_xlim(2025, 2050); a.grid(alpha=.3)
a1.legend(fontsize=7.5, loc="upper right")
fig.tight_layout(); fig.savefig(f"{out}/limits_aggregate.png", dpi=170); plt.close(fig)

# ------------------------------------------------------------- split between carriers
SEC, USE24, SIG = _lo["SEC"], _lo["USE24"], _lo["SIGMA0"]
m_tot = lambda y: max(B(y) - P(y), 0.0)
fig, axes = plt.subplots(2, 2, figsize=(12.5, 8.5))
for ax, c in zip(axes.flat, ["oil", "gas", "coal", "lignite"]):
    col = CARRIER_COLORS[c]
    ax.plot(YF, [SEC[c](y) + SIG[c] * m_tot(y) for y in YF], color=col, lw=2.3, label="-fuel: $P_c + \\sigma_c M$")
    if SIG[c] > 0:
        ax.plot(YF, [SEC[c](y) + m_tot(y) for y in YF], color=col, lw=1.6, ls="--",
                label="-total: upper bound $P_c + M$")
    ax.plot(YF, [SEC[c](y) for y in YF], color=col, ls=":", lw=1.4, label="European-safe production $P_c$")
    ax.scatter([2025], [USE24[c]], color=col, edgecolor="black", s=35, zorder=5, label="use in 2024")
    ax.set_title(CARRIER_LABELS[c] + (f" (share of today's imports {SIG[c]:.1%})" if SIG[c] > 0 else " (no imports)"), fontsize=10)
    ax.set_ylabel("MtCO$_2$/yr"); ax.set_xlim(2025, 2050); ax.set_ylim(0, None); ax.margins(y=0.08); ax.grid(alpha=.3)
    ax.set_ylim(0, ax.get_ylim()[1] * 1.08)
    ax.legend(fontsize=7.5)
fig.suptitle("Limits per fuel for scenario b (curve B): same pace (-fuel) and total import cap (-total)", fontsize=11)
fig.tight_layout(rect=(0, 0, 1, .96)); fig.savefig(f"{out}/limits_split.png", dpi=170); plt.close(fig)
print("D1 LULUCF exponent a =", round(A_LU, 1))
print("written; cumulative: B", round(cum(B), 1), "D1", round(cum(D1), 1), "B lulucf", round(cum(B_lu), 1),
      "D1 lulucf", round(cum(D1_lu), 1), "| budget", round(B_EU, 1), "lulucf", round(B_LU, 1))
