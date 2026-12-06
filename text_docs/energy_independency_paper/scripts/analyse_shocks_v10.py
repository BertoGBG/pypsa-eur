"""
Analysis of the price-shock dispatch runs of paper v10 (2026-12-03).
Input: <dir>/<scenario>_<year>.csv written by dispatch_price_shock.py --cases v10 (cases model, v10_{gas,oil,bio,all}_{lo,hi}). For every scenario and year:
  shock cost    = operating cost of the shocked dispatch minus the model case (bn EUR/yr), capacities fixed
  gradient      = shock cost / price rise of the shocked fuel (bn EUR/yr per EUR/MWh), a finite difference
  additivity    = joint shock minus the sum of the three single shocks
  biomass       = response of the domestic biomass price and of the biomass imports to each shock
Writes <out>/exposure_v10_summary.csv and the figures
  exposure_v10_gradient.png : one ternary per scenario: direction (shares of gas, oil, biomass in the gradient), label = total size
  exposure_v10_matrix.png   : shock cost of each single shock and of the joint shock, per scenario and year
Usage: python3 analyse_shocks_v10.py dispatch_dir out_dir
"""
import glob
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
d = pd.concat([pd.read_csv(f).assign(scenario=os.path.basename(f).rsplit("_", 1)[0]) for f in sorted(glob.glob(f"{src}/*_20??.csv"))
               if not os.path.basename(f).endswith(("_congestion.csv", "_nodal_prices.csv", "_lines.csv"))])
d = d[d.condition == "optimal"].drop_duplicates(["scenario", "year", "case"], keep="last").set_index(["scenario", "year", "case"])
LV = "hi"  # gradient from the high level; the low level is used for the linearity check
SHOCK = {"gas": (f"v10_gas_{LV}", "price_gas"), "oil": (f"v10_oil_{LV}", "price_oil primary"), "bio": (f"v10_bio_{LV}", "price_solid biomass import")}
rows = []
for (sc, y) in sorted({(s, y) for s, y, _ in d.index}):
    if (sc, y, "model") not in d.index:
        continue
    m = d.loc[(sc, y, "model")]
    r = {"scenario": sc, "year": y, "opex_model_bn": m.opex_bn}
    for k, (case, pcol) in SHOCK.items():
        if (sc, y, case) not in d.index:
            continue
        c = d.loc[(sc, y, case)]
        r[f"{k}_shock_bn"] = c.opex_bn - m.opex_bn
        r[f"{k}_gradient"] = (c.opex_bn - m.opex_bn) / (c[pcol] - m[pcol])  # bn EUR/yr per EUR/MWh
        r[f"{k}_dprice_bio_bus"] = c.get("price_biomass_bus", np.nan) - m.get("price_biomass_bus", np.nan)
        r[f"{k}_dbio_import_TWh"] = c.get("solid biomass import_TWh", np.nan) - m.get("solid biomass import_TWh", np.nan)
    if (sc, y, f"v10_all_{LV}") in d.index:
        a = d.loc[(sc, y, f"v10_all_{LV}")]
        r["joint_shock_bn"] = a.opex_bn - m.opex_bn
        r["sum_single_bn"] = sum(r.get(f"{k}_shock_bn", 0.0) for k in SHOCK)
        r["additivity_gap_bn"] = r["joint_shock_bn"] - r["sum_single_bn"]
    r["bio_import_TWh"] = m.get("solid biomass import_TWh", np.nan)
    r["bio_domestic_TWh"] = m.get("solid biomass domestic_TWh", np.nan)
    r["price_bio_bus"] = m.get("price_biomass_bus", np.nan)
    rows.append(r)
t = pd.DataFrame(rows)
t.round(3).to_csv(f"{out}/exposure_v10_summary.csv", index=False)
print(t.set_index(["scenario", "year"])[[c for c in ["gas_shock_bn", "oil_shock_bn", "bio_shock_bn", "joint_shock_bn", "additivity_gap_bn",
                                                  "bio_import_TWh"] if c in t]].round(1).to_string())

NAME = {"ui_fast": "unlimited, fast", "ui_slow": "unlimited, slow", "early_fast": "early (2036), fast", "late_fast": "late (2050), fast",
        "late_slow": "late (2050), slow", "early_slow": "early (2036), slow", "perfuel_early": "per fuel (2036), fast"}
COL = {"ui": "#59a14f", "early": "#b07aa1", "late": "#e8a33d", "perfuel": "#4d4d4d"}
sty = lambda sc: (COL[sc.split("_")[0]], ":" if sc.startswith("perfuel") else ("-" if sc.endswith("fast") else "--"))
INK, GRID = "#333333", "#e6e6e6"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#777777", "text.color": INK, "axes.labelcolor": INK})
# --- gradient figure: one ternary per scenario, 20% share grid; label = year and total sensitivity
V = {"gas": np.array([0.0, 0.0]), "oil": np.array([1.0, 0.0]), "bio": np.array([0.5, np.sqrt(3) / 2])}
FU = ("gas", "oil", "bio")
PAN = [("ui_fast", "Unlimited imports, fast"), ("early_fast", "Early independence (2036), fast"), ("late_fast", "Late independence (2050), fast"),
       ("ui_slow", "Unlimited imports, slow"), ("late_slow", "Late independence (2050), slow"), ("perfuel_early", "Early (2036), per-fuel limits, fast")]
