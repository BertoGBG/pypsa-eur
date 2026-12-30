"""
Concept figures (2026-12-29): the policies that independence would need, against the exogenous settings of current
policies, for independence by 2036 and 2045 (proposals for one figure; not yet in the paper).

Levers with a current-policy setting (Note S5, tab:cp): zero-emission share of new vehicles (CO2 standards), early
scrapping (none allowed), electrolytic share of industrial hydrogen (RED III), non-fossil share of aviation fuel
(ReFuelEU) and of ship fuel (FuelEU). Current policy: the mandated share, a direct demand of the sector. Independence
(2026-12-29, uniform attribution): the fuels are pooled, so every user of a pool gets the pool's share, the same for
all sectors and never above 100 %: hydrogen = electrolytic share of the hydrogen supply, electrolysis / (electrolysis +
SMR) from the final_demand_v14 rows "_supply|Hydrogen|electricity" and "...|gas" (not the "_hydrogen" SMR share, whose
total includes hydrogen pipeline flows); aviation = non-fossil share of the oil pool; ships = their oil, gas and methanol at the
non-fossil share of each pool (oil and gas split in final_demand_v14 by the share of the bus supply; methanol from
data/v14/pool_shares_v14.csv, scripts/pool_shares_v14.py; until it exists methanol counts as non-fossil and the cells
where it matters are marked provisional); electricity for LNG liquefaction is not ship fuel.
Levers without a setting (electrolysis, hydrogen in steel, direct air capture) are compared with the outcome of current
policies with the land-sink correction (ui_current_policies).

A: policy scorecard (heat table), B: gap ladder (2030, 2035, 2040), C: policy timetable (milestones on one time axis).
Usage (from text_docs/energy_independency_paper): python3 paper_figures/proposals/policy_profile_concepts_v14.py <out_dir>
"""
import os
import sys

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import FancyArrowPatch, Patch, Rectangle  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else "paper_figures/proposals"
os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({"font.family": ["Helvetica", "DejaVu Sans"], "font.size": 8.5, "axes.titlesize": 9.5})
INK, INK2, MUTED, GRID = "#1a1a1a", "#52514e", "#8a8984", "#e6e5e1"
C36, C45, CCP = "#008300", "#e69f00", "#5f6b73"
Y = [2030, 2035, 2040, 2045, 2050]
D = "data/v14"

# ---------------------------------------------------------------- data
m = pd.read_csv(f"{D}/policy_mandates_v14.csv").set_index(["run", "year"])
lte = pd.read_csv(f"{D}/lte_results_v14.csv").set_index(["run", "year"])
summ = pd.read_csv(f"{D}/summary_v14.csv").set_index(["run", "year"])
fd = pd.read_csv(f"{D}/final_demand_v14.csv")
RUNS = {"CP": "ui_current_policies", "I36": "early_v12", "I45": "ind2045_v12"}


FDS = fd.groupby(["run", "year", "sector", "input"]).TWh.sum()
POOL = pd.read_csv(f"{D}/pool_shares_v14.csv").set_index(["run", "year"]) if os.path.exists(f"{D}/pool_shares_v14.csv") else None


def tw(r, y, sec, inp):
    return float(FDS.get((r, y, sec, inp), 0.0))


def lever(r, y):
    l = lte.loc[(r, y)]
    new = l["new vehicles (share of fleet)"]
    av_n, av_f = tw(r, y, "Aviation", "non-fossil liquids"), tw(r, y, "Aviation", "fossil oil")
    nfl, fo = tw(r, y, "Shipping", "non-fossil liquids"), tw(r, y, "Shipping", "fossil oil")
    bm, fg = tw(r, y, "Shipping", "biomethane and synthetic methane"), tw(r, y, "Shipping", "fossil gas")
    me = tw(r, y, "Shipping", "methanol")
    el, smr = tw(r, y, "_supply|Hydrogen|electricity", "H2 Electrolysis"), tw(r, y, "_supply|Hydrogen|gas", "SMR")
    r_me = float(POOL.loc[(r, y), "nonfossil_methanol"]) if POOL is not None else 1.0
    ship = nfl + fo + bm + fg + me                                   # ship fuel, without electricity for liquefaction
    return {"zev": 100 * (1 - l["ICE new"] / new) if new > 1e-9 else np.nan,
            "scrap": 0.0 if pd.isna(l["retired early"]) else 100 * l["retired early"],
            "h2": 100 * el / (el + smr) if el + smr > 0 else np.nan,
            "av": 100 * av_n / (av_n + av_f) if av_n + av_f > 0 else np.nan,
            "sh": 100 * (nfl + bm + r_me * me) / ship if ship > 0 else np.nan,
            "sh_prov": POOL is None and me > 0.02 * ship}


