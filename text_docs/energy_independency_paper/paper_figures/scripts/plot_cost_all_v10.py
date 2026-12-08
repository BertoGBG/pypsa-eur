"""
Fig. 2 of paper v10 (2026-12-07 review version): feasibility, cost and timing of independence for every scenario solved.
Reference scenario: unlimited imports with the slow policy set (ui_slow).
(a) Cumulative system cost 2025-2050 (linear between planning horizons, undiscounted) minus the reference scenario, by the
    year in which imports end (2036, 2040, 2045, 2050) and for unlimited imports, one bar per policy set; cross: no feasible
    pathway (with the year of infeasibility); label: difference in percent of the reference scenario.
    Groups 2036 and 2040 also show the two runs that separate the slow policies: fast land transport with the slow hydrogen
    ramp (feasible) and the slow land transport with the fast hydrogen ramp (infeasible) (2026-12-08).
(b) Annual system cost minus the reference scenario, every feasible pathway (fast set solid, slow set dashed; darker = later
    independence).
(c) Why the slow policies fail before 2045: synthetic and biogenic liquids needed in the horizon in which imports end,
    = exogenous liquid demand (aviation, land transport at the policy's electric share, chemical feedstock, agriculture;
    from ui_fast / ui_slow) minus the fossil oil available (European secure production of oil in the v10 configs plus, in
    2035, the whole remaining import allowance used as oil). Dots: produced by the feasible run; line: the most that any
    feasible run produced in any horizon.
Inputs: data/v10/costs_<run>.csv. Usage: python3 plot_cost_all_v10.py data_dir out_dir
"""
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

src, out = sys.argv[1], sys.argv[2]
Y = ["2025", "2030", "2035", "2040", "2045", "2050"]
x = np.array([int(y) for y in Y])
REF = "ui_slow"
GROUPS = ["2036", "2040", "2045", "2050", "unlimited"]
RUN = {("fast", "2036"): "early_fast", ("fast", "2040"): "ind2040_fast", ("fast", "2045"): "ind2045_fast",
       ("fast", "2050"): "late_fast", ("fast", "unlimited"): "ui_fast",
       ("slow", "2036"): "early_slow", ("slow", "2040"): "ind2040_slow", ("slow", "2045"): "ind2045_slow",
       ("slow", "2050"): "late_slow", ("slow", "unlimited"): "ui_slow"}
INFEAS = {"early_slow": 2035, "ind2040_slow": 2040, "early_trslow": 2035, "ind2040_trslow": 2040}
# runs separating the two slow policies (Supplemental Note S8)
MIX = {"2036": [("early_h2slow", "fast transport,\nslow H$_2$"), ("early_trslow", "slow transport,\nfast H$_2$")],
       "2040": [("ind2040_h2slow", "fast transport,\nslow H$_2$"), ("ind2040_trslow", "slow transport,\nfast H$_2$")]}
COLMIX = {"h2slow": "#d9c2d5", "trslow": "#f3d39a"}
COL = {"fast": "#b07aa1", "slow": "#e8a33d"}
LINE = {("fast", "2036"): "#3f007d", ("fast", "2040"): "#6a51a3", ("fast", "2045"): "#9e9ac8", ("fast", "2050"): "#cbc9e2",
        ("fast", "unlimited"): "#59a14f", ("slow", "2045"): "#d95f0e", ("slow", "2050"): "#fdae6b"}


def ann(r):
    f = f"{src}/v10/costs_{r}.csv"
    return pd.read_csv(f)[Y].sum().values / 1e9 if os.path.exists(f) and r not in INFEAS else None


integ = lambda v: np.trapezoid(v, x) / 1e3
ref = ann(REF); ref_tot = integ(ref)
INK, GRID = "#333333", "#e6e6e6"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#777777", "text.color": INK, "axes.labelcolor": INK})
PANEL_C = False  # the liquid-fuel panel moved to Fig. 3 (plot_why_v10.py, 2026-12-08)
fig, axs = plt.subplots(1, 3 if PANEL_C else 2, figsize=(16, 5.0) if PANEL_C else (13, 5.0),
                        gridspec_kw={"width_ratios": [1.25, 1.1, 0.8] if PANEL_C else [1.2, 1]})
