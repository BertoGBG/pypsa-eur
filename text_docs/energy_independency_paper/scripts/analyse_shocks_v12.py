"""
Analysis and figures of the v12 price-shock dispatch (2026-12-15; copy of analyse_shocks_v11.py), from the dispatch CSVs of
dispatch_price_shock.py --cases v11 and the fit of fit_shock_surface_v11.py.

Systems: ui_v12 (unlimited imports), ui_current_policies, late_v12, ind2045_v12, ind2040_v12, early_v12 (independent from
2050/2045/2040/2036); capacities fixed from the v12 capacity runs (final endogenous land transport). Case names stay v11_*.
Shocks apply to the whole supply (domestic gas and oil at the world price; biomass as the same increment on domestic
and imported), coal and lignite at base.

Figures (out_dir):
  shock_price_map.png      fitted extra cost over gas x oil prices (EUR/MWh), biomass at base and doubled, historical shocks
  shock_ternary.png         one doubling split between gas, oil and biomass, coloured by the extra cost
  shock_historical.png      historical shocks replayed on each system and year (fitted surface; 2022 also solved)
  shock_payback.png         independence premium vs avoided shock cost, break-even shock frequency
Tables: shock_payback_v12.csv, shock_share_of_system_cost_v12.csv

Usage: python3 analyse_shocks_v11.py <dispatch_dir> <fit_csv> <historical_csv> <out_dir>
"""
import glob
import os
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

plt.rcParams.update({"font.family": ["Helvetica", "DejaVu Sans"], "font.size": 9})
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
HORMUZ = "#b2182b"   # marker of the 2026 Hormuz crisis on the shock maps
FUEL = {"g": ("gas", "#e05b09"), "o": ("oil", "#555555"), "b": ("solid biomass", "#6b8e23")}   # paper_style colours
SYS_ALL = {"ui_v12": ("unlimited imports (reference)", "#2a78d6"),
           "ui_current_policies": ("unlimited imports, current policies", "#17a2b8"),
           "late_v12": ("independent from 2050", "#b3529f"), "ind2045_v12": ("independent from 2045", "#e69f00"),
           "ind2040_v12": ("independent from 2040", "#8c564b"), "early_v12": ("independent from 2036", "#008300"),
           "ui_v12_ltcp": ("unlimited imports, land transport at current policies", "#7f7f7f"),
           "cp_ind2045_v12": ("current policies, independent from 2045", "#d4a017"),
           # 2026-12-24: car standards as voted by the European Parliament (87.5 % from 2035)
           "ui_current_policies_ep875": ("unlimited imports, current policies, cars 87.5 %", "#0e6e7e"),
           "ui_v12_ltcp_ep875": ("unlimited imports, land transport at current policies, cars 87.5 %", "#4d4d4d"),
           "cp_ind2045_v12_ep875": ("current policies, cars 87.5 %, independent from 2045", "#8a6a10"),
           # 2026-12-26: without the land-sink (LULUCF) correction of the climate path
           "lulucfoff_ui_v12": ("unlimited imports, no land-sink correction", "#7fb3e8"),
           "lulucfoff_ui_current_policies": ("current policies, no land-sink correction", "#8fd3dc"),
           "lulucfoff_early_v12": ("independent from 2036, no land-sink correction", "#7cc47c"),
           "lulucfoff_ind2045_v12": ("independent from 2045, no land-sink correction", "#f2c46d")}
SYS = dict(SYS_ALL)   # restricted in main() to the systems with dispatch results
YEARS = [2030, 2035, 2040, 2045, 2050]
# main payback figure (2026-12-15 storyline): independence by 2036 and by 2045 on the least-cost path, vs the reference
PAYBACK_SYS = ("early_v12", "ind2045_v12")
# the four systems of Figures 3-5 of the paper, in this order
MAIN_SYS = ["ui_v12", "ui_current_policies", "early_v12", "ind2045_v12"]