PAN = [(sc, ti) for sc, ti in PAN if sc in set(t.scenario)]
nc = 3; nr = int(np.ceil(len(PAN) / nc))
fig, axs = plt.subplots(nr, nc, figsize=(4.6 * nc, 4.3 * nr + 0.4))
tern = lambda w: sum(V[k] * w[i] for i, k in enumerate(FU))
for ax, (sc, title) in zip(np.ravel(axs), PAN):
    for c in np.arange(0.2, 1.0, 0.2):  # grid: share of fuel k = c, line between its two edges
        for i, k in enumerate(FU):
            j1, j2 = [f for f in FU if f != k]
            p1, p2 = c * V[k] + (1 - c) * V[j1], c * V[k] + (1 - c) * V[j2]
            ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=GRID, lw=.7, zorder=0)
            # tick on one edge per fuel: gas on the bottom edge, oil on the right edge, biomass on the left edge
            q, off, ha = {"gas": (c * V["gas"] + (1 - c) * V["oil"], (0, -0.045), "center"),
                          "oil": (c * V["oil"] + (1 - c) * V["bio"], (0.035, 0.0), "left"),
                          "bio": (c * V["bio"] + (1 - c) * V["gas"], (-0.035, 0.0), "right")}[k]
            ax.text(q[0] + off[0], q[1] + off[1], f"{c * 100:.0f}", fontsize=6.5, color="#888888", ha=ha, va="center")
    tri = np.array([V["gas"], V["oil"], V["bio"], V["gas"]])
    ax.plot(tri[:, 0], tri[:, 1], color="#777777", lw=1)
    ax.text(0.5, -0.13, "gas share (%)", ha="center", fontsize=7.5, color="#666666")
    ax.text(0.86, 0.47, "oil share (%)", ha="center", rotation=-60, fontsize=7.5, color="#666666")
    ax.text(0.14, 0.47, "biomass share (%)", ha="center", rotation=60, fontsize=7.5, color="#666666")
    for k, (dx, dy, ha) in {"gas": (-0.02, -0.04, "right"), "oil": (0.02, -0.04, "left"), "bio": (0, 0.03, "center")}.items():
        ax.text(V[k][0] + dx, V[k][1] + dy, {"gas": "gas", "oil": "oil", "bio": "biomass"}[k], ha=ha, fontsize=9, fontweight="bold")
    g = t[t.scenario == sc].dropna(subset=["gas_gradient", "oil_gradient", "bio_gradient"]).sort_values("year")
    gr = g[["gas_gradient", "oil_gradient", "bio_gradient"]].clip(lower=0).values
    tot = gr.sum(axis=1)
    pts = np.array([tern(w / T) for w, T in zip(gr, tot)])
    col, ls = sty(sc)
    ax.plot(pts[:, 0], pts[:, 1], color=col, ls=ls, lw=1.6, zorder=2)
    ax.scatter(pts[:, 0], pts[:, 1], s=25 + 140 * tot / 7.5, color=col, edgecolor="white", lw=1, zorder=3)
    for n, (y, p_, v) in enumerate(zip(g.year, pts, tot)):
        ax.annotate(f"{y}: {v:.1f}", p_, xytext=(9, 0) if n % 2 == 0 else (-9, 0), textcoords="offset points", va="center",
                    ha="left" if n % 2 == 0 else "right", fontsize=7.5, color=INK, zorder=4,
                    bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.8))
    ax.set_xlim(-0.16, 1.16); ax.set_ylim(-0.17, 0.95); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(title, fontsize=9.5, loc="left", fontweight="bold")
for ax in np.ravel(axs)[len(PAN):]:
    ax.axis("off")
fig.text(0.5, 0.01, "Position: share of gas (hard coal linked), oil and biomass in the sensitivity of the annual operating cost to their prices. "
         "Label: year and total sensitivity, bn EUR/yr per +1 EUR/MWh on all three (marker size).", ha="center", fontsize=8, color="#555555")
fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(f"{out}/exposure_v10_gradient.png", dpi=200); plt.close(fig)
# --- matrix figure: shock cost per scenario and year
cols = [("gas", "gas to 120 (coal linked)"), ("oil", "oil to 120"), ("bio", "imported biomass to 120"), ("joint", "all three")]
scs = [s for s in NAME if s in set(t.scenario)]
fig, axes = plt.subplots(1, len(cols), figsize=(3.1 * len(cols), 3.8), sharey=True)
for ax, (k, lab) in zip(axes, cols):
    col = f"{k}_shock_bn"
    for sc in scs:
        g = t[t.scenario == sc].sort_values("year")
        if col in g and g[col].notna().any():
            c, ls = sty(sc)
            ax.plot(g.year, g[col], color=c, ls=ls, lw=2, marker="o", ms=4, label=NAME[sc])
    ax.set_title(lab, fontsize=9, fontweight="bold"); ax.set_xticks([2030, 2040, 2050]); ax.grid(color=GRID, lw=.6)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
axes[0].set_ylabel("extra operating cost (bn EUR/yr)"); axes[0].legend(frameon=False, fontsize=7.5)
fig.tight_layout(); fig.savefig(f"{out}/exposure_v10_matrix.png", dpi=200)
print("wrote", f"{out}/exposure_v10_summary.csv, exposure_v10_gradient.png, exposure_v10_matrix.png")