ax, bx = axs[0], axs[1]; cx = axs[2] if PANEL_C else None
rows = []
for gi, g in enumerate(GROUPS):
    variants = [("fast", RUN[("fast", g)], COL["fast"])]
    variants += [(r.split("_")[-1], r, COLMIX[r.split("_")[-1]]) for r, _ in MIX.get(g, [])]
    variants += [("slow", RUN[("slow", g)], COL["slow"])]
    w = 0.8 / len(variants)
    for k, (pol, r, colr) in enumerate(variants):
        xi = gi + (k - (len(variants) - 1) / 2) * w
        a = ann(r)
        if a is None:
            ax.plot(xi, 0.04, marker="x", color=colr if pol != "trslow" else "#d08c1a", ms=9, mew=2.2)
            if pol == "slow":  # one label for the infeasible runs of the group
                n_inf = sum(ann(v[1]) is None for v in variants)
                ax.text(xi - (n_inf - 1) * w / 2, 0.13, f"infeasible\nin {INFEAS[r]}", ha="center", va="bottom",
                        fontsize=7, color="#9a6a10")
            rows.append({"policy": pol, "independence": g, "run": r, "feasible": False})
            continue
        d = integ(a) - ref_tot
        ax.bar(xi, d, w * 0.92, color=colr, edgecolor="white", hatch="//" if pol == "h2slow" else None)
        lab = "reference\nscenario" if r == REF else f"{100 * d / ref_tot:+.1f}%"
        ax.text(xi, max(d, 0) + 0.04 if d >= 0 or r == REF else d - 0.04, lab, ha="center",
                va="bottom" if d >= 0 or r == REF else "top", fontsize=6.5 if len(variants) > 2 else 7.5)
        if pol not in ("fast", "slow"):
            rows.append({"policy": pol, "independence": g, "run": r, "feasible": True, "extra_trn": d, "extra_pct": 100 * d / ref_tot})
            continue
        rows.append({"policy": pol, "independence": g, "run": r, "feasible": True, "extra_trn": d, "extra_pct": 100 * d / ref_tot})
        lw = 2.2 if g in ("2036", "2045") else 1.4
        if r != REF:
            bx.plot(x, a - ref, color=LINE[(pol, g)], ls="-" if pol == "fast" else "--", lw=lw,
                    marker="o", ms=3, label=f"{pol}, " + (f"independent by {g}" if g != "unlimited" else "unlimited imports"))
ax.axhline(0, color="#777777", lw=.8)
ax.set_xticks(range(len(GROUPS))); ax.set_xticklabels(["2036", "2040", "2045", "2050", "unlimited\nimports"])
ax.set_xlabel("year by which all fossil and biomass imports end")
ax.set_ylabel(f"cumulative system cost 2025-2050 minus the reference\nscenario ({ref_tot:.1f} trillion EUR), trillion EUR")
ax.set_ylim(-1.15, 0.85)
ax.set_title("(a) Feasibility and extra cost of each pathway", fontsize=10, loc="left", fontweight="bold")
ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=COL["fast"], label="fast policy set"),
                   plt.Rectangle((0, 0), 1, 1, facecolor=COLMIX["h2slow"], hatch="//", edgecolor="white",
                                 label="fast transport, slow H$_2$ ramp"),
                   plt.Line2D([], [], ls="", marker="x", color="#d08c1a", mew=2, label="slow transport, fast H$_2$ ramp"),
                   plt.Rectangle((0, 0), 1, 1, color=COL["slow"], label="slow policy set"),
                   plt.Line2D([], [], ls="", marker="x", color="#777777", mew=2, label="no feasible pathway")],
          frameon=False, fontsize=7.5, loc="upper right")
