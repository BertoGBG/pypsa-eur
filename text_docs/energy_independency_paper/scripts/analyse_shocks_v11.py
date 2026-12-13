"""
Analysis and figures of the v11 price-shock dispatch (2026-12-13), from the dispatch CSVs of
dispatch_price_shock.py --cases v11 and the fit of fit_shock_surface_v11.py.

Systems: ui_v11 (unlimited imports), late_v11 (independent from 2050), early_v11 (independent from 2036);
capacities fixed from the v11 capacity runs (renewal-band land transport, results_backup_v11_renewalband on GenomeDK).
Shocks apply to the whole supply (domestic gas and oil at the world price; biomass as the same increment on domestic
and imported), coal and lignite at base.

Figures (out_dir):
  shock_price_map.png      fitted extra cost over gas x oil prices (EUR/MWh), biomass at base and doubled, historical shocks
  shock_ternary.png         one doubling split between gas, oil and biomass, coloured by the extra cost
  shock_historical.png      historical shocks replayed on each system and year (fitted surface; 2022 also solved)
  shock_payback.png         independence premium vs avoided shock cost, break-even shock frequency
Tables: shock_payback_v11.csv, shock_share_of_system_cost_v11.csv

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
FUEL = {"g": ("gas", "#e05b09"), "o": ("oil", "#555555"), "b": ("solid biomass", "#6b8e23")}   # paper_style colours
SYS_ALL = {"ui_v11": ("unlimited imports", "#2a78d6"),
           "ui_nobio_v11": ("unlimited fossil imports, no biomass imports", "#17a2b8"),
           "late_v11": ("independent from 2050", "#b3529f"), "early_v11": ("independent from 2036", "#008300")}
SYS = dict(SYS_ALL)   # restricted in main() to the systems with dispatch results
YEARS = [2030, 2035, 2040, 2045, 2050]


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
                   label=f"{FUEL[k][0]} x2" if s == "ui_v11" else None)
            bottom = bottom + np.nan_to_num(v)
        j = d[(d.run == s) & (d.case == "v11_gob2")].set_index("year")
        b = d[(d.run == s) & (d.case == "model")].set_index("year")
        jv = [j.at[y, "opex_bn"] - b.at[y, "opex_bn"] if y in j.index else np.nan for y in YEARS]
        ax.plot(x, jv, "o", ms=7, mfc="white", mec=INK, mew=1.4, label="all three x2 together (solved)" if s == "ui_v11" else None)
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
    axes[0].legend(frameon=False, fontsize=7.5, loc="upper left")
    fig.suptitle("Historical gas and oil shocks replayed on each system (real 2025 €/MWh increments, one year, capacities fixed)",
                 x=0.01, ha="left", fontsize=10.5)
    fig.tight_layout()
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


def fig_price_map(fit, hist, d, out):
    """Gas price x oil price (EUR/MWh) per system and year, level curves of the extra cost of a one-year shock; solid:
    biomass at the model price, dashed: biomass doubled. Markers: model prices, solved cases, historical shocks."""
    sysc = system_cost(d)
    nr = len(SYS)
    fig, axes = plt.subplots(nr, 5, figsize=(15, 2.87 * nr), facecolor="white", sharex=True, sharey=True, squeeze=False)
    G, O = np.meshgrid(np.linspace(15, 170, 156), np.linspace(30, 100, 71))
    levels = [-50, 0, 25, 50, 100, 150, 200, 300, 400, 500]
    for i, s in enumerate(SYS):
        for j, y in enumerate(YEARS):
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
            ax.clabel(cl, fmt="%d", fontsize=6)
            if r.q_b_TWh > 0:
                cb = ax.contour(G, O, Zb, levels=levels[2:], colors=FUEL["b"][1], linewidths=0.8, linestyles="--")
                ax.clabel(cb, fmt="%d", fontsize=5.5, colors=FUEL["b"][1])
            ax.plot([r.p0_g, 2 * r.p0_g, 2 * r.p0_g, r.p0_g, r.p0_g], [r.p0_o, r.p0_o, 2 * r.p0_o, 2 * r.p0_o, r.p0_o],
                    color=INK, lw=0.8, ls=":")
            ax.plot(r.p0_g, r.p0_o, "X", ms=7, color=INK, mec="white")
            for _, h in hist.iterrows():
                ax.plot(r.p0_g + h.gas_inc, r.p0_o + h.oil_inc, "o", ms=4.5, mfc="#eb6834", mec="white", mew=0.7)
                if i == 0 and j == 0:
                    ax.annotate(h.event.split(" ")[0], (r.p0_g + h.gas_inc, r.p0_o + h.oil_inc), xytext=(3, 2),
                                textcoords="offset points", fontsize=6, color=INK)
            ax.set_title(f"{y}: system {sysc[(s, y)]:.0f} bn€/yr", fontsize=8, loc="left")
            if j == 0:
                ax.set_ylabel(f"{SYS[s][0]}\noil price, €/MWh", color=SYS[s][1], fontsize=8.5)
            if i == nr - 1:
                ax.set_xlabel("gas price, €/MWh", fontsize=8.5)
    from matplotlib.lines import Line2D
    handles = [
        Line2D([], [], marker="X", ls="none", ms=8, color=INK, mec="white", label="model prices of the system and year"),
        Line2D([], [], marker="o", ls="none", ms=6, mfc="#eb6834", mec="white",
               label="historical shocks: model prices + real 2025 €/MWh increments (labelled top left)"),
        Line2D([], [], color=INK, lw=0.8, ls=":", label="solved grid (each fuel x1.5 and x2); outside it the surface is extrapolated"),
        Line2D([], [], color=INK2, lw=0.8, label="extra cost, bn€: biomass at the model price"),
        Line2D([], [], color=FUEL["b"][1], lw=0.9, ls="--", label="extra cost, bn€: biomass price doubled"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False, fontsize=8, bbox_to_anchor=(0.5, -0.01))
    fig.suptitle("Extra system cost of a one-year gas and oil price shock, bn€ (fitted surface, capacities fixed); "
                 "panel titles: annual system cost of the capacity run", x=0.01, ha="left", fontsize=10)
    fig.tight_layout(rect=(0, 0.06, 1, 0.97))
    fig.savefig(os.path.join(out, "shock_price_map.png"), dpi=200, bbox_inches="tight")
    plt.close(fig)


def fig_ternary(fit, out):
    """Ternary of one doubling split between the fuels: a point (u_g, u_o, u_b), sum 1, raises each price by u_f times
    its model price; colour: extra system cost (bn EUR). Corners: one fuel doubled; centre: each fuel x1.33."""
    n = 60
    pts = [(a / n, b / n, (n - a - b) / n) for a in range(n + 1) for b in range(n + 1 - a)]
    U = np.array(pts)
    X = U[:, 1] + 0.5 * U[:, 2]
    Y = np.sqrt(3) / 2 * U[:, 2]
    vals = {}
    for s in SYS:
        for y in YEARS:
            r = fit[(fit.system == s) & (fit.year == y)]
            if len(r):
                r = r.iloc[0]
                vals[(s, y)] = surf3(r, U[:, 0] * r.p0_g, U[:, 1] * r.p0_o, U[:, 2] * r.p0_b)
    vmax = max(v.max() for v in vals.values())
    levels = np.arange(0, np.ceil(vmax / 15) * 15 + 1, 15)
    fig, axes = plt.subplots(len(SYS), 5, figsize=(14, 2.8 * len(SYS)), facecolor="white", squeeze=False)
    for i, s in enumerate(SYS):
        for j, y in enumerate(YEARS):
            ax = axes[i, j]
            ax.set_aspect("equal")
            ax.axis("off")
            if (s, y) not in vals:
                continue
            v = vals[(s, y)]
            cf = ax.tricontourf(X, Y, v, levels=levels, cmap="YlOrRd")
            ax.tricontour(X, Y, v, levels=levels[::2], colors="white", linewidths=0.4)
            ax.plot([0, 1, 0.5, 0], [0, 0, np.sqrt(3) / 2, 0], color=INK, lw=0.8)
            k = int(np.argmax(v))
            ax.plot(X[k], Y[k], "v", color=INK, ms=6)
            ax.text(0.5, -0.17, f"worst {v.max():.0f}, best {v.min():.0f} bn€", ha="center", fontsize=7)
            for (tx, ty, t, ha) in ((0.0, -0.06, "gas", "center"), (1.0, -0.06, "oil", "center"), (0.5, 0.9, "biomass", "center")):
                ax.text(tx, ty, t, fontsize=6.8, ha=ha, va="top" if ty < 0 else "bottom", color=INK2)
            if i == 0:
                ax.set_title(str(y), fontsize=10, pad=16)
            if j == 0:
                ax.text(-0.25, 0.43, SYS[s][0], rotation=90, va="center", ha="center", fontsize=9, color=SYS[s][1], weight="bold")
    cax = fig.add_axes([0.92, 0.15, 0.012, 0.7])
    fig.colorbar(cf, cax=cax, label="extra system cost, bn€")
    fig.suptitle("One price doubling split between gas, oil and solid biomass (corner: that fuel x2; centre: every fuel "
                 "x1.33); triangle: worst mix", x=0.01, ha="left", fontsize=10)
    fig.subplots_adjust(left=0.04, right=0.9, top=0.9, bottom=0.04, wspace=0.3, hspace=0.35)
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
                           ("v11_2022", "2022")):
                if c in dd.index:
                    row[f"{lab} bn"] = dd.at[c, "opex_bn"] - c0
                    row[f"{lab} %"] = 100 * (dd.at[c, "opex_bn"] - c0) / sysc[(s, y)]
            rows.append(row)
    t = pd.DataFrame(rows)
    t.to_csv(os.path.join(out, "shock_share_of_system_cost_v11.csv"), index=False)
    return t


def payback(fit, d, hist):
    """Independence premium (system cost of the capacity run, independent minus unlimited imports) and avoided cost
    of a shock year (shock cost unlimited minus independent), per year; break-even frequency = premium / avoided."""
    b = d[d.case == "model"].set_index(["run", "year"])
    sysc = (b.capex_bn + b.opex_capacity_run_bn)
    rows = []
    for s in ("early_v11", "late_v11"):
        for y in YEARS:
            if (s, y) not in sysc.index or ("ui_v11", y) not in sysc.index:
                continue
            prem = sysc[(s, y)] - sysc[("ui_v11", y)]
            fi = fit[(fit.system == s) & (fit.year == y)]
            fu = fit[(fit.system == "ui_v11") & (fit.year == y)]
            if fi.empty or fu.empty:
                continue
            fi, fu = fi.iloc[0], fu.iloc[0]
            row = {"system": s, "year": y, "system_cost_bn": sysc[(s, y)], "system_cost_ui_bn": sysc[("ui_v11", y)], "premium_bn": prem}
            for lab, col in (("gas x2", "dC_g_x2_bn"), ("oil x2", "dC_o_x2_bn"), ("biomass x2", "dC_b_x2_bn")):
                row[f"avoided {lab}"] = fu[col] - fi[col]
            for c in ("v11_gob2", "v11_2022"):
                a_u = d[(d.run == "ui_v11") & (d.year == y) & (d.case == c)]
                a_i = d[(d.run == s) & (d.year == y) & (d.case == c)]
                if len(a_u) and len(a_i):
                    row[f"avoided {c}"] = (a_u.opex_bn.iloc[0] - b.at[("ui_v11", y), "opex_bn"]) - (a_i.opex_bn.iloc[0] - b.at[(s, y), "opex_bn"])
            row["avoided gas+oil x2"] = (fu.dC_g_x2_bn + fu.dC_o_x2_bn) - (fi.dC_g_x2_bn + fi.dC_o_x2_bn)
            for e in hist.event:
                row[f"avoided {e}"] = fu[f"hist_{e}_bn"] - fi[f"hist_{e}_bn"]
            rows.append(row)
    return pd.DataFrame(rows)


def fig_payback(pb, out):
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.0), facecolor="white")
    ax = axes[0]
    for s in ("early_v11", "late_v11"):
        p = pb[pb.system == s].set_index("year")
        ax.plot(p.index, p.premium_bn, "-o", color=SYS[s][1], lw=2, ms=5, label=f"premium, {SYS[s][0]}")
        if "avoided v11_2022" in p:
            ax.plot(p.index, p["avoided v11_2022"], "--s", color=SYS[s][1], lw=1.3, ms=4, mfc="white", label=f"avoided cost of a 2022 shock year")
        ax.plot(p.index, p["avoided gas+oil x2"], ":^", color=SYS[s][1], lw=1.3, ms=4, mfc="white", label="avoided cost of gas and oil x2")
    ax.axhline(0, color=INK2, lw=0.6)
    ax.set_ylabel("bn€ per year")
    ax.set_xticks(YEARS)
    ax.set_title("Independence premium (system cost vs unlimited imports)\nand the shock cost it avoids", fontsize=9.5, loc="left")
    ax.legend(frameon=False, fontsize=7, loc="upper right")
    style(ax)
    ax = axes[1]
    for s in ("early_v11", "late_v11"):
        p = pb[pb.system == s].set_index("year")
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
    ax.legend(frameon=False, fontsize=7, loc="upper right")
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
    fig_ternary(fit, out)
    fig_hist(fit, hist, d, out)
    pb = payback(fit, d, hist)
    pb.to_csv(os.path.join(out, "shock_payback_v11.csv"), index=False)
    fig_payback(pb, out)
    pd.set_option("display.width", 250)
    print(pb.round(1).to_string(index=False))
    t = share_table(fit, d, out)
    print(t[[c for c in t.columns if not c.endswith(' bn')]].round(1).to_string(index=False))


if __name__ == "__main__":
    main()
