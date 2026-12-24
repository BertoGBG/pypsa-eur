"""
Proposals (2026-12-24) for clearer figures of the price-shock results of paper v12, for review; not yet in the paper.
Each figure carries one message about the resilience of the pathways to fuel price shocks and how it evolves.

  P0  headline: cost of a 2022-type and a Hormuz-type shock year, % of the system cost, 2030-2050, per pathway
  P1  sensitivity: extra cost per +10 EUR/MWh on gas, oil and biomass (the fuel volumes), per pathway
  P2  exposure trajectory: where the cost of a price doubling comes from (gas/oil/biomass shares), one triangle,
      one path per pathway, marker size = cost of doubling all three
  P3  stress curves: extra cost against the size of a gas price increase, with 2021, 2022 and Hormuz 2026 marked
  P4  history replayed: every historical shock on every pathway and year, % of the system cost
  P5  payback in plain terms: 2022-type shocks per decade needed to repay independence, against history

Inputs: data/shock_fit_v12.csv, figures_shocks_v12/shock_share_of_system_cost_v12.csv, shock_payback_v12.csv,
data/historical_shocks_real2025.csv; the response surface surf3 of analyse_shocks_v12.py.
Usage (from text_docs/energy_independency_paper): python3 scripts/shock_visual_proposals_v12.py <out_dir>
"""
import importlib.util
import os
import sys

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else "figures_shocks_v12/proposals"
os.makedirs(OUT, exist_ok=True)

spec = importlib.util.spec_from_file_location("ash", "scripts/analyse_shocks_v12.py")
ash = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ash)

plt.rcParams.update({"font.family": ["Helvetica", "DejaVu Sans"], "font.size": 9, "axes.titlesize": 9.5,
                     "axes.labelsize": 8.5, "xtick.labelsize": 8, "ytick.labelsize": 8})
INK, INK2, MUTED, GRID = "#1a1a1a", "#52514e", "#8a8984", "#e6e5e1"
FUEL = {"g": ("gas", "#e05b09"), "o": ("oil", "#4a4a4a"), "b": ("solid biomass", "#6b8e23")}
# the four pathways of the paper (colours as in Figures 2-6), plus the other independence years as context
PATHS = [("ui_v12", "Unlimited imports (reference)", "#2a78d6", "-"),
         ("ui_current_policies", "Unlimited imports, current policies", "#17a2b8", "--"),
         ("early_v12", "Independent by 2036", "#008300", "-"),
         ("ind2045_v12", "Independent by 2045", "#e69f00", "-")]
CONTEXT = [("ind2040_v12", "Independent by 2040", "#8c564b"), ("late_v12", "Independent by 2050", "#b3529f")]
YEARS = [2030, 2035, 2040, 2045, 2050]
HIST_FREQ = 6 / 50        # major fossil fuel shocks per year since the early 1970s

fit = pd.read_csv("data/shock_fit_v12.csv").set_index(["system", "year"])
share = pd.read_csv("figures_shocks_v12/shock_share_of_system_cost_v12.csv").set_index(["system", "year"])
pb = pd.read_csv("figures_shocks_v12/shock_payback_v12.csv")
hist = pd.read_csv("data/historical_shocks_real2025.csv")
sysc = share["system_cost_bn"]


def style(ax, grid="y"):
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(MUTED)
    ax.tick_params(colors=INK2, length=3)
    if grid:
        ax.grid(axis=grid, color=GRID, lw=0.7)
    ax.set_axisbelow(True)


PAPER = os.environ.get("PAPER") == "1"     # paper mode: no review header (title and message go in the caption)


def header(fig, title, message, y=0.995):
    if PAPER:
        return
    fig.text(0.01, y, title, fontsize=12, fontweight="bold", color=INK, va="top", ha="left")
    fig.text(0.01, y - 0.045, message, fontsize=9, color=INK2, va="top", ha="left")