def law(y):
    x = m.loc[("ui_current_policies", y)]
    zev = {2030: 42, 2035: 82, 2040: 100, 2045: 100, 2050: 100}[y]
    return {"zev": zev, "scrap": 0.0, "h2": 100 * x.q, "av": 100 * x.s_av, "sh": 100 * x.s_sh}


ely = {}
for k, r in RUNS.items():
    c = pd.read_csv(f"{D}/capacities_{r}.csv")
    ely[k] = c[(c.iloc[:, 0] == "Link") & (c.iloc[:, 1] == "H2 Electrolysis")].iloc[0, 2:].astype(float) / 1e3
st_h2 = fd[(fd.sector == "Steel") & (fd.input == "hydrogen")].groupby(["run", "year"]).TWh.sum()


def other(k, y):
    r = RUNS[k]
    return {"ely": ely[k][str(y)], "steel_h2": st_h2.get((r, y), 0.0), "dac": summ.loc[(r, y), "dac_Mt"]}


V = {k: {y: lever(r, y) | other(k, y) for y in Y} for k, r in RUNS.items()}
LAW = {y: law(y) for y in Y}
# Ships in the unit of FuelEU Maritime (2026-12-30): cut of the well-to-wake GHG intensity against 91.16 gCO2e/MJ,
# 6/14.5/31/62/80 % in 2030-2050 (Regulation (EU) 2023/1805; it prescribes no fuel share). Independence: non-fossil share
# x (91.16 - 18)/91.16, non-fossil fuel at 18 gCO2e/MJ as in Note S5 (whose minimum share s_sh is the same cut divided by it).
I_REF, I_G = 91.16, 18.0
FUELEU_CUT = {2030: 6.0, 2035: 14.5, 2040: 31.0, 2045: 62.0, 2050: 80.0}
for y in Y:
    LAW[y]["sh"] = FUELEU_CUT[y]
    for k in V:
        V[k][y]["sh"] *= (I_REF - I_G) / I_REF
# sanity: current policies meet each binding setting exactly
assert abs(V["CP"][2030]["zev"] - 42) < 0.5 and abs(V["CP"][2035]["zev"] - 82) < 0.5
assert all(0 <= V[k][y][x] <= 100.0001 for k in V for y in Y for x in ("h2", "av", "sh"))   # uniform shares stay within 0-100 %

LEGIS = [("zev", "Zero-emission share\nof new vehicles", "CO2 standards", "%"),
         ("scrap", "Early scrapping\n(share of the fleet)", "none allowed", "%"),
         ("h2", "Electrolytic share of\nindustrial hydrogen", "RED III", "%"),
         ("av", "Non-fossil share of\naviation fuel", "ReFuelEU Aviation", "%"),
         ("sh", "GHG-intensity cut\nof ship fuel", "FuelEU Maritime", "%")]
OTHER = [("ely", "Electrolysis", "GW"), ("steel_h2", "Hydrogen in steel", "TWh"), ("dac", "Direct air capture", "Mt")]

# ---------------------------------------------------------------- A: policy scorecard
BINS = [(0, 0.5, "#2c6aa0", "far below"), (0.5, 0.9, "#a9c9e4", "below"), (0.9, 1.1, "#ebe9e4", "about the same"),
        (1.1, 2.0, "#f3ad8a", "above"), (2.0, np.inf, "#c4472d", "far above")]


def bin_colour(ratio):
    for lo, hi, c, _ in BINS:
        if lo <= ratio < hi:
            return c
    return BINS[-1][2]


