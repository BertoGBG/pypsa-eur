"""
Figure 3 of paper v14 (2026-12-27): exposure to fuel price shocks, fuel by fuel.
(a) Maps: extra system cost of a one-year shock (bn EUR, capacities fixed, operation re-optimised; fitted response
    surface of fit_shock_surface_v14.py) over the gas price (x) and the oil price (y), both 20-160 EUR/MWh, biomass at
    the model price; one column per system, rows 2035, 2045, 2050. Markers: model prices (cross), solved cases (small
    dots: the shocks of gas and oil the surface is fitted to), historical shocks (circles; Hormuz 2026: diamond).
(b) Exposure by fuel: extra system cost of doubling the price of gas, oil or solid biomass, each alone (fitted surface),
    stacked, % of the annual system cost, 2030-2050; label: the fuel whose doubling costs most.
Inputs: data/shock_fit_v14.csv, data/historical_shocks_real2025.csv, data/v14/summary_v14.csv, ../dispatch_v12 and
../dispatch_v14 (solved cases).
Usage (from text_docs/energy_independency_paper): python3 paper_figures/scripts/plot_fig3_v14.py <out_dir>
"""
import os
import sys

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else "figures_v14"
plt.rcParams.update({"font.family": ["Helvetica", "DejaVu Sans"], "font.size": 8.5, "axes.titlesize": 9,
                     "axes.labelsize": 8.4, "xtick.labelsize": 7.8, "ytick.labelsize": 7.8})
INK, INK2, MUTED, GRID = "#1a1a1a", "#52514e", "#8a8984", "#e6e5e1"
SYS = [("lulucfoff_ui_current_policies", "Current policies", "#5f6b73"),
       ("ui_current_policies", "Current policies +\nland-sink correction", "#17a2b8"),
       ("early_v12", "Independent by 2036 +\nland-sink correction", "#008300"),
       ("ind2045_v12", "Independent by 2045 +\nland-sink correction", "#e69f00")]
# FIG3_YEARS / FIG3_NAME (environment): the supplement draws every year (2030-2050) under another name
MAP_YEARS = [int(y) for y in os.environ.get("FIG3_YEARS", "2035,2045,2050").split(",")]
NAME = os.environ.get("FIG3_NAME", "main_v14_fig3_shock_fuels")
BAR_YEARS = [2030, 2035, 2040, 2045, 2050]
FUEL = [("g", "gas", "#e05b09"), ("o", "oil", "#4a4a4a"), ("b", "solid biomass", "#6b8e23")]
HORMUZ = "#c2185b"
LEVELS = [0, 25, 50, 100, 150, 200, 300, 400, 600, 800]
fit = pd.read_csv("data/shock_fit_v14.csv").set_index(["system", "year"])
hist = pd.read_csv("data/historical_shocks_real2025.csv")
summ = pd.read_csv("data/v14/summary_v14.csv").set_index(["run", "year"])


def surf3(r, dg, do, db):
    return (r.q_g_TWh * dg + r.q_o_TWh * do + r.q_b_TWh * db) / 1e3 + 0.5 * (
        r.H_gg * dg ** 2 + r.H_oo * do ** 2 + r.H_bb * db ** 2 + 2 * (r.H_go * dg * do + r.H_gb * dg * db + r.H_ob * do * db))


def solved_points(run, year):
    pts = []
    for d in ("../dispatch_v12", "../dispatch_v14"):
        f = f"{d}/{run}_{year}.csv"
        if os.path.exists(f):
            t = pd.read_csv(f)
            t = t[(t.condition == "optimal") & (t.case != "model")]
            base_b = 54.01
            t = t[(t["price_solid biomass import"].fillna(base_b) - base_b).abs() < 0.5]   # gas-oil plane only
            pts += list(zip(t.price_gas, t["price_oil primary"]))
    return pts


def style(ax, grid="y"):
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(MUTED)
    ax.tick_params(colors=INK2, length=2.5)
    if grid:
        ax.grid(axis=grid, color=GRID, lw=0.7)
    ax.set_axisbelow(True)


nr, nc = len(MAP_YEARS), len(SYS)
_h = 2.9 * (len(MAP_YEARS) + 0.95)          # 11.5 in for three map rows (the layout of the first draft)
fig = plt.figure(figsize=(10.6, _h), facecolor="white")
gs = fig.add_gridspec(nr + 1, nc, height_ratios=[1] * nr + [0.95], hspace=0.34, wspace=0.12,
                      left=0.075, right=0.905, top=1 - 0.62 / _h, bottom=0.8 / _h)
