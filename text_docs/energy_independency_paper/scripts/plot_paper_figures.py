"""
Paper figures (2026-11-27, updated 2026-12-01: no 1.9 C lines, slim main prices figure). Run from the pypsa-eur repository root:

    python text_docs/energy_independency_paper/scripts/plot_paper_figures.py text_docs/energy_independency_paper/data out_dir

  fig2_costs.png   official PyPSA-Eur cost breakdown (rename_techs, preferred_order,
                   tech_colors, 1 bn EUR threshold) for the reference path, rows a/b/c,
                   columns without/with LULUCF correction, one legend
  fig3_fuels.png   fuel use (TWh) per year, rows coal and lignite / oil / gas / biomass,
                   columns a/b/c, one line per climate path and LULUCF case
  fig4_prices.png  (Supplemental) binding constraints, price of fossil CO2 and all
                   demand-weighted prices incl. levelised industry products, columns a/b/c
  fig5_prices_main.png  (main text) the same, slim: binding constraints, price of
                   fossil CO2, methane, land-transport and aviation fuel, industrial heat
  marker shape = the limit that sets the price in that year
"""
import numpy as np
import os
import sys

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import pandas as pd
import yaml

sys.path.insert(0, os.getcwd())
from scripts._helpers import rename_techs  # noqa: E402

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
TC = yaml.safe_load(open("config/plotting.default.yaml"))["plotting"]["tech_colors"]
try:
    from scripts.plot_summary import preferred_order  # noqa: E402
except Exception:
    preferred_order = pd.Index([])
OFF = f"{src}/official"
Y = [2025, 2030, 2035, 2040, 2045, 2050]
SC = [("a", "a: climate target only"), ("b", "b-fuel: imports end with the climate target"),
      ("c", "c-fuel: early independence")]
VAR = [("core", "0", "without LULUCF correction", "black", "-"), ("core", "1", "with LULUCF correction", "#d62728", "--")]

# ------------------------------------------------------------------ figure 2
costs = {}
for s, _ in SC:
    for lu in "01":
        df = pd.read_csv(f"{OFF}/core_{s}{lu}/costs.csv", index_col=[0, 1, 2])
        df.columns = df.columns.astype(int)
        d = df.groupby(level="carrier").sum() / 1e9
        costs[(s, lu)] = d.groupby(d.index.map(rename_techs)).sum()
allidx = pd.concat(costs.values(), axis=1).fillna(0)
keep = allidx.index[allidx.max(axis=1) >= 1.0]
order = preferred_order.intersection(keep).append(keep.difference(preferred_order))
fig, axes = plt.subplots(3, 2, figsize=(13, 12.5), sharex=True, sharey=True)
for i, (s, slab) in enumerate(SC):
    for j, lu in enumerate("01"):
        ax = axes[i, j]
        d = costs[(s, lu)].reindex(order).fillna(0)
        bottom = pd.Series(0.0, index=Y)
        for tech in order:
            v = d.loc[tech].reindex(Y).fillna(0)
            ax.bar([str(y) for y in Y], v.values, 0.7, bottom=bottom.values, color=TC.get(tech, "#cccccc"),
                   label=tech, edgecolor="white", lw=.2)
            bottom += v
        for k, y in enumerate(Y):
            ax.text(k, bottom[y] + 15, f"{bottom[y]:.0f}", ha="center", fontsize=7.5)
        ax.set_title(f"{slab}, {'with' if lu == '1' else 'without'} LULUCF correction", fontsize=10)
        ax.grid(axis="y", alpha=.3)
        if j == 0: ax.set_ylabel("System cost [EUR billion per year]")
h, l = axes[0, 0].get_legend_handles_labels()
fig.legend(h[::-1], l[::-1], loc="center left", bbox_to_anchor=(1.0, 0.5), fontsize=7.5, frameon=False)
fig.suptitle("Total annual system cost, reference path (about 1.7 °C)", fontsize=12)
fig.tight_layout(rect=(0, 0, 1, .97))
fig.savefig(f"{out}/fig2_costs.png", dpi=170, bbox_inches="tight"); plt.close(fig)

