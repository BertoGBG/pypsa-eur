"""
Supplemental figure on networks and land transport (2026-11-29), reference path.

Panels:
  (a) power grid volume (AC + DC, TWkm) and the allowed volume of the grid-
      expansion limit (dotted); markers where the limit binds
  (b) shadow price of the grid-expansion limit (EUR per MWkm)
  (c) H2 pipelines (TWkm)
  (d) CO2 pipelines (TWkm)
  (e,f) scenarios b and c: liquid fuel for land transport (exogenous fleet),
      fossil oil allowed by the oil limit and fossil oil used (TWh); markers
      where the oil limit binds

Usage: python3 plot_grid_transport.py core_results_dir out_dir
"""
import sys

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D

src, out = sys.argv[1], sys.argv[2]
g = pd.concat([pd.read_csv(f"{src}/grid_transport.csv"), pd.read_csv(f"{src}/grid_transport_tr.csv")]).set_index(["run", "year"])
s = pd.read_csv(f"{src}/core_summary.csv").set_index(["run", "year"])
Y = [2025, 2030, 2035, 2040, 2045, 2050]
COL = {"a": "#1f77b4", "b": "#ff7f0e", "c": "#2ca02c"}
NAME = {"a": "a: climate target only", "b": "b: imports end with the climate target", "c": "c: early independence"}
EF_OIL = 0.2571
OIL_LIMIT = {  # MtCO2 of carbon content (config/test_ei/scenarios_core6.yaml)
    "core_b0": [1582.6, 966.7, 358.8, 133.6, 104.8, 79.2], "core_b1": [1544.5, 918.1, 291.5, 133.6, 104.8, 79.2],
    "core_c0": [1638.4, 451.7, 187.9, 134.1, 104.8, 79.2], "core_c1": [1638.4, 281.6, 171.7, 133.6, 104.8, 79.2]}


def series(df, run, col):
    return df.loc[run][col].reindex(Y)


fig, axes = plt.subplots(3, 2, figsize=(12, 12))
ax_g, ax_mu, ax_h2, ax_co2, ax_b, ax_c = axes.flat
for sc in "abc":
    for lu, ls in [("0", "-"), ("1", "--")]:
        r = f"core_{sc}{lu}"
        mfc = "white" if lu == "1" else COL[sc]
        v = series(g, r, "grid_TWkm"); mu = series(g, r, "mu_lv_limit").abs()
        ax_g.plot(Y, v, color=COL[sc], ls=ls, lw=1.4)
        b = mu > 0.5
        ax_g.plot([y for y, k in zip(Y, b) if k], v[b], ls="", marker="s", ms=5, color=COL[sc], mfc=mfc)
        if lu == "0":
            ax_g.plot(Y, series(g, r, "lv_limit_TWkm"), color=COL[sc], ls=":", lw=1)
        ax_mu.plot(Y, mu, color=COL[sc], ls=ls, lw=1.4, marker="o", ms=3.5, mfc=mfc)
        ax_h2.plot(Y, series(g, r, "h2_pipe_TWkm"), color=COL[sc], ls=ls, lw=1.4, marker="o", ms=3.5, mfc=mfc)
        ax_co2.plot(Y, series(g, r, "co2_pipe_TWkm"), color=COL[sc], ls=ls, lw=1.4, marker="o", ms=3.5, mfc=mfc)
ax_g.set_title("Power grid (AC lines and DC links)", fontsize=10); ax_g.set_ylabel("TWkm")
ax_mu.set_title("Shadow price of the grid-expansion limit", fontsize=10); ax_mu.set_ylabel("EUR/MWkm")
ax_h2.set_title("Hydrogen pipelines", fontsize=10); ax_h2.set_ylabel("TWkm")
ax_co2.set_title("CO$_2$ pipelines", fontsize=10); ax_co2.set_ylabel("TWkm")
for ax, sc in [(ax_b, "b"), (ax_c, "c")]:
    for lu, ls in [("0", "-"), ("1", "--")]:
        r = f"core_{sc}{lu}"
        mfc = "white" if lu == "1" else COL[sc]
        if lu == "0":
            ax.plot(Y, series(g, r, "lt_oil_TWh"), color="black", lw=2, label="liquid fuel for land transport, default fleet")
            ax.plot(Y, series(g, f"tr_{sc}1", "lt_oil_TWh"), color="black", lw=2, ls=(0, (1, 1.5)),
                    label="liquid fuel for land transport, fast electrification")
        lim = [x / EF_OIL for x in OIL_LIMIT[r]]
        ax.plot(Y, lim, color="tab:red", ls=ls, lw=1.4, label="fossil oil allowed by the oil limit" if lu == "0" else None)
        used = series(s, r, "oil_TWh")
        ax.plot(Y, used, color="gray", ls=ls, lw=1.2, label="fossil oil used (all sectors)" if lu == "0" else None)
        mu = series(s, r, "mu_oil").abs()
        bnd = mu > 0.5
        ax.plot([y for y, k in zip(Y, bnd) if k], used[bnd], ls="", marker="^", ms=6, color="tab:red",
                mfc="white" if lu == "1" else "tab:red",
                label="oil limit binds" if lu == "0" else None)
    ax.set_title(f"Land transport and the oil limit, {NAME[sc]}", fontsize=10); ax.set_ylabel("TWh/yr")
    ax.set_ylim(0, None)
ax_b.legend(fontsize=7.5, loc="upper right")
for ax in axes.flat:
    ax.set_xticks(Y); ax.grid(alpha=.3)
handles = [Line2D([], [], color=COL[c], label=NAME[c]) for c in "abc"]
handles += [Line2D([], [], color="gray", ls="-", label="without LULUCF correction"),
            Line2D([], [], color="gray", ls="--", label="with LULUCF correction"),
            Line2D([], [], color="gray", ls=":", label="allowed grid volume"),
            Line2D([], [], color="gray", ls="", marker="s", label="grid limit binds")]
fig.legend(handles=handles, loc="lower center", ncol=4, fontsize=8.5, frameon=False)
fig.suptitle("Networks built and land transport against the oil limit, reference path", fontsize=12)
fig.tight_layout(rect=(0, .05, 1, .97))
fig.savefig(f"{out}/grid_transport.png", dpi=170); plt.close(fig)
print("written")
