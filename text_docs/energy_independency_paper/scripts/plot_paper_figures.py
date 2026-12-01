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
SC_COST = [("core_a", "a: climate target only"), ("core_b", "b-fuel"), ("imp_b", "b-total"),
           ("core_c", "c-fuel"), ("imp_c", "c-total")]
costs = {}
for s, _ in SC_COST:
    for lu in "01":
        df = pd.read_csv(f"{OFF}/{s}{lu}/costs.csv", index_col=[0, 1, 2])
        df.columns = df.columns.astype(int)
        d = df.groupby(level="carrier").sum() / 1e9
        costs[(s, lu)] = d.groupby(d.index.map(rename_techs)).sum()
allidx = pd.concat(costs.values(), axis=1).fillna(0)
keep = allidx.index[allidx.max(axis=1) >= 1.0]
order = preferred_order.intersection(keep).append(keep.difference(preferred_order))
fig, axes = plt.subplots(len(SC_COST), 2, figsize=(13, 3.9 * len(SC_COST) + 0.8), sharex=True, sharey=True)
for i, (s, slab) in enumerate(SC_COST):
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

# ------------------------------------------------------------------ prices (Fig. 5 and Fig. S9)
def _read(name):
    return pd.read_csv(f"{src}/{name}") if os.path.exists(f"{src}/{name}") else None


# the total-cap summary with the dual of the import cap (imp_summary_v2) replaces the first extraction
summ = pd.concat([d for d in (_read("core_summary.csv"),
                              _read("imp_summary_v2.csv") if _read("imp_summary_v2.csv") is not None
                              else _read("imp_summary.csv")) if d is not None]).set_index(["run", "year"])
EI_ALL = pd.concat([d for d in (_read("energy_inputs.csv"), _read("energy_inputs_imp.csv")) if d is not None])
_ic = pd.concat([d for d in (_read("industry_energy_cost.csv"), _read("industry_energy_cost_imp.csv")) if d is not None])
_ic = _ic[(_ic.category != "internal") & ~_ic.category.str.startswith("memo")]
IND_COST = _ic.groupby(["product", "run", "year"]).EUR_per_unit.sum()
SOLID_POT = lambda y: float(np.interp(y, [2025, 2030, 2035, 2040, 2045, 2050], [1224, 1153, 1087, 1025, 1025, 1026]))
COLS = [("core_a", "a: climate target only"), ("core_b", "b-fuel"), ("imp_b", "b-total"), ("core_c", "c-fuel")]
LU = [("0", "-", "without LULUCF correction"), ("1", "--", "with LULUCF correction")]
wp = {}
for pre, _ in COLS:
    for lu, _, _ in LU:
        w = pd.read_csv(f"{OFF}/{pre}{lu}/weighted_prices.csv", index_col=0)
        w.columns = w.columns.astype(int)
        wp[f"{pre}{lu}"] = w

CONS = [("oil", "Oil limit", "^"), ("gas", "Gas limit", "s"), ("coal", "Coal/lignite limit", "X"),
        ("imp", "Total import cap", "p"), ("co2", "CO$_2$ limit", "*"), ("lfl", "Like-for-like", "D"),
        ("seq", "CO$_2$ storage limit", "P"), ("bio", "Biomass import limit", "v"), ("dom", "Solid biomass potential", "h")]
MSIZE = {"^": 7, "s": 6, "*": 10, "D": 6, "P": 7, "v": 7, "h": 7, "X": 7, "p": 8}
MK = {k: m for k, _, m in CONS}


def _mu(m, col):
    v = m.get(col, 0)
    return 0.0 if v is None or pd.isna(v) else abs(v)