def save(fig, name, pdf):
    fig.savefig(os.path.join(OUT, f"{name}.png"), dpi=220, bbox_inches="tight", facecolor="white")
    pdf.savefig(fig, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def direct_label(ax, x, y, text, color, dy=0.0):
    ax.annotate(text, (x, y), xytext=(6, dy), textcoords="offset points", fontsize=7.6, color=color, va="center",
                fontweight="bold")


pdf = PdfPages(os.path.join(OUT, "shock_visual_proposals.pdf"))

# ---------------------------------------------------------------- P0 headline
fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.1), sharey=True, facecolor="white")
header(fig, "P0  The transition does most of the protecting; independence adds most around its target year",
       "Extra system cost of a one-year shock, % of the annual system cost (capacities fixed). Left: 2022-type shock "
       "(gas +126, oil +14 EUR/MWh, solved). Right: Hormuz 2026 so far (gas +29, oil +14.5 EUR/MWh, fitted).", y=1.10)
for ax, col, ttl in ((axes[0], "2022", "2022-type shock (Ukraine)"), (axes[1], "hormuz", "Hormuz 2026, January-November")):
    for r, lab, c, ls in PATHS:
        if col == "2022":
            v = share.loc[r, "2022 %"].reindex(YEARS)
        else:
            v = pd.Series({y: 100 * fit.loc[(r, y), "hist_2026 Hormuz_bn"] / sysc[(r, y)] for y in YEARS})
        ax.plot(YEARS, v.values, ls=ls, color=c, lw=2.0, marker="o", ms=5, mec="white", mew=0.8, zorder=3)
    ax.set_title(ttl, loc="left", color=INK)
    ax.set_xticks(YEARS)
    ax.set_xlim(2028, 2052)
    style(ax)
axes[0].set_ylabel("% of the annual system cost")
axes[0].set_ylim(0, 40)
h = [Line2D([], [], color=c, ls=ls, lw=2, marker="o", ms=5, mec="white", label=lab) for _, lab, c, ls in PATHS]
fig.legend(handles=h, loc="lower center", ncol=4, frameon=False, fontsize=7.8, bbox_to_anchor=(0.5, -0.07))
fig.tight_layout(rect=(0, 0.03, 1, 1))
save(fig, "P0_headline_shock_cost", pdf)

# ---------------------------------------------------------------- P1 sensitivity per +10 EUR/MWh
fig, axes = plt.subplots(1, 3, figsize=(11.5, 3.9), sharey=True, facecolor="white")
header(fig, "P1  How much each +10 EUR/MWh on a fuel costs the system",
       "First-order sensitivity: fuel volume x 10 EUR/MWh, bn EUR per year (European production and imports). Independence "
       "cuts gas and oil earliest; the reference's biomass imports make it the most exposed to biomass by 2050.", y=1.10)
for ax, k in zip(axes, "gob"):
    for r, lab, c in CONTEXT:
        v = [fit.loc[(r, y), f"q_{k}_TWh"] / 100 for y in YEARS]
        ax.plot(YEARS, v, color=c, lw=1.0, alpha=0.45, zorder=2)
    for r, lab, c, ls in PATHS:
        v = [fit.loc[(r, y), f"q_{k}_TWh"] / 100 for y in YEARS]
        ax.plot(YEARS, v, ls=ls, color=c, lw=2.0, marker="o", ms=5, mec="white", mew=0.8, zorder=3)
    ax.set_title(f"+10 EUR/MWh on {FUEL[k][0]}", loc="left", color=FUEL[k][1], fontweight="bold")
    ax.set_xticks(YEARS)
    style(ax)
axes[0].set_ylabel("bn EUR per year")
h = [Line2D([], [], color=c, ls=ls, lw=2, marker="o", ms=5, mec="white", label=lab) for _, lab, c, ls in PATHS]
h += [Line2D([], [], color=c, lw=1, alpha=0.5, label=lab) for _, lab, c in CONTEXT]
fig.legend(handles=h, loc="lower center", ncol=3, frameon=False, fontsize=7.8, bbox_to_anchor=(0.5, -0.12))
fig.tight_layout()
save(fig, "P1_sensitivity_per_10eur", pdf)

# ---------------------------------------------------------------- P2 exposure trajectory in a triangle
T = {"g": np.array([0.0, 0.0]), "o": np.array([1.0, 0.0]), "b": np.array([0.5, np.sqrt(3) / 2])}


def xy(sg, so, sb):
    return sg * T["g"] + so * T["o"] + sb * T["b"]


