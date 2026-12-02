"""
MOCK-UP (2026-12-02, not in the paper): Fig. 5 with a third shocked fuel, solid biomass.
Left: gas x oil, as main_fig5_exposure.png (dispatch results: extra operating cost when only gas, or
only oil, rises to 120 EUR/MWh; data/dispatch/shock_exposure_gas_oil_120.csv).
Right: biomass x oil, same oil axis. The biomass values are a PLACEHOLDER, not a dispatch result:
first-order estimate = solid biomass bought x (120 EUR/MWh - its model price), i.e. no fuel switching
(upper bound). Quantities from data/main/energy_inputs_main.csv, prices from nodal_prices_main_carriers.csv.
Usage: python3 plot_shock_exposure3_draft.py data_dir out_dir
"""
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

src, out = sys.argv[1], sys.argv[2]
SC = [("main_a1", "unlimited imports", "#59a14f"), ("main_bt1", "energy security", "#b07aa1"),
      ("main_bf1", "energy security per fuel", "#4d4d4d")]
YEARS = [2030, 2035, 2040, 2045, 2050]
go = pd.read_csv(f"{src}/dispatch/shock_exposure_gas_oil_120.csv").set_index(["run", "year"])
e = pd.read_csv(f"{src}/main/energy_inputs_main.csv")
q = e[e.input == "solid biomass"].groupby(["run", "year"]).TWh.sum()
pr = pd.read_csv(f"{src}/main/nodal_prices_main_carriers.csv")
pb = pr[pr.carrier == "solid biomass"].set_index(["run", "year"])["mean"]
bio = {k: q[k] * max(0.0, 120 - pb[k]) / 1e3 for k in q.index if k in pb.index}  # bn EUR/yr

INK, GRID = "#333333", "#e6e6e6"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#777777", "text.color": INK, "axes.labelcolor": INK})
fig, axes = plt.subplots(1, 2, figsize=(11.5, 5.4), sharey=True)
lim = 310
for ax in axes:
    for v in (100, 200, 300, 400, 500):
        xs = np.linspace(0, v, 50)
        ax.plot(xs, v - xs, color="#cccccc", lw=0.8, zorder=0)
        lx, ly = (v * 0.5, v * 0.5) if v <= lim else (v - 0.96 * lim, 0.96 * lim)
        ax.text(lx, ly, f"{v}", color="#999999", fontsize=7.5, ha="center", va="center",
                bbox=dict(facecolor="white", edgecolor="none", pad=0.5))
rows = []
for run, lab, col in SC:
    pts = [(y, go.loc[(run, y), "gas_shock_bn"], go.loc[(run, y), "oil_shock_bn"], bio.get((run, y), np.nan))
           for y in YEARS if (run, y) in go.index]
    yy, gx, oy, bx = zip(*pts)
    off = {"main_a1": (6, 3), "main_bt1": (-30, 3), "main_bf1": (6, -11)}[run]
    for ax, xv in ((axes[0], gx), (axes[1], bx)):
        ax.plot(xv, oy, color=col, lw=2, marker="o", ms=6, mec="white", mew=1, label=lab, zorder=3)
        for y, xx, o in zip(yy, xv, oy):
            if y in (2030, 2035, 2050):
                ax.annotate(str(y), (xx, o), xytext=off, textcoords="offset points", fontsize=7.5, color=col)
    rows += [{"run": run, "year": y, "gas_bn": g, "oil_bn": o, "biomass_placeholder_bn": b} for y, g, o, b in pts]
axes[0].set_xlabel("extra cost if gas rises to 120 EUR/MWh (bn EUR/yr)")
axes[1].set_xlabel("extra cost if solid biomass rises to 120 EUR/MWh (bn EUR/yr)\nPLACEHOLDER: biomass bought x price rise, no fuel switching")
axes[0].set_ylabel("extra cost if oil rises to 120 EUR/MWh (bn EUR/yr)")
axes[0].set_title("(a) Gas and oil (dispatch results)", fontsize=10, loc="left", fontweight="bold")
axes[1].set_title("(b) Biomass and oil (biomass: illustrative)", fontsize=10, loc="left", fontweight="bold")
for ax in axes:
    ax.set_xlim(0, lim); ax.set_ylim(0, lim)
    ax.grid(color=GRID, lw=.6); ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
axes[0].legend(frameon=False, fontsize=8.5, loc="lower right")
axes[1].text(0.98, 0.06, "grey lines: cost of a joint shock (sum)", transform=axes[1].transAxes, ha="right",
             fontsize=7.5, color="#888888")
fig.suptitle("MOCK-UP: biomass exposure is a first-order placeholder, not a dispatch result", fontsize=9, color="#c0392b", x=0.01, ha="left")
fig.tight_layout(rect=(0, 0, 1, 0.96))
fig.savefig(f"{out}/fig5_exposure_3fuels_draft.png", dpi=200)
print("wrote", f"{out}/fig5_exposure_3fuels_draft.png")
print(pd.DataFrame(rows).round(0).to_string(index=False))
