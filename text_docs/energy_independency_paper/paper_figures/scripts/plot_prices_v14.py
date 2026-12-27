"""
v14 version (2026-12-27): the four systems of paper v14, current policies without and with the land-sink correction,
independence by 2036 and by 2045, from data/v14 (prepare_data_v14.py). Usage: python3 plot_prices_v14.py data_dir out_dir

v12 version (2026-12-15): same figure from data/v12, runs ui_v12, ui_current_policies, early_v12; hydrogen ramp 100 GW of output
(125 GW of electrolysis input) in all runs. Usage: python3 plot_prices_v11.py data_dir out_dir

Fig. 5 of paper v10 (2026-12-03, from plot_prices_v3.py): binding constraints and shadow prices of the five
feasible scenarios.

Top row: which constraint binds in which year (dual above 0.5 EUR per unit; hydrogen ramp and power-grid limit
derived from capacities and network volumes, see derived()).
Price rows: demand-weighted European mean (line) and the spread across nodes (band: 10th-90th
percentile of the node prices, weighted by consumption; nodal_price_stats.py). Carriers on a
single European bus (oil products, methanol, hard coal, lignite) have no band. Hard coal and lignite are not
shown in years with less than 1 TWh of use (shadow price not determined). Methane: price at the gas bus, without
the CO2 cost, which is paid where the gas is burned; oil products (aviation-fuel bus, the same price
as land-transport fuel while that is used) and shipping fuel include the CO2 cost of combustion. Fossil CO2: price of the CO2 limit plus
the like-for-like price. Industrial products: levelised cost including the capital cost of the
plants in use (industry_energy_cost.py), no band.
(Row with the levelised cost of the deployed CO2 removals: to be added.)

Inputs: data/main/main_summary.csv, nodal_prices_main_carriers.csv, industry_energy_cost_main.csv.
Usage: python3 plot_prices_v3.py data_dir out_dir
"""
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

src, out = sys.argv[1], sys.argv[2]
Y = [2025, 2030, 2035, 2040, 2045, 2050]
# main cases first (2026-12-06): reference, independence by 2036 (fast), by 2045 (slow); then two comparisons
COLS = [("lulucfoff_ui_current_policies", "Current policies"), ("ui_current_policies", "Current policies +\nland-sink correction"),
        ("early_v12", "Independent by 2036 +\nland-sink correction"), ("ind2045_v12", "Independent by 2045 +\nland-sink correction")]
INK, GRID = "#333333", "#e6e6e6"
summ = pd.read_csv(f"{src}/v14/summary_v14.csv").set_index(["run", "year"])
st = pd.read_csv(f"{src}/v14/nodal_prices_v14_carriers.csv").set_index(["run", "carrier", "year"])
ic = pd.read_csv(f"{src}/v14/industry_energy_cost_v14_nocredit.csv")  # no carbon credits (industry_cost_no_credit.py)
ic = ic[(ic.category != "internal") & ~ic.category.str.startswith("memo")]
IND = ic.groupby(["product", "run", "year"]).EUR_per_unit.sum()

# single-fuel limits (oil, gas, coal/lignite) are left out (2026-12-06): they apply to the per-fuel sensitivity, not to
# the one-cap cases shown here (the coal/lignite dual of 2025 is the starting-year production bound)
CONS = [
        ("imp", "Total import cap", "p"), ("co2", "CO$_2$ limit", "*"), ("lfl", "Like-for-like", "D"),
        ("seq", "CO$_2$ storage limit", "P"), ("bio", "Biomass import limit", "v"),
        ("h2", "Hydrogen ramp", "h"), ("grid", "Power grid limit", "d")]
MSIZE = {"^": 7, "s": 6, "*": 10, "D": 6, "P": 7, "v": 7, "X": 7, "p": 8, "h": 8, "d": 7}
# constraints without a stored dual (2026-12-06), derived from the results:
#  hydrogen ramp: new electrolysis in the horizon >= 99% of the ramp (125 GW of electricity input per horizon in the
#                 fast set, 62.5 GW in the slow set; 100 / 50 GW of H2 output at 80% efficiency)
#  power grid:    AC + DC volume >= 99.9% of 1.046 x the volume of the previous horizon (transmission_limit v1.046)
RAMP = {"fast": 125.0, "slow": 62.5, "v11": 125.0}
_NV = pd.read_csv(f"{src}/v14/network_volumes_v14.csv")
GRIDV = _NV[_NV.network.isin(["AC lines", "DC"])].groupby(["run", "year"]).TWkm.sum()
ELY = {}
for _r, _ in COLS:
    _c = pd.read_csv(f"{src}/v14/capacities_{_r}.csv")
    ELY[_r] = pd.Series(_c[(_c.iloc[:, 0] == "Link") & (_c.iloc[:, 1] == "H2 Electrolysis")].iloc[0, 2:].astype(float).values / 1e3,
                        index=[int(v) for v in _c.columns[2:]])