def binds(run, year):
    m = summ.loc[(run, year)]
    out = set()
    for col, key in [("mu_oil", "oil"), ("mu_gas", "gas"), ("mu_coal", "coal"), ("mu_lignite", "coal"),
                     ("mu_import_cap", "imp"), ("co2_price", "co2"), ("mu_like_for_like", "lfl"),
                     ("mu_sequestration", "seq")]:
        if _mu(m, col) > 0.5: out.add(key)
    # total-cap runs: the per-fuel gas and oil limits left in by the config merge equal the cap once the
    # allowance is zero (2050), so their dual belongs to the total import cap
    if run.startswith("imp_") and out & {"gas", "oil"}:
        out -= {"gas", "oil"}; out.add("imp")
    w = wp[run]  # biomass import cap binds when the import price rises above its cost (54 EUR/MWh)
    if "solid biomass import" in w.index:
        v = w.loc["solid biomass import"].get(year)
        if v is not None and not pd.isna(v) and v > 54.5: out.add("bio")
    use = EI_ALL[(EI_ALL.run == run) & (EI_ALL.year == year) & (EI_ALL.input == "solid biomass")].TWh.sum()
    if use >= 0.98 * SOLID_POT(year): out.add("dom")
    return out


def series(run, key):
    if key == "CO2":  # price of fossil CO2 = CO2-limit price + like-for-like price
        cp = summ.loc[run]["co2_price"].reindex(Y).fillna(0).clip(lower=0)
        lf = (-summ.loc[run]["mu_like_for_like"]).reindex(Y).fillna(0).clip(lower=0)
        return cp + lf
    if key.startswith("P:"):
        prod = key[2:]
        try:
            return IND_COST.loc[prod].loc[run].reindex(Y)
        except KeyError:
            return pd.Series(index=Y, dtype=float)
    return wp[run].loc[key].reindex(Y) if key in wp[run].index else pd.Series(index=Y, dtype=float)


# row: (label, unit, [(key, line label, colour)], constraints marked in this row)
R_CO2 = ("Price of fossil CO$_2$", "EUR/tCO$_2$", [("CO2", "fossil CO$_2$", "black")], ["co2", "lfl"])
R_METH_EL = ("Methane and\nelectricity", "EUR/MWh", [("gas", "methane", "#e05b09"), ("AC", "electricity", "#1f77b4")],
             ["gas", "imp"])
R_LT = ("Land transport\nfuel", "EUR/MWh", [("land transport oil", "land transport fuel", "#555555")], ["oil", "imp"])
R_SHAV = ("Shipping and\naviation fuel", "EUR/MWh", [("shipping", "shipping fuel", "#17becf"),
                                                   ("kerosene for aviation", "aviation fuel", "#9467bd")], ["oil", "imp"])
# low-temperature heat: buildings, agriculture and industrial heat below 100 C share these heat buses (as in Fig. 4)
R_LOWT = ("Low-temperature heat\n(buildings, agriculture,\nindustry <100 °C)", "EUR/MWh",
          [("urban central heat", "district heating", "#d62728"),
           ("urban decentral heat", "individual heating, urban", "#ff9896"),  # buildings not on district heating
           ("rural heat", "individual heating, rural", "#8c564b")], ["gas", "imp"])
R_HEAT = ("Industrial heat\nabove 100 °C", "EUR/MWh", [("heat100-200 industry", "100-200 °C", "#fdae6b"),
                                         ("heat200-500 industry", "200-500 °C", "#e6550d"),
                                         ("heat500+ industry", "above 500 °C", "#7f2704")], ["gas", "imp"])
R_PROD = ("Industrial products\n(levelised)", "EUR/t", [("P:ammonia", "ammonia", "#2ca02c"), ("P:steel", "steel", "#7f7f7f"),
                                                       ("P:cement", "cement", "#bcbd22")], [])
R_H2 = ("Hydrogen", "EUR/MWh", [("H2", "hydrogen", "#d62728")], [])
R_BIO = ("Solid biomass", "EUR/MWh", [("solid biomass", "solid biomass", "#6b8e23")], ["bio", "dom"])
ROWS_MAIN = [R_CO2, R_METH_EL, R_LT, R_SHAV, R_LOWT, R_HEAT, R_PROD]
ROWS_FULL = [R_CO2, R_METH_EL, R_H2, R_LT, R_SHAV, R_LOWT, R_HEAT, R_BIO, R_PROD]