# ------------------------------------------------------------------ figure 3
ei = pd.read_csv(f"{src}/energy_inputs.csv")
# European-safe production (TWh) and domestic biomass potential, from the limits script
import contextlib, io  # noqa: E402
_g = {"__file__": os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_energy_limit_per_carrier.py"), "__name__": "lim"}
_argv = sys.argv; sys.argv = [_g["__file__"], os.path.join(out, "_lim")]
with contextlib.redirect_stdout(io.StringIO()):
    exec(open(_g["__file__"]).read(), _g)
sys.argv = _argv
SEC = _g["SECURE_TWH"]
SAFE = {"Coal and lignite": (lambda y: SEC["coal"](y) + SEC["lignite"](y), "European-safe production"),
        "Oil (fossil)": (SEC["oil"], "European-safe production"),
        "Gas (fossil)": (SEC["gas"], "European-safe production"),
        # domestic solid biomass potential in the model (ENSPRESO medium, sustainable + residual unsustainable),
        # read from the networks (e_sum_max of the solid biomass generators, core_b0)
        "Solid biomass": (lambda y: float(np.interp(y, [2025, 2030, 2035, 2040, 2045, 2050],
                                                    [1224, 1153, 1087, 1025, 1025, 1026])), "domestic potential")}
fp = pd.read_csv(f"{src}/fuel_production.csv") if os.path.exists(f"{src}/fuel_production.csv") else None
FUEL = [("Coal and lignite", ("in", ["coal", "lignite"])), ("Oil (fossil)", ("in", ["fossil oil"])),
        ("Synthetic and biogenic\nliquids and methanol", ("prod", "liquids")), ("Gas (fossil)", ("in", ["fossil gas"])),
        ("Biomethane and\nsynthetic methane", ("prod", "methane")), ("Solid biomass", ("in", ["solid biomass"]))]
if fp is not None:
    fig, axes = plt.subplots(len(FUEL), 3, figsize=(13, 18), sharex=True, sharey="row")
    for i, (flab, inps) in enumerate(FUEL):
        for j, (s, slab) in enumerate(SC):
            ax = axes[i, j]
            for pre, lu, vlab, col, ls in VAR:
                kind, sel = inps
                if kind == "in":
                    d = ei[(ei.run == f"{pre}_{s}{lu}") & ei.input.isin(sel)].groupby("year").TWh.sum().reindex(Y)
                else:
                    d = fp[(fp.run == f"{pre}_{s}{lu}") & (fp.group == sel)].groupby("year").TWh.sum().reindex(Y).fillna(0)
                ax.plot(Y, d.values, color=col, ls=ls, marker="o", ms=4, label=vlab)
            if flab in SAFE:
                fn, flabel = SAFE[flab]
                ax.plot(Y, [fn(y) for y in Y], color="tab:green", ls=":", lw=2, marker="s", ms=3.5,
                        label="European-safe production (solid biomass: domestic potential)")
            if i == 0: ax.set_title(slab, fontsize=10)
            if j == 0: ax.set_ylabel(f"{flab}\nTWh/yr")
            ax.set_xticks(Y); ax.grid(alpha=.3); ax.set_ylim(bottom=0)
    h, l = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=5, fontsize=8.5, frameon=False)
    for row in axes:  # common y-range per row from all three columns
        top = max(l.get_ydata().max() for ax in row for l in ax.get_lines() if len(l.get_ydata()))
        row[0].set_ylim(0, top * 1.05)
    fig.suptitle("Fossil fuels, biomass and the synthetic and biogenic fuels that replace them", fontsize=12)
    fig.tight_layout(rect=(0, .03, 1, .975))
    fig.savefig(f"{out}/fig3_fuels.png", dpi=170); plt.close(fig)

# ------------------------------------------------------------------ figure 4
summ = pd.read_csv(f"{src}/core_summary.csv")
EI_ALL = pd.read_csv(f"{src}/energy_inputs.csv")
_ic = pd.read_csv(f"{src}/industry_energy_cost.csv")
_ic = _ic[(_ic.category != "internal") & ~_ic.category.str.startswith("memo")]
IND_COST = _ic.groupby(["product", "run", "year"]).EUR_per_unit.sum()
SOLID_POT = lambda y: float(np.interp(y, [2025, 2030, 2035, 2040, 2045, 2050], [1224, 1153, 1087, 1025, 1025, 1026]))
summ = summ.set_index(["run", "year"])
wp = {}
for pre in ("core",):
    for s, _ in SC:
        for lu in "01":
            r = f"{pre}_{s}{lu}"
            w = pd.read_csv(f"{OFF}/{r}/weighted_prices.csv", index_col=0)
            w.columns = w.columns.astype(int)
            wp[r] = w

