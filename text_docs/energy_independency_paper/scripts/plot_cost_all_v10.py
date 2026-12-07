"""
Fig. 2 of paper v10 (2026-12-07 review version): feasibility, cost and timing of independence for every scenario solved.
Reference scenario: unlimited imports with the slow policy set (ui_slow).
(a) Cumulative system cost 2025-2050 (linear between planning horizons, undiscounted) minus the reference scenario, by the
    year in which imports end (2036, 2040, 2045, 2050) and for unlimited imports, one bar per policy set; cross: no feasible
    pathway (with the year of infeasibility); label: difference in percent of the reference scenario.
(b) Annual system cost minus the reference scenario, every feasible pathway (fast set solid, slow set dashed; darker = later
    independence).
Inputs: data/v10/costs_<run>.csv. Usage: python3 plot_cost_all_v10.py data_dir out_dir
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
GROUPS = ["2036", "2040", "2045", "2050", "unlimited"]
RUN = {("fast", "2036"): "early_fast", ("fast", "2040"): "ind2040_fast", ("fast", "2045"): "ind2045_fast",
       ("fast", "2050"): "late_fast", ("fast", "unlimited"): "ui_fast",
       ("slow", "2036"): "early_slow", ("slow", "2040"): "ind2040_slow", ("slow", "2045"): "ind2045_slow",
       ("slow", "2050"): "late_slow", ("slow", "unlimited"): "ui_slow"}
INFEAS = {"early_slow": 2035, "ind2040_slow": 2040}
COL = {"fast": "#b07aa1", "slow": "#e8a33d"}
LINE = {("fast", "2036"): "#3f007d", ("fast", "2040"): "#6a51a3", ("fast", "2045"): "#9e9ac8", ("fast", "2050"): "#cbc9e2",
        ("fast", "unlimited"): "#59a14f", ("slow", "2045"): "#d95f0e", ("slow", "2050"): "#fdae6b"}


def ann(r):
    f = f"{src}/v10/costs_{r}.csv"
    return pd.read_csv(f)[Y].sum().values / 1e9 if os.path.exists(f) and r not in INFEAS else None


integ = lambda v: np.trapezoid(v, x) / 1e3
ref = ann(REF); ref_tot = integ(ref)
INK, GRID = "#333333", "#e6e6e6"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#777777", "text.color": INK, "axes.labelcolor": INK})
fig, (ax, bx) = plt.subplots(1, 2, figsize=(12, 4.8), gridspec_kw={"width_ratios": [1, 1.15]})
w = 0.36
rows = []
for gi, g in enumerate(GROUPS):
    for k, pol in enumerate(("fast", "slow")):
        r = RUN[(pol, g)]; xi = gi + (k - 0.5) * w
        a = ann(r)
        if a is None:
            ax.plot(xi, 0.04, marker="x", color=COL[pol], ms=9, mew=2.2)
            ax.text(xi, 0.13, f"infeasible\nin {INFEAS[r]}", ha="center", va="bottom", fontsize=7, color=COL[pol])
            rows.append({"policy": pol, "independence": g, "run": r, "feasible": False})
            continue
        d = integ(a) - ref_tot
        ax.bar(xi, d, w * 0.92, color=COL[pol], edgecolor="white")
        lab = "reference\nscenario" if r == REF else f"{100 * d / ref_tot:+.1f}%"
        ax.text(xi, max(d, 0) + 0.04 if d >= 0 or r == REF else d - 0.04, lab, ha="center",
                va="bottom" if d >= 0 or r == REF else "top", fontsize=7.5)
        rows.append({"policy": pol, "independence": g, "run": r, "feasible": True, "extra_trn": d, "extra_pct": 100 * d / ref_tot})
        lw = 2.2 if g in ("2036", "2045") else 1.4
        if r != REF:
            bx.plot(x, a - ref, color=LINE[(pol, g)], ls="-" if pol == "fast" else "--", lw=lw,
                    marker="o", ms=3, label=f"{pol}, " + (f"independent by {g}" if g != "unlimited" else "unlimited imports"))
ax.axhline(0, color="#777777", lw=.8)
ax.set_xticks(range(len(GROUPS))); ax.set_xticklabels(["2036", "2040", "2045", "2050", "unlimited\nimports"])
ax.set_xlabel("year by which all fossil and biomass imports end")
ax.set_ylabel(f"cumulative system cost 2025-2050 minus the reference\nscenario ({ref_tot:.1f} trillion EUR), trillion EUR")
ax.set_ylim(-1.15, 0.85)
ax.set_title("(a) Feasibility and extra cost of each pathway", fontsize=10, loc="left", fontweight="bold")
ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=COL["fast"], label="fast policy set"),
                   plt.Rectangle((0, 0), 1, 1, color=COL["slow"], label="slow policy set"),
                   plt.Line2D([], [], ls="", marker="x", color="#777777", mew=2, label="no feasible pathway")],
          frameon=False, fontsize=8, loc="upper right")
bx.axhline(0, color="black", lw=1.2)
bx.set_xticks(x); bx.set_ylabel("annual system cost minus the reference scenario (bn EUR/yr)")
bx.set_title("(b) When the extra cost is paid", fontsize=10, loc="left", fontweight="bold")
bx.legend(frameon=False, fontsize=7.5, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.1), handlelength=3.5)
for a_ in (ax, bx):
    a_.grid(axis="y", color=GRID, lw=.6); a_.set_axisbelow(True)
    for s in ("top", "right"):
        a_.spines[s].set_visible(False)
fig.tight_layout()
fig.savefig(f"{out}/main_fig2_cost.png", dpi=200)
print("wrote", f"{out}/main_fig2_cost.png")
print(pd.DataFrame(rows).round(2).to_string())
