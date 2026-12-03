"""
Fig. 2 of paper v10 (2026-12-03): the cost of independence and its timing.
(a) Cumulative system cost 2025-2050 (linear between planning horizons, undiscounted) of each scenario minus unlimited
    imports with the fast policy set (ui_fast), split into capital cost (investment, annualised) and operating cost
    (fuel and other variable cost); dot and label: net difference (percent of ui_fast). early_slow is infeasible.
(b) Annual system cost minus ui_fast, by planning horizon.
Input: data/v10/costs_<run>.csv (results/<run>/csvs/costs.csv). Usage: python3 plot_cost_v10.py data_dir out_dir
"""
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

src, out = sys.argv[1], sys.argv[2]
Y = ["2025", "2030", "2035", "2040", "2045", "2050"]
x = np.array([int(y) for y in Y])
REF = "ui_fast"
SC = [("early_fast", "early\n(2036)", "#b07aa1", "-"), ("late_fast", "late\n(2050)", "#e8a33d", "-"),
      ("ui_slow", "unlimited", "#59a14f", "--"), ("early_slow", "early\n(2036)", "#b07aa1", "--"), ("late_slow", "late\n(2050)", "#e8a33d", "--")]
c = {r: pd.read_csv(f"{src}/v10/costs_{r}.csv") for r in [REF] + [s for s, *_ in SC] if os.path.exists(f"{src}/v10/costs_{r}.csv")}
ann = {r: d[Y].sum().values / 1e9 for r, d in c.items()}
cap = {r: d[d.cost == "capital"][Y].sum().values / 1e9 for r, d in c.items()}
integ = lambda v: np.trapezoid(v, x) / 1e3  # trillion EUR
INK, GRID = "#333333", "#e6e6e6"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#777777", "text.color": INK, "axes.labelcolor": INK})
fig, (ax, bx) = plt.subplots(1, 2, figsize=(11.5, 4.4), gridspec_kw={"width_ratios": [1.05, 1]})
ref_tot = integ(ann[REF])
for i, (r, lab, col, ls) in enumerate(SC):
    xi = i + (0.6 if i >= 2 else 0)
    if r not in c:
        ax.text(xi, 0.05, "infeasible\nin 2035", ha="center", va="bottom", fontsize=8, color="#888888")
        continue
    dcap = integ(cap[r]) - integ(cap[REF]); dop = (integ(ann[r]) - integ(cap[r])) - (integ(ann[REF]) - integ(cap[REF]))
    net = dcap + dop
    ax.bar(xi, dcap, 0.6, color=col, edgecolor="white")
    ax.bar(xi, dop, 0.6, bottom=0 if dop < 0 else dcap, color=col, alpha=0.4, hatch="///", edgecolor="white")
    ax.plot(xi, net, marker="o", color="black", ms=5, zorder=4)
    ax.text(xi, max(net, dcap, 0) + 0.06, f"{net:+.2f}\n({100 * net / ref_tot:+.1f}%)", ha="center", va="bottom", fontsize=8)
ax.axhline(0, color="#777777", lw=.8)
ax.set_ylim(-0.75, 2.5)
ax.set_xticks([0, 1, 2.6, 3.6, 4.6]); ax.set_xticklabels([s[1] for s in SC], fontsize=8.5)
ax.text(0.5, -0.24, "fast policy set", transform=ax.get_xaxis_transform(), ha="center", fontsize=9, fontweight="bold")
ax.text(3.6, -0.24, "slow policy set", transform=ax.get_xaxis_transform(), ha="center", fontsize=9, fontweight="bold")
ax.set_ylabel(f"cumulative cost 2025-2050 minus\nunlimited imports, fast policy ({ref_tot:.1f} trillion EUR)\n(trillion EUR, undiscounted)")
ax.set_title("(a) Extra cumulative cost", fontsize=10, loc="left", fontweight="bold")
ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color="#999999", label="capital cost"),
                   plt.Rectangle((0, 0), 1, 1, facecolor="#999999", alpha=.4, hatch="///", edgecolor="white", label="operating cost"),
                   plt.Line2D([], [], color="black", marker="o", ls="", label="net")], frameon=False, fontsize=8, loc="upper right")
for r, lab, col, ls in [("ui_slow", "unlimited, slow", "#59a14f", "--")] + [(s, l.replace("\n", " ") + (", fast" if s.endswith("fast") else ", slow"), cc, lls) for s, l, cc, lls in SC if s != "ui_slow"]:
    if r in c:
        bx.plot(x, ann[r] - ann[REF], color=col, ls=ls, lw=2, marker="o", ms=4, label=lab)
bx.axhline(0, color="black", lw=1.4, label="unlimited, fast (reference)")
bx.set_xticks(x); bx.set_ylabel("annual system cost minus unlimited imports, fast (bn EUR/yr)")
bx.set_title("(b) When the extra cost is paid", fontsize=10, loc="left", fontweight="bold")
bx.legend(frameon=False, fontsize=8, loc="upper right")
for a in (ax, bx):
    a.grid(axis="y", color=GRID, lw=.6); a.set_axisbelow(True)
    for s in ("top", "right"):
        a.spines[s].set_visible(False)
fig.tight_layout(); fig.subplots_adjust(bottom=0.2)
fig.savefig(f"{out}/main_fig2_cost.png", dpi=200)
print("wrote", f"{out}/main_fig2_cost.png")
for r in c:
    print(f"{r:11} cum {integ(ann[r]):.2f} trn (cap {integ(cap[r]):.2f}); 2050 annual {ann[r][-1]:.0f}; vs ref by year", np.round(ann[r] - ann[REF]).astype(int))