CONS = [("oil", "Oil limit", "^"), ("gas", "Gas limit", "s"), ("coal", "Coal/lignite limit", "X"), ("co2", "CO$_2$ limit", "*"),
        ("lfl", "Like-for-like", "D"), ("seq", "CO$_2$ storage limit", "P"), ("bio", "Biomass import limit", "v"),
        ("dom", "Solid biomass potential", "h")]
MSIZE = {"^": 7, "s": 6, "*": 10, "D": 6, "P": 7, "v": 7, "h": 7, "X": 7}


def binds(run, year):
    m = summ.loc[(run, year)]
    out = set()
    if abs(m.get("mu_oil", 0) or 0) > 0.5: out.add("oil")
    if abs(m.get("mu_gas", 0) or 0) > 0.5: out.add("gas")
    if any(abs(v) > 0.5 for v in [m.get("mu_coal", 0), m.get("mu_lignite", 0)] if not pd.isna(v)): out.add("coal")
    if abs(m.get("co2_price", 0) or 0) > 0.5: out.add("co2")
    if abs(m.get("mu_like_for_like", 0) or 0) > 0.5: out.add("lfl")
    if abs(m.get("mu_sequestration", 0) or 0) > 0.5: out.add("seq")
    # biomass import cap binds when the import price rises above its cost (54 EUR/MWh)
    w = wp[run]
    if "solid biomass import" in w.index:
        v = w.loc["solid biomass import"].get(year)
        if v is not None and not pd.isna(v) and v > 54.5: out.add("bio")
    # European solid biomass potential binds when solid biomass use reaches the domestic potential
    use = EI_ALL[(EI_ALL.run == run) & (EI_ALL.year == year) & (EI_ALL.input == "solid biomass")].TWh.sum()
    if use >= 0.98 * SOLID_POT(year): out.add("dom")
    return out


ROWS_FULL = [("Electricity", "AC", []), ("Hydrogen", "H2", []), ("Methane", "gas", ["gas"]),
        ("Price of fossil CO$_2$", "CO2", ["co2"]), ("Shipping fuel", "shipping", ["oil", "gas"]),
        ("Aviation fuel", "kerosene for aviation", ["oil"]), ("Land transport fuel (oil)", "land transport oil", ["oil"]),
        ("Industrial heat\nabove 500 °C", "IH", ["gas"]), ("Solid biomass", "solid biomass", ["bio", "dom"]),
        ("Ammonia\n(levelised)", "P:ammonia", []), ("Steel\n(levelised)", "P:steel", []),
        ("Cement\n(levelised)", "P:cement", [])]
ROWS_MAIN = [("Price of fossil CO$_2$", "CO2", ["co2"]), ("Methane", "gas", ["gas"]),
             ("Land transport fuel (oil)", "land transport oil", ["oil"]), ("Aviation fuel", "kerosene for aviation", ["oil"]),
             ("Industrial heat\nabove 500 °C", "IH", ["gas"])]
MK = {k: m for k, _, m in CONS}


def draw_points(ax, r, series, col, relevant, hollow):
    for y in Y:
        v = series.get(y)
        if v is None or pd.isna(v): continue
        b = [c for c in relevant if c in binds(r, y)]
        if not b:
            ax.plot(y, v, marker="o", ms=3, color=col, mfc="white" if hollow else col)
            continue
        for k, c in enumerate(b):
            dx = (k - (len(b) - 1) / 2) * 0.7
            ax.plot(y + dx, v, marker=MK[c], ms=MSIZE[MK[c]], color=col, mfc="white" if hollow else col, mew=1.2)


