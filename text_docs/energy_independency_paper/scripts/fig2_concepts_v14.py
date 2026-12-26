"""
v14 Figure 2 concepts (2026-12-26): one figure for the cost of the transition and its sensitivity to a price shock.
Scenarios: current policies without the land-sink correction (baseline), current policies with it, independence by
2036 and by 2045 (least-cost sector path, with the correction); the least-cost reference with unlimited imports as a
grey benchmark.
Unit shock: +1 EUR/MWh on every world-priced fuel (gas, oil, imported solid biomass), first order = volume x price
increase, whole supply (European production valued at the world price). Coal and lignite are not shocked (as in the
solved dispatch cases).
  C1 break-even fan: annual cost against the baseline as a function of the shock size, one panel per year
  C2 where the money goes and what it buys: cost difference by category (top), exposure removed by fuel (bottom)
  C3 trade-off path: cumulative cost against the baseline vs exposure per 10 EUR/MWh, 2025 to 2050
Usage (from text_docs/energy_independency_paper): python3 scripts/fig2_concepts_v14.py <out_dir>
"""
import glob
import os
import sys

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else "figures_v14/fig2_concepts"
os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({"font.family": ["Helvetica", "DejaVu Sans"], "font.size": 9, "axes.titlesize": 9.5,
                     "axes.labelsize": 8.5, "xtick.labelsize": 8, "ytick.labelsize": 8})
INK, INK2, MUTED, GRID = "#1a1a1a", "#52514e", "#8a8984", "#e6e5e1"
BASE = "lulucfoff_ui_current_policies"
SC = [("ui_current_policies", "Current policies + land-sink correction", "#17a2b8", "-"),
      ("early_v12", "Independent by 2036", "#008300", "-"),
      ("ind2045_v12", "Independent by 2045", "#e69f00", "-")]
BENCH = ("ui_v12", "Least-cost, unlimited imports (benchmark)", "#8a8984", "--")
BASE_LAB, BASE_COL = "Current policies (baseline)", "#0e6e7e"
YEARS = [2025, 2030, 2035, 2040, 2045, 2050]
D = "data/v12"
summ = pd.concat([pd.read_csv(f) for f in [f"{D}/summary_v12.csv"] + glob.glob(f"{D}/summary_v12lulucf_*.csv")],
                 ignore_index=True).drop_duplicates(["run", "year"], keep="last").set_index(["run", "year"])
RUNS = [BASE] + [r for r, *_ in SC] + [BENCH[0]]
cost = summ.system_cost_bn.unstack("run")[RUNS]
vol = {f: summ[c].unstack("run")[RUNS] for f, c in (("gas", "gas_TWh"), ("oil", "oil_TWh"), ("biomass", "biomass_import_TWh"))}
expo1 = sum(vol.values()) / 1e3                      # bn EUR per +1 EUR/MWh on all world-priced fuels
dcost = cost.sub(cost[BASE], axis=0)                 # bn EUR/yr against the baseline
cumd = (dcost * 5).cumsum() / 1e3                    # trn EUR, to date


def style(ax, grid="y"):
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(MUTED)
    ax.tick_params(colors=INK2, length=3)
    if grid:
        ax.grid(axis=grid, color=GRID, lw=0.7)
    ax.set_axisbelow(True)


