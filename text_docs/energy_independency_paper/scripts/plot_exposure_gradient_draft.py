"""
MOCK-UP (2026-12-02, not in the paper): exposure gradient of the three systems to world fuel prices.
Gradient of the annual cost to the prices of gas, oil and solid biomass, in bn EUR/yr per +1 EUR/MWh.
Gas and oil: secant gradient Delta C / Delta p of the dispatch shocks (one fuel raised to 120 EUR/MWh, capacities\nfixed). Biomass (placeholder until its shock is run): first order, the quantity bought at the world price,
1 TWh = 1 MEUR per EUR/MWh. Gas and oil: fossil supply (domestic and imported, sold at world prices);
solid biomass: all solid biomass used (domestic and imported). No fuel switching (an upper bound; the
dispatch shocks would give the effective, lower gradient).
(a) Direction: ternary position = shares of gas, oil and biomass in the gradient; one path per
    scenario 2025 -> 2050; marker area = total gradient. (b) Magnitude: total gradient per year.
Inputs: data/main/main_summary.csv, energy_inputs_main.csv. Usage: python3 plot_exposure_gradient_draft.py data_dir out_dir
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
s = pd.read_csv(f"{src}/main/main_summary.csv").set_index(["run", "year"])
# secant gradient from the dispatch shocks (gas or oil alone raised to 120 EUR/MWh, capacities fixed)
MAIN = {2030: "dispatch_main_2030_v3.csv", 2035: "dispatch_main_2035_v4.csv"}
_d = pd.concat([pd.read_csv(f"{src}/dispatch/{f}").assign(year=y) for y in [2030, 2035, 2040, 2045, 2050]
                for f in (MAIN.get(y, f"dispatch_main_{y}.csv"), f"dispatch_grid_{y}.csv")])
_d = _d[_d.condition == "optimal"].drop_duplicates(["run", "year", "case"], keep="last").set_index(["run", "year", "case"])


def secant(run, y, case, col):
    m, k = _d.loc[(run, y, "model")], _d.loc[(run, y, case)]
    return (k.opex_bn - m.opex_bn) / (k[col] - m[col]) * 1e3  # TWh-equivalent (MEUR per EUR/MWh)

e = pd.read_csv(f"{src}/main/energy_inputs_main.csv")
bio = e[e.input == "solid biomass"].groupby(["run", "year"]).TWh.sum()
V = {"gas": np.array([0.0, 0.0]), "oil": np.array([1.0, 0.0]), "biomass": np.array([0.5, np.sqrt(3) / 2])}
INK, GRID = "#333333", "#e6e6e6"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#777777", "text.color": INK, "axes.labelcolor": INK})
fig, (ax, bx) = plt.subplots(1, 2, figsize=(12, 5.6), gridspec_kw={"width_ratios": [1.25, 1]})
# triangle and grid lines (10 % steps)
tri = np.array([V["gas"], V["oil"], V["biomass"], V["gas"]])
ax.plot(tri[:, 0], tri[:, 1], color="#777777", lw=1)
for f in np.arange(0.2, 1.0, 0.2):
    for a, b, c in (("gas", "oil", "biomass"), ("oil", "biomass", "gas"), ("biomass", "gas", "oil")):
        p1 = V[a] * f + V[b] * (1 - f); p2 = V[a] * f + V[c] * (1 - f)
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=GRID, lw=.7, zorder=0)
for k, (dx, dy, ha) in {"gas": (-0.03, -0.05, "right"), "oil": (0.03, -0.05, "left"), "biomass": (0, 0.04, "center")}.items():
    ax.text(V[k][0] + dx, V[k][1] + dy, f"all {k}", ha=ha, fontsize=9.5, fontweight="bold")
rows = []
for run, lab, col in SC:
    pts, tot = [], []
    for y in YEARS:
        g = {"gas": secant(run, y, "grid_g120_om", "price_gas"), "oil": max(0.0, secant(run, y, "grid_gm_o120", "price_oil primary")),
             "biomass": bio.get((run, y), 0.0)}
        T = sum(g.values())
        p = sum(V[k] * g[k] / T for k in g)
        pts.append(p); tot.append(T / 1e3)
        rows.append({"run": run, "year": y, **{k: v / 1e3 for k, v in g.items()}, "total": T / 1e3})
    pts = np.array(pts)
    ax.plot(pts[:, 0], pts[:, 1], color=col, lw=2, zorder=2, label=lab)
    ax.scatter(pts[:, 0], pts[:, 1], s=[22 * t for t in tot], color=col, edgecolor="white", lw=1, zorder=3)
    for y, p in zip(YEARS, pts):
        if y in (2030, 2035, 2050):
            ax.annotate(str(y), p, xytext=(7, -3), textcoords="offset points", fontsize=7.5, color=col)
    bx.plot(YEARS, tot, color=col, lw=2, marker="o", ms=5, label=lab)
ax.set_xlim(-0.12, 1.12); ax.set_ylim(-0.1, 0.98); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("(a) Direction: which fuel the cost depends on\n(share of the gradient; marker area: its size)",
             fontsize=10, loc="left", fontweight="bold")
ax.legend(frameon=False, fontsize=8.5, loc="upper left", bbox_to_anchor=(0.0, 0.92))
bx.set_title("(b) Size: total gradient", fontsize=10, loc="left", fontweight="bold")
bx.set_ylabel("bn EUR/yr per +1 EUR/MWh on all three fuels")
bx.set_xticks(YEARS); bx.set_ylim(0, None); bx.grid(color=GRID, lw=.6); bx.set_axisbelow(True)
for sp in ("top", "right"):
    bx.spines[sp].set_visible(False)
fig.suptitle("MOCK-UP: gas and oil = secant gradient of the dispatch shocks (to 120 EUR/MWh); biomass = placeholder (biomass bought, no switching)",
             fontsize=9, color="#c0392b", x=0.01, ha="left")
fig.tight_layout(rect=(0, 0, 1, 0.95))
fig.savefig(f"{out}/exposure_gradient_draft.png", dpi=200)
print("wrote", f"{out}/exposure_gradient_draft.png")
print(pd.DataFrame(rows).set_index(["run", "year"]).round(2).to_string())
