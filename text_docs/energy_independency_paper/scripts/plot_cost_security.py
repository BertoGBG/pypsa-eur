"""
Fig. 2 of the paper (version 3, 2026-12-01): the cost of energy security.

(a) Waterfall of the cumulative system cost 2025-2050 (linear between the planning horizons, 25
    years, undiscounted): unlimited imports (reference, bold line), then for each security scenario
    the extra capital cost (annualised investment), the change in operating cost (fuel and other
    variable costs; negative = savings) and its total, with the extra cost in percent.
(b) Annual system cost of the three scenarios, with the cost in 2050 (which continues after 2050)
    and the period of the steepest extra cost.
Input: data/main/costs_<run>.csv. Usage: python3 plot_cost_security.py data_dir out_dir
"""
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

src, out = sys.argv[1], sys.argv[2]
Y = ["2025", "2030", "2035", "2040", "2045", "2050"]
x = np.array([int(y) for y in Y])
BASE = "main_a1"
SC = [("main_bt1", "energy security", "#b07aa1"), ("main_bf1", "energy security per fuel", "#4d4d4d")]
INK, GRID = "#333333", "#e6e6e6"
c = {r: pd.read_csv(f"{src}/main/costs_{r}.csv", index_col=[0, 1, 2]) for r in [BASE] + [s for s, _, _ in SC]}
ann = {r: (d[Y].sum() / 1e9).values for r, d in c.items()}
anncap = {r: (d.xs("capital", level=0)[Y].sum() / 1e9).values for r, d in c.items()}
integ = lambda v: np.trapezoid(v, x) / 1e3
tot = {r: integ(v) for r, v in ann.items()}
cap = {r: integ(v) for r, v in anncap.items()}

plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#777777", "text.color": INK, "axes.labelcolor": INK})
fig, (ax, bx) = plt.subplots(1, 2, figsize=(11.5, 4.5), gridspec_kw={"width_ratios": [1.35, 1]})
ref = tot[BASE]
ax.axhline(ref, color="black", lw=1.8, zorder=1)
ax.bar(0, ref, 0.62, color="black", zorder=2)
ax.text(0, ref + 0.06, f"{ref:.1f}", ha="center", va="bottom", fontweight="bold")
ticks, labels = [0], ["unlimited\nimports"]
for g, (r, lab, col) in enumerate(SC):
    p0 = 1.6 + g * 3.6
    inv = cap[r] - cap[BASE]
    sav = (tot[r] - cap[r]) - (tot[BASE] - cap[BASE])
    ax.bar(p0, inv, 0.62, bottom=ref, color=col, zorder=2)
    ax.text(p0, ref + inv + 0.06, f"+{inv:.1f}", ha="center", va="bottom")
    ax.bar(p0 + 1, -sav, 0.62, bottom=ref + inv + sav, color=col, alpha=0.35, hatch="///", edgecolor="white", zorder=2)
    ax.text(p0 + 1, ref + inv + 0.06, f"{sav:.1f}", ha="center", va="bottom")
    ax.bar(p0 + 2, tot[r], 0.62, color=col, zorder=2)
    ax.text(p0 + 2, tot[r] + 0.06, f"{tot[r]:.1f}", ha="center", va="bottom", fontweight="bold")
    ax.text(p0 + 2, ref + (tot[r] - ref) / 2, f"+{100 * (tot[r] / ref - 1):.1f}%", ha="center", va="center",
            color="white", fontweight="bold", fontsize=8.5)
    for a, b, h in ((p0, p0 + 1, ref + inv), (p0 + 1, p0 + 2, tot[r])):
        ax.plot([a + 0.31, b - 0.31], [h, h], color="#999999", lw=0.8, ls=":", zorder=1)
    ticks += [p0, p0 + 1, p0 + 2]
    labels += ["extra\ninvestment", "fuel and\noperating\nsavings", lab.replace("energy ", "energy\n", 1).replace(" per", "\nper")]
ax.set_xticks(ticks); ax.set_xticklabels(labels, fontsize=7.8)
ax.set_ylim(21, 25.3)
ax.set_ylabel("cumulative system cost 2025-2050\n(trillion EUR, undiscounted)")
ax.set_title("(a) Cumulative cost 2025-2050", fontsize=10, fontweight="bold", loc="left")
ax.grid(axis="y", color=GRID, lw=.6); ax.set_axisbelow(True)

bx.plot(x, ann[BASE], color="black", lw=2.6, marker="o", ms=4, zorder=4)
for r, lab, col in SC:
    bx.plot(x, ann[r], color=col, lw=2, marker="o", ms=4, zorder=5)
for k, (r, lab, col) in enumerate([(BASE, "", "black")] + SC):
    v = ann[r][-1]
    d = "" if r == BASE else f" (+{v - ann[BASE][-1]:.0f}, +{100 * (v / ann[BASE][-1] - 1):.1f}%)"
    bx.text(2050.6, v + (k - 1) * 9, f"{v:.0f}{d}", va="center", fontsize=8, color=col, fontweight="bold")
gap = [ann[r][2] - ann[BASE][2] for r, _, _ in SC]
bx.annotate(f"steepest extra cost: 2035-2040\n(+{gap[0]:.0f} and +{gap[1]:.0f} bn EUR/yr in 2035)",
            (2035, ann["main_bt1"][2]), xytext=(-105, 22), textcoords="offset points", fontsize=8, color="#555555",
            arrowprops=dict(arrowstyle="-", color="#999999", lw=0.8))
bx.text(2025.4, 812, "unlimited imports", fontsize=8, fontweight="bold")
bx.text(2025.4, 798, "energy security", fontsize=8, fontweight="bold", color=SC[0][2])
bx.text(2034.4, 798, "per fuel", fontsize=8, fontweight="bold", color=SC[1][2])
bx.set_xlim(2025, 2050); bx.set_xticks(x); bx.set_ylim(780, 1100)
bx.set_ylabel("annual system cost (bn EUR/yr)")
bx.set_title("(b) Annual cost; label: 2050", fontsize=10, fontweight="bold", loc="left")
bx.grid(color=GRID, lw=.6); bx.set_axisbelow(True)
for a in (ax, bx):
    for s in ("top", "right"):
        a.spines[s].set_visible(False)
fig.tight_layout()
fig.subplots_adjust(right=0.86)
fig.savefig(f"{out}/main_fig2_cost.png", dpi=200); fig.savefig(f"{out}/main_fig2_cost.pdf")
print("wrote", f"{out}/main_fig2_cost.png")
for r in tot:
    print(r, f"2025-2050 {tot[r]:.2f} trillion EUR, capital {cap[r]:.2f}, 2050 annual {ann[r][-1]:.0f} bn EUR/yr")