def load(ddir):
    rows = []
    for f in sorted(glob.glob(os.path.join(ddir, "*_20[0-9][0-9].csv"))):
        d = pd.read_csv(f)
        if "case" in d and "model" in set(d.case):
            rows.append(d)
    d = pd.concat(rows, ignore_index=True)
    return d[d.condition == "optimal"]


def style(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.set_axisbelow(True)


def fig_x2(fit, d, out):
    fig, axes = plt.subplots(1, 3, figsize=(12.5, 3.8), sharey=True, facecolor="white")
    for ax, s in zip(axes, SYS):
        f = fit[fit.system == s].set_index("year")
        x = np.arange(len(YEARS))
        bottom = np.zeros(len(YEARS))
        for k in "gob":
            v = np.array([f.at[y, f"dC_{k}_x2_bn"] if y in f.index else np.nan for y in YEARS])
            ax.bar(x, v, bottom=bottom, width=0.62, color=FUEL[k][1], edgecolor="white", lw=1.5,
                   label=f"{FUEL[k][0]} x2" if s == "ui_v12" else None)
            bottom = bottom + np.nan_to_num(v)
        j = d[(d.run == s) & (d.case == "v11_gob2")].set_index("year")
        b = d[(d.run == s) & (d.case == "model")].set_index("year")
        jv = [j.at[y, "opex_bn"] - b.at[y, "opex_bn"] if y in j.index else np.nan for y in YEARS]
        ax.plot(x, jv, "o", ms=7, mfc="white", mec=INK, mew=1.4, label="all three x2 together (solved)" if s == "ui_v12" else None)
        ax.set_xticks(x, YEARS)
        ax.set_title(SYS[s][0], fontsize=10, loc="left", color=SYS[s][1], weight="bold")
        style(ax)
    axes[0].set_ylabel("extra system cost in the shock year, bn€")
    axes[0].legend(frameon=False, fontsize=7.8, loc="upper right")
    fig.suptitle("Cost of doubling each fuel price for one year (capacities fixed): the costs add up", x=0.01, ha="left", fontsize=10.5)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "shock_x2_by_fuel.png"), dpi=200, bbox_inches="tight")
    plt.close(fig)


def fig_map(fit, hist, out, years=(2035, 2045)):
    fig, axes = plt.subplots(len(years), 3, figsize=(12.5, 4.0 * len(years)), facecolor="white", sharex=True, sharey=True)
    mg, mo = np.linspace(0.9, 7, 123), np.linspace(0.9, 2.4, 76)
    G, O = np.meshgrid(mg, mo)
    levels = [0, 25, 50, 100, 150, 200, 300, 400, 600]
    for i, y in enumerate(years):
        for j, s in enumerate(SYS):
            ax = axes[i, j]
            r = fit[(fit.system == s) & (fit.year == y)]
            if r.empty:
                ax.text(0.5, 0.5, "not available", transform=ax.transAxes, ha="center")
                continue
            r = r.iloc[0]
            dg, do = (G - 1) * r.p0_g, (O - 1) * r.p0_o          # price increments, EUR/MWh
            Z = (r.q_g_TWh * dg + r.q_o_TWh * do) / 1e3 + 0.5 * (r.H_gg * dg ** 2 + 2 * r.H_go * dg * do + r.H_oo * do ** 2)
            ax.contourf(G, O, Z, levels=levels, cmap="Blues", extend="both")
            cl = ax.contour(G, O, Z, levels=levels[1:], colors=INK2, linewidths=0.5)
            ax.plot([1, 2, 2], [2, 2, 1], color=INK, lw=1.2, ls="--")
            ax.text(1.05, 2.03, "solved grid (x1.5, x2)", fontsize=6.5, color=INK)
            ax.clabel(cl, fmt="%d", fontsize=6.5)
            for _, h in hist.iterrows():
                xg, xo = 1 + h.gas_inc / r.p0_g, 1 + h.oil_inc / r.p0_o
                ax.plot(xg, xo, "o", ms=6, mfc="#eb6834", mec="white", mew=1)
                ax.annotate(h.event.replace(" ", "\n", 1), (xg, xo), xytext=(4, 3), textcoords="offset points", fontsize=6.3, color=INK)
            ax.set_title(f"{SYS[s][0]}, {y}  (gas {r.p0_g:.0f}, oil {r.p0_o:.0f} €/MWh)", fontsize=8.8, loc="left", color=SYS[s][1])
            if i == len(years) - 1:
                ax.set_xlabel("gas price, multiple of the model price")
            if j == 0:
                ax.set_ylabel("oil price, multiple")
    fig.suptitle("Extra cost of a one-year gas and oil price shock (bn€, fitted quadratic surface, biomass at base); outside the "
                 "dashed box extrapolated (2022 solved: Figure shock_historical). Orange: historical shocks, real 2025 €/MWh increments",
                 x=0.01, ha="left", fontsize=9.5)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "shock_map_gas_oil.png"), dpi=200, bbox_inches="tight")
    plt.close(fig)


