"""
DRAFT (2026-12-02, not in the paper): Fig. 1 with the actual fossil supply of the unlimited-imports
scenario (main_a1) as bars over the security limits (light areas), to show how far the limits cut
below the unconstrained use and how independent the unlimited-imports system is by itself.

Left: total fossil supply of main_a1 (MtCO2), split into the part covered by European secure
production (sum_c min(F_c, P_c)) and the imports (sum_c max(0, F_c - P_c)), as in the import cap.
Right: the same per fuel; the part of each fuel above its European secure production is hatched.
Fossil supply F_c from data/main/main_summary.csv (<fuel>_MtCO2: supply at the wellhead/mine times
its CO2 content); limits as in build_limits_figure_v3.py. Solid biomass imports are not fossil and
are reported in the text box only.

Usage: python3 build_limits_use_draft.py data_dir out_dir   (writes fig1_limits_use_draft.png)
"""
import contextlib
import io
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

src, out_dir = sys.argv[1], sys.argv[2]
os.makedirs(out_dir, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
_argv = sys.argv
sys.argv = ["build_limit_options.py", os.path.join(out_dir, "_lo")]
g = {"__file__": os.path.join(HERE, "build_limit_options.py"), "__name__": "lo"}
with contextlib.redirect_stdout(io.StringIO()):
    exec(open(g["__file__"]).read(), g)
sys.argv = _argv
P, SEC, SIGMA0, PROC, YF, dlt = g["P"], g["SEC"], g["SIGMA0"], g["PROC"], g["YF"], g["dlt"]
sys.path.insert(0, HERE)
from paper_style import CARRIER_COLORS as _CC  # noqa: E402

FOSSIL = ["oil", "gas", "coal", "lignite"]
NAME = {"oil": "Oil", "gas": "Natural gas", "coal": "Hard coal", "lignite": "Lignite"}
COL = {"oil": _CC["oil"], "gas": _CC["gas"], "coal": _CC["coal"], "lignite": "#c49c94"}
INK, GRID = "#333333", "#e6e6e6"
Ec = lambda y: g["eu"](y) - dlt(y)
net = lambda y: Ec(y) - PROC(y)
L = lambda y: max(net(y), P(y))
M = lambda y: max(L(y) - P(y), 0.0)
cap = {c: (lambda c: (lambda y: SEC[c](y) + SIGMA0[c] * M(y)))(c) for c in FOSSIL}

s = pd.read_csv(f"{src}/main/main_summary.csv").set_index(["run", "year"])
H = [2025, 2030, 2035, 2040, 2045, 2050]
F = {c: np.array([max(0.0, float(s.loc[("main_a1", y), f"{c}_MtCO2"])) for y in H]) for c in FOSSIL}
Pc = {c: np.array([SEC[c](y) for y in H]) for c in FOSSIL}
dom_c = {c: np.minimum(F[c], Pc[c]) for c in FOSSIL}
imp_c = {c: F[c] - dom_c[c] for c in FOSSIL}
dom, imp = sum(dom_c.values()), sum(imp_c.values())
bio = np.array([float(s.loc[("main_a1", y), "biomass_import_TWh"]) for y in H])

plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#777777", "text.color": INK, "axes.labelcolor": INK})
fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.9), sharey=True)
x = np.array(YF)
W, A = 1.6, 0.38  # bar width (years), alpha of the limit areas
# left
ax = axes[0]
ax.stackplot(x, [P(y) for y in YF], [M(y) for y in YF], colors=["#bdbdbd", "#6b8fb3"], alpha=A, edgecolor="none")
ax.bar(H, dom, W, color="#7f7f7f", edgecolor="white", lw=.5, zorder=3)
ax.bar(H, imp, W, bottom=dom, color="#2f5f8f", edgecolor="white", lw=.5, zorder=3)
for y, d, i in zip(H, dom, imp):
    ax.text(y, d + i + 40, f"{i:.0f}", ha="center", va="bottom", fontsize=7.8, color="#2f5f8f", fontweight="bold")
ax.set_title("Energy security: limit on total fossil supply", fontsize=10, loc="left", fontweight="bold")
leg_l = [Patch(color="#bdbdbd", alpha=A, label="limit: European secure production"),
         Patch(color="#6b8fb3", alpha=A, label="limit: import allowance"),
         Patch(color="#7f7f7f", label="unlimited imports: from European production"),
         Patch(color="#2f5f8f", label="unlimited imports: imported (label, MtCO$_2$)")]
# right
ax = axes[1]
ax.stackplot(x, *[np.array([cap[c](y) for y in YF]) for c in FOSSIL], colors=[COL[c] for c in FOSSIL], alpha=A,
             edgecolor="none")
b = np.zeros(len(H))
for c in FOSSIL:
    ax.bar(H, dom_c[c], W, bottom=b, color=COL[c], edgecolor="white", lw=.5, zorder=3)
    b += dom_c[c]
    ax.bar(H, imp_c[c], W, bottom=b, color=COL[c], edgecolor="white", lw=.5, hatch="////", zorder=3)
    b += imp_c[c]
ax.set_title("Energy security per fuel: limits per fuel", fontsize=10, loc="left", fontweight="bold")
leg_r = [Patch(color=COL[c], label=NAME[c]) for c in FOSSIL] + [
    Patch(facecolor="#999999", hatch="////", edgecolor="white", label="imported part (above European production)"),
    Patch(color="#999999", alpha=A, label="light areas: limits per fuel")]
for ax, leg in zip(axes, (leg_l, leg_r)):
    l1, = ax.plot(x, [L(y) for y in YF], color="black", lw=1.6, label="total fossil limit")
    l2, = ax.plot(x, [net(y) for y in YF], color="#d62728", lw=1.6, ls="--", label="CO$_2$ limit (net of process CO$_2$)")
    ax.axhline(0, color="#999999", lw=.6)
    ax.set_xlim(2023.5, 2051.5); ax.set_ylim(-300, 3100); ax.set_xticks(H)
    ax.grid(axis="y", color=GRID, lw=.6); ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.legend(handles=leg + [l1, l2], loc="upper right", fontsize=7.6, frameon=False)
axes[0].set_ylabel("fossil supply and limits (MtCO$_2$/yr)\nbars: unlimited imports scenario")
i50, g50 = imp[-1], imp_c["gas"][-1]
axes[0].annotate(f"2050: {i50:.0f} Mt imported\n(gas, about {g50 / 0.198:.0f} TWh)\n+ {bio[-1]:.0f} TWh solid biomass\nimported (not shown)",
                 (2050, dom[-1] + imp[-1]), xytext=(2039.6, 1500), textcoords="data", va="top", fontsize=7.8, color="#555555",
                 arrowprops=dict(arrowstyle="-", color="#999999", lw=0.8))
axes[1].text(2037.2, 1500, "2025: lignite use above European production\nis a model artefact (no fuel limit in the\n2025 horizon); lignite is not imported", fontsize=7.4, color="#555555", va="top")
fig.tight_layout()
fig.savefig(f"{out_dir}/fig1_limits_use_draft.png", dpi=200)
print("wrote", f"{out_dir}/fig1_limits_use_draft.png")
print(pd.DataFrame({"fossil": dom + imp, "European": dom, "imported": imp, "imported share": imp / (dom + imp),
                    "limit L": [L(y) for y in H], "biomass import TWh": bio, **{f"imp_{c}": imp_c[c] for c in FOSSIL}},
                   index=H).round(2).to_string())