def fmt(v):
    return f"{v:,.0f}" if abs(v) >= 9.5 or v == 0 else f"{v:.1f}".rstrip("0").rstrip(".")


fig, ax = plt.subplots(figsize=(11.2, 5.3), facecolor="white")
rows = [(k, lab, src, u, "law") for k, lab, src, u in LEGIS] + [(k, lab, "", u, "outcome") for k, lab, u in OTHER]
nr, cw, gap = len(rows), 1.0, 0.55
blocks = [("CP", "Current policy\n(setting; grey italic: outcome)"), ("I36", "Independent by 2036"), ("I45", "Independent by 2045")]
x0s = [0, 5 * cw + gap, 10 * cw + 2 * gap]
for (bk, btitle), x0 in zip(blocks, x0s):
    ax.text(x0 + 2.5 * cw, -1.25, btitle, ha="center", va="bottom", fontsize=9.5, color=INK, fontweight="bold")
    for j, y in enumerate(Y):
        ax.text(x0 + j * cw + 0.5, -0.25, str(y), ha="center", va="bottom", fontsize=8, color=INK2)
    for i, (k, lab, src, u, kind) in enumerate(rows):
        yy = i + (0.45 if kind == "outcome" else 0)
        for j, y in enumerate(Y):
            ref = LAW[y][k] if kind == "law" else V["CP"][y][k]
            if bk == "CP":
                face, txt, style = "#f6f5f2", ("none" if k == "scrap" else f"{round(ref, 1):g}" if kind == "law" else fmt(ref)), ("italic" if kind == "outcome" else "normal")
                tcol = MUTED if kind == "outcome" else INK
            else:
                v = V[bk][y][k]
                surplus = k in ("av", "sh") and v > 100.5    # pooled fuels: non-fossil supply above the sector's whole demand
                if k in ("av", "sh"):
                    v = min(v, 100.0)
                if max(abs(v), abs(ref)) < 1.0:          # both below one unit (%, GW, TWh, Mt): about the same
                    ratio = 1.0
                else:
                    ratio = np.inf if ref <= 0 else v / ref
                face, txt, style, tcol = bin_colour(ratio), fmt(v) + ("*" if k == "sh" and V[bk][y].get("sh_prov") else ""), "normal", INK
                if face in ("#2c6aa0", "#c4472d"):
                    tcol = "white"
            ax.add_patch(Rectangle((x0 + j * cw + 0.04, yy + 0.04), cw - 0.08, 0.92, facecolor=face, edgecolor="white", lw=0))
            ax.text(x0 + j * cw + 0.5, yy + 0.52, txt, ha="center", va="center", fontsize=8.2, color=tcol, style=style)
for i, (k, lab, src, u, kind) in enumerate(rows):
    yy = i + (0.45 if kind == "outcome" else 0)
    ax.text(-0.15, yy + 0.38, lab.replace("\n", " ") if kind == "outcome" else lab, ha="right", va="center", fontsize=8.2, color=INK)
    ax.text(-0.15, yy + 0.86, f"{src} · {u}" if src else u, ha="right", va="center", fontsize=6.8, color=MUTED)
ax.plot([-4.3, x0s[-1] + 5 * cw], [5.22, 5.22], color=MUTED, lw=0.6)
ax.text(-4.3, 5.36, "Not legislated: compared with the outcome of current policies", ha="left", va="top", fontsize=7.4, color=MUTED, style="italic")
ax.set_xlim(-4.4, x0s[-1] + 5 * cw + 0.1)
ax.set_ylim(nr + 0.6, -1.6)
ax.axis("off")
ax.legend(handles=[Patch(facecolor=c, label=l) for *_, c, l in BINS], loc="lower center", bbox_to_anchor=(0.6, -0.1), ncol=5,
          frameon=False, fontsize=7.8, title="Independence compared with current policy (far below: < ½×; about the same: ±10 %; far above: > 2× or a new requirement)",
          title_fontsize=7.8)