def fig_hist(fit, hist, d, out):
    ev = list(hist.event)
    fig, axes = plt.subplots(1, len(YEARS), figsize=(14, 3.9), sharey=True, facecolor="white")
    w = 0.8 / len(SYS)
    for ax, y in zip(axes, YEARS):
        x = np.arange(len(ev))
        for k, s in enumerate(SYS):
            r = fit[(fit.system == s) & (fit.year == y)]
            if r.empty:
                continue
            r = r.iloc[0]
            v = [r[f"hist_{e}_bn"] for e in ev]
            off = (k - (len(SYS) - 1) / 2) * w
            ax.bar(x + off, v, width=w, color=SYS[s][1], edgecolor="white", lw=0.8, label=SYS[s][0] if y == YEARS[0] else None)
            a = d[(d.run == s) & (d.year == y) & (d.case == "v11_2022")]
            b = d[(d.run == s) & (d.year == y) & (d.case == "model")]
            if len(a) and len(b):
                ax.plot(ev.index("2022 Ukraine") + off, a.opex_bn.iloc[0] - b.opex_bn.iloc[0], "_", ms=9, mew=2, color=INK,
                        label="2022 solved" if (y == YEARS[0] and k == 0) else None)
        ax.set_xticks(x, [e.split(" ")[0] for e in ev], rotation=45, fontsize=7.5)
        ax.set_title(str(y), fontsize=10, loc="left")
        style(ax)
    axes[0].set_ylabel("extra system cost in the shock year, bn€")
    hh, ll = axes[0].get_legend_handles_labels()
    fig.legend(hh, ll, frameon=False, fontsize=7.5, loc="lower center", ncol=5, bbox_to_anchor=(0.5, -0.01))
    fig.suptitle("Historical gas and oil shocks replayed on each system (real 2025 €/MWh increments, one year, capacities fixed)",
                 x=0.01, ha="left", fontsize=10.5)
    fig.tight_layout(rect=(0, 0.12, 1, 1))
    fig.savefig(os.path.join(out, "shock_historical.png"), dpi=200, bbox_inches="tight")
    plt.close(fig)



def surf3(r, dg, do, db):
    """Fitted extra cost (bn EUR) for price increments dg, do, db (EUR/MWh), arrays broadcast."""
    return (r.q_g_TWh * dg + r.q_o_TWh * do + r.q_b_TWh * db) / 1e3 + 0.5 * (
        r.H_gg * dg ** 2 + r.H_oo * do ** 2 + r.H_bb * db ** 2
        + 2 * (r.H_go * dg * do + r.H_gb * dg * db + r.H_ob * do * db))


def system_cost(d):
    b = d[d.case == "model"].set_index(["run", "year"])
    return b.capex_bn + b.opex_capacity_run_bn