fig = plt.figure(figsize=(11.0, 7.6), facecolor="white")
header(fig, "P2  Where the exposure comes from, and how it moves",
       "Each point: the cost of doubling gas, oil and biomass prices, split by fuel (position) and its total, % of the "
       "system cost (size); arrows run 2030 to 2050.\nAll pathways leave the oil corner; independence moves "
       "earlier and ends further from the biomass corner, where the reference's imported biomass takes it.", y=1.03)
ax = fig.add_axes([0.0, 0.0, 1.0, 0.88])
ax.set_aspect("equal")
ax.axis("off")
# Scales: each fuel is read on its own edge, 100 % at its corner and 0 % at the corner before it; its gridlines (in
# its colour) run parallel to the edge opposite its corner, so a point's share of the fuel is read where its gridline
# meets the scale.  Oil: bottom edge, gas corner 0 % -> oil corner 100 %.  Biomass: right edge, oil corner 0 % ->
# biomass corner 100 %.  Gas: left edge, biomass corner 0 % -> gas corner 100 %.
THIRD = {"o": "b", "b": "g", "g": "o"}                 # the corner that is not on the scale edge of the fuel
START = {"o": "g", "b": "o", "g": "b"}                 # the 0 % end of the scale edge of the fuel
for f in "gob":
    for v in np.arange(0.1, 1.0, 0.1):
        p1, p2 = v * T[f] + (1 - v) * T[START[f]], v * T[f] + (1 - v) * T[THIRD[f]]
        major = abs(v * 10 % 2) < 1e-6
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=FUEL[f][1], lw=0.7 if major else 0.45,
                alpha=0.30 if major else 0.14, zorder=1)
ax.plot([0, 1, 0.5, 0], [0, 0, np.sqrt(3) / 2, 0], color=MUTED, lw=1.1, zorder=1)
for f in "gob":
    for v in np.arange(0.0, 1.01, 0.2):
        P = v * T[f] + (1 - v) * T[START[f]]
        Q = v * T[f] + (1 - v) * T[THIRD[f]]
        d = P - Q
        n_ = np.linalg.norm(d)
        d = d / n_ if n_ > 1e-9 else (T[START[f]] - T[THIRD[f]]) / np.linalg.norm(T[START[f]] - T[THIRD[f]])
        ax.plot([P[0], P[0] + 0.022 * d[0]], [P[1], P[1] + 0.022 * d[1]], color=FUEL[f][1], lw=0.9, zorder=2)
        ax.text(P[0] + 0.05 * d[0], P[1] + 0.05 * d[1], f"{v:.0%}", fontsize=7, color=FUEL[f][1], ha="center",
                va="center", fontweight="bold" if v in (0.0, 1.0) else "normal")
SQ = np.sqrt(3) / 2
for f, (mid, rot, txt) in {"o": ((0.5, -0.115), 0, "oil share  \u2192"),
                            "b": ((0.86, 0.47), -60, "\u2190  biomass share"),
                            "g": ((0.14, 0.47), 60, "\u2190  gas share")}.items():
    ax.text(*mid, txt, rotation=rot, color=FUEL[f][1], fontsize=9, fontweight="bold", ha="center", va="center",
            rotation_mode="anchor")
for k, (dx, dy, ha, va) in {"g": (-0.07, -0.02, "right", "top"), "o": (0.07, -0.02, "left", "top"),
                            "b": (0, 0.07, "center", "bottom")}.items():
    ax.text(T[k][0] + dx, T[k][1] + dy, f"{FUEL[k][0]} corner", color=FUEL[k][1], fontsize=9, ha=ha, va=va)
ax.text(0.26, 0.10, "How to read: each fuel has its own scale (same colour),\n100 % at its corner, 0 % on the edge "
        "opposite it;\nfollow the gridlines of that colour to the scale.", fontsize=7.4, color=INK2, ha="center",
        va="center", style="italic", zorder=6, bbox=dict(fc="white", ec="none", pad=2.5, alpha=0.92))
