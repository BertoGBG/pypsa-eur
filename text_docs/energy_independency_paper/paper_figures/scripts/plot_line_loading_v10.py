"""
Paper v10 (2026-12-06), Supplemental Note S12: distribution of the loading of the power lines (from plot_line_loading.py, 2026-12-02): one violin (weighted Gaussian kernel density,
reflected at 0 and 1) per scenario and year, built from all lines and all time steps, weighted by capacity x length x time (line_loading.py). Loading 1 is
the usable capacity (0.7 x rating for AC lines, the N-1 approximation). Labels: share of the weighted
line-hours at the limit (loading >= 0.99). Works for any time resolution; with the two-week averaging
of the preliminary runs the loadings are averages and the distribution is compressed.
Feasible runs only; panels: fast policy set (unlimited, early, late) and slow policy set (unlimited, late; early is infeasible).
Input: data/v10/line_loading_v10.csv. Usage: python3 plot_line_loading_v10.py data_dir out_dir
"""
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

src, out = sys.argv[1], sys.argv[2]
d = pd.read_csv(f"{src}/v10/line_loading_v10.csv")
d["loading"] = d.loading.clip(upper=1.0)
YEARS = [2030, 2035, 2040, 2045, 2050]
PANELS = [("Fast policy set", [("ui_fast", "unlimited imports", "#59a14f"), ("early_fast", "independence by 2036", "#b07aa1"),
                                 ("late_fast", "independence by 2050", "#9c6b30")]),
          ("Slow policy set (independence by 2036 or 2040 infeasible)", [("ui_slow", "unlimited imports", "#59a14f"),
                                                ("ind2045_slow", "independence by 2045", "#e8a33d"), ("late_slow", "independence by 2050", "#9c6b30")])]
GRIDY = np.linspace(0, 1, 201)
BW = 0.035  # kernel bandwidth (loading units)


def wkde(x, w):
    """Weighted Gaussian kernel density on [0, 1], reflected at both bounds."""
    x, w = np.asarray(x), np.asarray(w) / np.sum(w)
    dens = np.zeros_like(GRIDY)
    for xx in (x, -x, 2 - x):
        dens += (w[None, :] * np.exp(-0.5 * ((GRIDY[:, None] - xx[None, :]) / BW) ** 2)).sum(axis=1)
    return dens
INK, GRID = "#333333", "#e6e6e6"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#777777", "text.color": INK, "axes.labelcolor": INK})
fig, axes = plt.subplots(2, 1, figsize=(10.5, 7.6), sharex=True)
half = 0.13  # half width of the widest violin
rows = []
for ax, (ptitle, SC) in zip(axes, PANELS):
    for i, y in enumerate(YEARS):
        for k, (run, lab, col) in enumerate(SC):
            q = d[(d.run == run) & (d.year == y) & (d.weight > 0)]
            if q.empty:
                continue
            x0 = i + (k - (len(SC) - 1) / 2) * 0.3
            h = wkde(q.loading.values, q.weight.values)
            h = h / h.max() * half
            ax.fill_betweenx(GRIDY, x0 - h, x0 + h, color=col, alpha=0.85, lw=0)
            wq = q.sort_values("loading")
            cw = wq.weight.cumsum() / wq.weight.sum()
            medv = float(wq.loading.values[np.searchsorted(cw.values, 0.5)])
            ax.plot([x0 - 0.06, x0 + 0.06], [medv, medv], color="white", lw=1.6)
            at = q.weight[q.loading >= 0.99].sum() / q.weight.sum()
            ax.text(x0, 1.03, f"{100 * at:.0f}%", ha="center", va="bottom", fontsize=7.5, color=INK)
            rows.append({"run": run, "year": y, "median_loading": medv, "share_at_limit": at,
                         "share_below_25pct": q.weight[q.loading < 0.25].sum() / q.weight.sum()})
    ax.axhline(1.0, color="#999999", lw=0.8, ls="--")
    ax.set_ylim(0, 1.14); ax.set_ylabel("loading of the power lines\n(flow / usable capacity)")
    ax.set_title(ptitle, fontsize=10, loc="left", fontweight="bold")
    ax.grid(axis="y", color=GRID, lw=.6); ax.set_axisbelow(True)
    for s_ in ("top", "right"):
        ax.spines[s_].set_visible(False)
    ax.text(len(YEARS) - 0.55, 1.03, "label: share of\nline-hours at the limit", ha="left", va="bottom", fontsize=7.5, color="#777777")
axes[-1].set_xticks(range(len(YEARS))); axes[-1].set_xticklabels(YEARS)
axes[-1].set_xlim(-0.5, len(YEARS) + 0.1)
axes[-1].legend(handles=[Patch(color=c, label=l) for _, l, c in PANELS[0][1] + [PANELS[1][1][1]]] + [Patch(facecolor="white", edgecolor="#999999", label="white bar: median")],
                loc="lower center", bbox_to_anchor=(0.5, -0.3), ncol=4, frameon=False, fontsize=8.5)
fig.tight_layout()
fig.savefig(f"{out}/si_line_loading_v10.png", dpi=200); plt.close(fig)
r = pd.DataFrame(rows)
r.round(3).to_csv(f"{src}/v10/line_loading_summary_v10.csv", index=False)
print("wrote", f"{out}/si_line_loading_v10.png")
print(r.pivot_table(index="run", columns="year", values=["share_at_limit", "median_loading"]).round(2).to_string())