def fig_price_map(fit, hist, d, out, systems=None, years=None, name="shock_price_map.png", transpose=False):
    """Gas price x oil price (EUR/MWh) per system and year, level curves of the extra cost of a one-year shock; solid:
    biomass at the model price, dashed: biomass doubled. Markers: model prices, solved cases, historical shocks."""
    sysc = system_cost(d)
    systems = [x for x in (systems or list(SYS)) if x in SYS]
    years = years or YEARS
    nr, nc = (len(years), len(systems)) if transpose else (len(systems), len(years))
    fsz = (2.45 * nc, 2.3 * nr + 0.55) if transpose else (3 * nc, 2.87 * nr + 0.4)
    fig, axes = plt.subplots(nr, nc, figsize=fsz, facecolor="white", sharex=True, sharey=True, squeeze=False)
    G, O = np.meshgrid(np.linspace(15, 170, 156), np.linspace(30, 180, 151))
    levels = [-50, 0, 25, 50, 100, 200, 300, 400, 600, 800, 1000]
    for i0, s in enumerate(systems):
        for j0, y in enumerate(years):
            i, j = (j0, i0) if transpose else (i0, j0)
            ax = axes[i, j]
            r = fit[(fit.system == s) & (fit.year == y)]
            if r.empty:
                continue
            r = r.iloc[0]
            dg, do = G - r.p0_g, O - r.p0_o
            Z = surf3(r, dg, do, 0.0)
            Zb = surf3(r, dg, do, r.p0_b)
            ax.contourf(G, O, Z, levels=levels, cmap="Blues", extend="both")
            cl = ax.contour(G, O, Z, levels=levels[2:], colors=INK2, linewidths=0.6)
            ax.clabel(cl, fmt="%d", fontsize=7 if transpose else 6)
            if r.q_b_TWh > 0:
                cb = ax.contour(G, O, Zb, levels=levels[2:], colors=FUEL["b"][1], linewidths=0.8, linestyles="--")
                ax.clabel(cb, fmt="%d", fontsize=5.5, colors=FUEL["b"][1])
            ax.plot([r.p0_g, 4 * r.p0_g, 4 * r.p0_g, r.p0_g, r.p0_g], [r.p0_o, r.p0_o, 4 * r.p0_o, 4 * r.p0_o, r.p0_o],
                    color=INK, lw=0.8, ls=":")
            ax.plot(r.p0_g, r.p0_o, "X", ms=7, color=INK, mec="white")
            for _, h in hist.iterrows():
                now = h.event.startswith("2026")   # the current crisis (Hormuz), January-November average: own marker
                ax.plot(r.p0_g + h.gas_inc, r.p0_o + h.oil_inc, "D" if now else "o", ms=5 if now else 4.5,
                        mfc=HORMUZ if now else "#eb6834", mec="white", mew=0.7, zorder=6 if now else 5)
                if i == 0 and j == 0:
                    ax.annotate(h.event if now else h.event.split(" ")[0], (r.p0_g + h.gas_inc, r.p0_o + h.oil_inc),
                                xytext=(6, -4) if now else (3, 2), textcoords="offset points", fontsize=6,
                                color=HORMUZ if now else INK, weight="bold" if now else "normal")
            if transpose:
                ttl = f"system {sysc[(s, y)]:.0f} bn€/yr"
                if i == 0:
                    ttl = SYS[s][0].replace(" (reference)", "\n(reference)").replace(", current", ",\ncurrent").replace("independent from", "independent\nfrom") + "\n\n" + ttl
                    ax.set_title(ttl, fontsize=8, loc="left")
                    ax.title.set_color(INK)
                else:
                    ax.set_title(ttl, fontsize=8, loc="left")
                if j == 0:
                    ax.set_ylabel(f"{y}\noil price, €/MWh", fontsize=8.5)
            else:
                ax.set_title(f"{y}: system {sysc[(s, y)]:.0f} bn€/yr", fontsize=8, loc="left")
            if j == 0 and not transpose:
                ax.set_ylabel(f"{SYS[s][0]}\noil price, €/MWh", color=SYS[s][1], fontsize=8.5)
            if i == nr - 1:
                ax.set_xlabel("gas price, €/MWh", fontsize=8.5)
    from matplotlib.lines import Line2D
    handles = [
        Line2D([], [], marker="X", ls="none", ms=8, color=INK, mec="white", label="model prices of the system and year"),
        Line2D([], [], marker="o", ls="none", ms=6, mfc="#eb6834", mec="white",
               label="historical shocks: model prices + real 2025 €/MWh increments (labelled top left)"),
        Line2D([], [], marker="D", ls="none", ms=5.5, mfc=HORMUZ, mec="white",
               label="2026 Hormuz: January-November average, same method"),
        Line2D([], [], color=INK, lw=0.8, ls=":", label="solved range (each fuel x2 and x4); outside it the surface is extrapolated"),
        Line2D([], [], color=INK2, lw=0.8, label="extra cost, bn€: biomass at the model price"),
        Line2D([], [], color=FUEL["b"][1], lw=0.9, ls="--", label="extra cost, bn€: biomass price doubled"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=2 if transpose else 3, frameon=False, fontsize=8, bbox_to_anchor=(0.5, -0.01))
    if transpose:
        fig.tight_layout(rect=(0, 0.09, 1, 1))
        fig.savefig(os.path.join(out, name), dpi=200, bbox_inches="tight")
        plt.close(fig)
        return
    fig.suptitle("Extra system cost of a one-year gas and oil price shock, bn€ (fitted surface, capacities fixed); "
                 "panel titles: annual system cost of the capacity run", x=0.01, ha="left", fontsize=10)
    fig.tight_layout(rect=(0, 0.06, 1, 0.97))
    fig.savefig(os.path.join(out, name), dpi=200, bbox_inches="tight")
    plt.close(fig)


TRI = {"g": np.array([0.0, 0.0]), "o": np.array([1.0, 0.0]), "b": np.array([0.5, np.sqrt(3) / 2])}


def tri_xy(ug, uo, ub):
    """Barycentric (gas, oil, biomass shares) to plot coordinates."""
    return ug * TRI["g"][0] + uo * TRI["o"][0] + ub * TRI["b"][0], ug * TRI["g"][1] + uo * TRI["o"][1] + ub * TRI["b"][1]


def tri_frame(ax, key=False):
    """Triangle, 20 % gridlines of each fuel (in its colour), corner labels; with key=True also edge scales and titles."""
    ax.set_aspect("equal")
    ax.axis("off")
    for f, other in (("g", ("o", "b")), ("o", ("b", "g")), ("b", ("g", "o"))):
        for v in (0.2, 0.4, 0.6, 0.8):
            p1 = v * TRI[f] + (1 - v) * TRI[other[0]]
            p2 = v * TRI[f] + (1 - v) * TRI[other[1]]
            ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=FUEL[f][1], lw=0.5 if key else 0.35, alpha=0.55, zorder=3)
    ax.plot([0, 1, 0.5, 0], [0, 0, np.sqrt(3) / 2, 0], color=INK, lw=0.9, zorder=4)
    fs = 9 if key else 6.8
    ax.text(-0.03, -0.03, "gas ×2", color=FUEL["g"][1], fontsize=fs, ha="right", va="top", weight="bold")
    ax.text(1.03, -0.03, "oil ×2", color=FUEL["o"][1], fontsize=fs, ha="left", va="top", weight="bold")
    ax.text(0.5, np.sqrt(3) / 2 + 0.03, "biomass ×2", color=FUEL["b"][1], fontsize=fs, ha="center", va="bottom", weight="bold")
    if not key:
        return
    for v in (0.2, 0.4, 0.6, 0.8):
        x, y = v * TRI["g"] + (1 - v) * TRI["o"]                 # gas share on the bottom edge
        ax.text(x, y - 0.035, f"{v:.0%}", color=FUEL["g"][1], fontsize=7, ha="center", va="top")
        x, y = v * TRI["o"] + (1 - v) * TRI["b"]                 # oil share on the right edge
        ax.text(x + 0.03, y, f"{v:.0%}", color=FUEL["o"][1], fontsize=7, ha="left", va="center")
        x, y = v * TRI["b"] + (1 - v) * TRI["g"]                 # biomass share on the left edge
        ax.text(x - 0.03, y, f"{v:.0%}", color=FUEL["b"][1], fontsize=7, ha="right", va="center")
    ax.text(0.5, -0.13, "← share of the shock on gas", color=FUEL["g"][1], fontsize=8, ha="center", va="top")
    ax.text(0.93, 0.54, "← share on oil", color=FUEL["o"][1], fontsize=8, rotation=-60, ha="center", va="center")
    ax.text(0.07, 0.54, "share on biomass →", color=FUEL["b"][1], fontsize=8, rotation=60, ha="center", va="center")
    for (u, t, dx, dy) in (((1 / 3, 1 / 3, 1 / 3), "centre: every fuel ×1.33", 0.0, -0.06),
                           ((0.5, 0.5, 0.0), "gas ×1.5 and oil ×1.5", 0.0, 0.05)):
        x, y = tri_xy(*u)
        ax.plot(x, y, "o", ms=5, mfc="white", mec=INK, zorder=5)
        ax.text(x + dx, y + dy, t, fontsize=7, ha="center", va="center", color=INK, zorder=6,
                bbox=dict(fc="white", ec="none", pad=1.2))


