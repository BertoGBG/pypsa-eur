"""
Paper v13 (2026-12-24), Figure 2: system cost against current policies.
(a) cumulative system cost 2025-2050 of every pathway minus that of current policies (each horizon counted for five
    years, undiscounted), grouped by policy frame;
(b) the difference between current policies and independence by 2045 on the least-cost path, step by step: car
    standards (land transport only at current policies -> least-cost), sector mandates, independence by 2045; the other
    independence years as markers.
Input: data/v12/summary_v12.csv. Usage (from text_docs/energy_independency_paper): python3 paper_figures/scripts/plot_v13.py data <out_dir>
"""
import os
import sys

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

plt.rcParams.update({"font.family": ["Helvetica", "DejaVu Sans"], "font.size": 8.5})
INK, INK2, MUTED, GRID = "#1a1a1a", "#52514e", "#8a8984", "#e6e5e1"
src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
s = pd.read_csv(f"{src}/v12/summary_v12.csv")
p = s.pivot_table(index="year", columns="run", values="system_cost_bn")
cum = (p * 5).sum() / 1e3
CP = "ui_current_policies"
d = cum - cum[CP]

GROUPS = [
    ("Least-cost path", [("ui_v12", "Unlimited imports (reference)", "#2a78d6", None),
                         ("late_v12", "Independent by 2050", "#b3529f", None),
                         ("ind2045_v12", "Independent by 2045", "#e69f00", None),
                         ("ind2040_v12", "Independent by 2040", "#8c564b", None),
                         ("early_v12", "Independent by 2036", "#008300", None)]),
    ("Current policies", [(CP, "Unlimited imports", "#17a2b8", "///"),
                          ("cp_late_v12", "Independent by 2050", "#17a2b8", "///"),
                          ("cp_ind2045_v12", "Independent by 2045", "#d4a017", "///"),
                          (None, "Independent by 2040, 2036", "#d4a017", None)]),
    ("Current policies, cars 87.5 % (EP vote)", [("ui_current_policies_ep875", "Unlimited imports", "#0e6e7e", "xxx"),
                                                 ("cp_ind2045_v12_ep875", "Independent by 2045", "#8a6a10", "xxx")]),
]

fig, axes = plt.subplots(1, 2, figsize=(11.0, 4.6), facecolor="white", gridspec_kw={"width_ratios": [1.2, 1.0]})
ax = axes[0]
y, ticks, labels = 0, [], []
for g, rows in GROUPS:
    ax.text(-1.55, y - 0.15, g, fontsize=8, fontweight="bold", color=INK, va="bottom")
    y += 0.75
    for r, lab, c, h in rows:
        ticks.append(y)
        labels.append(lab)
        if r is None:
            ax.text(0.03, y, "infeasible", fontsize=7.4, color=INK2, style="italic", va="center")
        else:
            v = d[r]
            ax.barh(y, v, height=0.62, color="white" if h else c, edgecolor=c, hatch=h, lw=1.1)
            txt = "0 (starting point)" if r == CP else f"{v:+.2f} trn ({100 * v / cum[CP]:+.1f}%)"
            inside = v < -0.5                                  # long negative bars: label inside, in white
            ax.text(v + 0.04 if inside else (v + 0.03 if v >= 0 else v - 0.03), y, txt, fontsize=7.2, va="center",
                    ha="left" if (inside or v >= 0) else "right", color="white" if inside else INK,
                    fontweight="bold" if inside else "normal")
        y += 1
    y += 0.35
ax.axvline(0, color=INK, lw=0.9)
ax.set_yticks(ticks, labels, fontsize=7.6)
ax.set_ylim(y - 0.6, -0.4)
ax.set_xlim(-1.6, 1.45)
ax.set_xlabel("cumulative system cost 2025-2050 minus current policies, trillion EUR")
ax.set_title("a  Against current policies", loc="left", fontweight="bold", fontsize=9)
ax.spines[["top", "right", "left"]].set_visible(False)
ax.tick_params(axis="y", length=0)
ax.grid(axis="x", color=GRID, lw=0.6)
ax.set_axisbelow(True)

ax = axes[1]
cars = cum["ui_v12_ltcp"] - cum["ui_v12"]          # car standards (land transport at current policies)
mand = cum[CP] - cum["ui_v12_ltcp"]                  # sector mandates
ind = cum["ind2045_v12"] - cum["ui_v12"]             # independence by 2045 on the least-cost path
steps = [("Current\npolicies", 0.0, 0.0, "#17a2b8", "total"),
         ("Cars at\nthe least-\ncost pace", 0.0, -cars, "#4f7a3a", "step"),
         ("No sector\nmandates", -cars, -cars - mand, "#4f7a3a", "step"),
         ("Least-cost,\nunlimited\nimports", 0.0, -cars - mand, "#2a78d6", "total"),
         ("Indepen-\ndence\nby 2045", -cars - mand, -cars - mand + ind, "#b2182b", "step"),
         ("Indepen-\ndent\nby 2045", 0.0, d["ind2045_v12"], "#e69f00", "total")]
for i, (lab, a, b, c, kind) in enumerate(steps):
    lo, hi = min(a, b), max(a, b)
    if kind == "total" and abs(b) < 1e-9:
        ax.plot([i - 0.32, i + 0.32], [0, 0], color=c, lw=3)
    else:
        ax.bar(i, hi - lo, bottom=lo, width=0.64, color=c, alpha=0.9 if kind == "total" else 0.75, edgecolor="white")
    val = b - a if kind == "step" else b
    ax.text(i, (lo if val < 0 else hi) + (-0.05 if val < 0 else 0.05), "0" if abs(val) < 1e-9 else f"{val:+.2f}", ha="center",
            va="top" if val < 0 else "bottom", fontsize=7.6, color=INK)
    if i < len(steps) - 1:
        ax.plot([i + 0.32, i + 0.68], [b, b], color=MUTED, lw=0.7, ls=":")
for r, lab, c in (("ind2040_v12", "independent by 2040", "#8c564b"), ("early_v12", "independent by 2036", "#008300")):
    xm = len(steps) - 1
    ax.plot([xm - 0.36, xm + 0.36], [d[r], d[r]], color=c, lw=2.2, zorder=4)
    ax.annotate(f"{lab}: {d[r]:+.2f}", (xm + 0.36, d[r]), xytext=(4, 0), textcoords="offset points", fontsize=7,
                color=c, fontweight="bold", va="center")
ax.axhline(0, color=INK, lw=0.9)
ax.set_xticks(range(len(steps)), [st[0] for st in steps], fontsize=7.0)
ax.set_xlim(-0.5, len(steps) + 0.9)
ax.set_ylabel("trillion EUR against current policies, 2025-2050")
ax.set_ylim(-1.35, 0.45)
ax.set_title("b  From current policies to independence by 2045", loc="left", fontweight="bold", fontsize=9)
ax.spines[["top", "right"]].set_visible(False)
ax.grid(axis="y", color=GRID, lw=0.6)
ax.set_axisbelow(True)
fig.tight_layout()
fig.savefig(os.path.join(out, "main_v13_fig2_cost.png"), dpi=300, bbox_inches="tight", facecolor="white")
print(f"cars {cars:.3f} mandates {mand:.3f} independence 2045 {ind:.3f} | vs cp:", d.round(2).to_dict())