def derived(run, year):
    out = set()
    if year > Y[0]:
        e = ELY.get(run)
        if e is not None and year in e and (year - 5) in e and e[year] - e[year - 5] >= 0.99 * RAMP.get(run.rsplit("_", 1)[1], 125.0):
            out.add("h2")
        if (run, year) in GRIDV and (run, year - 5) in GRIDV and GRIDV[(run, year)] >= 0.999 * 1.046 * GRIDV[(run, year - 5)]:
            out.add("grid")
    return out


def mu(run, year, col):
    v = summ.loc[(run, year)].get(col, 0.0)
    return 0.0 if v is None or pd.isna(v) else abs(float(v))


def binds(run, year):
    out = set()
    for col, key in [("mu_oil", "oil"), ("mu_gas", "gas"), ("mu_coal", "coal"), ("mu_lignite", "coal"),
                     ("mu_import_cap", "imp"), ("co2_price", "co2"), ("mu_like_for_like", "lfl"),
                     ("mu_sequestration", "seq")]:
        if mu(run, year, col) > 0.5:
            out.add(key)
    if run in ("early_fast", "late_fast", "late_slow", "early_slow", "early_v11", "ind2040_v11", "ind2045_v11", "late_v11", "early_v12", "ind2040_v12", "ind2045_v12", "late_v12", "cp_ind2045_v12") and out & {"gas", "oil"}:  # per-fuel duals equal to the cap: they belong to the cap
        out -= {"gas", "oil"}; out.add("imp")
    k = (run, "solid biomass import", year)
    if k in st.index and st.loc[k, "mean"] > 54.5:  # import price above its cost: the import limit binds
        out.add("bio")
    return out | derived(run, year)


def band(run, carrier):
    try:
        d = st.loc[(run, carrier)].reindex(Y).copy()
    except KeyError:
        return None
    # a bus with (almost) no use has no meaningful shadow price (e.g. lignite after its phase-out)
    # (only for the single-bus solid fuels: the consumption measure counts loads and link inputs at bus0,
    #  so carriers used at other ports, e.g. hydrogen in Haber-Bosch, would be dropped wrongly)
    if carrier in ("coal", "lignite"):
        d.loc[d.consumption_TWh < 1, ["mean", "p10", "p90"]] = float("nan")
    return d


# constraints whose binding is marked on each price line (as in the earlier price figure)
REL = {"CO2": ["co2", "lfl"], "AC": ["gas", "imp", "grid"], "gas": ["gas", "imp"], "H2": ["h2"], "coal": ["coal"],
       "lignite": ["coal"], "kerosene for aviation": ["oil", "imp"], "shipping": ["oil", "gas", "imp"]}
MK = {c: m for c, _, m in CONS}


def draw(ax, run, key, vals, col):
    """Price line; marker of a binding constraint where one that acts on this carrier binds, else a dot."""
    ax.plot(Y, vals, color=col, lw=1.6, zorder=3)
    rel = REL.get(key, [] if key.startswith("P:") else ["gas", "imp"])  # heat buses: gas limit / import cap
    for y, v in zip(Y, vals):
        if v is None or pd.isna(v):
            continue
        b = [c for c in rel if c in binds(run, y) and c in MK]
        if not b:
            ax.plot(y, v, marker="o", ms=3, color=col, zorder=4)
        for k, c in enumerate(b):
            ax.plot(y + (k - (len(b) - 1) / 2) * 0.9, v, marker=MK[c], ms=MSIZE[MK[c]] * 0.9, color=col,
                    mec="white", mew=0.5, zorder=5)


def co2(run):
    cp = pd.Series([summ.loc[(run, y)].get("co2_price", 0.0) for y in Y], index=Y).fillna(0).clip(lower=0)
    lf = pd.Series([-summ.loc[(run, y)].get("mu_like_for_like", 0.0) for y in Y], index=Y).fillna(0).clip(lower=0)
    return cp + lf


