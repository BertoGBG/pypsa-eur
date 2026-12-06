"""
Paper v10 (2026-12-06): cost and feasibility of independence as a function of the target year, both policy sets.
Target years: 2036 (early_*), 2040 (ind2040_*), 2045 (ind2045_*), 2050 (late_*); reference: unlimited imports, fast (ui_fast).
Cumulative cost 2025-2050, linear between planning horizons, undiscounted (as plot_cost_v10.py). A run without all six
horizons solved is infeasible from its first missing horizon.
Writes data/v10/independence_year_summary.csv and figures/draft/independence_year.png:
(a) extra cumulative cost vs ui_fast by target year (fast and slow; cross = infeasible), (b) annual difference by horizon.
Inputs: data/v10/costs_<run>.csv, infeasible_runs.csv (run, first_infeasible). Usage: python3 analyse_independence_year.py data_dir out_dir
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
RUNS = {"fast": {2036: "early_fast", 2040: "ind2040_fast", 2045: "ind2045_fast", 2050: "late_fast"},
        "slow": {2036: "early_slow", 2040: "ind2040_slow", 2045: "ind2045_slow", 2050: "late_slow"}}
REF = {"fast": "ui_fast", "slow": "ui_slow"}
COL = {"fast": "#b07aa1", "slow": "#e8a33d"}
# first infeasible horizon of runs that stopped (no costs.csv): from the solver logs on the cluster, data/v10/infeasible_runs.csv
INF = {"early_slow": "2035"}
if os.path.exists(f"{src}/v10/infeasible_runs.csv"):
    INF.update(pd.read_csv(f"{src}/v10/infeasible_runs.csv", dtype=str).set_index("run").first_infeasible.to_dict())


def annual(run):
    f = f"{src}/v10/costs_{run}.csv"
    if not os.path.exists(f):
        return None
    c = pd.read_csv(f)
    return c[[y for y in Y if y in c]].sum() / 1e9


ref = annual("ui_fast")
ref_tot = np.trapezoid(ref.values, x) / 1e3
rows = []
for pol, runs in RUNS.items():
    for T, r in runs.items():
        a = annual(r)
        solved = [] if a is None else [y for y in Y if y in a.index and a[y] > 0]
        feas = len(solved) == len(Y)
        row = {"policy": pol, "target_year": T, "run": r, "feasible": feas,
               "first_infeasible": None if feas else INF.get(r, next((y for y in Y if y not in solved), None))}
        if feas:
            tot = np.trapezoid(a[Y].values, x) / 1e3
            row.update({"cum_trn": tot, "extra_vs_ui_fast_trn": tot - ref_tot, "extra_pct": 100 * (tot / ref_tot - 1)})
            row.update({f"d{y}": a[y] - ref[y] for y in Y})
        rows.append(row)
t = pd.DataFrame(rows)
t.round(3).to_csv(f"{src}/v10/independence_year_summary.csv", index=False)
print(t.round(2).to_string())
ui_slow = annual("ui_slow")
if ui_slow is not None:
    print(f"ui_slow extra vs ui_fast: {np.trapezoid(ui_slow.values, x) / 1e3 - ref_tot:+.2f} trn")

INK, GRID = "#333333", "#e6e6e6"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#777777", "text.color": INK, "axes.labelcolor": INK})
fig, (ax, bx) = plt.subplots(1, 2, figsize=(11, 4.2))
for pol in RUNS:
    q = t[t.policy == pol]
    f = q[q.feasible]
    ax.plot(f.target_year, f.extra_vs_ui_fast_trn, color=COL[pol], marker="o", lw=2, label=f"{pol} policy set")
    for _, r in f.iterrows():
        ax.annotate(f"{r.extra_pct:+.1f}%", (r.target_year, r.extra_vs_ui_fast_trn), xytext=(0, 7), textcoords="offset points",
                    ha="center", fontsize=7.5)
    for _, r in q[~q.feasible].iterrows():
        ax.plot(r.target_year, 0, marker="x", color=COL[pol], ms=9, mew=2)
        ax.annotate(f"slow set infeasible\nin {r.first_infeasible}" if pol == "slow" else f"infeasible in {r.first_infeasible}",
                    (r.target_year, 0), xytext=(0, 9), textcoords="offset points", ha="center", fontsize=7, color=COL[pol])
    for _, r in f.iterrows():
        bx.plot(x, [r[f"d{y}"] for y in Y], color=COL[pol], ls="-" if pol == "fast" else "--", lw=1.6, marker="o", ms=3,
                alpha=0.4 + 0.6 * (r.target_year - 2036) / 14, label=f"{pol}, independent by {r.target_year}")
ax.axhline(0, color="#777777", lw=.8)
if ui_slow is not None:
    d_us = np.trapezoid(ui_slow.values, x) / 1e3 - ref_tot
    ax.axhline(d_us, color=COL["slow"], lw=.9, ls=":")
    ax.text(2050.3, d_us, "unlimited imports,\nslow set", fontsize=7, color=COL["slow"], va="center", ha="left")
ax.set_xlim(2034.5, 2053.5)
ax.set_xticks([2036, 2040, 2045, 2050]); ax.set_xlabel("year of independence")
ax.set_ylabel("cumulative cost 2025-2050 minus unlimited\nimports, fast (trillion EUR, undiscounted)")
ax.set_title("(a) Extra cost by year of independence", fontsize=10, loc="left", fontweight="bold")
ax.legend(frameon=False, fontsize=8)
bx.axhline(0, color="black", lw=1.2)
bx.set_xticks(x); bx.set_ylabel("annual cost minus unlimited imports, fast (bn EUR/yr)")
bx.set_title("(b) When the extra cost is paid", fontsize=10, loc="left", fontweight="bold")
bx.legend(frameon=False, fontsize=7, ncol=2, loc="upper center", bbox_to_anchor=(0.5, 1.0))
bx.set_ylim(None, 200)
for a in (ax, bx):
    a.grid(axis="y", color=GRID, lw=.6); a.set_axisbelow(True)
    for s in ("top", "right"):
        a.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig(f"{out}/independence_year.png", dpi=200)
print("wrote", f"{out}/independence_year.png")
