"""
Figures of paper v12 (2026-12-15) from the extracted v12 tables (../data/v12/):
  main_fig2_cost.png        total system cost: cumulative 2025-2050 (bars) and per planning horizon (lines), the
                            reference, current policies (all, land transport only), independence by 2050-2036, and
                            current policies with independence by 2045 (by 2040 and 2036 infeasible)
  main_fig6_transport.png   land transport: zero-emission share of the fleet and fleet renewal
Inputs: summary_v12.csv (analyse_core_runs.py, merged), lte_results_v12.csv (lte_results.py).
Usage: python3 plot_v12.py <data_dir> <out_dir>
"""
import os
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

plt.rcParams.update({"font.family": ["Helvetica", "DejaVu Sans"], "font.size": 8.5})
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
YEARS = [2025, 2030, 2035, 2040, 2045, 2050]
# (run, label, colour, line style, hatch)
FIG2 = [
    ("ui_v12", "Unlimited imports (reference)", "#2a78d6", "-", None),
    ("ui_v12_ltcp", "Unlimited imports, land transport\nat current policies", "#7f7f7f", ":", ".."),
    ("ui_current_policies", "Unlimited imports, current policies", "#17a2b8", "--", "///"),
    ("ui_current_policies_ep875", "Unlimited imports, current policies,\ncars 87.5 % (EP vote)", "#0e6e7e", "-.", "xxx"),
    ("late_v12", "Independent by 2050", "#b3529f", "-", None),
    ("ind2045_v12", "Independent by 2045", "#e69f00", "-", None),
    ("ind2040_v12", "Independent by 2040", "#8c564b", "-", None),
    ("early_v12", "Independent by 2036", "#008300", "-", None),
    ("cp_ind2045_v12", "Current policies,\nindependent by 2045", "#d4a017", "--", "///"),
    ("cp_ind2045_v12_ep875", "Current policies, cars 87.5 %,\nindependent by 2045", "#8a6a10", "-.", "xxx"),
]


def style(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.set_axisbelow(True)


def fig_cost(s, out):
    p = s.pivot_table(index="year", columns="run", values="system_cost_bn")
    runs = [r for r in FIG2 if r[0] in p]
    cum = (p * 5).sum() / 1e3
    ref = cum["ui_v12"]
    fig, axes = plt.subplots(1, 2, figsize=(7.8, 4.0), facecolor="white", gridspec_kw={"width_ratios": [1.05, 1.3]})
    ax = axes[0]
    y = np.arange(len(runs) + 2)
    rows = [(r, lab, col, ls, h) for r, lab, col, ls, h in runs]
    rows += [(None, "Current policies,\nindependent by 2040", "#d4a017", "--", None),
             (None, "Current policies,\nindependent by 2036", "#d4a017", "--", None)]
    for yi, (r, lab, col, ls, h) in zip(y, rows):
        if r is None:
            ax.text(0.6, yi, "infeasible (car fleet too slow)", va="center", fontsize=6.4, color=INK2, style="italic")
            continue
        ax.barh(yi, cum[r], color="white" if h else col, edgecolor=col, hatch=h, lw=1.2)
        txt = f"{cum[r]:.1f}" + (" (reference)" if r == "ui_v12" else f"  (+{100 * (cum[r] / ref - 1):.1f}%)")
        ax.text(cum[r] + 0.3, yi, txt, va="center", fontsize=6.6)
    ax.set_yticks(y, [lab for _, lab, *_ in rows], fontsize=6.6)
    ax.set_ylim(len(rows) - 0.4, -0.6)
    ax.set_xlim(0, max(cum[[r for r, *_ in runs]]) * 1.45)
    ax.set_xlabel("total system cost 2025–2050, trillion €")
    ax.set_title("a  Cumulative", fontsize=9, loc="left", weight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    ax = axes[1]
    for r, lab, col, ls, h in runs:
        ax.plot(p.index, p[r], color=col, ls=ls, marker="o", ms=3.0, lw=1.5, label=lab.replace("\n", " "))
    ax.set_xticks(YEARS)
    ax.set_ylabel("total system cost, bn€/yr")
    ax.set_title("b  Per planning horizon", fontsize=9, loc="left", weight="bold")
    style(ax)
    h_, l_ = ax.get_legend_handles_labels()
    fig.legend(h_, l_, loc="lower center", ncol=3, frameon=False, fontsize=6.4, bbox_to_anchor=(0.55, -0.03))
    fig.tight_layout(rect=(0, 0.14, 1, 1))
    fig.savefig(os.path.join(out, "main_fig2_cost.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)
    return pd.DataFrame({"cumulative_trn": cum, "extra_pct": 100 * (cum / ref - 1)})


def fig_transport(lte, out):
    lte = lte.copy()
    lte["ZEV"] = 100 * (lte["BEV"] + lte["FCEV"])
    runs = [("ui_v12", "Unlimited imports (reference)", "#2a78d6", "-"),
            ("ui_current_policies", "Unlimited imports, current policies", "#17a2b8", "--"),
            ("early_v12", "Independent by 2036", "#008300", "-"),
            ("ind2045_v12", "Independent by 2045", "#e69f00", "-")]   # the four systems of Figures 3-6
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.1), facecolor="white")
    ax = axes[0]
    for r, lab, col, ls in runs:
        d = lte[lte.run == r].set_index("year")
        ax.plot(d.index, d.ZEV, color=col, ls=ls, marker="o", ms=3.5, lw=1.6, label=lab)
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
    fig.savefig(os.path.join(out, "main_fig6_transport.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)


def main():
    d, out = sys.argv[1:3]
    os.makedirs(out, exist_ok=True)
    s = pd.read_csv(os.path.join(d, "v12", "summary_v12.csv"))
    print(fig_cost(s, out).round(2).to_string())
    fig_transport(pd.read_csv(os.path.join(d, "v12", "lte_results_v12.csv")), out)


if __name__ == "__main__":
    main()
