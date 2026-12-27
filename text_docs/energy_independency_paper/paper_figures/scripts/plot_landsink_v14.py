"""
Land-sink figure of paper v14 (2026-12-27; Supplemental Note S16): each pathway with and without the correction of the
climate path for the projected shortfall of the land sink. Panels: cumulative system cost 2025-2050; in 2050, fossil oil,
fossil gas, imported solid biomass, direct air capture, land-based removals (afforestation, perennials, biochar) and the
extra cost of a 2022-type shock (solved). Pathways: least-cost path with unlimited imports, current policies,
independence by 2036 and by 2045.
Inputs: data/v14/summary_v14.csv, ../dispatch_v12/<run>_2050.csv.
Usage (from text_docs/energy_independency_paper): python3 paper_figures/scripts/plot_landsink_v14.py <out_dir>
"""
import sys

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else "figures_v14"
plt.rcParams.update({"font.family": ["Helvetica", "DejaVu Sans"], "font.size": 8.5})
INK, INK2, MUTED, GRID = "#1a1a1a", "#52514e", "#8a8984", "#e6e5e1"
PATHS = [("ui_v12", "lulucfoff_ui_v12", "Least-cost,\nimports", "#8a8984"),
         ("ui_current_policies", "lulucfoff_ui_current_policies", "Current\npolicies", "#17a2b8"),
         ("early_v12", "lulucfoff_early_v12", "Indep.\n2036", "#008300"),
         ("ind2045_v12", "lulucfoff_ind2045_v12", "Indep.\n2045", "#e69f00")]
s = pd.read_csv("data/v14/summary_v14.csv").set_index(["run", "year"])
cum = (s.system_cost_bn.unstack("run") * 5).sum() / 1e3


def v2050(run, key):
    if key == "cum":
        return cum[run]
    if key == "land":
        return sum(s.loc[(run, 2050), c] for c in ("cdr_afforestation_Mt", "cdr_perennials_Mt", "cdr_biochar_Mt"))
    if key == "shock":
        d = pd.read_csv(f"../dispatch_v12/{run}_2050.csv").set_index("case")
        return float(d.loc["v11_2022", "opex_bn"] - d.loc["model", "opex_bn"])
    return s.loc[(run, 2050), key]


PANELS = [("cum", "Cumulative system cost\n2025-2050, trn EUR", "{:.1f}"), ("oil_TWh", "Fossil oil, 2050, TWh", "{:.0f}"),
          ("gas_TWh", "Fossil gas, 2050, TWh", "{:.0f}"), ("biomass_import_TWh", "Imported solid biomass,\n2050, TWh", "{:.0f}"),
          ("dac_Mt", "Direct air capture, 2050, MtCO$_2$", "{:.0f}"), ("land", "Land-based removals,\n2050, MtCO$_2$", "{:.0f}"),
          ("shock", "Extra cost of a 2022-type\nshock, 2050, bn EUR", "{:.0f}")]
fig, axs = plt.subplots(2, 4, figsize=(11.0, 6.6), facecolor="white")
axes = axs.flat
rows = []
for ax, (key, title, fmt) in zip(axes, PANELS):
    x = np.arange(len(PATHS))
    for k, (w, wo, lab, c) in enumerate(PATHS):
        a, b = v2050(wo, key), v2050(w, key)
        ax.bar(k - 0.19, a, 0.36, color="white", edgecolor=c, hatch="////", lw=1.0, zorder=2)
        ax.bar(k + 0.19, b, 0.36, color=c, edgecolor="white", lw=0.6, zorder=2)
        rows.append({"panel": key, "pathway": lab.replace("\n", " "), "without": a, "with": b})
        for xx, v in ((k - 0.19, a), (k + 0.19, b)):
            ax.text(xx, v, fmt.format(v), ha="center", va="bottom", fontsize=6.2, color=INK2, rotation=90 if key != "cum" else 0)
    ax.set_xticks(x)
    ax.set_xticklabels([p[2] for p in PATHS], fontsize=7.0)
    ax.set_title(title, fontsize=8.2, loc="left", color=INK)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(MUTED)
    ax.grid(axis="y", color=GRID, lw=0.7)
    ax.set_axisbelow(True)
    hi = max(r["without"] for r in rows if r["panel"] == key) if key else 1
    hi = max(hi, max(r["with"] for r in rows if r["panel"] == key))
    ax.set_ylim(0 if key != "cum" else 27.5, hi * 1.22 if key != "cum" else 31.0)
lax = axs.flat[-1]
lax.axis("off")
lax.legend(handles=[Patch(facecolor="white", edgecolor=INK2, hatch="////", label="without the land-sink\ncorrection (net zero in 2050)"),
                    Patch(facecolor=INK2, label="with the land-sink correction\n(-129 MtCO$_2$ in 2050)")],
           loc="center", frameon=False, fontsize=8.4, title="colours: pathway", title_fontsize=7.8)
fig.tight_layout()
fig.savefig(f"{OUT}/si_v14_landsink.png", dpi=220, facecolor="white")
t = pd.DataFrame(rows)
t.round(2).to_csv(f"{OUT}/si_v14_landsink.csv", index=False)
print(t.round(1).to_string(index=False))
