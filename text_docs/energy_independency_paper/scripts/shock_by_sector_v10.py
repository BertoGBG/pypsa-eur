"""
Paper v10 (2026-12-07): who bears a fuel price shock, and the electrification share of final energy.

Shock cost by sector. For the joint high shock (gas with hard coal linked, oil, solid biomass; dispatch_price_shock.py,
case v10_all_hi), each sector's first-order cost is the price rise times the fuel it uses, directly or embodied in the
electricity, district heat and hydrogen it buys:
  c_sector = sum_f dp_f * [ direct_f,sector + E_sector * e_f + DH_sector * d_f + H_sector * h_f ]
with e_f = fuel input per MWh of electricity (generation by fuel / efficiency / total generation), d_f the same for heat
from CHP, h_f = gas per MWh of hydrogen (SMR share x gas per H2). Efficiencies of the fuel input (assumed): power from
gas 0.55, coal 0.40, solid biomass 0.35; heat from CHP 0.80. The sector costs are then scaled to the extra operating cost
of the joint shock in the model (the scaling factor is printed: close to 1 means the first-order split is consistent).
Groups: industry = steel, other industrial processes, industrial process heat above 100 C; buildings and agriculture =
heat for buildings (incl. industry below 100 C), buildings, services and agriculture; transport = land, shipping, aviation.
Electrification share = electricity / all energy delivered to the eight end-use sectors (incl. district heat, hydrogen).
Inputs: data/v10/final_demand_v10_all.csv, data/dispatch_v10/<run>_<year>.csv.
Outputs: data/v10/shock_by_sector_v10.csv, data/v10/electrification_share_v10.csv, figures/draft/si_shock_by_sector.png.
Usage: python3 shock_by_sector_v10.py data_dir out_dir
"""
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

src, out = sys.argv[1], sys.argv[2]
RUNS = [("ui_slow", "Unlimited imports, slow policies"), ("early_fast", "Independent by 2036, fast policies"),
        ("ind2045_slow", "Independent by 2045, slow policies")]
YEARS = [2030, 2035, 2040, 2045, 2050]
GROUP = {"Steel": "industry", "Other industrial processes": "industry", "Industrial process heat": "industry",
         "Heat for buildings": "buildings and agriculture", "Buildings, services and agriculture": "buildings and agriculture",
         "Land transport": "transport", "Shipping": "transport", "Aviation": "transport"}
ETA = {"fossil gas": 0.55, "coal": 0.40, "solid biomass": 0.35}
ETA_CHP = 0.80
FUEL = {"fossil gas": "gas", "coal": "coal", "fossil oil": "oil", "solid biomass": "bio"}
fd = pd.read_csv(f"{src}/v10/final_demand_v10_all.csv")


def dprices(run, y):
    d = pd.read_csv(f"{src}/dispatch_v10/{run}_{y}.csv")
    d = d[d.condition == "optimal"].drop_duplicates("case", keep="last").set_index("case")
    m, a = d.loc["model"], d.loc["v10_all_hi"]
    dp = {"gas": a.price_gas - m.price_gas, "coal": a.price_coal - m.price_coal,
          "oil": a["price_oil primary"] - m["price_oil primary"],
          "bio": a["price_solid biomass import"] - m["price_solid biomass import"]}
    return dp, a.opex_bn - m.opex_bn