def fig_ternary(fit, out):
    """Ternary of one price doubling split between the fuels: a point (u_g, u_o, u_b), sum 1, raises each price by u_f
    times its model price; colour: extra system cost (bn EUR). Corners: one fuel doubled; centre: each fuel x1.33.
    Left: a key explaining how to read the triangle."""
    n = 60
    pts = [(a / n, b / n, (n - a - b) / n) for a in range(n + 1) for b in range(n + 1 - a)]
    U = np.array(pts)
    X, Y = tri_xy(U[:, 0], U[:, 1], U[:, 2])
    vals = {}
    for s in SYS:
        for y in YEARS:
            r = fit[(fit.system == s) & (fit.year == y)]
            if len(r):
                r = r.iloc[0]
                vals[(s, y)] = surf3(r, U[:, 0] * r.p0_g, U[:, 1] * r.p0_o, U[:, 2] * r.p0_b)
    vmax = max(v.max() for v in vals.values())
    levels = np.arange(0, np.ceil(vmax / 15) * 15 + 1, 15)
    nr = len(SYS)
    fig = plt.figure(figsize=(17, 2.9 * nr + 0.6), facecolor="white")
    gs = fig.add_gridspec(nr, 7, width_ratios=[1.9, 0.25, 1, 1, 1, 1, 1], wspace=0.35, hspace=0.45)
    kax = fig.add_subplot(gs[:, 0])
    tri_frame(kax, key=True)
    kax.set_xlim(-0.25, 1.25)
    kax.set_ylim(-0.3, 1.05)
    kax.set_title("How to read the triangles", fontsize=10, loc="left")
    kax.text(-0.22, -0.3, "Each point is one price doubling shared between\nthe fuels: the shares (read along the edges in the\n"
             "fuel's colour, gridlines every 20 %) add up to 100 %.\nA fuel with share u rises to (1 + u) × its model price.\n"
             "Corner: that fuel alone doubles. Colour: extra\nsystem cost of the shock year; ▼ worst mix.",
             fontsize=7.6, va="top", color=INK)
    cf = None
    for i, s in enumerate(SYS):
        for j, y in enumerate(YEARS):
            ax = fig.add_subplot(gs[i, j + 2])
            tri_frame(ax)
            ax.set_xlim(-0.12, 1.12)
            ax.set_ylim(-0.22, 1.0)
            if (s, y) not in vals:
                continue
            v = vals[(s, y)]
            cf = ax.tricontourf(X, Y, v, levels=levels, cmap="YlOrRd", zorder=1)
            k = int(np.argmax(v))
            ax.plot(X[k], Y[k], "v", color=INK, ms=6, zorder=6)
            ax.text(0.5, -0.17, f"worst {v.max():.0f}, best {v.min():.0f} bn€", ha="center", fontsize=7)
            if i == 0:
                ax.set_title(str(y), fontsize=10, pad=14)
            if j == 0:
                ax.text(-0.3, 0.43, SYS[s][0], rotation=90, va="center", ha="center", fontsize=8.5, color=SYS[s][1], weight="bold",
                        wrap=True)
    cax = fig.add_axes([0.915, 0.18, 0.01, 0.64])
    fig.colorbar(cf, cax=cax, label="extra system cost of the shock year, bn€")
    fig.suptitle("One price doubling shared between gas, oil and solid biomass: extra system cost by system and year "
                 "(fitted surface, capacities fixed)", x=0.01, ha="left", fontsize=10.5)
    fig.subplots_adjust(left=0.02, right=0.9, top=0.9, bottom=0.04)
    fig.savefig(os.path.join(out, "shock_ternary.png"), dpi=200, bbox_inches="tight")
    plt.close(fig)


