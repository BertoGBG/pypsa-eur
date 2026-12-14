"""
Figures of paper v11 (2026-12-13) from the extracted v11 tables (../data/v11/):
  main_fig2_cost.png        extra system cost of independence by target year (annual and cumulative)
  main_fig3_transport.png   endogenous land transport: zero-emission share and fleet renewal
  main_fig4_prices.png      CO2 price and prices of methane, hydrogen and electricity
Inputs: summary_v11_<run>.csv (analyse_core_runs.py), lte_results_v11.csv (lte_results.py).
Usage: python3 plot_v11.py <data_dir> <out_dir>
"""
import glob
import os
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

plt.rcParams.update({"font.family": ["Helvetica", "DejaVu Sans"], "font.size": 8.5})
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
RUNS = {
    "ui_v11": ("unlimited imports (reference)", "#2a78d6", "-"),
    "ui_nobio_v11": ("unlimited fossil imports, no biomass imports", "#17a2b8", "--"),
    "late_v11": ("independent by 2050", "#b3529f", "-"),
    "ind2045_v11": ("independent by 2045", "#e69f00", "-"),
    "ind2040_v11": ("independent by 2040", "#8c564b", "-"),
    "early_v11": ("independent by 2036", "#008300", "-"),
    "perfuel_early_v11": ("independent by 2036, same pace per fuel", "#7fbf3f", ":"),
}
YEARS = [2025, 2030, 2035, 2040, 2045, 2050]


def style(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.set_axisbelow(True)


def load_summary(d):
    s = pd.concat([pd.read_csv(f) for f in glob.glob(os.path.join(d, "summary_v11_*.csv"))])
    return s[s.run.isin(RUNS)]


def fig_cost(s, out):
    p = s.pivot_table(index="year", columns="run", values="system_cost_bn")
    extra = p.sub(p["ui_v11"], axis=0)
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.1), facecolor="white", gridspec_kw={"width_ratios": [1.5, 1]})
    ax = axes[0]
    for r, (lab, col, ls) in RUNS.items():
        if r in ("ui_v11", "ui_nobio_v11") or r not in extra:   # the variant without biomass imports: Supplemental Note S8
            continue
        ax.plot(extra.index, extra[r], color=col, ls=ls, marker="o", ms=3.5, lw=1.6, label=lab)
    ax.axhline(0, color=INK2, lw=0.6)
    ax.set_xticks(YEARS)
    ax.set_ylabel("extra system cost vs reference, bn€/yr")
    ax.set_title("a  Annual extra cost", fontsize=9, loc="left", weight="bold")
    ax.legend(frameon=False, fontsize=6.2, loc="upper left")
    style(ax)
    ax = axes[1]
    cum = (extra * 5).sum()
    share = 100 * cum / (p["ui_v11"] * 5).sum()
    order = [r for r in ["late_v11", "ind2045_v11", "ind2040_v11", "early_v11", "perfuel_early_v11"] if r in cum]
    y = np.arange(len(order))
    ax.barh(y, [cum[r] for r in order], color=[RUNS[r][1] for r in order], edgecolor="white")
    for yi, r in zip(y, order):
        ax.text(cum[r] + 25, yi, f"{cum[r]:,.0f} bn€ ({share[r]:.1f}%)", va="center", fontsize=6.8)
    ax.set_yticks(y, [RUNS[r][0].replace("independent by ", "by ").replace("unlimited fossil imports, no biomass imports", "no biomass imports").replace(", same pace per fuel", ", per fuel") for r in order], fontsize=7)
    ax.invert_yaxis()
    ax.set_xlim(0, max(cum[order]) * 1.6)
    ax.set_xlabel("cumulative extra cost 2025–2050, bn€")
    ax.set_title("b  Cumulative (share of system cost)", fontsize=9, loc="left", weight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "main_fig2_cost.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)
    t = pd.DataFrame({"cumulative_extra_bn": cum, "share_pct": share})
    t.to_csv(os.path.join(out, "v11_cost_summary.csv"))
    return extra, t


FIG2 = [  # (run, label, colour, line style); ui_slow: v10 placeholder until the v11 current-policy run exists
    ("ui_v11", "Unlimited imports (reference)", "#2a78d6", "-"),
    ("ui_slow", "Unlimited imports, land transport\nat current policy (v10 placeholder)", "#7f7f7f", "--"),
    ("late_v11", "Independent by 2050", "#b3529f", "-"),
    ("ind2045_v11", "Independent by 2045", "#e69f00", "-"),
    ("ind2040_v11", "Independent by 2040", "#8c564b", "-"),
    ("early_v11", "Independent by 2036", "#008300", "-"),
]


def fig_cost_abs(s, d, out):
    """Fig. 2 (2026-12-14): total system cost, absolute. Left: cumulative 2025-2050 (each horizon for five years,
    undiscounted); right: per planning horizon."""
    v10 = os.path.join(d, "..", "v10", "summary_v10_ui_slow.csv")
    s = pd.concat([s, pd.read_csv(v10)]) if os.path.exists(v10) else s
    p = s.pivot_table(index="year", columns="run", values="system_cost_bn")
    runs = [r for r in FIG2 if r[0] in p]
    cum = (p * 5).sum() / 1e3   # trillion EUR
    ref = cum["ui_v11"]
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.3), facecolor="white", gridspec_kw={"width_ratios": [1, 1.35]})
    ax = axes[0]
    y = np.arange(len(runs))
    for yi, (r, lab, col, ls) in zip(y, runs):
        ax.barh(yi, cum[r], color="white" if ls == "--" else col, edgecolor=col, hatch="///" if ls == "--" else None, lw=1.2)
        txt = f"{cum[r]:.1f}" + (" (reference)" if r == "ui_v11" else ("" if r == "ui_slow" else f"  (+{100 * (cum[r] / ref - 1):.1f}%)"))
        ax.text(cum[r] + 0.3, yi, txt, va="center", fontsize=6.8)
    ax.set_yticks(y, [lab for _, lab, _, _ in runs], fontsize=6.8)
    ax.invert_yaxis()
    ax.set_xlim(0, max(cum[[r for r, *_ in runs]]) * 1.45)
    ax.set_xlabel("total system cost 2025–2050, trillion €")
    ax.set_title("a  Cumulative", fontsize=9, loc="left", weight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    ax = axes[1]
    for r, lab, col, ls in runs:
        ax.plot(p.index, p[r], color=col, ls=ls, marker="o", ms=3.2, lw=1.5, label=lab.replace("\n", " "))
    ax.set_xticks(YEARS)
    ax.set_ylabel("total system cost, bn€/yr")
    ax.set_title("b  Per planning horizon", fontsize=9, loc="left", weight="bold")
    style(ax)
    h, l = ax.get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, frameon=False, fontsize=6.6, bbox_to_anchor=(0.55, -0.02))
    fig.tight_layout(rect=(0, 0.12, 1, 1))
    fig.savefig(os.path.join(out, "main_fig2_cost.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)
    return cum


def fig_transport(lte, out):
    lte = lte.copy()
    lte["ZEV"] = 100 * (lte["BEV"] + lte["FCEV"])
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.0), facecolor="white")
    ax = axes[0]
    for r in ["ui_v11", "ind2040_v11", "early_v11"]:
        d = lte[lte.run == r].set_index("year")
        ax.plot(d.index, d.ZEV, color=RUNS[r][1], marker="o", ms=3.5, lw=1.6, label=RUNS[r][0])
    ax.plot(YEARS, [5, 28, 61, 89, 100, 100], color=INK, ls=":", lw=1, label="previous fast policy path")
    ax.plot(YEARS, [5, 20, 45, 70, 85, 100], color=INK2, ls="-.", lw=1, label="previous slow policy path (current policy)")
    ax.set_xticks(YEARS)
    ax.set_ylim(0, 104)
    ax.set_ylabel("zero-emission share of land transport, %")
    ax.set_title("a  Chosen by the model", fontsize=9, loc="left", weight="bold")
    ax.legend(frameon=False, fontsize=6.4, loc="lower right")
    style(ax)
    ax = axes[1]
    x = np.arange(len(YEARS[1:]))
    w = 0.38
    for k, r in enumerate(["ui_v11", "early_v11"]):
        d = lte[lte.run == r].set_index("year").reindex(YEARS[1:])
        new = 100 * d["new vehicles (share of fleet)"].fillna(0)
        early = 100 * d["retired early"].fillna(0)
        ax.bar(x + (k - 0.5) * w, new - early, width=w, color=RUNS[r][1], alpha=0.85, edgecolor="white",
               label=f"{RUNS[r][0].split(' (')[0]}: replacing vehicles at 20 years")
        ax.bar(x + (k - 0.5) * w, early, bottom=new - early, width=w, color="white", edgecolor=RUNS[r][1], hatch="////",
               label="early retirement (residual value)" if k == 1 else None)
    ax.axhline(30, color=INK2, ls="--", lw=0.9)
    ax.text(x[-1] + 0.45, 30.6, "market cap 6 %/yr", fontsize=6.5, ha="right", color=INK2)
    ax.set_xticks(x, YEARS[1:])
    ax.set_ylim(0, 40)
    ax.set_ylabel("new vehicles in the horizon, % of fleet")
    ax.set_title("b  Fleet renewal", fontsize=9, loc="left", weight="bold")
    ax.legend(frameon=False, fontsize=6.2, loc="upper left")
    style(ax)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "main_fig3_transport.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)