rows, el_rows = [], []
for run, _ in RUNS:
    for y in YEARS:
        q = fd[(fd.run == run) & (fd.year == y)]
        g = lambda sec, inp: q[(q.sector == sec) & (q.input == inp)].TWh.sum()
        gen = g("_electricity", "total")
        e = {f: g("_electricity", f) / ETA[f] / gen if gen > 0 else 0.0 for f in ETA}
        chp_heat = q[(q.input == "heat from CHP")].TWh.sum()
        d = {f: g("_chp_heat", f) / ETA_CHP / chp_heat if chp_heat > 0 else 0.0 for f in ("fossil gas", "solid biomass")}
        h_gas = g("_hydrogen", "SMR share") * g("_hydrogen", "gas per H2 of SMR")
        sec = q[q.sector.isin(GROUP)]
        fe_tot = sec.TWh.sum(); el_tot = sec[sec.input == "electricity"].TWh.sum()
        el_rows.append({"run": run, "year": y, "final_energy_TWh": fe_tot, "electricity_TWh": el_tot, "electrification_share": el_tot / fe_tot})
        if not os.path.exists(f"{src}/dispatch_v10/{run}_{y}.csv"):
            continue
        dp, dopex = dprices(run, y)
        cost = {}
        for s_ in GROUP:
            fuel = {f: g(s_, f) for f in FUEL}
            for f in ETA:
                fuel[f] = fuel.get(f, 0.0) + g(s_, "electricity") * e[f]
            for f in d:
                fuel[f] += g(s_, "heat from CHP") * d[f]
            fuel["fossil gas"] += g(s_, "hydrogen") * h_gas
            cost[s_] = sum(dp[FUEL[f]] * v for f, v in fuel.items()) / 1e3  # bn EUR/yr
        tot = sum(cost.values())
        for s_, c in cost.items():
            rows.append({"run": run, "year": y, "sector": s_, "group": GROUP[s_], "first_order_bn": c,
                         "scaled_bn": c * dopex / tot if tot > 0 else 0.0, "joint_shock_bn": dopex, "scale": dopex / tot if tot > 0 else np.nan})
t = pd.DataFrame(rows)
t.round(2).to_csv(f"{src}/v10/shock_by_sector_v10.csv", index=False)
el = pd.DataFrame(el_rows)
el.round(3).to_csv(f"{src}/v10/electrification_share_v10.csv", index=False)
gsum = t.groupby(["run", "year", "group"]).scaled_bn.sum().unstack()
print("scaling factor (model joint shock / first-order sum):")
print(t.groupby(["run", "year"]).scale.first().unstack().round(2).to_string())
print((gsum.div(gsum.sum(axis=1), axis=0) * 100).round(0).to_string())
print(el.pivot(index="run", columns="year", values="electrification_share").mul(100).round(0).to_string())

INK, GRID = "#333333", "#e6e6e6"
COLG = {"industry": "#7f2704", "buildings and agriculture": "#fdae6b", "transport": "#6b6b6b"}
plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#777777", "text.color": INK, "axes.labelcolor": INK})
fig, axes = plt.subplots(1, len(RUNS), figsize=(12, 4.1), sharey=True)
for ax, (run, title) in zip(axes, RUNS):
    for i, y in enumerate(YEARS):
        if (run, y) not in gsum.index:
            continue
        b = 0.0
        for gname in ("industry", "buildings and agriculture", "transport"):
            v = gsum.loc[(run, y)].get(gname, 0.0)
            ax.bar(i, v, 0.62, bottom=b, color=COLG[gname], edgecolor="white", lw=.5); b += v
        ind = gsum.loc[(run, y)].get("industry", 0.0)
        ax.text(i, b + 8, f"{100 * ind / b:.0f}%", ha="center", fontsize=7.5, color=COLG["industry"], fontweight="bold")
    ax.set_title(title, fontsize=9.5, fontweight="bold", loc="left")
    ax.set_xticks(range(len(YEARS))); ax.set_xticklabels(YEARS)
    ax.grid(axis="y", color=GRID, lw=.6); ax.set_axisbelow(True)
    for s_ in ("top", "right"):
        ax.spines[s_].set_visible(False)
axes[0].set_ylabel("cost of the joint high shock\nby the sector that bears it (bn EUR/yr)")
handles = [plt.Rectangle((0, 0), 1, 1, color=COLG[k], label=k) for k in COLG]
handles.append(plt.Line2D([], [], ls="", marker="$\\%$", color=COLG["industry"], label="label: industry share"))
fig.legend(handles=handles, loc="lower center", ncol=4, fontsize=8.5, frameon=False)
fig.tight_layout(rect=(0, 0.08, 1, 1))
fig.savefig(f"{out}/si_shock_by_sector.png", dpi=200)
print("wrote", f"{out}/si_shock_by_sector.png")