def share_table(fit, d, out):
    """Shock costs as a share of the annual system cost of the capacity run."""
    sysc = system_cost(d)
    rows = []
    for s in SYS:
        for y in YEARS:
            dd = d[(d.run == s) & (d.year == y)].set_index("case")
            if "model" not in dd.index:
                continue
            c0 = dd.at["model", "opex_bn"]
            row = {"system": s, "year": y, "system_cost_bn": sysc[(s, y)]}
            for c, lab in (("v11_g2", "gas x2"), ("v11_o2", "oil x2"), ("v11_b2", "biomass x2"), ("v11_gob2", "all x2"),
                           ("v11_g4", "gas x4"), ("v11_o4", "oil x4"), ("v11_b4", "biomass x4"), ("v11_gob4", "all x4"),
                           ("v11_2022", "2022")):
                if c in dd.index:
                    row[f"{lab} bn"] = dd.at[c, "opex_bn"] - c0
                    row[f"{lab} %"] = 100 * (dd.at[c, "opex_bn"] - c0) / sysc[(s, y)]
            rows.append(row)
    t = pd.DataFrame(rows)
    t.to_csv(os.path.join(out, "shock_share_of_system_cost_v12.csv"), index=False)
    return t


def payback(fit, d, hist):
    """Independence premium (system cost of the capacity run, independent minus unlimited imports) and avoided cost
    of a shock year (shock cost unlimited minus independent), per year; break-even frequency = premium / avoided."""
    b = d[d.case == "model"].set_index(["run", "year"])
    sysc = (b.capex_bn + b.opex_capacity_run_bn)
    rows = []
    for s in ("early_v12", "ind2040_v12", "ind2045_v12", "late_v12", "cp_ind2045_v12", "cp_ind2045_v12_ep875",
              "lulucfoff_early_v12", "lulucfoff_ind2045_v12"):
        # each independence case vs its own reference (current policies with the same car standard; the reference
        # without the land-sink correction for the cases without it)
        if s.startswith("lulucfoff_"):
            ref = "lulucfoff_ui_v12"
        else:
            ref = ("ui_current_policies" + ("_ep875" if s.endswith("_ep875") else "")) if s.startswith("cp_") else "ui_v12"
        for y in YEARS:
            if (s, y) not in sysc.index or (ref, y) not in sysc.index:
                continue
            prem = sysc[(s, y)] - sysc[(ref, y)]
            fi = fit[(fit.system == s) & (fit.year == y)]
            fu = fit[(fit.system == ref) & (fit.year == y)]
            if fi.empty or fu.empty:
                continue
            fi, fu = fi.iloc[0], fu.iloc[0]
            row = {"system": s, "reference": ref, "year": y, "system_cost_bn": sysc[(s, y)], "system_cost_ui_bn": sysc[(ref, y)], "premium_bn": prem}
            for lab, col in (("gas x2", "dC_g_x2_bn"), ("oil x2", "dC_o_x2_bn"), ("biomass x2", "dC_b_x2_bn")):
                row[f"avoided {lab}"] = fu[col] - fi[col]
            for c in ("v11_gob2", "v11_2022"):
                a_u = d[(d.run == ref) & (d.year == y) & (d.case == c)]
                a_i = d[(d.run == s) & (d.year == y) & (d.case == c)]
                if len(a_u) and len(a_i):
                    row[f"avoided {c}"] = (a_u.opex_bn.iloc[0] - b.at[(ref, y), "opex_bn"]) - (a_i.opex_bn.iloc[0] - b.at[(s, y), "opex_bn"])
            row["avoided gas+oil x2"] = (fu.dC_g_x2_bn + fu.dC_o_x2_bn) - (fi.dC_g_x2_bn + fi.dC_o_x2_bn)
            for e in hist.event:
                row[f"avoided {e}"] = fu[f"hist_{e}_bn"] - fi[f"hist_{e}_bn"]
            rows.append(row)
    return pd.DataFrame(rows)


