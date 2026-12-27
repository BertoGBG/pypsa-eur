"""
Land-transport figure of paper v14 (2026-12-27; Supplemental Note S9, referred to from the main text): zero-emission share
of the fleet and fleet renewal for the four systems of v14, from data/v14/lte_results_v14.csv (fig_transport of
plot_v12.py with the v14 systems). Usage: python3 plot_transport_v14.py <data_dir> <out_dir>
"""
import os
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

plt.rcParams.update({"font.family": ["Helvetica", "DejaVu Sans"], "font.size": 8.5})
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
YEARS = [2025, 2030, 2035, 2040, 2045, 2050]
def style(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.set_axisbelow(True)


def fig_transport(lte, out):
    lte = lte.copy()
    lte["ZEV"] = 100 * (lte["BEV"] + lte["FCEV"])
    runs = [("lulucfoff_ui_current_policies", "Current policies", "#5f6b73", "--"),
            ("ui_current_policies", "Current policies + land-sink correction", "#17a2b8", "-"),
            ("early_v12", "Independent by 2036 + land-sink correction", "#008300", "-"),
            ("ind2045_v12", "Independent by 2045 + land-sink correction", "#e69f00", "-")]   # the four systems of paper v14
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.1), facecolor="white")
    ax = axes[0]
    for r, lab, col, ls in runs:
        d = lte[lte.run == r].set_index("year")
        ax.plot(d.index, d.ZEV, color=col, ls=ls, marker="o", ms=3.5, lw=1.6, label=lab, zorder=4 if ls == "--" else 3)
    ax.set_xticks(YEARS)
    ax.set_ylim(0, 104)
    ax.set_ylabel("zero-emission share of the fleet, %")
    ax.set_title("a  Zero-emission vehicles", fontsize=9, loc="left", weight="bold")
    ax.legend(frameon=False, fontsize=6.6, loc="upper left")
    style(ax)
    ax = axes[1]
    x = np.arange(len(YEARS[1:]))
    sel = runs
    w = 0.2
    for k, (r, lab, col, ls) in enumerate(sel):
        d = lte[lte.run == r].set_index("year").reindex(YEARS[1:])
        new = 100 * d["new vehicles (share of fleet)"].fillna(0)
        early = 100 * d["retired early"].fillna(0)
        ax.bar(x + (k - 1.5) * w, new - early, width=w, color=col, alpha=0.85, edgecolor="white")
        ax.bar(x + (k - 1.5) * w, early, bottom=new - early, width=w, color="white", edgecolor=col, hatch="////")
    ax.axhline(33.5, color=INK2, ls="--", lw=0.9)
    ax.text(x[0] - 0.45, 34.2, "market cap 6.7 %/yr (~20 million cars)", fontsize=6.3, ha="left", color=INK2)
    ax.set_xticks(x, YEARS[1:])
    ax.set_ylim(0, 50)
    ax.set_ylabel("new vehicles in the horizon, % of fleet")
    ax.set_title("b  Fleet renewal", fontsize=9, loc="left", weight="bold")
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(facecolor="#9a9a9a", edgecolor="white", label="vehicles reaching 20 years"),
                       Patch(facecolor="white", edgecolor="#6b6b6b", hatch="////", label="early scrapping at residual value")],
              frameon=False, fontsize=6.6, loc="upper left", ncol=2, title="colours as in a", title_fontsize=6.3,
              alignment="left")
    style(ax)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "si_v14_transport.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)

def main():
    d, out = sys.argv[1:3]
    os.makedirs(out, exist_ok=True)
    lte = pd.read_csv(os.path.join(d, "v14", "lte_results_v14.csv"))
    fig_transport(lte, out)
    t = lte[lte.run.isin(["lulucfoff_ui_current_policies", "ui_current_policies", "early_v12", "ind2045_v12"])].copy()
    t["ZEV %"] = 100 * (t.BEV + t.FCEV)
    print(t.pivot_table(index="year", columns="run", values="ZEV %").round(1).to_string())


if __name__ == "__main__":
    main()