def draw_prices(ROWS, fname, title, rowh, legb):
    fig, axes = plt.subplots(len(ROWS) + 1, len(COLS), figsize=(15, rowh * (len(ROWS) + 1) + 2.2), sharex=True,
                             sharey="row", gridspec_kw={"height_ratios": [1.4] + [1] * len(ROWS)})
    for j, (pre, clab) in enumerate(COLS):
        ax = axes[0, j]
        for v, (lu, _, _) in enumerate(LU):
            r = f"{pre}{lu}"
            for ci, (c, _, m) in enumerate(CONS):
                ys = [y for y in Y if c in binds(r, y)]
                ax.plot([y + (v - .5) * .9 for y in ys], [ci] * len(ys), ls="", marker=m, ms=MSIZE[m] * .85,
                        color="black" if lu == "0" else "#d62728", mfc="black" if lu == "0" else "white", mew=1.1)
        ax.set_yticks(range(len(CONS))); ax.set_yticklabels([c[1] for c in CONS], fontsize=8)
        ax.set_ylim(-.6, len(CONS) - .4); ax.invert_yaxis(); ax.grid(alpha=.3)
        ax.set_title(clab, fontsize=10.5)
    axes[0, 0].set_ylabel("Binding\nconstraints\n(black: without,\nred: with LULUCF corr.)", fontsize=8)
    for i, (rlab, unit, lines, relevant) in enumerate(ROWS, start=1):
        for j, (pre, _) in enumerate(COLS):
            ax = axes[i, j]
            for key, llab, col in lines:
                for lu, ls, _ in LU:
                    r = f"{pre}{lu}"
                    v = series(r, key)
                    ax.plot(Y, v.values, color=col, ls=ls, lw=1.3)
                    for y in Y:
                        val = v.get(y)
                        if val is None or pd.isna(val): continue
                        b = [c for c in relevant if c in binds(r, y)]
                        if not b:
                            ax.plot(y, val, marker="o", ms=2.5, color=col, mfc=col if lu == "0" else "white")
                        for k, c in enumerate(b):
                            dx = (k - (len(b) - 1) / 2) * .7
                            ax.plot(y + dx, val, marker=MK[c], ms=MSIZE[MK[c]] * .85, color=col,
                                    mfc=col if lu == "0" else "white", mew=1.1)
            if j == 0: ax.set_ylabel(f"{rlab}\n{unit}", fontsize=8.5)
            ax.set_xticks(Y); ax.grid(alpha=.3)
        if len(lines) > 1:
            axes[i, -1].legend(handles=[Line2D([], [], color=c, lw=1.5, label=l) for _, l, c in lines],
                               fontsize=7.5, loc="center left", bbox_to_anchor=(1.01, .5), frameon=False)
    handles = [Line2D([], [], color="gray", ls=ls, marker="o", ms=4, mfc="gray" if lu == "0" else "white", label=l)
               for lu, ls, l in LU]
    handles += [Line2D([], [], color="gray", ls="", marker=m, ms=MSIZE[m], label=f"{lab} binds") for _, lab, m in CONS]
    fig.legend(handles=handles, loc="lower center", ncol=4, fontsize=8, frameon=False)
    fig.suptitle(title, fontsize=12)
    fig.tight_layout(rect=(0, legb, .93, .98))
    fig.savefig(f"{out}/{fname}", dpi=170); plt.close(fig)


draw_prices(ROWS_FULL, "fig4_prices.png",
            "Binding constraints, price of fossil CO$_2$, prices of energy carriers and cost of industrial products", 2.0, .06)
draw_prices(ROWS_MAIN, "fig5_prices_main.png",
            "Binding constraints, price of fossil CO$_2$, energy prices and cost of industrial products", 2.1, .07)
print("written")