def fig_payback(pb, out):
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.7), facecolor="white")
    ax = axes[0]
    for s in PAYBACK_SYS:
        p = pb[(pb.system == s) & (pb.premium_bn > 1)].set_index("year")
        ax.plot(p.index, p.premium_bn, "-o", color=SYS[s][1], lw=2, ms=5, label=f"premium, {SYS[s][0]}")
        if "avoided v11_2022" in p:
            ax.plot(p.index, p["avoided v11_2022"], "--s", color=SYS[s][1], lw=1.3, ms=4, mfc="white", label=f"avoided cost of a 2022 shock year")
        ax.plot(p.index, p["avoided gas+oil x2"], ":^", color=SYS[s][1], lw=1.3, ms=4, mfc="white", label="avoided cost of gas and oil x2")
    ax.axhline(0, color=INK2, lw=0.6)
    ax.set_ylabel("bn€ per year")
    ax.set_xticks(YEARS)
    ax.set_title("Independence premium (system cost vs its reference)\nand the shock cost it avoids", fontsize=9.5, loc="left")
    ax.legend(frameon=False, fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2)
    style(ax)
    ax = axes[1]
    for s in PAYBACK_SYS:
        p = pb[(pb.system == s) & (pb.premium_bn > 1)].set_index("year")
        for col, ls, lab in (("avoided v11_2022", "--", "2022-type"), ("avoided gas+oil x2", ":", "gas and oil x2")):
            if col not in p:
                continue
            f = (p.premium_bn / p[col]).where((p[col] > 0) & (p.premium_bn > 0))
            ax.plot(p.index, f, ls, marker="o", color=SYS[s][1], lw=1.6, ms=4, label=f"{SYS[s][0]}: {lab}")
    ax.axhline(1, color=INK2, lw=0.8)
    ax.text(2030.2, 1.05, "one shock every year", fontsize=7, color=INK2)
    ax.axhline(6 / 50, color="#eb6834", lw=0.8, ls="--")
    ax.text(2030.2, 6 / 50 * 1.1, "historical frequency: 6 major shocks in 50 years", fontsize=7, color="#eb6834")
    ax.set_yscale("log")
    ax.set_xticks(YEARS)
    ax.set_ylabel("break-even shock years per year (premium / avoided)")
    ax.set_title("Shock frequency at which independence pays for itself\n(below the orange line: history repays it)", fontsize=9.5, loc="left")
    ax.legend(frameon=False, fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2)
    style(ax)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "shock_payback.png"), dpi=200, bbox_inches="tight")
    plt.close(fig)


def main():
    ddir, fit_csv, hist_csv, out = sys.argv[1:5]
    os.makedirs(out, exist_ok=True)
    d = load(ddir)
    for s in list(SYS):
        if s not in set(d.run):
            SYS.pop(s)
    fit = pd.read_csv(fit_csv)
    hist = pd.read_csv(hist_csv)
    fig_price_map(fit, hist, d, out)
    fig_price_map(fit, hist, d, out, systems=MAIN_SYS, years=[2035, 2045, 2050], name="shock_price_map_main.png", transpose=True)
    fig_ternary(fit, out)
    fig_hist(fit, hist, d, out)
    pb = payback(fit, d, hist)
    pb.to_csv(os.path.join(out, "shock_payback_v12.csv"), index=False)
    fig_payback(pb, out)
    pd.set_option("display.width", 250)
    print(pb.round(1).to_string(index=False))
    t = share_table(fit, d, out)
    print(t[[c for c in t.columns if not c.endswith(' bn')]].round(1).to_string(index=False))


if __name__ == "__main__":
    main()
