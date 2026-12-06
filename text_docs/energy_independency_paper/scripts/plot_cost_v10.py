"""
Fig. 2 of paper v10: the cost of independence and its timing.
Reference (2026-12-06): unlimited imports with the slow policy set (ui_slow), i.e. today's policy pace without import
limits. Main cases: early independence (2036) with the fast set, independence by 2045 and by 2050 with the slow set; unlimited
imports with the fast set shows the effect of the policies alone. The slow set cannot reach independence by 2036 or 2040.
(a) Cumulative system cost 2025-2050 (linear between planning horizons, undiscounted) minus ui_slow, split into capital
    cost (investment, annualised) and operating cost (fuel and other variable cost); dot and label: net difference.
(b) Annual system cost minus ui_slow, by planning horizon.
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
REF = "ui_slow"
# run, bar label, line label, colour, line style
SC = [("early_fast", "independent\nby 2036,\nfast", "independent by 2036, fast policies", "#b07aa1", "-"),
      ("ind2045_slow", "independent\nby 2045,\nslow", "independent by 2045, slow policies", "#e8a33d", "--"),
      ("late_slow", "independent\nby 2050,\nslow", "independent by 2050, slow policies", "#9c6b30", ":"),
      ("ui_fast", "unlimited\nimports,\nfast", "unlimited imports, fast policies", "#59a14f", "-")]
INFEAS = ["slow policies:\nnot feasible by\n2036 or 2040"]
c = {r: pd.read_csv(f"{src}/v10/costs_{r}.csv") for r in [REF] + [s[0] for s in SC] if os.path.exists(f"{src}/v10/costs_{r}.csv")}
ann = {r: d[Y].sum().values / 1e9 for r, d in c.items()}
cap = {r: d[d.cost == "capital"][Y].sum().values / 1e9 for r, d in c.items()}
integ = lambda v: np.trapezoid(v, x) / 1e3  # trillion EUR
INK, GRID = "#333333", "#e6e6e6"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#777777", "text.color": INK, "axes.labelcolor": INK})
fig, (ax, bx) = plt.subplots(1, 2, figsize=(11.5, 5.2), gridspec_kw={"width_ratios": [1, 1]})
ref_tot = integ(ann[REF])
XS = [0, 1, 2, 3.4]
for xi, (r, lab, _, col, ls) in zip(XS, SC):
    if r not in c:
        continue
    dcap = integ(cap[r]) - integ(cap[REF]); dop = (integ(ann[r]) - integ(cap[r])) - (integ(ann[REF]) - integ(cap[REF]))
    net = dcap + dop
    ax.bar(xi, dcap, 0.6, color=col, edgecolor="white")
    ax.bar(xi, dop, 0.6, bottom=(0 if dop * dcap < 0 else dcap), color=col, alpha=0.4, hatch="///", edgecolor="white")
    ax.plot(xi, net, marker="o", color="black", ms=5, zorder=4)
    top = max(net, dcap, dcap + dop, 0)
    yl = top + 0.06 if net >= 0 else min(net, dcap, dop, dcap + dop) - 0.06
    ax.text(xi, yl, f"{net:+.2f}\n({100 * net / ref_tot:+.1f}%)", ha="center", va="bottom" if net >= 0 else "top", fontsize=8)
ax.axhline(0, color="#777777", lw=.8)
ax.axvline(2.7, color="#cccccc", lw=.8, ls="-")
ax.text(1, 1.0, "independence", transform=ax.get_xaxis_transform(), ha="center", va="bottom", fontsize=8.5, fontweight="bold")
ax.text(3.4, 1.0, "policies only", transform=ax.get_xaxis_transform(), ha="center", va="bottom", fontsize=8.5, fontweight="bold")
ax.text(4.3, -0.75, INFEAS[0], ha="center", va="center", fontsize=7.5, color="#888888")
ax.set_xlim(-0.6, 5.0); ax.set_ylim(-1.3, 2.1)
ax.set_xticks(XS); ax.set_xticklabels([s[1] for s in SC], fontsize=8)
ax.set_ylabel(f"cumulative cost 2025-2050 minus unlimited\nimports, slow policies ({ref_tot:.1f} trillion EUR)\n(trillion EUR, undiscounted)")
ax.set_title("(a) Extra cumulative cost", fontsize=10, loc="left", fontweight="bold", pad=16)
ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color="#999999", label="capital cost"),
                   plt.Rectangle((0, 0), 1, 1, facecolor="#999999", alpha=.4, hatch="///", edgecolor="white", label="operating cost"),
                   plt.Line2D([], [], color="black", marker="o", ls="", label="net")], frameon=False, fontsize=8, loc="upper right")
for r, _, lab, col, ls in SC:
    if r in c:
        bx.plot(x, ann[r] - ann[REF], color=col, ls=ls, lw=2, marker="o", ms=4, label=lab)
bx.axhline(0, color="black", lw=1.4, label="unlimited imports, slow policies (reference)")
bx.set_xticks(x); bx.set_ylabel("annual system cost minus unlimited imports,\nslow policies (bn EUR/yr)")
bx.set_title("(b) When the extra cost is paid", fontsize=10, loc="left", fontweight="bold", pad=16)
bx.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2, handlelength=4)
for a in (ax, bx):
    a.grid(axis="y", color=GRID, lw=.6); a.set_axisbelow(True)
    for s in ("top", "right"):
        a.spines[s].set_visible(False)
fig.tight_layout()
fig.savefig(f"{out}/main_fig2_cost.png", dpi=200)
print("wrote", f"{out}/main_fig2_cost.png")
for r in c:
    print(f"{r:13} cum {integ(ann[r]):.2f} trn, vs {REF} {integ(ann[r]) - ref_tot:+.2f} ({100 * (integ(ann[r]) / ref_tot - 1):+.1f}%); by year",
          np.round(ann[r] - ann[REF]).astype(int))