ROWS = [
    ("Fossil CO$_2$", "EUR/tCO$_2$", [("CO2", "CO$_2$ limit + like-for-like", "#000000")]),
    ("Electricity, methane,\nhydrogen and coal", "EUR/MWh", [("AC", "electricity", "#1f77b4"), ("gas", "methane", "#e05b09"),
                                                       ("H2", "hydrogen", "#9467bd"), ("coal", "hard coal", "#8c564b"),
                                                       ("lignite", "lignite", "#c49c94")]),
    ("Transport fuels", "EUR/MWh", [("kerosene for aviation", "oil products for land transport\nand aviation (incl. CO$_2$ cost)", "#555555"),
                                    ("shipping", "shipping (LNG, methanol, oil)", "#17becf")]),
    ("Low-temperature heat\n(buildings, agriculture,\nindustry <100 °C)", "EUR/MWh",
     [("urban central heat", "district heating", "#d62728"), ("urban decentral heat", "individual, urban", "#ff9896"),
      ("rural heat", "individual, rural", "#8c564b")]),
    ("Industrial heat\nabove 100 °C", "EUR/MWh", [("heat100-200 industry", "100-200 °C", "#fdae6b"),
                                                ("heat200-500 industry", "200-500 °C", "#e6550d"),
                                                ("heat500+ industry", "above 500 °C", "#7f2704")]),
    ("Industrial products\n(levelised)", "EUR/t", [("P:ammonia", "ammonia", "#2ca02c"), ("P:steel", "steel", "#7f7f7f"),
                                                  ("P:cement", "cement", "#bcbd22")]),
]

plt.rcParams.update({"font.size": 8.5, "axes.edgecolor": "#777777", "text.color": INK, "axes.labelcolor": INK})
fig, axes = plt.subplots(len(ROWS) + 1, len(COLS), figsize=(3.9 * len(COLS) + 0.5, 1.75 * (len(ROWS) + 1) + 1.0), sharex=True, sharey="row",
                         gridspec_kw={"height_ratios": [1.6] + [1] * len(ROWS)})
for j, (run, clab) in enumerate(COLS):
    ax = axes[0, j]
    for ci, (c, _, m) in enumerate(CONS):
        ys = [y for y in Y if c in binds(run, y)]
        ax.plot(ys, [ci] * len(ys), ls="", marker=m, ms=MSIZE[m] * .85, color=INK)
    ax.set_yticks(range(len(CONS))); ax.set_yticklabels([c[1] for c in CONS], fontsize=7.5)
    ax.set_ylim(-.6, len(CONS) - .4); ax.invert_yaxis()
    ax.set_title(clab, fontsize=10.5, fontweight="bold")
axes[0, 0].set_ylabel("Binding\nconstraints", fontsize=8.5)
for i, (rlab, unit, lines) in enumerate(ROWS, start=1):
    for j, (run, _) in enumerate(COLS):
        ax = axes[i, j]
        for key, llab, col in lines:
            if key == "CO2":
                draw(ax, run, "CO2", co2(run).values, col)
                continue
            if key.startswith("P:"):
                try:
                    v = IND.loc[key[2:]].loc[run].reindex(Y)
                except KeyError:
                    continue
                draw(ax, run, key, v.values, col)
                continue
            d = band(run, key)
            if d is None:
                continue
            if (d.p90 - d.p10).abs().max() > 0.5:
                ax.fill_between(Y, d.p10.values, d.p90.values, color=col, alpha=.16, lw=0)
            draw(ax, run, key, d["mean"].values, col)
        if j == 0:
            ax.set_ylabel(f"{rlab}\n{unit}", fontsize=8.5)
    if len(lines) > 1 or i == 1:
        axes[i, -1].legend(handles=[Line2D([], [], color=c, lw=1.6, label=l) for _, l, c in lines],
                           fontsize=7.5, loc="center left", bbox_to_anchor=(1.01, .5), frameon=False)
for row in axes[1:]:  # shared y per row: scale over all three columns, from zero
    vals = [np.asarray(l.get_ydata(), dtype=float) for a in row for l in a.get_lines()]
    vals += [c.get_paths()[0].vertices[:, 1] for a in row for c in a.collections if c.get_paths()]
    hi = max((np.nanmax(v) for v in vals if np.isfinite(v).any()), default=1.0)
    row[0].set_ylim(0, hi * 1.08)
for ax in axes.flat:
    ax.grid(color=GRID, lw=.6); ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.set_xticks(Y)
fig.legend(handles=[Line2D([], [], color="#777777", lw=1.6, marker="o", ms=3, label="European mean, weighted by demand"),
                    Patch(color="#777777", alpha=.25, label="spread across nodes (10th-90th percentile)"),
                    Line2D([], [], ls="", marker="^", ms=6, color="#777777",
                           label="marker as in the top row: that constraint binds and acts on this price")],
           loc="lower center", ncol=3, fontsize=8, frameon=False)
for j, row in enumerate(axes):  # row letters for the text (2026-12-08)
    row[0].text(-0.62 if j == 0 else -0.42, 1.04, "abcdefghij"[j], transform=row[0].transAxes, fontsize=12,
                fontweight="bold", va="bottom", ha="left")
fig.tight_layout(rect=(0, .025, 1, 1))
fig.savefig(f"{out}/main_v14_fig4_prices.png", dpi=200)
print("wrote", f"{out}/main_v14_fig4_prices.png")
for run, lab in COLS:
    print(lab, "binds:", {y: sorted(binds(run, y)) for y in Y})