bx.axhline(0, color="black", lw=1.2)
bx.set_xticks(x); bx.set_ylabel("annual system cost minus the reference scenario (bn EUR/yr)")
bx.set_title("(b) When the extra cost is paid", fontsize=10, loc="left", fontweight="bold")
bx.legend(frameon=False, fontsize=7.5, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.1), handlelength=3.5)
if PANEL_C:
    # ---- (c) synthetic and biogenic liquids needed in the year imports end (2026-12-08)
    fd = pd.read_csv(f"{src}/v10/final_demand_v10_all.csv")
    LIQ = ["fossil oil", "non-fossil liquids", "non-fossil oil"]
    EXO = ["Aviation", "Land transport", "Other industrial processes", "Buildings, services and agriculture"]
    OIL_SECURE_MT = {2035: 171.5, 2040: 133.6, 2045: 104.8}   # fossil_import_cap_domestic oil of the v10 configs, MtCO2
    ALLOW_MT = {2035: 171.6, 2040: 0.0, 2045: 0.0}            # import allowance left in the horizon (independence by 2036)
    EPS_OIL = 0.2571
    dem = lambda run, h: fd[(fd.run == run) & (fd.year == h) & fd.input.isin(LIQ) & fd.sector.isin(EXO)].TWh.sum()
    made = lambda run, h: fd[(fd.run == run) & (fd.year == h) & (fd.input == "non-fossil liquids")].TWh.sum()
    feas_runs = [r for r in fd.run.unique() if r not in INFEAS]
    ceiling = max(made(r, h) for r in feas_runs for h in (2030, 2035, 2040, 2045, 2050))
    CASES = [("2036", 2035, "early"), ("2040", 2040, "ind2040"), ("2045", 2045, "ind2045")]
    need_rows = []
    for gi, (g, h, stem) in enumerate(CASES):
        oil = (OIL_SECURE_MT[h] + ALLOW_MT[h]) / EPS_OIL * 1e3 / 1e3  # TWh
        for k, pol in enumerate(("fast", "slow")):
            need = dem(f"ui_{pol}", h) - oil
            r = f"{stem}_{pol}"; ok = r not in INFEAS
            xi = gi + (k - 0.5) * 0.36
            cx.bar(xi, need, 0.33, color=COL[pol] if ok else "white", edgecolor=COL[pol], lw=1.6, hatch=None if ok else "xx")
            if ok:
                cx.plot(xi, made(r, h), marker="o", color="black", ms=4.5, zorder=5)
            if ok:
                cx.text(xi, 30, f"{need:.0f}", ha="center", va="bottom", fontsize=7.5, color="white", fontweight="bold")
            else:
                cx.text(xi, need + 20, f"{need:.0f}", ha="center", va="bottom", fontsize=7.5, color="#9a6a10", fontweight="bold")
            need_rows.append({"independence": g, "horizon": h, "policy": pol, "needed_TWh": need, "feasible": ok,
                              "produced_TWh": made(r, h) if ok else np.nan})
    cx.axhline(ceiling, color="#555555", ls="--", lw=1)
    cx.text(2.45, ceiling - 30, f"most produced by any\nfeasible pathway in\nany year ({ceiling:.0f})", ha="right", va="top",
            fontsize=7, color="#555555")
    cx.set_xticks(range(len(CASES))); cx.set_xticklabels([f"by {g}\n({h})" for g, _, h in [(c[0], 0, c[1]) for c in CASES]])
    cx.set_xlabel("independence (horizon in which imports end)")
    cx.set_ylabel("synthetic and biogenic liquids needed (TWh/yr)")
    cx.set_ylim(0, 2000)
    cx.set_title("(c) Why the slow policies fail before 2045", fontsize=10, loc="left", fontweight="bold")
    cx.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=COL["fast"], label="fast policy set"),
                       plt.Rectangle((0, 0), 1, 1, color=COL["slow"], label="slow policy set"),
                       plt.Rectangle((0, 0), 1, 1, facecolor="white", edgecolor="#777777", hatch="xx", label="infeasible"),
                       plt.Line2D([], [], ls="", marker="o", color="black", ms=4.5, label="produced by the run")],
              frameon=False, fontsize=7.5, loc="upper right")
    pd.DataFrame(need_rows).round(0).to_csv(f"{src}/v10/liquids_needed_v10.csv", index=False)
    print(pd.DataFrame(need_rows).round(0).to_string())
for a_ in [a for a in (ax, bx, cx) if a is not None]:
    a_.grid(axis="y", color=GRID, lw=.6); a_.set_axisbelow(True)
    for s in ("top", "right"):
        a_.spines[s].set_visible(False)
fig.tight_layout()
fig.savefig(f"{out}/main_fig2_cost.png", dpi=200)
print("wrote", f"{out}/main_fig2_cost.png")
print(pd.DataFrame(rows).round(2).to_string())
