"""
Fig. 1 of the restructured paper (2026-12-01): the security limits of the two energy-security
scenarios, with the LULUCF correction (EEA 2026 projections), reference climate path.

Left, energy security: one limit on total fossil supply, in MtCO2: European secure production
(sum of P_c) plus the import allowance M(t) (curve B), against the CO2 limit net of the process
CO2 of industry. The two coincide until the import allowance reaches zero; then the security
limit stays at European secure production and the CO2 limit is the tighter one.
Right, energy security per fuel: the same limit split by fuel, every fuel at the same pace
(limit_c = P_c + sigma_c M, sigma_c = today's import share of fuel c).
Unlimited imports: only the CO2 limit.

Usage: python3 build_limits_figure_v3.py out_dir
"""
import contextlib
import io
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

out_dir = sys.argv[1]
os.makedirs(out_dir, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))

_argv = sys.argv
sys.argv = ["build_limit_options.py", os.path.join(out_dir, "_lo")]
g = {"__file__": os.path.join(HERE, "build_limit_options.py"), "__name__": "lo"}
with contextlib.redirect_stdout(io.StringIO()):
    exec(open(g["__file__"]).read(), g)
sys.argv = _argv

P, SEC, SIGMA0, PROC, YF, dlt, cum = g["P"], g["SEC"], g["SIGMA0"], g["PROC"], g["YF"], g["dlt"], g["cum"]
sys.path.insert(0, HERE)
from paper_style import CARRIER_COLORS as _CC  # noqa: E402

FOSSIL = ["oil", "gas", "coal", "lignite"]
NAME = {"oil": "Oil", "gas": "Natural gas", "coal": "Hard coal", "lignite": "Lignite"}
COL = {"oil": _CC["oil"], "gas": _CC["gas"], "coal": _CC["coal"], "lignite": "#c49c94"}
INK, GRID = "#333333", "#e6e6e6"

Ec = lambda y: g["eu"](y) - dlt(y)          # CO2 limit with the LULUCF correction
net = lambda y: Ec(y) - PROC(y)              # net of the process CO2 of industry
L = lambda y: max(net(y), P(y))              # curve B: total fossil limit
M = lambda y: max(L(y) - P(y), 0.0)          # import allowance
cap = {c: (lambda c: (lambda y: SEC[c](y) + SIGMA0[c] * M(y)))(c) for c in FOSSIL}
y0 = next(y for y in YF if M(y) <= 1e-6)     # first year without imports

plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#777777", "text.color": INK, "axes.labelcolor": INK})
fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), sharey=True)
x = np.array(YF)
# left: European secure production + import allowance
ax = axes[0]
dom = np.array([P(y) for y in YF]); imp = np.array([M(y) for y in YF])
ax.stackplot(x, dom, imp, colors=["#bdbdbd", "#6b8fb3"], edgecolor="white", linewidth=.4,
             labels=["European secure production", "import allowance"])
ax.set_title("Energy security: one limit on total fossil supply", fontsize=10, loc="left", fontweight="bold")
# right: per fuel
ax = axes[1]
ax.stackplot(x, *[np.array([cap[c](y) for y in YF]) for c in FOSSIL], colors=[COL[c] for c in FOSSIL],
             edgecolor="white", linewidth=.4, labels=[NAME[c] for c in FOSSIL])
ax.set_title("Energy security per fuel: the same limit split by fuel", fontsize=10, loc="left", fontweight="bold")
for ax in axes:
    ax.plot(x, [L(y) for y in YF], color="black", lw=1.6, label="total fossil limit")
    ax.plot(x, [net(y) for y in YF], color="#d62728", lw=1.6, ls="--", label="CO$_2$ limit (net of process CO$_2$)")
    ax.axvline(y0, color="#999999", lw=.8, ls=":")
    ax.axhline(0, color="#999999", lw=.6)
    ax.set_xlim(2025, 2050); ax.set_ylim(-300, 3100)
    ax.grid(color=GRID, lw=.6); ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.legend(loc="upper right", fontsize=8, frameon=False)
axes[0].text(y0 + .3, 2350, f"imports end\n(about {round(y0)})", fontsize=8, color="#555555", va="top")
axes[0].set_ylabel("MtCO$_2$/yr")
fig.tight_layout()
fig.savefig(f"{out_dir}/main_fig1_limits.png", dpi=200)
fig.savefig(f"{out_dir}/main_fig1_limits.pdf")
print("wrote", f"{out_dir}/main_fig1_limits.png")
for y in (2025, 2030, 2035, 2040, 2050):
    print(y, f"net CO2 limit {net(y):7.0f} | total limit {L(y):7.0f} | European {P(y):6.0f} | imports {M(y):6.0f} |",
          " ".join(f"{c} {cap[c](y):5.0f}" for c in FOSSIL))
print("cumulative fossil carbon 2025-50 (Gt):", round(cum(L), 1), "| net CO2 budget (Gt):", round(cum(net), 1))
