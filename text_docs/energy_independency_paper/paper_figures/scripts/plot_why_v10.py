"""
Fig. 3 of paper v10 (2026-12-08): why the electrification of land transport decides the earliest year of independence.
(a) Synthetic and biogenic liquids needed in the horizon in which imports end, by policy set: the exogenous demand for
    liquid hydrocarbons (aviation, land transport at the policy's electric share, chemical feedstock, agriculture; from
    ui_fast / ui_slow) minus the fossil oil available (European secure production of oil in the v10 configs and, in 2035,
    the remaining import allowance used as oil). Dots: produced by the feasible run; dashed: the most that any feasible run
    produced in any horizon.
(b) Liquid hydrocarbons by origin in the three main cases (supply into the "oil" bus of the solved networks): fossil oil
    (imported part hatched), electrobiofuels, crop-based biofuels, Fischer-Tropsch, biomass to liquid.
(c) Biomass used against the European potential: European solid biomass (sustainable and unsustainable), imported solid
    biomass (hatched) and crop-based biofuels; black marks: European potential of solid biomass plus crop-based biofuels.
(d) New electrolysis per planning horizon (GW of electricity input, by build year in the 2050 networks; lifetime 18 years)
    against the hydrogen ramp of each policy set (125 / 62.5 GW of electricity input, i.e. 100 / 50 GW of H2 output).
Inputs: data/v10/final_demand_v10_all.csv, summary_v10.csv, causes_v10.csv and causes_v10_2030.csv
(analyse_causes_v10.py), data/biomass_potentials_v10/summary_TWh.csv.
Usage: python3 plot_why_v10.py data_dir out_dir
"""
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

src, out = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from paper_style import CARRIER_COLORS as CC  # noqa: E402

INK, GRID = "#333333", "#e6e6e6"
COL = {"fast": "#b07aa1", "slow": "#e8a33d"}
CASES = [("ui_slow", "Unlimited imports,\nslow policies", "slow"), ("early_fast", "Independent by 2036,\nfast policies", "fast"),
         ("ind2045_slow", "Independent by 2045,\nslow policies", "slow")]
CASE_COL = {"ui_slow": "#59a14f", "early_fast": COL["fast"], "ind2045_slow": COL["slow"]}
Y = [2030, 2035, 2040, 2045, 2050]
INFEAS = {"early_slow": 2035, "ind2040_slow": 2040}
plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#777777", "text.color": INK, "axes.labelcolor": INK})

fd = pd.read_csv(f"{src}/v10/final_demand_v10_all.csv")
summ = pd.read_csv(f"{src}/v10/summary_v10.csv").set_index(["run", "year"])
cz = pd.concat([pd.read_csv(f"{src}/v10/{f}") for f in ("causes_v10.csv", "causes_v10_2030.csv")])
bal = cz[cz.kind == "balance"].groupby(["run", "year", "bus", "carrier"]).value.sum()
cap = cz[(cz.kind == "capacity") & (cz.year == 2050)]
pot = pd.read_csv(f"{src}/biomass_potentials_v10/summary_TWh.csv", index_col=0)
CROP_POT = float(pot.loc[2030, "unsustainable bioliquids"])

# import share of oil (as Fig. 4, Fig. 3 rows): use above the European secure production (v10 configs)
OIL_SECURE_MT = {2025: 326.2, 2030: 258.1, 2035: 171.5, 2040: 133.6, 2045: 104.8, 2050: 79.2}
EPS_OIL = 0.2571


def b(run, y, bus, car):
    return float(bal.get((run, y, bus, car), 0.0))


fig = plt.figure(figsize=(15.5, 9.4))
gs = fig.add_gridspec(2, 4, width_ratios=[1.25, 1, 1, 1], hspace=0.62, wspace=0.28)