def draw_prices(ROWS, fname, title, rowh, legb):
    fig, axes = plt.subplots(len(ROWS) + 1, 3, figsize=(13, rowh * (len(ROWS) + 1) + 1.6), sharex=True, sharey="row",
                             gridspec_kw={"height_ratios": [1.3] + [1] * len(ROWS)})
    # top row: which constraints bind
    for j, (s, slab) in enumerate(SC):
        ax = axes[0, j]
        for v, (pre, lu, vlab, col, ls) in enumerate(VAR):
            r = f"{pre}_{s}{lu}"
            for ci, (c, clab, m) in enumerate(CONS):
                ys = [y for y in Y if c in binds(r, y)]
                ax.plot([y + (v - (len(VAR) - 1) / 2) * 0.8 for y in ys], [ci] * len(ys), ls="", marker=m, ms=MSIZE[m] * 0.85,
                        color=col, mfc="white" if lu == "1" else col, mew=1.1)
        ax.set_yticks(range(len(CONS))); ax.set_yticklabels([c[1] for c in CONS], fontsize=8)
        ax.set_ylim(-0.6, len(CONS) - 0.4); ax.invert_yaxis(); ax.grid(alpha=.3)
        ax.set_title(slab, fontsize=10)
    axes[0, 0].set_ylabel("Binding\nconstraints", fontsize=8.5)
    for i, (rlab, key, relevant) in enumerate(ROWS, start=1):
        for j, (s, slab) in enumerate(SC):
            ax = axes[i, j]
            if key == "CO2":
                # price of fossil CO2 = CO2-limit price + like-for-like price; markers show which binds
                for pre, lu, vlab, col, ls in VAR:
                    r = f"{pre}_{s}{lu}"
                    cp = summ.loc[r]["co2_price"].reindex(Y).fillna(0).clip(lower=0)
                    lf = (-summ.loc[r]["mu_like_for_like"]).reindex(Y).fillna(0).clip(lower=0)
                    v = cp + lf
                    ax.plot(Y, v.values, color=col, ls=ls, lw=1.3)
                    draw_points(ax, r, v, col, ["co2", "lfl"], lu == "1")
            elif key == "IH":
                for pre, lu, vlab, col, ls in VAR:
                    r = f"{pre}_{s}{lu}"
                    band = "heat500+ industry"
                    v = wp[r].loc[band].reindex(Y) if band in wp[r].index else pd.Series(index=Y, dtype=float)
                    ax.plot(Y, v.values, color=col, ls=ls, lw=1.3)
                    draw_points(ax, r, v, col, relevant, lu == "1")
            elif key.startswith("P:"):
                prod = key[2:]
                for pre, lu, vlab, col, ls in VAR:
                    r = f"{pre}_{s}{lu}"
                    v = IND_COST.loc[prod].loc[r].reindex(Y) if (prod in IND_COST.index.get_level_values(0) and r in IND_COST.loc[prod].index.get_level_values(0)) else pd.Series(index=Y, dtype=float)
                    ax.plot(Y, v.values, color=col, ls=ls, lw=1.3, marker="o", ms=3, mfc="white" if lu == "1" else col)
            else:
                for pre, lu, vlab, col, ls in VAR:
                    r = f"{pre}_{s}{lu}"
                    v = summ.loc[r]["co2_price"].reindex(Y) if key == "CO2" else (
                        wp[r].loc[key].reindex(Y) if key in wp[r].index else pd.Series(index=Y, dtype=float))
                    ax.plot(Y, v.values, color=col, ls=ls, lw=1.3)
                    draw_points(ax, r, v, col, relevant, lu == "1")
            unit = "EUR/tCO$_2$" if key == "CO2" else ("EUR/t" if key.startswith("P:") else "EUR/MWh")
            if j == 0: ax.set_ylabel(f"{rlab}\n{unit}", fontsize=8.5)
            ax.set_xticks(Y); ax.grid(alpha=.3)
    handles = [Line2D([], [], color=c, ls=ls, marker="o", ms=4, mfc="white" if lu == "1" else c, label=l) for _, lu, l, c, ls in VAR]
    handles += [Line2D([], [], color="gray", ls="", marker=m, ms=MSIZE[m], label=f"{lab} binds") for _, lab, m in CONS]
    from matplotlib.patches import Patch
    handles += [Line2D([], [], color="gray", ls="", marker="o", ms=3, label="no relevant limit binds"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=4, fontsize=8, frameon=False)
    fig.suptitle(title, fontsize=12)
    fig.tight_layout(rect=(0, legb, 1, .98))
    fig.savefig(f"{out}/{fname}", dpi=170); plt.close(fig)


draw_prices(ROWS_FULL, "fig4_prices.png", "Binding constraints, price of fossil CO$_2$ and demand-weighted prices of energy carriers", 2.3, .05)
draw_prices(ROWS_MAIN, "fig5_prices_main.png", "Which limit sets the prices: binding constraints, price of fossil CO$_2$ and fuel prices", 2.4, .065)
print("written")
