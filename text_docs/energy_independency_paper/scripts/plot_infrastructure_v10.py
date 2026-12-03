"""
Fig. 4 of paper v10 (2026-12-03): infrastructure of the five feasible scenarios.
(a) Electrolysis capacity (GW of electricity input); triangle: the hydrogen ramp binds in that horizon (new capacity
    at least 99% of the limit: 125 GW of electricity input per horizon in the fast set, 62.5 GW in the slow set).
(b) Transmission volume of the power grid (AC and DC), the hydrogen pipelines and the CO2 pipelines, 2035 and 2050 (TWkm).
(c) Loading of the power lines: share of the line-hours at the limit (loading >= 0.99 of the usable capacity),
    weighted by capacity x length x time (line_loading.py).
Inputs: data/v10/capacities_<run>.csv, network_volumes_v10.csv, line_loading_v10.csv.
Usage: python3 plot_infrastructure_v10.py data_dir out_dir
"""
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

src, out = sys.argv[1], sys.argv[2]
Y = [2025, 2030, 2035, 2040, 2045, 2050]
SC = [("ui_fast", "unlimited, fast", "#59a14f", "-"), ("early_fast", "early (2036), fast", "#b07aa1", "-"),
      ("late_fast", "late (2050), fast", "#e8a33d", "-"), ("ui_slow", "unlimited, slow", "#59a14f", "--"),
      ("late_slow", "late (2050), slow", "#e8a33d", "--")]
RAMP = {"fast": 125.0, "slow": 62.5}  # GW of electricity input per horizon
INK, GRID = "#333333", "#e6e6e6"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#777777", "text.color": INK, "axes.labelcolor": INK})
fig, (ax, bx, cx) = plt.subplots(1, 3, figsize=(13.5, 4.3), gridspec_kw={"width_ratios": [1, 1.25, 1]})
for r, lab, col, ls in SC:
    c = pd.read_csv(f"{src}/v10/capacities_{r}.csv")
    e = c[(c.iloc[:, 0] == "Link") & (c.iloc[:, 1] == "H2 Electrolysis")].iloc[0, 2:].astype(float).values / 1e3
    ax.plot(Y, e, color=col, ls=ls, lw=2, marker="o", ms=4, label=lab)
    lim = RAMP["fast" if r.endswith("fast") else "slow"]
    for i in range(1, len(Y)):
        if e[i] - e[i - 1] >= 0.99 * lim:
            ax.plot(Y[i], e[i] + 9, marker="v", color=col, ms=7, mec="white")
ax.set_xticks(Y); ax.set_ylabel("electrolysis (GW of electricity input)")
ax.set_title("(a) Electrolysis; triangle: hydrogen ramp binds", fontsize=9.5, fontweight="bold", loc="left")
ax.legend(frameon=False, fontsize=7.8, loc="upper left")
nv = pd.read_csv(f"{src}/v10/network_volumes_v10.csv")
grp = {"power grid": ["AC lines", "DC"], "hydrogen pipelines": ["H2 pipeline (new)", "H2 pipeline (retrofitted)"], "CO$_2$ pipelines": ["CO2 pipeline"]}
w = 0.15
for k, (g, nets) in enumerate(grp.items()):
    for j, y in enumerate((2035, 2050)):
        for i, (r, lab, col, ls) in enumerate(SC):
            v = nv[(nv.run == r) & (nv.year == y) & nv.network.isin(nets)].TWkm.sum()
            x = k * 2.2 + j * 0.95 + (i - 2) * w
            bx.bar(x, v, w, color=col, alpha=1.0 if ls == "-" else 0.45, edgecolor="white", lw=.3)
        bx.text(k * 2.2 + j * 0.95, -0.07, str(y), transform=bx.get_xaxis_transform(), ha="center", fontsize=8)
    bx.text(k * 2.2 + 0.475, -0.16, g, transform=bx.get_xaxis_transform(), ha="center", fontsize=8.5, fontweight="bold")
bx.set_xticks([]); bx.set_yscale("log"); bx.set_ylim(1, 400)
bx.set_ylabel("transmission volume (TWkm, log scale)")
bx.set_title("(b) Networks (pale: slow policy set)", fontsize=9.5, fontweight="bold", loc="left")
ll = pd.read_csv(f"{src}/v10/line_loading_v10.csv")
for r, lab, col, ls in SC:
    q = ll[ll.run == r]
    sh = [100 * q[(q.year == y) & (q.loading >= 0.99)].weight.sum() / q[q.year == y].weight.sum() if (q.year == y).any() else np.nan for y in Y[1:]]
    cx.plot(Y[1:], sh, color=col, ls=ls, lw=2, marker="o", ms=4)
cx.set_xticks(Y[1:]); cx.set_ylim(0, None)
cx.set_ylabel("power line-hours at the limit (%)")
cx.set_title("(c) Congestion of the power grid", fontsize=9.5, fontweight="bold", loc="left")
for a in (ax, bx, cx):
    a.grid(axis="y", color=GRID, lw=.6); a.set_axisbelow(True)
    for s in ("top", "right"):
        a.spines[s].set_visible(False)
fig.tight_layout(); fig.subplots_adjust(bottom=0.2)
fig.savefig(f"{out}/main_fig4_infrastructure.png", dpi=200)
print("wrote", f"{out}/main_fig4_infrastructure.png")
t = nv[nv.run.isin([s[0] for s in SC]) & nv.year.isin([2035, 2050])].copy()
t["group"] = t.network.map({n: g for g, ns in grp.items() for n in ns})
print(t.dropna(subset=["group"]).pivot_table(index=["group", "year"], columns="run", values="TWkm", aggfunc="sum").round(1).to_string())
for r, *_ in SC:
    q = ll[ll.run == r]
    print(r, {y: round(100 * q[(q.year == y) & (q.loading >= 0.99)].weight.sum() / q[q.year == y].weight.sum(), 1) for y in Y[1:]})