# ---- (a) liquids needed
ax = fig.add_subplot(gs[0, 0])
LIQ = ["fossil oil", "non-fossil liquids", "non-fossil oil"]
EXO = ["Aviation", "Land transport", "Other industrial processes", "Buildings, services and agriculture"]
ALLOW_MT = {2035: 171.6, 2040: 0.0, 2045: 0.0}
dem = lambda run, h: fd[(fd.run == run) & (fd.year == h) & fd.input.isin(LIQ) & fd.sector.isin(EXO)].TWh.sum()
made = lambda run, h: fd[(fd.run == run) & (fd.year == h) & (fd.input == "non-fossil liquids")].TWh.sum()
feas = [r for r in fd.run.unique() if r not in INFEAS]
ceiling = max(made(r, h) for r in feas for h in Y)
TGT = [("2036", 2035, "early"), ("2040", 2040, "ind2040"), ("2045", 2045, "ind2045")]
rows = []
for gi, (g, h, stem) in enumerate(TGT):
    oil = (OIL_SECURE_MT[h] + ALLOW_MT[h]) / EPS_OIL
    for k, pol in enumerate(("fast", "slow")):
        need = dem(f"ui_{pol}", h) - oil
        r = f"{stem}_{pol}"; ok = r not in INFEAS
        xi = gi + (k - 0.5) * 0.36
        ax.bar(xi, need, 0.33, color=COL[pol] if ok else "white", edgecolor=COL[pol], lw=1.6, hatch=None if ok else "xx")
        if ok:
            ax.plot(xi, made(r, h), marker="o", color="black", ms=4.5, zorder=5)
            ax.text(xi, 30, f"{need:.0f}", ha="center", va="bottom", fontsize=7.5, color="white", fontweight="bold")
        else:
            ax.text(xi, need + 20, f"{need:.0f}", ha="center", va="bottom", fontsize=7.5, color="#9a6a10", fontweight="bold")
        rows.append({"independence": g, "horizon": h, "policy": pol, "needed_TWh": need, "feasible": ok,
                     "produced_TWh": made(r, h) if ok else np.nan})
ax.axhline(ceiling, color="#555555", ls="--", lw=1)
ax.set_xticks(range(3)); ax.set_xticklabels([f"by {g}\n({h})" for g, h, _ in TGT])
ax.set_xlabel("independence (horizon in which imports end)")
ax.set_ylabel("synthetic and biogenic liquids needed (TWh/yr)")
ax.set_ylim(0, 1800)
ax.set_title("(a) Liquid fuels needed", fontsize=10, loc="left", fontweight="bold")
ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=COL["fast"], label="fast policy set"),
                   plt.Rectangle((0, 0), 1, 1, color=COL["slow"], label="slow policy set"),
                   plt.Rectangle((0, 0), 1, 1, facecolor="white", edgecolor="#777777", hatch="xx", label="infeasible"),
                   plt.Line2D([], [], ls="", marker="o", color="black", ms=4.5, label="produced by the run"),
                   plt.Line2D([], [], ls="--", color="#555555", lw=1, label=f"most produced by any feasible run ({ceiling:.0f})")],
          frameon=False, fontsize=7.5, loc="upper center", bbox_to_anchor=(0.5, -0.24), ncol=2)
pd.DataFrame(rows).round(0).to_csv(f"{src}/v10/liquids_needed_v10.csv", index=False)

# ---- (b) liquid fuels by origin, (c) biomass against potential
# official PyPSA-Eur tech_colors (config/plotting.default.yaml), 2026-12-08
TC = {"oil": "#c9c9c9", "electrobiofuels": "#ff0000", "Fischer-Tropsch": "#25c49a", "biofuels": "#32CD32",
      "solid biomass": "#baa741", "solid biomass import": "#d5ca8d"}
ROUTES = [("fossil oil", ["oil refining"], TC["oil"]), ("electrobiofuels (biomass + H$_2$)", ["electrobiofuels"], TC["electrobiofuels"]),
          ("biofuels (crop-based, biomass to liquid)", ["unsustainable bioliquids", "biomass to liquid"], TC["biofuels"]),
          ("Fischer-Tropsch (CO$_2$ + H$_2$)", ["Fischer-Tropsch"], TC["Fischer-Tropsch"])]
BIO = [("European solid biomass", ["solid biomass", "unsustainable solid biomass"], TC["solid biomass"], None),
       ("crop-based biofuels (European)", None, TC["biofuels"], None),
       ("imported solid biomass", ["solid biomass import"], TC["solid biomass import"], "////")]