fig.text(0.01, 0.008, "Hydrogen and aviation: current policy = the mandated share, a direct demand of the sector; independence = the non-fossil (electrolytic) share of the pooled fuel,\n"
         "the same for every user of the pool. Ships: FuelEU cuts the GHG intensity (no fuel share); independence = non-fossil share of the ship fuel x 0.8 (non-fossil fuel at 18 gCO2e/MJ)."
         + ("  *: provisional, methanol counted as non-fossil." if POOL is None else ""), fontsize=7.2, color=INK2, ha="left", va="bottom", linespacing=1.4)
fig.subplots_adjust(left=0.01, right=0.99, top=0.97, bottom=0.15)
fig.savefig(f"{OUT}/concept_A_scorecard.png", dpi=200, facecolor="white")
plt.close(fig)

# ---------------------------------------------------------------- B: gap ladder (2030, 2035, 2040)
fig, axes = plt.subplots(1, 3, figsize=(11.2, 4.0), facecolor="white", sharey=True, gridspec_kw={"wspace": 0.08})
for ax, y in zip(axes, (2030, 2035, 2040)):
    for i, (k, lab, src, u) in enumerate(LEGIS):
        L = LAW[y][k]
        ax.plot([0, 100], [i, i], color=GRID, lw=6, solid_capstyle="round", zorder=1)
        ax.plot([L, L], [i - 0.32, i + 0.32], color=INK, lw=2.2, zorder=4)
        for key, col, dy in (("I36", C36, -0.17), ("I45", C45, 0.17)):
            v = V[key][y][k]
            vp = min(v, 100)
            if abs(vp - L) > 1.0:
                ax.add_patch(FancyArrowPatch((L, i + dy), (vp, i + dy), arrowstyle="-|>", mutation_scale=8, color=col, lw=1.3, zorder=3,
                                             shrinkA=0, shrinkB=3))
            ax.plot(vp, i + dy, "o", ms=6.5, color=col, mec="white", mew=0.9, zorder=5)
            if v > 100:
                ax.text(101.5, i + dy, f"{v:.0f}%", va="center", ha="left", fontsize=7, color=INK2)
    ax.set_xlim(-3, 118)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xticklabels(["0", "25", "50", "75", "100%"])
    ax.set_title(str(y), loc="left", color=INK, fontweight="bold")
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(MUTED)
    ax.tick_params(colors=INK2, length=2, left=False)
axes[0].set_yticks(range(len(LEGIS)))
axes[0].set_yticklabels([f"{lab}\n" for k, lab, src, u in LEGIS], fontsize=8)
axes[0].set_ylim(len(LEGIS) - 0.4, -0.6)
for t, (k, lab, src, u) in zip(axes[0].get_yticklabels(), LEGIS):
    t.set_color(INK)
fig.legend(handles=[Line2D([], [], color=INK, lw=2.2, label="current policy (setting)"),
                    Line2D([], [], ls="", marker="o", color=C36, mec="white", ms=7, label="independent by 2036"),
                    Line2D([], [], ls="", marker="o", color=C45, mec="white", ms=7, label="independent by 2045")],
           loc="lower center", ncol=3, frameon=False, fontsize=8)
fig.subplots_adjust(left=0.13, right=0.99, top=0.92, bottom=0.16)
fig.savefig(f"{OUT}/concept_B_gap_ladder.png", dpi=200, facecolor="white")
plt.close(fig)


# ---------------------------------------------------------------- C: policy timetable
def reach(series, level):
    """First year (linear between horizons) at which the series reaches the level; None if not by 2050."""
    ys = [2030, 2035, 2040, 2045, 2050]
    vals = [series[y] for y in ys]
    tol = 0.5                                    # percentage points
    if vals[0] >= level - tol:
        return 2030.0
    for (y0, v0), (y1, v1) in zip(zip(ys, vals), zip(ys[1:], vals[1:])):
        if v1 >= level - tol > v0:
            return y0 + (level - v0) / (v1 - v0) * (y1 - y0)
    return None


