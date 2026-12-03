"""
Fig. 6 of paper v10 (2026-12-03): exposure of the energy systems to fuel price shocks.
For every scenario and year, the operation is re-optimised with all capacities fixed (dispatch_price_shock.py,
cases v10) and one fuel raised to its high shock level: gas 120 EUR/MWh (hard coal linked, 33), oil 120, solid biomass
83.3 for European supply and 120 for imports (offset of the model case kept). Bars: extra operating cost of each single
shock, split into the part paid abroad (darker; imports x price rise, imports = use above the European secure
production of the fuel, as in the import cap; for biomass the imported biomass) and the part paid to European
producers (lighter; the rest). Diamond: the three shocks together (joint run).
Inputs: data/dispatch_v10/<scenario>_<year>.csv, cluster/scenarios_main.yaml (European secure production P_c).
Usage: python3 plot_shock_v10.py data_dir out_dir [fast|slow|perfuel]
"""
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

src, out = sys.argv[1], sys.argv[2]
which = sys.argv[3] if len(sys.argv) > 3 else "fast"
HERE = os.path.dirname(os.path.abspath(__file__))
P = yaml.safe_load(open(os.path.join(HERE, "..", "cluster", "scenarios_main.yaml")))["main_bt1"]["fossil_import_cap_domestic"]
EPS = {"gas": 0.198, "oil": 0.2571, "coal": 0.3361}  # tCO2/MWh
YEARS = [2030, 2035, 2040, 2045, 2050]
PANELS = {"fast": [("ui_fast", "Unlimited imports"), ("early_fast", "Early independence (2036)"), ("late_fast", "Late independence (2050)")],
          "slow": [("ui_slow", "Unlimited imports"), ("early_slow", "Early independence (2036)"), ("late_slow", "Late independence (2050)")],
          "perfuel": [("early_fast", "Early independence, total cap"), ("perfuel_early", "Early independence, per fuel")]}[which]
FUEL = {"gas": ("#e05b09", "gas (coal linked)"), "oil": ("#555555", "oil"), "bio": ("#6b8e23", "solid biomass")}


def load(sc, y):
    f = f"{src}/dispatch_v10/{sc}_{y}.csv"
    if not os.path.exists(f):
        return None
    d = pd.read_csv(f)
    return d[d.condition == "optimal"].drop_duplicates("case", keep="last").set_index("case")


def split(d, y):
    """Extra cost of each single high shock, split into (abroad, Europe), and the joint shock."""
    m = d.loc["model"]
    res = {}
    for f, case in (("gas", "v10_gas_hi"), ("oil", "v10_oil_hi"), ("bio", "v10_bio_hi")):
        c = d.loc[case]
        tot = c.opex_bn - m.opex_bn
        if f == "gas":
            imp = max(0.0, c.gas_TWh - P["gas"][y] / EPS["gas"]) * (c.price_gas - m.price_gas) / 1e3
            imp += max(0.0, c.coal_TWh - P["coal"][y] / EPS["coal"]) * (c.price_coal - m.price_coal) / 1e3
        elif f == "oil":
            imp = max(0.0, c["oil primary_TWh"] - P["oil"][y] / EPS["oil"]) * (c["price_oil primary"] - m["price_oil primary"]) / 1e3
        else:
            imp = c["solid biomass import_TWh"] * (c["price_solid biomass import"] - m["price_solid biomass import"]) / 1e3
        imp = min(max(imp, 0.0), max(tot, 0.0))
        res[f] = (imp, max(tot - imp, 0.0))
    res["joint"] = d.loc["v10_all_hi"].opex_bn - m.opex_bn
    return res


rows = []
INK, GRID = "#333333", "#e6e6e6"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#777777", "text.color": INK, "axes.labelcolor": INK})
fig, axes = plt.subplots(1, len(PANELS), figsize=(3.9 * len(PANELS), 4.3), sharey=True)
for ax, (sc, title) in zip(np.atleast_1d(axes), PANELS):
    for i, y in enumerate(YEARS):
        d = load(sc, y)
        if d is None:
            ax.text(i, 15, "infeasible", rotation=90, ha="center", va="bottom", fontsize=8, color="#999999")
            continue
        r = split(d, y)
        b = 0.0
        for f in ("gas", "oil", "bio"):
            col = FUEL[f][0]
            ab, eu = r[f]
            ax.bar(i, ab, 0.62, bottom=b, color=col, edgecolor="white", lw=.4); b += ab
            ax.bar(i, eu, 0.62, bottom=b, color=col, alpha=0.38, edgecolor="white", lw=.4); b += eu
        ax.plot(i, r["joint"], marker="D", ms=5, color="black", zorder=4)
        ax.text(i, max(b, r["joint"]) + 12, f"{r['joint']:.0f}", ha="center", fontsize=7.5)
        rows.append({"scenario": sc, "year": y, **{f"{f}_abroad": r[f][0] for f in FUEL}, **{f"{f}_europe": r[f][1] for f in FUEL},
                     "joint": r["joint"], "abroad_total": sum(r[f][0] for f in FUEL)})
    ax.set_title(title, fontsize=10, fontweight="bold", loc="left")
    ax.set_xticks(range(len(YEARS))); ax.set_xticklabels(YEARS)
    ax.grid(axis="y", color=GRID, lw=.6); ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
np.atleast_1d(axes)[0].set_ylabel("extra operating cost of a price shock\n(bn EUR/yr, capacities fixed)")
handles = []
for f in FUEL:
    handles += [Patch(color=FUEL[f][0], label=f"{FUEL[f][1]}: paid abroad"), Patch(color=FUEL[f][0], alpha=.38, label=f"{FUEL[f][1]}: paid to European producers")]
handles.append(plt.Line2D([], [], color="black", marker="D", ls="", label="all three together (label)"))
fig.legend(handles=handles, loc="lower center", ncol=4, fontsize=7.8, frameon=False)
fig.tight_layout(rect=(0, 0.14, 1, 1))
name = {"fast": "main_fig6_shocks.png", "slow": "si_shocks_slow.png", "perfuel": "si_shocks_perfuel.png"}[which]
fig.savefig(f"{out}/{name}", dpi=200); plt.close(fig)
t = pd.DataFrame(rows)
t.round(1).to_csv(f"{src}/dispatch_v10/shock_split_{which}.csv", index=False)
print("wrote", f"{out}/{name}")
print(t.set_index(["scenario", "year"]).round(0).to_string())
