"""
Draft alternative for Fig. 5 (2026-12-01): exposure of the three systems to gas and oil price shocks.
x: extra operating cost when only gas rises to 120 EUR/MWh; y: the same for oil (bn EUR/yr, against
the dispatch at model prices, capacities fixed; coal and lignite at model prices). One point per
scenario and year, joined 2030 -> 2050. Grey diagonals: x + y, the cost of a joint gas and oil shock
if the two add up (they do within 0-14 bn EUR/yr in the dispatch runs).
Inputs: data/dispatch/dispatch_grid_<year>.csv, dispatch_main_<year>*.csv.
Usage: python3 plot_shock_exposure.py data_dir out_dir
"""
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

src, out = sys.argv[1], sys.argv[2]
D = f"{src}/dispatch"
YEARS = [2030, 2035, 2040, 2045, 2050]
SC = [("main_a1", "unlimited imports", "#59a14f"), ("main_bt1", "energy security", "#b07aa1"),
      ("main_bf1", "energy security per fuel", "#4d4d4d")]
MAIN = {2030: "dispatch_main_2030_v3.csv", 2035: "dispatch_main_2035_v4.csv"}
rows = []
for y in YEARS:
    for f in (MAIN.get(y, f"dispatch_main_{y}.csv"), f"dispatch_grid_{y}.csv"):
        if os.path.exists(f"{D}/{f}"):
            rows.append(pd.read_csv(f"{D}/{f}").assign(year=y))
d = pd.concat(rows)
d = d[d.condition == "optimal"].drop_duplicates(["run", "year", "case"], keep="last").set_index(["run", "year", "case"]).opex_bn

INK, GRID = "#333333", "#e6e6e6"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#777777", "text.color": INK, "axes.labelcolor": INK})
fig, ax = plt.subplots(figsize=(6.4, 5.6))
lim = 310
for v in (100, 200, 300, 400, 500):
    xs = np.linspace(0, v, 50)
    ax.plot(xs, v - xs, color="#cccccc", lw=0.8, zorder=0)
    lx, ly = (v * 0.5, v * 0.5) if v <= lim else (v - 0.96 * lim, 0.96 * lim)
    ax.text(lx, ly, f"{v}", color="#999999", fontsize=7.5, ha="center", va="center",
            bbox=dict(facecolor="white", edgecolor="none", pad=0.5))
rows_out = []
for run, lab, col in SC:
    pts = []
    for y in YEARS:
        m, g, o = d.get((run, y, "model")), d.get((run, y, "grid_g120_om")), d.get((run, y, "grid_gm_o120"))
        if None in (m, g, o):
            continue
        pts.append((y, g - m, o - m))
        rows_out.append({"run": run, "year": y, "gas_shock_bn": g - m, "oil_shock_bn": o - m})
    yy, xx, oo = zip(*pts)
    ax.plot(xx, oo, color=col, lw=2, marker="o", ms=6, mec="white", mew=1, label=lab, zorder=3)
    for y, x, o in pts:
        off = {"main_a1": (6, 3), "main_bt1": (-30, 3), "main_bf1": (6, -11)}[run]
        ax.annotate(str(y), (x, o), xytext=off, textcoords="offset points", fontsize=7.5, color=col)
ax.set_xlim(0, lim); ax.set_ylim(0, lim)
ax.set_xlabel("extra cost if gas rises to 120 EUR/MWh (bn EUR/yr)")
ax.set_ylabel("extra cost if oil rises to 120 EUR/MWh (bn EUR/yr)")
ax.grid(color=GRID, lw=.6); ax.set_axisbelow(True)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
ax.legend(frameon=False, fontsize=8.5, loc="lower right")
ax.text(0.98, 0.22, "grey lines: cost of a joint\ngas and oil shock (sum)", transform=ax.transAxes, ha="right",
        fontsize=7.5, color="#888888")
fig.tight_layout()
fig.savefig(f"{out}/main_fig5_exposure_draft.png", dpi=200); fig.savefig(f"{out}/main_fig5_exposure_draft.pdf")
pd.DataFrame(rows_out).round(1).to_csv(f"{src}/dispatch/shock_exposure_gas_oil_120.csv", index=False)
print("wrote", f"{out}/main_fig5_exposure_draft.png")
print(pd.DataFrame(rows_out).round(0).to_string(index=False))
