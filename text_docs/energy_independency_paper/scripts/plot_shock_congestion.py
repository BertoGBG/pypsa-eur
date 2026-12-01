"""
Dumbbell chart (2026-12-01): energy transmitted at the limit on the power grid in the price-shock
dispatch of the main cases (a, b-fuel, b-total); one line per year and case, from model prices
(open circle) through gas and oil at 60 EUR/MWh (tick) to 120 EUR/MWh (filled circle).
Only the power grid: AC flows follow Kirchhoff's laws, so they are unique and the dispatch at
model prices reproduces the capacity runs (within 0.2-2 percentage points). Not shown, because
they are not robust with all capacities fixed: congestion rents (shadow prices not unique) and
pipeline shares (many equally cheap routings; barrier without crossover returns an interior one).

Input: data/dispatch_cong/dispatch_main_<year>_congestion.csv (from dispatch_price_shock.py).
Usage: python scripts/plot_shock_congestion.py [out_dir]   (default: figures/)
Colours: a #59a14f, b-fuel #4d4d4d, b-total #b07aa1 (the -fuel / -total colours of Fig. 2);
checked for colour-blind separation (OKLab distance >= 10 under protan, deutan, tritan).
"""
import glob
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.transforms as mtrans  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(BASE, "figures")
CASES = [("main_a1", "a", "#59a14f"), ("main_bf1", "b-fuel", "#4d4d4d"), ("main_bt1", "b-total", "#b07aa1")]
NETS = [("electricity", "Power grid")]
METRICS = [("share_energy_at_limit", "Energy transmitted on lines at their limit (% of all transmitted)", 100.0)]
SHOCKS = ["model", "shock_60", "shock_120"]
INK, MUTED, GRID = "#333333", "#777777", "#e6e6e6"

d = pd.concat(pd.read_csv(f) for f in sorted(glob.glob(f"{BASE}/data/dispatch_cong/dispatch_main_*_congestion.csv")))
years = sorted(d.year.unique())
step = len(CASES) + 1
pos = {(y, run): i * step + j for i, y in enumerate(years) for j, (run, _, _) in enumerate(CASES)}

plt.rcParams.update({"font.size": 8, "axes.edgecolor": MUTED, "xtick.color": MUTED, "ytick.color": INK,
                     "axes.labelcolor": INK, "text.color": INK})
fig, axes = plt.subplots(len(METRICS), len(NETS), figsize=(6.2, 0.17 * step * len(years) * len(METRICS) + 1.4),
                         sharey=True, squeeze=False)
missing = 0
for r, (col, xlabel, scale) in enumerate(METRICS):
    for c, (net, title) in enumerate(NETS):
        ax = axes[r, c]
        for y in years:
            for run, lab, color in CASES:
                p = pos[(y, run)]
                x = d[(d.year == y) & (d.run == run) & (d.network == net)].set_index("case")[col].reindex(SHOCKS) * scale
                if x.isna().any():
                    missing += 1
                v = x.dropna()
                if v.empty:
                    continue
                if len(v) > 1:
                    ax.plot([v.min(), v.max()], [p, p], color=color, lw=2, solid_capstyle="round", zorder=1)
                if pd.notna(x["model"]):
                    ax.scatter(x["model"], p, s=34, facecolor="white", edgecolor=color, lw=1.4, zorder=3)
                if pd.notna(x["shock_60"]):
                    ax.scatter(x["shock_60"], p, s=46, marker="|", color=color, lw=1.6, zorder=3)
                if pd.notna(x["shock_120"]):
                    ax.scatter(x["shock_120"], p, s=34, color=color, edgecolor="white", lw=0.8, zorder=4)
        for i in range(1, len(years)):
            ax.axhline(i * step - 1, color=GRID, lw=0.8, zorder=0)
        lo = d[d.network == net][col].min() * scale
        ax.set_xlim(left=max(0, 5 * int(lo // 5) - 5))
        ax.grid(axis="x", color=GRID, lw=0.6, zorder=0)
        ax.tick_params(axis="y", length=0)
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)
        ax.set_xlabel(xlabel, fontsize=8)
        if r == 0:
            ax.set_title(title, fontsize=9, fontweight="bold", loc="left")
ax0 = axes[0, 0]
ax0.set_yticks([pos[(y, run)] for y in years for run, _, _ in CASES])
ax0.set_yticklabels([lab for _ in years for _, lab, _ in CASES], fontsize=7)
ax0.set_ylim(len(years) * step - 1, -1)
for r in range(len(METRICS)):
    tr = mtrans.blended_transform_factory(axes[r, 0].transAxes, axes[r, 0].transData)
    for i, y in enumerate(years):
        axes[r, 0].text(-0.2, i * step + 1, str(y), transform=tr, ha="right", va="center", fontsize=8, fontweight="bold")
handles = [Line2D([], [], color=col, lw=2, marker="o", ms=5, mec="white", label=lab) for _, lab, col in CASES]
handles += [Line2D([], [], ls="", marker="o", ms=5, mfc="white", mec=INK, label="model prices"),
            Line2D([], [], ls="", marker="|", ms=7, mew=1.6, color=INK, label="gas and oil 60 EUR/MWh"),
            Line2D([], [], ls="", marker="o", ms=5, color=INK, mec="white", label="gas and oil 120 EUR/MWh")]
fig.legend(handles=handles, loc="upper center", ncol=3, frameon=False, fontsize=8, bbox_to_anchor=(0.55, 1.0))
fig.tight_layout(rect=(0.06, 0, 1, 0.9))
os.makedirs(OUT, exist_ok=True)
for ext in ("png", "pdf"):
    fig.savefig(f"{OUT}/fig_shock_congestion.{ext}", dpi=200, bbox_inches="tight")
print("wrote", f"{OUT}/fig_shock_congestion.png", "| missing points:", missing)
e = d[d.network == "electricity"].pivot_table(index=["run", "year"], columns="case", values="share_energy_at_limit") * 100
for c in ("shock_60", "shock_120"):
    if c in e:
        dd = (e[c] - e["model"]).dropna()
        print(f"{c} - model, power grid (pp): min {dd.min():+.1f}, max {dd.max():+.1f}, n={len(dd)}")
