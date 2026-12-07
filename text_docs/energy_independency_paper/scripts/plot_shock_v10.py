"""
Fig. 6 of paper v10 (2026-12-03): exposure of the energy systems to fuel price shocks.
For every scenario and year, the operation is re-optimised with all capacities fixed (dispatch_price_shock.py,
cases v10) and one fuel raised to its high shock level: gas 120 EUR/MWh (hard coal linked, 33), oil 120, solid biomass
83.3 for European supply and 120 for imports (offset of the model case kept). Bars: extra operating cost of each single
shock, split into the part paid abroad (darker; imports x price rise, imports = use above the European secure
production of the fuel, as in the import cap; for biomass the imported biomass) and the part paid to European
producers (lighter; the rest). Diamond: the three shocks together (joint run).
Layout (2026-12-06): one row per import scenario; left the bars, right a ternary of the direction of the exposure (shares
of gas, oil and biomass in the cost sensitivity, from the high level: shock cost / price rise), 20% share grid, labels =
year and total sensitivity (bn EUR/yr per +1 EUR/MWh on all three fuels), as in analyse_shocks_v10.py.
Points coloured by the total sensitivity on one shared sequential scale (colour bar under the triangles). The per-fuel
overlay (perfuel_early, dotted, squares) is drawn only in the SI variant 'fast'.
Inputs: data/dispatch_v10/<scenario>_<year>.csv, cluster/scenarios_main.yaml (European secure production P_c).
Usage: python3 plot_shock_v10.py data_dir out_dir [main|main2045|fast|slow|perfuel]
main (2026-12-06): unlimited imports slow, independence by 2036 fast, by 2050 slow (main2045: by 2045 slow)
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
which = sys.argv[3] if len(sys.argv) > 3 else "main"
HERE = os.path.dirname(os.path.abspath(__file__))
P = yaml.safe_load(open(os.path.join(HERE, "..", "cluster", "scenarios_main.yaml")))["main_bt1"]["fossil_import_cap_domestic"]
EPS = {"gas": 0.198, "oil": 0.2571, "coal": 0.3361}  # tCO2/MWh
YEARS = [2030, 2035, 2040, 2045, 2050]
PANELS = {"main": [("ui_slow", "Unlimited imports, slow policies"), ("early_fast", "Independent by 2036, fast policies"),
                   ("late_slow", "Independent by 2050, slow policies")],
          "main2045": [("ui_slow", "Unlimited imports, slow policies"), ("early_fast", "Independent by 2036, fast policies"),
                       ("ind2045_slow", "Independent by 2045, slow policies")],
          "fast": [("ui_fast", "Unlimited imports"), ("early_fast", "Early independence (2036)"), ("late_fast", "Late independence (2050)")],
          "slow": [("ui_slow", "Unlimited imports"), ("early_slow", "Early independence (2036)"), ("late_slow", "Late independence (2050)")],
          "perfuel": [("early_fast", "Independent by 2036, one cap for all fuels"), ("perfuel_early", "Independent by 2036, limits per fuel at the same pace")],
          # main Fig. 6 since 2026-12-08: the three bar panels and one large ternary with all paths (+ per-fuel overlay)
          "single": [("ui_slow", "Unlimited imports, slow policies"), ("early_fast", "Independent by 2036, fast policies"),
                     ("ind2045_slow", "Independent by 2045, slow policies")]}[which]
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
SCOL = {"ui": "#59a14f", "early": "#b07aa1", "late": "#9c6b30", "ind2045": "#e8a33d", "ind2040": "#c08a3e", "perfuel": "#4d4d4d"}
V = {"gas": np.array([0.0, 0.0]), "oil": np.array([1.0, 0.0]), "bio": np.array([0.5, np.sqrt(3) / 2])}
FU = ("gas", "oil", "bio")
PCOL = {"gas": "price_gas", "oil": "price_oil primary", "bio": "price_solid biomass import"}
# total sensitivity (bn EUR/yr per +1 EUR/MWh on gas, oil and biomass) as colour, one shared sequential scale (2026-12-06)
from matplotlib.colors import LinearSegmentedColormap, Normalize  # noqa: E402

SENS_CMAP = LinearSegmentedColormap.from_list("sens", plt.get_cmap("Blues")(np.linspace(0.22, 1.0, 256)))
SENS_NORM = Normalize(0.0, 7.5)


LABEL_OFFSET = {("early_fast", 2035): (-6, -13)} if which == "single" else {}  # label clear of the per-fuel square


def ternary(ax, sc, extra=False, ref=None, side=None, grid_on=True, label_years=None):
    """Ternary of one scenario; extra=True draws it as an overlay (dotted, labels on the other side)."""
    for c in (np.arange(0.2, 1.0, 0.2) if grid_on else []):
        for k in FU:
            j1, j2 = [f for f in FU if f != k]
            p1, p2 = c * V[k] + (1 - c) * V[j1], c * V[k] + (1 - c) * V[j2]
            ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=GRID, lw=.7, zorder=0)
            q, off, ha = {"gas": (c * V["gas"] + (1 - c) * V["oil"], (0, -0.05), "center"),
                          "oil": (c * V["oil"] + (1 - c) * V["bio"], (0.035, 0.0), "left"),
                          "bio": (c * V["bio"] + (1 - c) * V["gas"], (-0.035, 0.0), "right")}[k]
            ax.text(q[0] + off[0], q[1] + off[1], f"{c * 100:.0f}", fontsize=6, color="#999999", ha=ha, va="center")
    tri = np.array([V["gas"], V["oil"], V["bio"], V["gas"]])
    if grid_on:
        ax.plot(tri[:, 0], tri[:, 1], color="#777777", lw=1)
        for k, (dx, dy, ha) in {"gas": (-0.03, -0.03, "right"), "oil": (0.03, -0.03, "left"), "bio": (0, 0.035, "center")}.items():
            ax.text(V[k][0] + dx, V[k][1] + dy, {"gas": "gas %", "oil": "oil %", "bio": "biomass %"}[k], ha=ha, fontsize=8, fontweight="bold")
    ys, pts, tots = [], [], []
    for y in YEARS:
        d = load(sc, y)
        if d is None:
            continue
        m = d.loc["model"]
        g = np.array([max(0.0, (d.loc[f"v10_{f}_hi"].opex_bn - m.opex_bn) / (d.loc[f"v10_{f}_hi"][PCOL[f]] - m[PCOL[f]])) for f in FU])
        ys.append(y); tots.append(g.sum()); pts.append(sum(V[k] * g[i] / g.sum() for i, k in enumerate(FU)))
    ax.set_xlim(-0.2, 1.2); ax.set_ylim(-0.12, 0.95); ax.set_aspect("equal"); ax.axis("off")
    if not ys and extra:
        return
    if not ys:
        ax.text(0.5, 0.3, "infeasible", ha="center", color="#999999", fontsize=9)
        return
    pts = np.array(pts); col = SCOL[sc.split("_")[0]]
    if extra:
        ax.plot(pts[:, 0], pts[:, 1], color=col, lw=1.6, ls=":", zorder=2)
        ax.scatter(pts[:, 0], pts[:, 1], s=28, marker="s", facecolor="none", edgecolor=col, lw=1.3, zorder=5)
    else:  # path in the scenario colour, points coloured by the total sensitivity on the shared scale
        ax.plot(pts[:, 0], pts[:, 1], color=col, lw=1.4, zorder=2, alpha=0.8)
        ax.scatter(pts[:, 0], pts[:, 1], s=[45 + 90 * t / 7.5 for t in tots], c=SENS_CMAP(SENS_NORM(np.array(tots))),
                   edgecolor=col, lw=1.4, zorder=3)
    for n, (y, p_, v) in enumerate(zip(ys, pts, tots)):
        if label_years is not None and y not in label_years:
            continue
        right = (n % 2 == 0) != extra if side is None else side == "right"
        if extra and ref is not None and abs(ref.get(y, -9) - v) < 0.05:
            continue  # same total as the main case: its label is enough
        off = LABEL_OFFSET.get((sc, y), (8, 0) if right else (-8, 0))
        ax.annotate(f"{y}: {v:.1f}", p_, xytext=off, textcoords="offset points", va="center",
                    ha="left" if right else "right", fontsize=7, color="#666666" if extra else INK, zorder=4,
                    bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.8))
    return dict(zip(ys, tots))


EXTRA = {"fast": {"early_fast": ["perfuel_early"]}, "perfuel": {"perfuel_early": ["early_fast"]}}.get(which, {})  # overlays (SI only)
_ELF = f"{src}/v10/electrification_share_v10.csv"  # electrification share of final energy (shock_by_sector_v10.py)
ELS = pd.read_csv(_ELF).set_index(["run", "year"]).electrification_share if os.path.exists(_ELF) else pd.Series(dtype=float)
nr = len(PANELS)
SINGLE = which == "single"
if SINGLE:
    fig = plt.figure(figsize=(12.5, 3.05 * nr + 1.0))
    gs_ = fig.add_gridspec(nr, 2, width_ratios=[1.3, 1])
    axes = [fig.add_subplot(gs_[k, 0]) for k in range(nr)]
    tax = fig.add_subplot(gs_[:, 1])
    grid = None
else:
    fig, grid = plt.subplots(nr, 2, figsize=(10.5, 3.05 * nr + 1.0), gridspec_kw={"width_ratios": [1.55, 1]}, squeeze=False)
    axes = grid[:, 0]
for k_, (ax, (sc, title)) in enumerate(zip(axes, PANELS)):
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
        ax.text(i, max(b, r["joint"]) + 15, f"{r['joint']:.0f}", ha="center", fontsize=7.5)
        rows.append({"scenario": sc, "year": y, **{f"{f}_abroad": r[f][0] for f in FUEL}, **{f"{f}_europe": r[f][1] for f in FUEL},
                     "joint": r["joint"], "abroad_total": sum(r[f][0] for f in FUEL)})
    ax.set_title(f"({('abc' if SINGLE else 'abcdef')[k_ if SINGLE else 2 * k_]}) {title}: cost of a price shock", fontsize=9.5,
                 fontweight="bold", loc="left")
    ax.set_xticks(range(len(YEARS)))
    ax.set_xticklabels([f"{y}\n{100 * ELS[(sc, y)]:.0f}%" if (sc, y) in ELS.index else str(y) for y in YEARS])
    ax.set_ylim(0, 690); ax.set_ylabel("bn EUR/yr")
    ax.grid(axis="y", color=GRID, lw=.6); ax.set_axisbelow(True)
    for s_ in ("top", "right"):
        ax.spines[s_].set_visible(False)
    if SINGLE:
        continue
    ms_, es_ = ("left", "right") if which == "perfuel" else ("right", "left")  # labels away from the overlay path
    ref = ternary(grid[k_, 1], sc, side=ms_ if EXTRA.get(sc) else None)
    for ex in EXTRA.get(sc, []):
        ternary(grid[k_, 1], ex, extra=True, ref=ref, side=es_)
    if EXTRA.get(sc):
        LAB = {"early_fast": "one cap, all fuels", "perfuel_early": "limits per fuel, same pace"}
        ex = EXTRA[sc][0]
        grid[k_, 1].legend(handles=[plt.Line2D([], [], color=SCOL[sc.split("_")[0]], marker="o", label=LAB.get(sc, sc)),
                                    plt.Line2D([], [], color=SCOL[ex.split("_")[0]], marker="s", mfc="none", ls=":", label=LAB.get(ex, ex))],
                           loc="upper right", bbox_to_anchor=(1.08, 0.98), fontsize=7, frameon=False)
    grid[k_, 1].set_title(f"({'abcdef'[2 * k_ + 1]}) Which fuel it depends on", fontsize=9.5, fontweight="bold", loc="left")
if SINGLE:  # one ternary: every path, labels at the first and last year and the independence year
    LABY = {"ui_slow": {2050}, "early_fast": {2035, 2050}, "ind2045_slow": {2045, 2050}}
    SIDE = {"ui_slow": "right", "early_fast": "left", "ind2045_slow": "left"}
    for k_, (sc, title) in enumerate(PANELS):
        ternary(tax, sc, grid_on=(k_ == 0), side=SIDE[sc], label_years=LABY[sc])
    tots30 = {}
    for sc, _ in PANELS:
        d30 = load(sc, 2030); m30 = d30.loc["model"]
        tots30[sc] = sum(max(0.0, (d30.loc[f"v10_{f}_hi"].opex_bn - m30.opex_bn) / (d30.loc[f"v10_{f}_hi"][PCOL[f]] - m30[PCOL[f]])) for f in FU)
    ternary(tax, "perfuel_early", extra=True, grid_on=False, side="right", label_years=set())
    p30 = np.array([0.72, 0.09])  # the three 2030 points nearly coincide: one label
    tax.annotate(f"2030: {min(tots30.values()):.1f}-{max(tots30.values()):.1f}", (0.70, 0.075), xytext=(10, -2),
                 textcoords="offset points", ha="left", va="center", fontsize=7, color=INK)
    tax.set_ylim(-0.12, 1.22)
    tax.legend(handles=[plt.Line2D([], [], color=SCOL[sc.split("_")[0]], marker="o", lw=1.6, label=t) for sc, t in PANELS] +
               [plt.Line2D([], [], color=SCOL["perfuel"], marker="s", mfc="none", ls=":", lw=1.6,
                           label="Independent by 2036, limits per fuel")],
               loc="upper center", bbox_to_anchor=(0.5, 1.0), fontsize=7.5, frameon=False, ncol=1)
    tax.set_title("(d) Which fuel each system depends on", fontsize=9.5, fontweight="bold", loc="left")
handles = []
for f in FUEL:
    handles += [Patch(color=FUEL[f][0], label=f"{FUEL[f][1]}: paid abroad"), Patch(color=FUEL[f][0], alpha=.38, label=f"{FUEL[f][1]}: paid to European producers")]
handles.append(plt.Line2D([], [], color="black", marker="D", ls="", label="all three together (label)"))
handles.append(plt.Line2D([], [], ls="", marker="", label="% under the year: electricity share of final energy"))
handles.append(plt.Line2D([], [], color="#888888", marker="o", mfc=SENS_CMAP(0.6), ls="-",
                          label="triangle: fuel shares; point colour and label: total sensitivity"))
fig.legend(handles=handles, loc="lower center", ncol=3, fontsize=7.8, frameon=False)
fig.tight_layout(rect=(0, 0.085 * 3 / nr, 1, 1))
fig.canvas.draw()  # the drawn (aspect-corrected) position of the triangle axes
pb = (tax if SINGLE else grid[-1, 1]).get_position()  # shared colour bar under the triangles
cax = fig.add_axes([pb.x0 + 0.1 * pb.width, pb.y0 - 0.012, 0.8 * pb.width, 0.012])
cb = fig.colorbar(plt.cm.ScalarMappable(norm=SENS_NORM, cmap=SENS_CMAP), cax=cax, orientation="horizontal")
cb.set_label("total sensitivity, bn EUR/yr per +1 EUR/MWh on all three fuels", fontsize=7.5)
cb.ax.tick_params(labelsize=7); cb.outline.set_visible(False)
name = {"single": "main_fig6_shocks_single.png", "main": "main_fig6_shocks.png", "main2045": "main_fig6_shocks_2045.png", "fast": "si_shocks_fast.png", "slow": "si_shocks_slow.png", "perfuel": "si_shocks_perfuel.png"}[which]
fig.savefig(f"{out}/{name}", dpi=200); plt.close(fig)
t = pd.DataFrame(rows)
t.round(1).to_csv(f"{src}/dispatch_v10/shock_split_{which}.csv", index=False)
print("wrote", f"{out}/{name}")
print(t.set_index(["scenario", "year"]).round(0).to_string())
