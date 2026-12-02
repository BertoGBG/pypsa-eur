"""
Distribution of the loading of the power lines (2026-12-02): one violin (weighted Gaussian kernel density,
reflected at 0 and 1) per scenario and year, built from all lines and all time steps, weighted by capacity x length x time (line_loading.py). Loading 1 is
the usable capacity (0.7 x rating for AC lines, the N-1 approximation). Labels: share of the weighted
line-hours at the limit (loading >= 0.99). Works for any time resolution; with the two-week averaging
of the preliminary runs the loadings are averages and the distribution is compressed.
Input: data/main/line_loading_main.csv. Usage: python3 plot_line_loading.py data_dir out_dir
"""
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

src, out = sys.argv[1], sys.argv[2]
d = pd.read_csv(f"{src}/main/line_loading_main.csv")
d["loading"] = d.loading.clip(upper=1.0)
YEARS = [2030, 2035, 2040, 2045, 2050]
SC = [("main_a1", "unlimited imports", "#59a14f"), ("main_bt1", "energy security", "#b07aa1"),
      ("main_bf1", "energy security per fuel", "#4d4d4d")]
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
fig, ax = plt.subplots(figsize=(10.5, 4.6))
half = 0.13  # half width of the widest violin (in years / 5)
rows = []
for i, y in enumerate(YEARS):
    for k, (run, lab, col) in enumerate(SC):
        q = d[(d.run == run) & (d.year == y)]
        if q.empty:
            continue
        x0 = i + (k - 1) * 0.3
        h = wkde(q.loading.values, q.weight.values)
        h = h / h.max() * half
        ax.fill_betweenx(GRIDY, x0 - h, x0 + h, color=col, alpha=0.85, lw=0)
        wq = q.sort_values("loading")
        cw = wq.weight.cumsum() / wq.weight.sum()
        medv = float(wq.loading.values[np.searchsorted(cw.values, 0.5)])
        ax.plot([x0 - 0.06, x0 + 0.06], [medv, medv], color="white", lw=1.6)
        at = q.weight[q.loading >= 0.99].sum() / q.weight.sum()
        ax.text(x0, 1.03, f"{100 * at:.0f}%", ha="center", va="bottom", fontsize=7.5, color=col)
        rows.append({"run": run, "year": y, "median_loading": medv, "share_at_limit": at,
                     "share_below_25pct": q.weight[q.loading < 0.25].sum() / q.weight.sum()})
ax.axhline(1.0, color="#999999", lw=0.8, ls="--")
ax.set_xticks(range(len(YEARS))); ax.set_xticklabels(YEARS)
ax.set_ylim(0, 1.12); ax.set_ylabel("loading of the power lines\n(flow / usable capacity, 0.7 x rating)")
ax.grid(axis="y", color=GRID, lw=.6); ax.set_axisbelow(True)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
ax.text(len(YEARS) - 0.5, 1.03, "share of line-hours\nat the limit", ha="left", va="bottom", fontsize=7.5, color="#777777")
ax.legend(handles=[Patch(color=c, label=l) for _, l, c in SC] + [Patch(facecolor="white", edgecolor="#999999", label="white bar: median")],
          loc="lower center", bbox_to_anchor=(0.5, -0.24), ncol=4, frameon=False, fontsize=8.5)
fig.tight_layout()
fig.savefig(f"{out}/line_loading.png", dpi=200); plt.close(fig)
r = pd.DataFrame(rows)
r.round(3).to_csv(f"{src}/main/line_loading_summary.csv", index=False)
print("wrote", f"{out}/line_loading.png")
print(r.assign(s=r.run.str[5:]).pivot_table(index="s", columns="year", values=["share_at_limit", "median_loading"]).round(2).to_string())