MILE = [("zev", "Zero-emission new vehicles", [(82, 2035), (100, 2040)]),
        ("h2", "Electrolytic industrial hydrogen", [(42, 2030), (60, 2035)]),
        ("av", "Non-fossil aviation fuel", [(20, 2035), (34, 2040), (42, 2045), (70, 2050)]),
        ("sh", "Ship fuel: GHG-intensity cut", [(14.5, 2035), (31, 2040), (62, 2045), (80, 2050)])]
fig, ax = plt.subplots(figsize=(11.2, 5.0), facecolor="white")
yy, ticks, labels = 0.0, [], []
for k, lab, miles in MILE:
    top = yy
    for level, ylaw in miles:
        ax.plot([2028.6, 2051.5], [yy, yy], color=GRID, lw=0.6, zorder=0)
        ax.plot(ylaw, yy, "D", ms=6.5, color=INK, mec="white", mew=0.8, zorder=5)
        ax.text(2028.4, yy, f"{level:.0f}%", ha="right", va="center", fontsize=7.6, color=INK2)
        for key, col, dy in (("I36", C36, -0.17), ("I45", C45, 0.17)):
            ser = {y: V[key][y][k] for y in Y}
            t = reach(ser, level)
            tp = 2051.2 if t is None else t
            if abs(tp - ylaw) > 0.3:
                ax.add_patch(FancyArrowPatch((ylaw, yy + dy), (tp, yy + dy), arrowstyle="-|>", mutation_scale=8, color=col, lw=1.3,
                                             shrinkA=2, shrinkB=3, zorder=3))
            ax.plot(tp, yy + dy, "o" if t is not None else ">", ms=6.5, color=col, mec="white", mew=0.9, zorder=6)
            if t is None:
                ax.text(2051.7, yy + dy, "not by 2050", va="center", fontsize=6.8, color=INK2)
        yy += 0.62
    ticks.append((top + yy - 0.62) / 2)
    labels.append(lab)
    yy += 0.45
# scrapping: periods with early scrapping (horizons where the model retires vehicles early)
for key, col, dy in (("I36", C36, -0.17), ("I45", C45, 0.17)):
    on = [y for y in Y if V[key][y]["scrap"] > 0.5]
    if on:
        ax.add_patch(Rectangle((min(on) - 5, yy + dy - 0.09), max(on) - min(on) + 5, 0.18, facecolor=col, edgecolor="none", alpha=0.9))
        ax.text(max(on) + 0.4, yy + dy, " / ".join(f"{V[key][y]['scrap']:.0f}%" for y in on) + " of the fleet", va="center", fontsize=7, color=INK2)
ax.text(2028.4, yy, "none", ha="right", va="center", fontsize=7.6, color=INK2)
ticks.append(yy)
labels.append("Early scrapping of vehicles")
ax.set_yticks(ticks)
ax.set_yticklabels(labels, fontsize=8.5, color=INK)
ax.tick_params(axis="y", length=0, pad=34)
ax.set_ylim(yy + 0.6, -0.6)
ax.set_xlim(2026.5, 2055)
ax.set_xticks([2030, 2035, 2040, 2045, 2050])
ax.grid(axis="x", color=GRID, lw=0.7)
ax.spines[["top", "right", "left"]].set_visible(False)
ax.spines["bottom"].set_color(MUTED)
ax.legend(handles=[Line2D([], [], ls="", marker="D", color=INK, mec="white", ms=7, label="current policy: year the level is required"),
                   Line2D([], [], ls="", marker="o", color=C36, mec="white", ms=7, label="independent by 2036: year the level is reached"),
                   Line2D([], [], ls="", marker="o", color=C45, mec="white", ms=7, label="independent by 2045: year the level is reached")],
          loc="upper center", bbox_to_anchor=(0.5, -0.07), ncol=3, frameon=False, fontsize=8)
fig.subplots_adjust(left=0.2, right=0.97, top=0.97, bottom=0.14)
fig.savefig(f"{OUT}/concept_C_timetable.png", dpi=200, facecolor="white")
plt.close(fig)

tab = pd.DataFrame({(k, y): {**V[k][y]} for k in V for y in Y}).T.round(1)
tab.to_csv(f"{OUT}/policy_profile_values.csv")
print(tab.to_string())