axb, axc = [], []
for i, (run, lab, pol) in enumerate(CASES):
    bx = fig.add_subplot(gs[0, i + 1], sharey=axb[0] if axb else None); axb.append(bx)
    cx = fig.add_subplot(gs[1, i + 1], sharey=axc[0] if axc else None); axc.append(cx)
    bot = np.zeros(len(Y))
    for rl, cars, col in ROUTES:
        v = np.array([sum(b(run, y, "oil", c) for c in cars) for y in Y])
        if cars == ["oil refining"]:
            share = np.array([max(0.0, summ.loc[(run, y), "oil_TWh"] - OIL_SECURE_MT[y] / EPS_OIL) / summ.loc[(run, y), "oil_TWh"]
                              if summ.loc[(run, y), "oil_TWh"] > 0 else 0.0 for y in Y])
            im = v * share
            bx.bar(Y, v - im, 3.6, bottom=bot, color=col, edgecolor="white", lw=.3); bot += v - im
            bx.bar(Y, im, 3.6, bottom=bot, color=col, edgecolor="black", lw=.3, hatch="////", alpha=.85); bot += im
        else:
            bx.bar(Y, v, 3.6, bottom=bot, color=col, edgecolor="white", lw=.3); bot += v
    bx.set_title(lab, fontsize=9.5, fontweight="bold", loc="left")
    bot = np.zeros(len(Y))
    for bl, cars, col, hatch in BIO:
        v = np.array([b(run, y, "oil", "unsustainable bioliquids") if cars is None else sum(b(run, y, "solid biomass", c) for c in cars)
                      for y in Y])
        cx.bar(Y, v, 3.6, bottom=bot, color=col, edgecolor="black" if hatch else "white", lw=.3, hatch=hatch,
               alpha=.85 if hatch else 1); bot += v
    # two potentials: European solid biomass alone, and with the crop-based biofuels on top
    cx.plot(Y, [float(pot.loc[y, "solid total"]) for y in Y], ls="", marker="_", ms=16, mew=2.4, color="black")
    cx.plot(Y, [float(pot.loc[y, "solid total"]) + CROP_POT for y in Y], ls="", marker="_", ms=16, mew=1.6, color="#888888")
    for a_ in (bx, cx):
        a_.set_xticks(Y); a_.set_xticklabels([str(y) for y in Y], fontsize=8)
        a_.grid(axis="y", color=GRID, lw=.6); a_.set_axisbelow(True)
        for s_ in ("top", "right"):
            a_.spines[s_].set_visible(False)
        if i > 0:
            plt.setp(a_.get_yticklabels(), visible=False)
axb[0].set_ylabel("liquid hydrocarbons by origin (TWh/yr)")
axc[0].set_ylabel("biomass used (TWh/yr)")
fig.text(0.355, 0.955, "(b) Where the liquid fuels come from", fontsize=10, fontweight="bold", ha="left")
fig.text(0.355, 0.455, "(c) Biomass used against the European potential", fontsize=10, fontweight="bold", ha="left")
axb[-1].legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c, label=l) for l, _, c in ROUTES] +
               [plt.Rectangle((0, 0), 1, 1, facecolor="white", edgecolor="black", hatch="////", label="imported")],
               frameon=False, fontsize=7.5, loc="upper left", bbox_to_anchor=(1.02, 1.0))
axc[-1].legend(handles=[plt.Rectangle((0, 0), 1, 1, facecolor=c, hatch=h, edgecolor="black" if h else c, label=l) for l, _, c, h in BIO] +
               [plt.Line2D([], [], ls="", marker="_", ms=12, mew=2.2, color="black", label="potential of European solid biomass"),
                plt.Line2D([], [], ls="", marker="_", ms=12, mew=1.6, color="#888888", label="... plus crop-based biofuels")],
               frameon=False, fontsize=7.5, loc="upper left", bbox_to_anchor=(1.02, 1.0))

# ---- (d) new electrolysis per horizon against the ramp
dx = fig.add_subplot(gs[1, 0])
ely = cap[cap.carrier == "H2 Electrolysis"].groupby(["run", "comp"]).value.sum() / 1e3  # GW, comp = build year
YB = [2035, 2040, 2045, 2050]
w = 0.26
for k, (run, lab, pol) in enumerate(CASES):
    v = [float(ely.get((run, str(y)), 0.0)) for y in YB]
    dx.bar(np.arange(len(YB)) + (k - 1) * w, v, w * 0.92, color=CASE_COL[run], edgecolor="white",
           label=lab.replace("\n", " "))
for pol, ramp in (("fast", 125.0), ("slow", 62.5)):
    dx.axhline(ramp, color=COL[pol], ls="--", lw=1.3)
    dx.text(3.45, ramp + 2, f"hydrogen ramp, {pol} policies", fontsize=7, color=COL[pol], va="bottom", ha="right")
dx.set_xticks(range(len(YB))); dx.set_xticklabels([str(y) for y in YB])
dx.set_ylabel("new electrolysis in the horizon\n(GW of electricity input)")
dx.set_ylim(0, 195)
dx.set_title("(d) Electrolysis built per horizon", fontsize=10, loc="left", fontweight="bold")
dx.legend(frameon=False, fontsize=7.5, loc="upper left")
for a_ in (ax, dx):
    a_.grid(axis="y", color=GRID, lw=.6); a_.set_axisbelow(True)
    for s_ in ("top", "right"):
        a_.spines[s_].set_visible(False)
fig.savefig(f"{out}/main_fig3_why.png", dpi=200, bbox_inches="tight")
print("wrote", f"{out}/main_fig3_why.png")
print(pd.DataFrame(rows).round(0).to_string())
print("electrolysis by build year (GW):", {r: [round(float(ely.get((r, str(y)), 0.0)), 1) for y in YB] for r, _, _ in CASES})