G, O = np.meshgrid(np.linspace(20, 160, 141), np.linspace(20, 160, 141))
cmap = plt.get_cmap("Blues")
map_axes = []
for j, (s, lab, col) in enumerate(SYS):
    for i, y in enumerate(MAP_YEARS):
        ax = fig.add_subplot(gs[i, j])
        map_axes.append(ax)
        r = fit.loc[(s, y)]
        Z = surf3(r, G - r.p0_g, O - r.p0_o, 0.0)
        ax.contourf(G, O, Z, levels=LEVELS, cmap=cmap, extend="max")
        cl = ax.contour(G, O, Z, levels=LEVELS[1:], colors=INK2, linewidths=0.55)
        ax.clabel(cl, fmt="%d", fontsize=6.2, inline_spacing=2)
        pts = solved_points(s, y)
        if pts:
            ax.plot(*zip(*pts), ".", ms=3.2, color=INK, alpha=0.55, zorder=4)
        ax.plot(r.p0_g, r.p0_o, "X", ms=7, color=INK, mec="white", mew=0.8, zorder=6)
        for _, h in hist.iterrows():
            now = h.event.startswith("2026")
            gx, oy = r.p0_g + h.gas_inc, r.p0_o + h.oil_inc
            ax.plot(gx, oy, "D" if now else "o", ms=5 if now else 4.3, mfc=HORMUZ if now else "#eb6834", mec="white",
                    mew=0.7, zorder=7 if now else 5)
            if i == 0 and j == 0:
                ax.annotate("Hormuz 2026" if now else h.event.split(" ")[0], (gx, oy), xytext=(5, -3) if now else (3, 2),
                            textcoords="offset points", fontsize=5.9, color=HORMUZ if now else INK,
                            weight="bold" if now else "normal")
        ax.set_xlim(20, 160)
        ax.set_ylim(20, 160)
        ax.set_xticks([25, 50, 75, 100, 125, 150])
        ax.set_yticks([25, 50, 75, 100, 125, 150])
        ax.set_aspect("equal")
        ax.tick_params(colors=INK2, length=2.5)
        if j > 0:
            ax.set_yticklabels([])
        else:
            ax.set_ylabel(f"{y}\noil price, EUR/MWh")
        if i < nr - 1:
            ax.set_xticklabels([])
        else:
            ax.set_xlabel("gas price, EUR/MWh")
        sc = summ.loc[(s, y), "system_cost_bn"]
        ttl = f"system {sc:.0f} bn EUR/yr"
        if i == 0:
            ax.set_title(f"{lab}\n{ttl}", loc="left", color=INK, fontsize=8.6)
        else:
            ax.set_title(ttl, loc="left", color=INK2, fontsize=8.0)
        if i == 0 and j == 0:
            ax.text(-0.32, 1.22, "a", transform=ax.transAxes, fontsize=12, fontweight="bold", va="bottom")
# colour bar of the maps
_top, _bot = map_axes[0].get_position().y1, map_axes[-1].get_position().y0
cax = fig.add_axes([0.925, _bot + 0.1 * (_top - _bot), 0.012, 0.8 * (_top - _bot)])
sm = plt.cm.ScalarMappable(cmap=cmap, norm=matplotlib.colors.BoundaryNorm(LEVELS, cmap.N))
cb = fig.colorbar(sm, cax=cax, orientation="vertical", ticks=LEVELS)
cb.ax.tick_params(labelsize=6.8, length=2)
cb.set_label("extra cost of a one-year shock, bn EUR (a)", fontsize=7.4, labelpad=3)
# ---------------------------------------------------------------- (b) exposure by fuel
rows = []
for j, (s, lab, col) in enumerate(SYS):
    ax = fig.add_subplot(gs[nr, j])
    bottom = np.zeros(len(BAR_YEARS))
    for k, f, fc in FUEL:
        v = []
        for y in BAR_YEARS:
            r = fit.loc[(s, y)]
            d = {"g": (r.p0_g, 0, 0), "o": (0, r.p0_o, 0), "b": (0, 0, r.p0_b)}[k]
            v.append(100 * surf3(r, *d) / summ.loc[(s, y), "system_cost_bn"])
        v = np.array(v)
        ax.bar(BAR_YEARS, v, 3.4, bottom=bottom, color=fc, edgecolor="white", lw=0.6, zorder=2)
        for y, vv in zip(BAR_YEARS, v):
            rows.append({"system": s, "year": y, "fuel": f, "pct": vv})
        bottom += v
    for y, tot in zip(BAR_YEARS, bottom):
        worst = max(FUEL, key=lambda t: [rr["pct"] for rr in rows if rr["system"] == s and rr["year"] == y and rr["fuel"] == t[1]][0])
        ax.text(y, tot + 0.6, worst[1].split(" ")[-1], ha="center", va="bottom", fontsize=6.4, color=worst[2], rotation=90)
    ax.set_xticks(BAR_YEARS)
    ax.set_xticklabels([str(y) for y in BAR_YEARS], fontsize=7.2)
    ax.set_ylim(0, 36)
    if j > 0:
        ax.set_yticklabels([])
    else:
        ax.set_ylabel("doubling one fuel price,\n% of annual system cost")
        ax.text(-0.32, 1.06, "b", transform=ax.transAxes, fontsize=12, fontweight="bold", va="bottom")
    ax.set_title(lab.replace("\n", " "), loc="left", color=INK2, fontsize=7.8)
    style(ax)
h = [Line2D([], [], marker="X", ls="none", ms=7, color=INK, mec="white", label="model prices"),
     Line2D([], [], marker=".", ls="none", ms=6, color=INK, alpha=0.6, label="solved shocks"),
     Line2D([], [], marker="o", ls="none", ms=5, mfc="#eb6834", mec="white", label="historical shocks (real 2025 increments)"),
     Line2D([], [], marker="D", ls="none", ms=5, mfc=HORMUZ, mec="white", label="Hormuz 2026, January-November")]
h += [Patch(color=fc, label=f"{f} price doubled") for _, f, fc in FUEL]
fig.legend(handles=h, loc="lower center", ncol=4, frameon=False, fontsize=7.4, bbox_to_anchor=(0.53, 0.0))
fig.savefig(f"{OUT}/{NAME}.png", dpi=220, facecolor="white")
fig.savefig(f"{OUT}/{NAME}.pdf", facecolor="white")
t = pd.DataFrame(rows).pivot_table(index=["system", "year"], columns="fuel", values="pct")
t.round(2).to_csv(f"{OUT}/{NAME.replace('shock_fuels', 'exposure')}.csv")
print(t.round(1).to_string())