ax.set_xlim(-0.2, 1.62)
ax.set_ylim(-0.17, 0.98)
all_paths = [(r, lab, c, ":") for r, lab, c in CONTEXT] + PATHS      # context drawn first, underneath
from matplotlib.patches import FancyArrowPatch  # noqa: E402
for r, lab, c, ls in all_paths:
    pts, sizes = [], []
    for y in YEARS:
        d = fit.loc[(r, y), ["dC_g_x2_bn", "dC_o_x2_bn", "dC_b_x2_bn"]].clip(lower=0).values
        pts.append(xy(*(d / d.sum())))
        sizes.append(100 * d.sum() / sysc[(r, y)])
    pts = np.array(pts)
    ctx = ls == ":"
    z = 2 if ctx else 4
    ax.plot(pts[:, 0], pts[:, 1], color=c, lw=0.9 if ctx else 1.8, ls="-" if ctx else ls, alpha=0.35 if ctx else 0.95, zorder=z)
    ax.scatter(pts[:, 0], pts[:, 1], s=[14 * v for v in sizes], color=c, edgecolor="white", lw=0.9,
               alpha=0.3 if ctx else 1.0, zorder=z + 1)
    if not ctx:
        for i in range(len(pts) - 1):                       # direction of time
            m = 0.55 * pts[i] + 0.45 * pts[i + 1]
            ax.add_patch(FancyArrowPatch(m - 0.001 * (pts[i + 1] - pts[i]), m + 0.001 * (pts[i + 1] - pts[i]),
                                         arrowstyle="-|>", mutation_scale=9, color=c, lw=0, zorder=z + 2))
def _pt(r, y):
    d = fit.loc[(r, y), ["dC_g_x2_bn", "dC_o_x2_bn", "dC_b_x2_bn"]].clip(lower=0).values
    return xy(*(d / d.sum()))


for (r, y), txt, off in ((("ui_v12", 2030), "2030", (14, -14)), (("ui_v12", 2050), "2050", (-4, 12)),
                         (("ind2045_v12", 2050), "2050", (12, 4))):
    ax.annotate(txt, _pt(r, y), xytext=off, textcoords="offset points", fontsize=7.6, color=INK2, style="italic",
                ha="center", va="center", zorder=7, bbox=dict(fc="white", ec="none", pad=1.2, alpha=0.9))
h = [Line2D([], [], color=c, ls=ls, lw=1.8, label=lab) for _, lab, c, ls in PATHS]
h += [Line2D([], [], color=c, lw=0.9, alpha=0.5, label=lab) for _, lab, c in CONTEXT]
h += [Line2D([], [], ls="none", marker="o", ms=np.sqrt(14 * v), color="#bdbcb7", mec="white",
             label=f"doubling all three prices: {v}% of the system cost") for v in (5, 15, 30)]
ax.legend(handles=h, loc="upper right", frameon=False, fontsize=7.8, bbox_to_anchor=(1.0, 0.98), labelspacing=1.0)
save(fig, "P2_exposure_trajectory_triangle", pdf)

# ---------------------------------------------------------------- P2b exposure stack per pathway
fig, axes = plt.subplots(1, 4, figsize=(12.0, 3.7), sharey=True, facecolor="white")
header(fig, "P2b  Exposure to a price doubling, by fuel",
       "Extra system cost of doubling the price of each fuel, stacked, % of the annual system cost (fitted surface). The "
       "height is the total exposure, the layers show which fuel carries it.", y=1.12)
for ax, (r, lab, c, ls) in zip(axes, PATHS):
    v = np.array([[100 * max(0.0, fit.loc[(r, y), f"dC_{k}_x2_bn"]) / sysc[(r, y)] for y in YEARS] for k in "gob"])
    ax.stackplot(YEARS, v, colors=[FUEL[k][1] for k in "gob"], alpha=0.88, edgecolor="white", lw=0.8)
    ax.plot(YEARS, v.sum(axis=0), color=INK, lw=0.8)
    ax.set_title(lab.replace("Unlimited imports, current policies", "Current policies"), loc="left", color=c,
                 fontweight="bold", fontsize=8.6)
    ax.set_xticks(YEARS)
    ax.set_xlim(2030, 2050)
    style(ax)
axes[0].set_ylabel("% of the annual system cost")
h = [plt.Rectangle((0, 0), 1, 1, color=FUEL[k][1], alpha=0.88, label=f"{FUEL[k][0]} price doubled") for k in "gob"]
fig.legend(handles=h, loc="lower center", ncol=3, frameon=False, fontsize=7.8, bbox_to_anchor=(0.5, -0.08))
fig.tight_layout(rect=(0, 0.03, 1, 1))
save(fig, "P2b_exposure_stack_by_fuel", pdf)