def save(fig, name):
    fig.savefig(os.path.join(OUT, f"{name}.png"), dpi=220, bbox_inches="tight", facecolor="white")
    fig.savefig(os.path.join(OUT, f"{name}.pdf"), bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ------------------------------------------------------------------ C1 break-even fan
yrs = [2030, 2035, 2040, 2045, 2050]
fig, axes = plt.subplots(1, len(yrs), figsize=(12.5, 3.9), sharey=True, facecolor="white")
x = np.linspace(0, 130, 131)
rows = []
for ax, y in zip(axes, yrs):
    ax.axhline(0, color=BASE_COL, lw=1.6)
    for r, lab, c, ls in SC + [BENCH]:
        dy = dcost.at[y, r] - x * (expo1.at[y, BASE] - expo1.at[y, r])
        ax.plot(x, dy, color=c, ls=ls, lw=2.0 if ls == "-" else 1.4, zorder=3)
        slope = expo1.at[y, BASE] - expo1.at[y, r]
        be = dcost.at[y, r] / slope if slope > 0 and dcost.at[y, r] > 0 else np.nan
        rows.append({"year": y, "run": r, "calm bn": dcost.at[y, r], "bn per EUR/MWh removed": slope, "break-even EUR/MWh": be})
        if ls == "-" and 0 < be <= 130:
            ax.plot(be, 0, "o", ms=6, color=c, mec="white", mew=1.0, zorder=4)
            ax.annotate(f"{be:.0f}", (be, 0), xytext=(0, -11 if r != "early_v12" else 7), textcoords="offset points",
                        ha="center", fontsize=7.4, color=c, fontweight="bold")
    for xv, lab in ((29, "Hormuz\n2026"), (126, "2022\n(gas)")):
        ax.axvline(xv, color=MUTED, lw=0.7, ls=":", zorder=1)
        ax.text(xv, 1.0, lab, transform=ax.get_xaxis_transform(), ha="center", va="bottom", fontsize=6.8, color=INK2)
    ax.set_title(str(y), loc="left", color=INK, fontweight="bold", pad=18)
    ax.set_xlim(0, 130)
    ax.set_xticks([0, 50, 100])
    style(ax)
axes[0].set_ylim(-150, 150)
axes[0].set_ylabel("Annual cost against current policies, bn EUR\n(below 0: cheaper)")
fig.supxlabel("Price increase on gas, oil and imported biomass in that year, EUR/MWh", fontsize=8.5, color=INK2, y=0.06)
h = [Line2D([], [], color=BASE_COL, lw=1.6, label=BASE_LAB)] + \
    [Line2D([], [], color=c, ls=ls, lw=2.0 if ls == "-" else 1.4, label=lab) for _, lab, c, ls in SC + [BENCH]]
fig.legend(handles=h, loc="lower center", ncol=5, frameon=False, fontsize=7.8, bbox_to_anchor=(0.5, -0.06))
fig.tight_layout(rect=(0, 0.06, 1, 1))
save(fig, "C1_break_even_fan")
pd.DataFrame(rows).to_csv(os.path.join(OUT, "C1_break_even.csv"), index=False)

# ------------------------------------------------------------------ C2 where the money goes, what it buys
CATS = [("World-priced fuels", "#3d3d3d"), ("Vehicles and chargers", "#2a78d6"), ("Power, storage and grids", "#e8b100"),
        ("Hydrogen and e-fuels", "#c2387e"), ("CO2 capture, storage, removal", "#7b4fb3"), ("Industry, heat, other", "#c4a27c")]


def cat(t):
    if t in ("gas", "oil primary", "coal", "lignite", "solid biomass import"):
        return CATS[0][0]
    if t.startswith("land transport") or t in ("BEV charger", "V2G", "H2 refuelling"):
        return CATS[1][0]
    if t.endswith(" CC") or t.startswith("co2") or t in ("DAC", "CO2 pipeline", "biochar heat", "1G land"):
        return CATS[4][0]
    if t.startswith(("H2 Electrolysis", "H2 Store", "H2 pipeline", "Fischer", "methanolisation", "Sabatier", "Haber",
                     "ammonia", "electrobiofuels", "biomass to liquid", "biomass-to-methanol", "SMR", "grey methanol",
                     "CH4 liquefaction", "shipping", "kerosene", "naphtha", "industry methanol", "methanol", "oil refining",
                     "agriculture machinery", "gas pipeline", "biogas to gas")):
        return CATS[3][0]
    if t in ("Onshore Wind", "Solar", "solar rooftop", "solar-hsat", "nuclear", "uranium", "Run of River", "Reservoir & Dam",
             "Pumped Hydro Storage", "geothermal", "Combined-Cycle Gas", "Open-Cycle Gas", "OCGT methanol", "H2 turbine",
             "H2 Fuel Cell", "Battery Storage", "battery charger", "battery discharger", "AC", "DC",
             "electricity distribution grid", "urban central gas CHP", "urban central solid biomass CHP") \
            or t.startswith(("Offshore", "home battery")):
        return CATS[2][0]
    return CATS[5][0]


cc = summ.filter(like="cost_").drop(columns=["system_cost_bn"], errors="ignore").fillna(0.0)
cc.columns = [c[5:] for c in cc.columns]
bycat = cc.T.groupby(cat).sum().T                    # (run, year) x category
chk = (bycat.sum(axis=1) - summ.system_cost_bn).abs().max()
print(f"C2: categories add up to the system cost within {chk:.2f} bn")
yb = [2030, 2035, 2040, 2045, 2050]
FUELS = [("gas", "Gas", "#e05b09"), ("oil", "Oil", "#4a4a4a"), ("biomass", "Imported solid biomass", "#6b8e23")]
fig, axes = plt.subplots(2, len(SC), figsize=(12.0, 6.6), sharex=True, facecolor="white",
                         gridspec_kw={"height_ratios": [1.45, 1.0], "hspace": 0.12})
for j, (r, lab, c, _) in enumerate(SC):
    ax = axes[0, j]
    pos, neg = np.zeros(len(yb)), np.zeros(len(yb))
    for k, col in CATS:
        v = np.array([bycat.loc[(r, y), k] - bycat.loc[(BASE, y), k] for y in yb])
        b = np.where(v >= 0, pos, neg)
        ax.bar(yb, v, 3.2, bottom=b, color=col, edgecolor="white", lw=0.8, zorder=2)
        pos, neg = pos + np.clip(v, 0, None), neg + np.clip(v, None, 0)
    net = [dcost.at[y, r] for y in yb]
    ax.plot(yb, net, "o", ms=7, color="white", mec=INK, mew=1.4, zorder=4)
    for y, v in zip(yb, net):
        ax.annotate(f"{v:+.0f}", (y, v), xytext=(7, 0), textcoords="offset points", fontsize=7.2, color=INK, va="center")
    ax.axhline(0, color=INK, lw=0.8)
    ax.set_title(f"{lab}\ncumulative {cumd.at[2050, r]:+.2f} trn EUR", loc="left", color=c, fontweight="bold")
    ax.set_ylim(-260, 260)
    style(ax)
    ax2 = axes[1, j]
    bot_neg = np.zeros(len(yb))
    for f, fl, fc in FUELS:
        v = -np.array([(vol[f].at[y, BASE] - vol[f].at[y, r]) * 10 / 1e3 for y in yb])   # negative: exposure removed
        pos_part, neg_part = np.clip(v, 0, None), np.clip(v, None, 0)
        ax2.bar(yb, neg_part, 3.2, bottom=bot_neg, color=fc, edgecolor="white", lw=0.8, zorder=2)
        ax2.bar(yb, pos_part, 3.2, color=fc, edgecolor="white", lw=0.8, zorder=2, alpha=0.55)
        bot_neg = bot_neg + neg_part
    tot = [-(expo1.at[y, BASE] - expo1.at[y, r]) * 10 for y in yb]
    ax2.plot(yb, tot, "o", ms=7, color="white", mec=INK, mew=1.4, zorder=4)
    ax2.axhline(0, color=INK, lw=0.8)
    ax2.set_ylim(-36, 8)
    ax2.set_xticks(yb)
    style(ax2)
axes[0, 0].set_ylabel("Extra annual cost against current\npolicies by category, bn EUR")
axes[1, 0].set_ylabel("Change in the cost of +10 EUR/MWh\non world-priced fuels, bn EUR\n(below 0: less exposed)")
h = [Patch(color=col, label=k) for k, col in CATS] + \
    [Line2D([], [], ls="", marker="o", ms=7, color="white", mec=INK, mew=1.4, label="Net")]
fig.legend(handles=h, loc="upper center", ncol=7, frameon=False, fontsize=7.6, bbox_to_anchor=(0.5, 0.995))
h2 = [Patch(color=fc, label=fl) for _, fl, fc in FUELS]
fig.legend(handles=h2, loc="lower center", ncol=3, frameon=False, fontsize=7.6, bbox_to_anchor=(0.5, -0.02))
fig.text(0.5, 0.955, f"Baseline: {BASE_LAB.lower()}, without the land-sink correction", ha="center", fontsize=7.6, color=INK2)
fig.subplots_adjust(top=0.86, bottom=0.08, wspace=0.16)
save(fig, "C2_money_and_exposure")
out = bycat.loc[[(r, y) for r in RUNS for y in YEARS]].round(1)
out.to_csv(os.path.join(OUT, "C2_cost_by_category.csv"))

# ------------------------------------------------------------------ C3 trade-off path
fig, ax = plt.subplots(figsize=(7.6, 5.4), facecolor="white")
allr = [(BASE, BASE_LAB, BASE_COL, "-")] + SC + [BENCH]
for r, lab, c, ls in allr:
    xs, ys = cumd[r].values, (expo1[r] * 10).values
    ax.plot(xs, ys, color=c, ls=ls, lw=2.0 if ls == "-" else 1.4, zorder=3)
    ax.plot(xs, ys, "o", ms=6, color=c, mec="white", mew=1.0, zorder=4)
    for y, xv, yv in zip(YEARS, xs, ys):
        if y in (2035, 2045, 2050) or (r == "early_v12" and y == 2040):
            ax.annotate(str(y), (xv, yv), xytext=(6, 2), textcoords="offset points", fontsize=7.2, color=c)
    ax.annotate(lab, (xs[-1], ys[-1]), xytext=(8, -10 if r in (BENCH[0], "ind2045_v12") else 4), textcoords="offset points",
                fontsize=7.6, color=c, fontweight="bold")
ax.annotate("2025: all start here", (0, expo1.at[2025, BASE] * 10), xytext=(10, 6), textcoords="offset points",
            fontsize=7.4, color=INK2)
ax.axvline(0, color=MUTED, lw=0.7, zorder=1)
ax.set_xlabel("Cumulative cost against current policies since 2025, trn EUR (right: spent more)")
ax.set_ylabel("Cost of +10 EUR/MWh on gas, oil and imported biomass\nin that year, bn EUR (exposure)")
ax.set_xlim(-0.8, 1.6)
ax.set_ylim(0, None)
style(ax, grid="both")
fig.tight_layout()
save(fig, "C3_trade_off_path")
print(pd.DataFrame(rows).round(1).to_string(index=False))
print((expo1 * 10).round(1).to_string())
print(cumd.round(2).to_string())