def fig_prices(s, out):
    panels = [("co2_price", "a  CO₂ price, €/t"), ("price_methane", "b  Methane, €/MWh"),
              ("price_hydrogen", "c  Hydrogen, €/MWh"), ("price_electricity", "d  Electricity, €/MWh")]
    fig, axes = plt.subplots(1, 4, figsize=(11, 2.9), facecolor="white")
    for ax, (v, t) in zip(axes, panels):
        p = s.pivot_table(index="year", columns="run", values=v)
        for r, (lab, col, ls) in RUNS.items():
            if r in p:
                ax.plot(p.index, p[r], color=col, ls=ls, marker="o", ms=2.8, lw=1.4, label=lab)
        ax.set_xticks(YEARS[1::2] if False else YEARS)
        ax.tick_params(axis="x", labelsize=7, rotation=45)
        ax.set_title(t, fontsize=9, loc="left", weight="bold")
        style(ax)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=4, frameon=False, fontsize=7, bbox_to_anchor=(0.5, -0.02))
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    fig.savefig(os.path.join(out, "main_fig4_prices.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)


def main():
    d, out = sys.argv[1:3]
    os.makedirs(out, exist_ok=True)
    s = load_summary(d)
    extra, t = fig_cost(s, out)
    print(fig_cost_abs(s, d, out).round(2).to_string())
    fig_transport(pd.read_csv(os.path.join(d, "lte_results_v11.csv")), out)
    fig_prices(s, out)
    print(extra.round(1).to_string())
    print(t.round(2).to_string())


if __name__ == "__main__":
    main()