# ---------------------------------------------------------------- P3 stress curves for gas
fig, axes = plt.subplots(1, 3, figsize=(11.5, 3.9), sharey=True, facecolor="white")
header(fig, "P3  Stress curves: the cost grows with the size of the gas shock, and less so without imports",
       "Extra system cost of a one-year gas price increase (other prices unchanged), % of the system cost, from the fitted "
       "surface; shaded and faded: beyond the solved range (x4 the model price), extrapolated. Marked: gas increments of history.", y=1.10)
dg = np.linspace(0, 150, 151)
for ax, y in zip(axes, (2035, 2045, 2050)):
    for r, lab, c, ls in PATHS:
        row = fit.loc[(r, y)]
        z = 100 * np.array([ash.surf3(row, d, 0.0, 0.0) for d in dg]) / sysc[(r, y)]
        lim = 3 * row.p0_g                                   # solved up to four times the model price
        ax.plot(dg[dg <= lim], z[dg <= lim], ls=ls, color=c, lw=2.0, zorder=3)
        ax.plot(dg[dg >= lim], z[dg >= lim], ls=ls, color=c, lw=1.1, alpha=0.45, zorder=3)
    lim = 3 * fit.loc[("ui_v12", y), "p0_g"]
    ax.axvspan(lim, 150, color="#f3f2ef", zorder=0)
    for _, h_ in hist.iterrows():
        if h_.event.startswith(("2021", "2022", "2026")):
            ax.axvline(h_.gas_inc, color="#b2182b" if h_.event.startswith("2026") else MUTED, lw=0.9, ls=":", zorder=1)
            ax.text(h_.gas_inc, 0.98, h_.event.split(" ")[0], transform=ax.get_xaxis_transform(), rotation=90,
                    fontsize=6.8, color="#b2182b" if h_.event.startswith("2026") else INK2, ha="right", va="top")
    ax.set_title(str(y), loc="left", color=INK, fontweight="bold")
    ax.set_xlabel("gas price increase, EUR/MWh")
    ax.set_xlim(0, 150)
    style(ax)
axes[0].set_ylabel("% of the annual system cost")
h = [Line2D([], [], color=c, ls=ls, lw=2, label=lab) for _, lab, c, ls in PATHS]
fig.legend(handles=h, loc="lower center", ncol=4, frameon=False, fontsize=7.8, bbox_to_anchor=(0.5, -0.1))
fig.tight_layout()
save(fig, "P3_stress_curves_gas", pdf)

# ---------------------------------------------------------------- P4 history replayed
events = list(hist.event)


def hist_cost(r, y, e):
    """Cost of a historical shock, bn EUR: the solved 2022 shock where available (the fit misses the fuel switching of
    the current-policy system in 2045), else the fitted surface."""
    if e.startswith("2022") and not np.isnan(fit.loc[(r, y), "v11_2022_actual_bn"]):
        return fit.loc[(r, y), "v11_2022_actual_bn"]
    return fit.loc[(r, y), f"hist_{e}_bn"]
fig, axes = plt.subplots(1, 4, figsize=(12.5, 3.9), sharey=True, facecolor="white")
header(fig, "P4  If history repeated: every past shock on every pathway",
       "Extra system cost of each historical shock (real 2025 increments of gas and oil, fitted surface), % of the annual "
       "system cost; 2022: solved. Darker = more exposed.", y=1.10)
