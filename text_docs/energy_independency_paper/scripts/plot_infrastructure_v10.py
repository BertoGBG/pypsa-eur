"""
Fig. 4 of paper v10 (2026-12-03, reworked 2026-12-06): infrastructure of the main cases, unlimited imports with the
slow policies (reference), independence by 2036 with the fast policies, independence by 2050 (or 2045: arg main2045)
with the slow policies.
(a) Electrolysis capacity (GW of electricity input). Binding constraints are discussed with Fig. 5.
(b) Hydrogen and CO2 pipelines, 2035 and 2050 (TWkm). The power grid (AC + DC) is at its volume limit (x1.25 of today
    by 2050) in every case and year, so it is given as a note, not as bars.
(c) Loading of the power lines: one violin per case and year (weighted Gaussian kernel density over all lines and time
    steps, weight = capacity x length x time, reflected at 0 and 1; as plot_line_loading_v10.py); white bar: median;
    label: share of the line-hours at the limit (loading >= 0.99).
Inputs: data/v10/capacities_<run>.csv, network_volumes_v10.csv, line_loading_v10.csv.
Usage: python3 plot_infrastructure_v10.py data_dir out_dir [main|main2045]
"""
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

src, out = sys.argv[1], sys.argv[2]
which = sys.argv[3] if len(sys.argv) > 3 else "main"
Y = [2025, 2030, 2035, 2040, 2045, 2050]
late = ("ind2045_slow", "independent by 2045, slow policies") if which == "main2045" else ("late_slow", "independent by 2050, slow policies")
SC = [("ui_slow", "unlimited imports, slow policies", "#59a14f", "--"),
      ("early_fast", "independent by 2036, fast policies", "#b07aa1", "-"),
      (late[0], late[1], "#9c6b30" if which == "main" else "#e8a33d", ":" if which == "main" else "--")]
INK, GRID = "#333333", "#e6e6e6"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#777777", "text.color": INK, "axes.labelcolor": INK})
fig, (ax, bx, cx) = plt.subplots(1, 3, figsize=(14, 4.6), gridspec_kw={"width_ratios": [1, 0.9, 1.35]})
# (a) electrolysis
for r, lab, col, ls in SC:
    c = pd.read_csv(f"{src}/v10/capacities_{r}.csv")
    e = c[(c.iloc[:, 0] == "Link") & (c.iloc[:, 1] == "H2 Electrolysis")].iloc[0, 2:].astype(float).values / 1e3
    ax.plot(Y, e, color=col, ls=ls, lw=2, marker="o", ms=4, label=lab)
ax.set_xticks(Y); ax.set_ylabel("electrolysis (GW of electricity input)")
ax.set_title("(a) Electrolysis", fontsize=9.5, fontweight="bold", loc="left")
# (b) pipelines; power grid as a note
nv = pd.read_csv(f"{src}/v10/network_volumes_v10.csv")
grp = {"hydrogen pipelines": ["H2 pipeline (new)", "H2 pipeline (retrofitted)"], "CO$_2$ pipelines": ["CO2 pipeline"]}
w = 0.24
for k, (g, nets) in enumerate(grp.items()):
    for j, y in enumerate((2035, 2050)):
        for i, (r, lab, col, ls) in enumerate(SC):
            v = nv[(nv.run == r) & (nv.year == y) & nv.network.isin(nets)].TWkm.sum()
            xx = k * 2.0 + j * 0.85 + (i - 1) * w
            bx.bar(xx, v, w, color=col, edgecolor="white", lw=.4)
            bx.text(xx, v + 1.5, f"{v:.0f}", ha="center", fontsize=6.5)
        bx.text(k * 2.0 + j * 0.85, -0.06, str(y), transform=bx.get_xaxis_transform(), ha="center", fontsize=8)
    bx.text(k * 2.0 + 0.425, -0.14, g, transform=bx.get_xaxis_transform(), ha="center", fontsize=8.5, fontweight="bold")
grid = {y: nv[(nv.run == SC[0][0]) & (nv.year == y) & nv.network.isin(["AC lines", "DC"])].TWkm.sum() for y in (2035, 2050)}
bx.text(0.98, 0.97, f"power grid at its limit in all cases:\n{grid[2035]:.0f} TWkm in 2035, {grid[2050]:.0f} in 2050",
        transform=bx.transAxes, ha="right", va="top", fontsize=7.5, color="#555555")
bx.set_xticks([]); bx.set_ylabel("transmission volume (TWkm)")
bx.set_title("(b) Pipelines", fontsize=9.5, fontweight="bold", loc="left")
# (c) line loading violins
ll = pd.read_csv(f"{src}/v10/line_loading_v10.csv")
ll["loading"] = ll.loading.clip(upper=1.0)
GY = np.linspace(0, 1, 201); BW = 0.035


def wkde(xv, wv):
    xv, wv = np.asarray(xv), np.asarray(wv) / np.sum(wv)
    dens = np.zeros_like(GY)
    for xx in (xv, -xv, 2 - xv):
        dens += (wv[None, :] * np.exp(-0.5 * ((GY[:, None] - xx[None, :]) / BW) ** 2)).sum(axis=1)
    return dens


YV = [2030, 2035, 2040, 2045, 2050]
for i, y in enumerate(YV):
    for k, (r, lab, col, ls) in enumerate(SC):
        q = ll[(ll.run == r) & (ll.year == y) & (ll.weight > 0)]
        if q.empty:
            continue
        x0 = i + (k - 1) * 0.28
        h = wkde(q.loading.values, q.weight.values); h = h / h.max() * 0.12
        cx.fill_betweenx(GY, x0 - h, x0 + h, color=col, alpha=0.85, lw=0)
        wq = q.sort_values("loading"); cw = (wq.weight.cumsum() / wq.weight.sum()).values
        med = float(wq.loading.values[np.searchsorted(cw, 0.5)])
        cx.plot([x0 - 0.06, x0 + 0.06], [med, med], color="white", lw=1.5)
        at = q.weight[q.loading >= 0.99].sum() / q.weight.sum()
        cx.text(x0, 1.02, f"{100 * at:.0f}", ha="center", va="bottom", fontsize=6.5)
cx.axhline(1.0, color="#999999", lw=0.8, ls="--")
cx.set_xticks(range(len(YV))); cx.set_xticklabels(YV); cx.set_ylim(0, 1.12)
cx.set_ylabel("loading of the power lines (flow / usable capacity)")
cx.set_title("(c) Loading of the power lines (label: % of line-hours at the limit)", fontsize=9.5, fontweight="bold", loc="left")
for a in (ax, bx, cx):
    a.grid(axis="y", color=GRID, lw=.6); a.set_axisbelow(True)
    for s in ("top", "right"):
        a.spines[s].set_visible(False)
handles = [plt.Line2D([], [], color=col, ls=ls, lw=2.2, marker="s", ms=7, label=lab) for r, lab, col, ls in SC]
handles.append(Patch(facecolor="white", edgecolor="#999999", label="(c) white bar: median"))
fig.legend(handles=handles, loc="lower center", ncol=4, fontsize=8.5, frameon=False, handlelength=4)
fig.tight_layout(rect=(0, 0.09, 1, 1))
name = "main_fig4_infrastructure.png" if which == "main" else "main_fig4_infrastructure_2045.png"
fig.savefig(f"{out}/{name}", dpi=200)
print("wrote", f"{out}/{name}")
t = nv[nv.run.isin([s[0] for s in SC]) & nv.year.isin([2035, 2050])].copy()
print(t.pivot_table(index=["network", "year"], columns="run", values="TWkm", aggfunc="sum").round(1).to_string())