vmax = 36
for ax, (r, lab, c, ls) in zip(axes, PATHS):
    M = np.array([[100 * hist_cost(r, y, e) / sysc[(r, y)] for y in YEARS] for e in events])
    ax.imshow(M, cmap="Blues", vmin=0, vmax=vmax, aspect="auto")
    for i in range(len(events)):
        for j in range(len(YEARS)):
            ax.text(j, i, f"{M[i, j]:.0f}", ha="center", va="center", fontsize=7.2,
                    color="white" if M[i, j] > 0.55 * vmax else INK)
    ax.set_xticks(range(len(YEARS)), YEARS)
    ax.set_yticks(range(len(events)), [e.replace(" embargo", "").replace(" run-up", "").replace(" gas squeeze", "")
                                       .replace(" Ukraine", " Ukraine").replace(" Gulf war", " Gulf war") for e in events])
    ax.set_title(lab.replace("Unlimited imports, current policies", "Current policies"), loc="left", color=c,
                 fontweight="bold", fontsize=8.6)
    ax.tick_params(length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
fig.tight_layout()
save(fig, "P4_history_replayed_heatmap", pdf)

# ---------------------------------------------------------------- P4b benefit: avoided cost against the reference
fig, axes = plt.subplots(1, 3, figsize=(11.0, 3.9), sharey=True, facecolor="white")
header(fig, "P4b  What each pathway saves when history repeats",
       "Shock cost of the reference minus that of the pathway, bn EUR per shock year (fitted surface; 2022: solved). Blue: "
       "the pathway loses less than the reference; red: more.", y=1.10)
lim = 70
for ax, (r, lab, c, ls) in zip(axes, PATHS[1:]):
    M = np.array([[hist_cost("ui_v12", y, e) - hist_cost(r, y, e) for y in YEARS] for e in events])
    ax.imshow(M, cmap="RdBu", vmin=-lim, vmax=lim, aspect="auto")
    for i in range(len(events)):
        for j in range(len(YEARS)):
            ax.text(j, i, f"{M[i, j]:+.0f}" if abs(M[i, j]) >= 0.5 else "0", ha="center", va="center", fontsize=7.2,
                    color="white" if abs(M[i, j]) > 0.6 * lim else INK)
    ax.set_xticks(range(len(YEARS)), YEARS)
    ax.set_yticks(range(len(events)), [e.replace(" embargo", "").replace(" run-up", "").replace(" gas squeeze", "") for e in events])
    ax.set_title(lab.replace("Unlimited imports, current policies", "Current policies"), loc="left", color=c,
                 fontweight="bold", fontsize=8.6)
    ax.tick_params(length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
fig.tight_layout()
save(fig, "P4b_history_benefit_heatmap", pdf)

# ---------------------------------------------------------------- P5 payback in plain terms
fig, ax = plt.subplots(figsize=(9.5, 4.0), facecolor="white")
header(fig, "P5  How often would a 2022-type shock have to recur to repay independence?",
       "Shocks per decade at which the shock cost avoided equals the extra system cost of independence, each against its "
       "own reference (solved 2022 shock),\nin the years in which independence costs more than 5 bn EUR. Bars above the "
       "red line: history does not repay it.", y=1.14)
Y5 = [2035, 2040, 2045, 2050]     # no case costs more than 5 bn EUR in 2030
cases = [("early_v12", "Independent by 2036", "#008300"), ("ind2045_v12", "Independent by 2045", "#e69f00"),
         ("cp_ind2045_v12", "Current policies, independent by 2045", "#d4a017")]
w = 0.26
present = {y: [s for s, *_ in cases if ((pb.system == s) & (pb.year == y) & (pb.premium_bn > 5)).any()] for y in Y5}
for k, (s, lab, c) in enumerate(cases):
    q = pb[(pb.system == s) & (pb.premium_bn > 5)].set_index("year")
    for y in Y5:
        if y not in q.index:
            continue
        av = q.loc[y, "avoided v11_2022"]
        here = present[y]
        x = Y5.index(y) + (here.index(s) - (len(here) - 1) / 2) * w
        if av <= 0:
            ax.text(x, 0.55, "never:\nmore\nexposed", ha="center", fontsize=6.3, color=c, va="bottom")
            continue
        v = 10 * q.loc[y, "premium_bn"] / av
        cp = s.startswith("cp_")
        ax.bar(x, v, width=w * 0.9, color="white" if cp else c, edgecolor=c, hatch="////" if cp else None, lw=1.0)
        ax.text(x, v * 1.08, f"{v:.0f}", ha="center", fontsize=7, color=INK2)
ax.axhline(10 * HIST_FREQ, color="#b2182b", lw=1.2, ls="--")
ax.text(1.5, 10 * HIST_FREQ * 1.12, "history: 1.2 major\nshocks per decade", color="#b2182b", fontsize=7.6, ha="center", va="bottom")
ax.set_yscale("log")
ax.set_ylim(0.5, 200)
from matplotlib.ticker import FuncFormatter  # noqa: E402
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
ax.set_xticks(range(len(Y5)), Y5)
ax.set_ylabel("2022-type shocks per decade to break even")
style(ax)
h = [plt.Rectangle((0, 0), 1, 1, facecolor="white" if s.startswith("cp_") else c, edgecolor=c,
                   hatch="////" if s.startswith("cp_") else None, label=lab) for s, lab, c in cases]
ax.legend(handles=h, frameon=False, fontsize=7.8, loc="upper left")
ax.set_xlim(-0.6, len(Y5) - 0.4)
fig.tight_layout()
save(fig, "P5_payback_shocks_per_decade", pdf)

# ---------------------------------------------------------------- P6 calm year vs shock year, against current policies
summ = pd.read_csv("data/v12/summary_v12.csv").pivot_table(index="year", columns="run", values="system_cost_bn")
P6 = [("ui_v12", "Unlimited imports (reference)", "#2a78d6"), ("early_v12", "Independent by 2036", "#008300"),
      ("ind2040_v12", "Independent by 2040", "#8c564b"), ("ind2045_v12", "Independent by 2045", "#e69f00")]
Y6 = [2035, 2040, 2045, 2050]
CP = "ui_current_policies"


def total(r, y, case):
    base = summ.loc[y, r]
    if case == "calm":
        return base
    if case == "hormuz":
        return base + fit.loc[(r, y), "hist_2026 Hormuz_bn"]
    return base + fit.loc[(r, y), "v11_2022_actual_bn"]


fig, ax = plt.subplots(figsize=(10.5, 4.6), facecolor="white")
header(fig, "P6  Cheaper than current policies in calm years and in shock years",
       "Annual system cost minus that of current policies, bn EUR, in a calm year (open circle), a year with a Hormuz-type "
       "shock (small diamond) and with a 2022-type shock (filled triangle), each system hit by the same shock.\nBelow zero: "
       "cheaper than current policies. 2022-type shock solved, Hormuz-type fitted.", y=1.12)
w = 0.18
for k, (r, lab, c) in enumerate(P6):
    for j, y in enumerate(Y6):
        x = j + (k - 1.5) * w
        v = {case: total(r, y, case) - total(CP, y, case) for case in ("calm", "hormuz", "2022")}
        ax.plot([x, x], [v["calm"], v["2022"]], color=c, lw=1.6, alpha=0.8, zorder=2)
        ax.scatter([x], [v["calm"]], s=46, facecolor="white", edgecolor=c, lw=1.6, zorder=4)
        ax.scatter([x], [v["hormuz"]], s=26, marker="D", color=c, edgecolor="white", lw=0.6, zorder=4)
        ax.scatter([x], [v["2022"]], s=60, marker="^" if v["2022"] >= v["calm"] else "v", color=c, edgecolor="white",
                   lw=0.6, zorder=5)
        if r == "ind2045_v12" or (r == "early_v12" and y == 2035):
            ax.annotate(f"{v['2022']:+.0f}", (x, v["2022"]), xytext=(9, 0), textcoords="offset points", fontsize=7,
                        color=c, va="center", fontweight="bold")
ax.axhline(0, color=INK, lw=1.0, zorder=1)
ax.text(len(Y6) - 0.55, 3, "current policies", fontsize=7.6, color=INK, ha="right", va="bottom")
ax.axhspan(-200, 0, color="#eef5ea", zorder=0)
ax.text(-0.45, -95, "cheaper than current policies", fontsize=7.6, color="#4f7a3a", style="italic", va="center")
ax.set_xticks(range(len(Y6)), Y6)
ax.set_xlim(-0.5, len(Y6) - 0.5)
ax.set_ylim(-105, 110)
ax.set_ylabel("bn EUR per year, relative to current policies")
style(ax)
h = [Line2D([], [], color=c, lw=1.6, marker="o", mfc="white", mec=c, ms=6, label=lab) for _, lab, c in P6]
h += [Line2D([], [], ls="none", marker="o", mfc="white", mec=INK2, ms=6, label="calm year"),
      Line2D([], [], ls="none", marker="D", color=INK2, ms=4.5, label="Hormuz-type shock year"),
      Line2D([], [], ls="none", marker="^", color=INK2, ms=7, label="2022-type shock year")]
fig.legend(handles=h, loc="lower center", ncol=4, frameon=False, fontsize=7.8, bbox_to_anchor=(0.5, -0.12))
fig.tight_layout(rect=(0, 0.04, 1, 1))
save(fig, "P6_calm_vs_shock_year", pdf)

pdf.close()
print("wrote", OUT)
