"""
Figures for the endogenous land transport review document (endogenous_land_transport_method.md), in the style of
text_docs/perennialisation_PR/make_cdr_pr_diagrams.py.

1. figures/lte_concept.png       exogenous shares (today) vs endogenous powertrain links (this branch)
2. figures/lte_code_map.png      where the code changes sit in the workflow, and what each step writes
3. figures/lte_time_averaging.png why each powertrain draws a fuel profile instead of delivering km to a demand bus
4. figures/lte_results.png       test results (only if figures/lte_results.csv exists, from cluster/lte_results.py)

Usage: /opt/anaconda3/bin/python make_lte_figures.py
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

HERE = Path(__file__).resolve().parent
OUT = HERE / "figures"
OUT.mkdir(exist_ok=True)
INK, INK2 = "#0b0b0b", "#52514e"
BLUE, BLUE_LIGHT, BLUE_PALE = "#2a78d6", "#cde2fb", "#eef5fd"
GREEN_PALE, GREEN, GREEN_LIGHT = "#e8f4e8", "#008300", "#c9e8c9"
GREY_PALE, GREY = "#f2f1ee", "#b9b8b2"
ORANGE_PALE, ORANGE = "#fdeee6", "#eb6834"
YELLOW_PALE, YELLOW = "#fdf6dc", "#c99a06"
PINK_PALE, PINK = "#fbeef8", "#b3529f"
# PyPSA-Eur tech colours (config/plotting.default.yaml)
C_EV, C_FC, C_ICE, C_ICE_OLD = "#baf238", "#c97ce3", "#8c8c8c", "#c4c4c4"
plt.rcParams.update({"font.family": ["Helvetica", "DejaVu Sans"], "font.size": 9})


def box(ax, x, y, w, h, text, fc="white", ec=INK2, lw=1.0, fs=8.5, weight="normal", ha="center", ls="-"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.008,rounding_size=0.012",
                                fc=fc, ec=ec, lw=lw, ls=ls))
    tx = x + w / 2 if ha == "center" else x + 0.012
    ax.text(tx, y + h / 2, text, ha=ha, va="center", fontsize=fs, color=INK, weight=weight, linespacing=1.35)


def arrow(ax, x0, y0, x1, y1, color=INK2, lw=1.1, style="-|>", rad=0.0, ls="-"):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle=style, mutation_scale=11, lw=lw, color=color,
                                 shrinkA=1, shrinkB=1, connectionstyle=f"arc3,rad={rad}", linestyle=ls))


def label(ax, x, y, text, color=INK2, fs=7.5, ha="center"):
    ax.text(x, y, text, ha=ha, va="center", fontsize=fs, color=color, style="italic",
            bbox=dict(fc="white", ec="none", pad=1))


def lane(ax, x, y, w, h, title, fc, ec):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.004,rounding_size=0.01", fc=fc, ec=ec, lw=0.8))
    ax.text(x + 0.01, y + h - 0.02, title, ha="left", va="top", fontsize=10, weight="bold", color=INK)


def new_ax(w, h):
    fig, ax = plt.subplots(figsize=(w, h), facecolor="white")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    return fig, ax


def save(fig, name):
    fig.savefig(OUT / name, dpi=200, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    print("saved", OUT / name)


# ---------------------------------------------------------------------------------------------------------------------
def concept():
    fig, ax = new_ax(11.5, 6.6)
    # A: today
    lane(ax, 0.005, 0.70, 0.99, 0.29, "A  Today (exogenous shares, add_land_transport)", GREY_PALE, GREY)
    ax.text(0.02, 0.925, "shares from config per year:\nland_transport_electric_share,\n..._fuel_cell_share, ..._ice_share",
            fontsize=7.8, color=INK2, va="top")
    box(ax, 0.30, 0.86, 0.15, 0.065, "AC  →  BEV charger\n→ EV battery", fc="white", fs=7.6)
    box(ax, 0.30, 0.785, 0.15, 0.06, "H2 bus", fc="white", fs=7.6)
    box(ax, 0.30, 0.715, 0.15, 0.06, "oil  →  land transport oil\n(+ CO2)", fc="white", fs=7.6)
    for y, t, c in ((0.892, "load  'land transport EV'  =  s_EV · D(t) / η_EV(t)", C_EV),
                    (0.815, "load  'land transport fuel cell'  =  s_FC · D(t) / η_FC(t)", C_FC),
                    (0.745, "load  'land transport oil'  =  s_ICE · D(t) / η_ICE(t)", C_ICE)):
        arrow(ax, 0.455, y, 0.53, y)
        box(ax, 0.535, y - 0.026, 0.40, 0.052, t, fc="white", ec=c, lw=1.6, fs=7.8, ha="left")
    # B: endogenous
    lane(ax, 0.005, 0.005, 0.99, 0.675, "B  This branch (land_transport_endogenous.enable: true), one node", GREEN_PALE, GREEN)
    # energy buses
    box(ax, 0.02, 0.50, 0.10, 0.06, "AC", fc="white", weight="bold")
    box(ax, 0.02, 0.30, 0.10, 0.06, "H2", fc="white", weight="bold")
    box(ax, 0.02, 0.10, 0.10, 0.06, "oil", fc="white", weight="bold")
    # BEV chain
    box(ax, 0.17, 0.50, 0.14, 0.06, "BEV charger\ncost: charging infra.", fc=YELLOW_PALE, ec=YELLOW, fs=7.4)
    box(ax, 0.36, 0.50, 0.12, 0.06, "EV battery\nbus", fc="white", fs=7.6)
    box(ax, 0.36, 0.57, 0.12, 0.05, "EV battery store\n(smart charging)", fc=YELLOW_PALE, ec=YELLOW, fs=7)
    box(ax, 0.17, 0.57, 0.14, 0.05, "V2G", fc=YELLOW_PALE, ec=YELLOW, fs=7.4)
    arrow(ax, 0.12, 0.53, 0.17, 0.53); arrow(ax, 0.31, 0.53, 0.36, 0.53)
    ax.plot([0.42, 0.42], [0.56, 0.57], color=INK2, lw=1)
    arrow(ax, 0.36, 0.595, 0.31, 0.595); arrow(ax, 0.17, 0.595, 0.10, 0.56, rad=0.25)
    # H2 chain
    box(ax, 0.17, 0.30, 0.14, 0.06, "H2 refuelling station\ncapex, O&M, −0.09 el.", fc=PINK_PALE, ec=PINK, fs=7.2)
    box(ax, 0.36, 0.30, 0.12, 0.06, "H2 refuelling\nbus", fc="white", fs=7.6)
    arrow(ax, 0.12, 0.33, 0.17, 0.33); arrow(ax, 0.31, 0.33, 0.36, 0.33)
    arrow(ax, 0.24, 0.36, 0.10, 0.50, rad=-0.2, ls="--")
    label(ax, 0.175, 0.43, "electricity", fs=7)
    # oil chain
    box(ax, 0.17, 0.10, 0.14, 0.06, "land transport oil\n(CO2 to atmosphere)", fc="white", fs=7.4)
    box(ax, 0.36, 0.10, 0.12, 0.06, "land transport\noil bus", fc="white", fs=7.6)
    arrow(ax, 0.12, 0.13, 0.17, 0.13); arrow(ax, 0.31, 0.13, 0.36, 0.13)
    # powertrain links
    box(ax, 0.55, 0.50, 0.17, 0.06, "land transport EV  (new)\nno cost", fc="white", ec=C_EV, lw=2.0, fs=7.6)
    box(ax, 0.55, 0.30, 0.17, 0.06, "land transport fuel cell  (new)\ncost: FCEV − ICE vehicle", fc="white", ec=C_FC, lw=2.0, fs=7.4)
    box(ax, 0.55, 0.15, 0.17, 0.06, "land transport ICE  (new)\nno cost, ZEV bounds", fc="white", ec=C_ICE, lw=2.0, fs=7.4)
    box(ax, 0.55, 0.05, 0.17, 0.07, "ICE vintages (fixed p_nom)\nACEA ages, 15-yr life", fc=GREY_PALE, ec=C_ICE, lw=1.2, fs=7.4, ls="--")
    arrow(ax, 0.48, 0.53, 0.55, 0.53); arrow(ax, 0.48, 0.33, 0.55, 0.33)
    arrow(ax, 0.48, 0.14, 0.55, 0.18); arrow(ax, 0.48, 0.12, 0.55, 0.09)
    # service bus
    box(ax, 0.80, 0.24, 0.17, 0.12, "land transport bus\n(no load; all links\nhave efficiency 0)", fc="white", weight="bold", fs=7.8)
    for y in (0.53, 0.33, 0.18, 0.085):
        arrow(ax, 0.72, y, 0.80, 0.30, color=GREY, lw=0.9)
    # equations
    ax.text(0.755, 0.64, "each powertrain k draws a fixed fuel profile:", fontsize=7.8, color=INK, va="top")
    ax.text(0.755, 0.60, "F_k(t) = D(t) / η_k(t)\n"
            "p_k(t) = p_nom_k · F_k(t) / max F_k\n"
            "s_k    = p_nom_k / max F_k\n"
            "Σ_k s_k = 1   (incl. vintages)\n"
            "1−zev_max ≤ Σ s_ICE ≤ 1−zev_min", fontsize=7.4, color=INK, va="top", family="DejaVu Sans Mono",
            linespacing=1.55)
    label(ax, 0.33, 0.462, "charger, store, V2G sized with the BEV share: cap = lt_ratio · p_nom(BEV)", color="#8a6a00", fs=7.2)
    save(fig, "lte_concept.png")


# ---------------------------------------------------------------------------------------------------------------------
def code_map():
    fig, ax = new_ax(11.5, 7.2)
    steps = [
        ("config/config.default.yaml\nsector: land_transport_endogenous", "options: enable (false), electric, fuel_cell, ice, max/min_zero_emission_share,\n"
         "vehicle_lifetime (15), car_ages_file, charging_infrastructure_cost (97 EUR/MWh), fcev_vehicle_premium,\n"
         "h2_station_capex/lifetime/maintenance/electricity, discount_rate;  schema: lib/validation/config/sector.py", GREY_PALE),
        ("prepare_sector_network.py\nadd_land_transport()\n→ _add_land_transport_endogenous()", "per node: land transport bus; BEV / FCEV / ICE powertrain links (p_min_pu = p_max_pu = F_k / max F_k,\n"
         "efficiency 0, lifetime 15); BEV charger (capital cost), EV battery store, V2G; H2 refuelling station.\n"
         "writes columns  lt_peak (all powertrains), lt_ratio (charger, store, V2G), lt_ice_min / lt_ice_max (ICE)", GREEN_PALE),
        ("add_existing_baseyear.py\nadd_existing_land_transport()", "base year only: existing ICE fleet as vintage links by build year (car_ages.csv from the ACEA report,\n"
         "grouped as in PR #960: y // 5 * 5 + 4), fixed p_nom, same driving profile, 15-year lifetime", BLUE_PALE),
        ("add_brownfield.py  (standard)\n+ set_land_transport_ice_bounds()", "previous horizon's links copied as fixed capacities (incl. lt_* columns and time series);\n"
         "retired when build_year + lifetime ≤ year → the fleet turns over with the vehicle lifetime", BLUE_PALE),
        ("_helpers.py\nset_land_transport_ice_bounds()", "new ICE link: p_nom_min / p_nom_max = lt_ice_min / lt_ice_max − existing ICE p_nom at the node;\n"
         "called after prepare, add_existing_baseyear and add_brownfield", ORANGE_PALE),
        ("solve_network.py  extra_functionality\nadd_land_transport_share_constraints()\nadd_land_transport_ratio_constraints()",
         "Σ_k p_nom_k / lt_peak_k = 1 − Σ_vintages p_nom / lt_peak   per node\n"
         "p_nom(charger), e_nom(EV battery), p_nom(V2G) = lt_ratio · p_nom(new BEV)   (BEV found via its EV battery bus)", YELLOW_PALE),
    ]
    h, gap, y = 0.13, 0.025, 0.97
    for i, (title, body, fc) in enumerate(steps):
        y0 = y - h
        box(ax, 0.01, y0, 0.29, h, title, fc=fc, ec=INK2, fs=8, weight="bold")
        box(ax, 0.32, y0, 0.67, h, body, fc="white", ec=GREY, fs=7.6, ha="left")
        if i < len(steps) - 1:
            arrow(ax, 0.155, y0, 0.155, y0 - gap)
        y = y0 - gap
    ax.text(0.01, 0.015, "Data (text_docs/land_transport_endogenous/): build_existing_vehicle_ages.py (ACEA PDF → car_ages.csv, "
            "truck_ages.csv), charging_heuristic.py (→ 97 EUR/MWh, 3.0 kW per MWh/yr), technology_data_vehicles_2025_2050.csv",
            fontsize=7.4, color=INK2)
    save(fig, "lte_code_map.png")


# ---------------------------------------------------------------------------------------------------------------------
def time_averaging():
    """Synthetic year: error of a 'km demand bus' formulation after 336-h averaging, vs the fuel-profile formulation."""
    h = np.arange(8760)
    temp = 9 - 9 * np.cos(2 * np.pi * (h - 24 * 15) / 8760) + 5 * np.sin(2 * np.pi * (h % 24 - 9) / 24)
    demand = 1 + 0.6 * np.sin(np.pi * np.clip((h % 24 - 6) / 14, 0, 1)) ** 2

    def eff(base, lw, up):
        dd = np.where(temp < 15, lw / 100 * (15 - temp), np.where(temp > 20, up / 100 * (temp - 20), 0.0))
        return base / (1 + dd)

    effs = {"BEV": eff(53.19, 0.98, 0.63), "ICE": eff(16.07, 0.375, 1.6)}
    blocks = h // 336
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.0), facecolor="white")
    for name, e in effs.items():
        fuel = demand / e
        df = pd.DataFrame({"D": demand, "F": fuel, "e": e, "b": blocks}).groupby("b").mean()
        km_bus = df.F * df.e / df.D - 1           # delivered km / demand - 1 with a km bus
        axes[0].plot(df.index, 100 * km_bus, marker="o", ms=3, lw=1.6, color=C_EV if name == "BEV" else C_ICE, label=name)
    axes[0].axhline(0, color=INK2, lw=0.8)
    axes[0].set_title("A  km demand bus: km delivered − demand per 2-week snapshot\n    (synthetic year, PyPSA-Eur temperature correction)", fontsize=9, loc="left")
    axes[0].set_ylabel("%"); axes[0].set_xlabel("snapshot (336 h)")
    axes[0].legend(frameon=False, fontsize=8)
    # right: the cross-powertrain consequence
    df = pd.DataFrame({"D": demand, "b": blocks, **{k: demand / v for k, v in effs.items()},
                       **{f"e_{k}": v for k, v in effs.items()}}).groupby("b").mean()
    s = 0.5
    km = s * df.BEV * df.e_BEV + (1 - s) * df.ICE * df.e_ICE
    axes[1].plot(df.index, 100 * (km / df.D - 1), marker="o", ms=3, lw=1.6, color=ORANGE, label="km bus, 50/50 BEV/ICE")
    axes[1].plot(df.index, 0 * df.D, lw=2, color=GREEN, label="fuel profiles (this branch): exact by construction")
    axes[1].axhline(0, color=INK2, lw=0.8)
    axes[1].set_title("B  small, but with fixed profiles and an exact balance\n    any mismatch makes the model infeasible", fontsize=9, loc="left")
    axes[1].set_xlabel("snapshot (336 h)")
    axes[1].legend(frameon=False, fontsize=8, loc="upper left")
    for a in axes:
        a.spines[["top", "right"]].set_visible(False)
        a.grid(axis="y", color=GREY_PALE)
    fig.tight_layout()
    save(fig, "lte_time_averaging.png")


# ---------------------------------------------------------------------------------------------------------------------
def results():
    """Test results with early retirement and the market cap (figures/lte_retire.csv, cluster/lte_retire.py)."""
    f = OUT / "lte_retire.csv"
    if not f.exists():
        print("no", f, "- skipping results figure")
        return
    d = pd.read_csv(f)
    fast = [5, 28, 61, 89, 100, 100]
    slow = [5, 20, 45, 70, 85, 100]
    fig, axes = plt.subplots(1, 3, figsize=(12.5, 3.6), facecolor="white")
    titles = {"lte_endogenous": "A  lte_endogenous (unlimited imports, free choice)",
              "lte_early": "B  lte_early (independence 2036, free choice)",
              "lte_regression": "C  lte_regression (slow path pinned)"}
    for ax, run in zip(axes, ["lte_endogenous", "lte_early", "lte_regression"]):
        x = d[d.run == run].set_index("year")
        yrs = x.index.values
        ax.bar(yrs, 100 * x["BEV"], width=3.2, color=C_EV, edgecolor="white", label="BEV")
        ax.bar(yrs, 100 * x["FCEV"], bottom=100 * x["BEV"], width=3.2, color=C_FC, edgecolor="white", label="FCEV")
        ax.bar(yrs, 100 * x["ICE"], bottom=100 * (x["BEV"] + x["FCEV"]), width=3.2, color=C_ICE, edgecolor="white", label="ICE")
        if "retired early" in x:
            r = x["retired early"].fillna(0)
            ax.bar(yrs, 100 * r, bottom=100 * (1 - x["ICE"]) - 100 * r, width=3.2, color="none", edgecolor=ORANGE,
                   hatch="///", lw=0, label="retired early this horizon")
        H = [2025, 2030, 2035, 2040, 2045, 2050]
        ax.plot(H, fast, color=INK, ls=":", lw=1.2, marker="_", ms=9, label="paper fast path (ZEV)")
        ax.plot(H, slow, color=INK, ls="--", lw=1.0, marker="_", ms=9, label="paper slow path (ZEV)")
        if run == "lte_regression":
            ax.text(2050, 50, "2050\ninfeasible:\npinned 100 %\nvs market cap", ha="center", fontsize=7, color=ORANGE)
        ax.set_title(titles[run], fontsize=9, loc="left")
        ax.set_ylim(0, 100)
        ax.set_xticks(H)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("% of distance driven")
    h, l = axes[2].get_legend_handles_labels()
    fig.legend(h, l, frameon=False, fontsize=7.5, loc="lower center", ncol=6, bbox_to_anchor=(0.5, -0.08))
    fig.tight_layout()
    save(fig, "lte_results.png")

# ---------------------------------------------------------------------------------------------------------------------
def turnover():
    """Fleet turnover: lower bound (maximum age), upper bound (market cap), peaks, and early retirement at a cost."""
    d = pd.read_csv(HERE / "car_ages.csv", index_col=0)
    sh = d.iloc[:, :-2]
    sh.columns = sh.columns.astype(int)
    sh = sh.div(sh.sum(axis=1), axis=0)
    w = d["Total"] / d["Total"].sum()
    eu = sh.mul(w, axis=0).sum()                                   # ACEA, PR #960 processing, fleet-weighted
    grp = eu.groupby(lambda y: min(y // 5 * 5 + 4, 2024)).sum()   # model build-year groups
    H = [2025, 2030, 2035, 2040, 2045, 2050]
    CAP = 17e6 / 305.5e6 * 5 * 100                                 # % of the fleet per 5-year horizon

    def mustrun(L):                                                # no early retirement: new = aged out
        g = grp * 95.0
        g[2024] += 5.0                                             # BEVs of 2025 (all young)
        drop = g[[b for b in g.index if b + L <= 2025]].sum()
        g = g[[b for b in g.index if b + L > 2025]]
        coh, rows = {2025: drop}, [drop]
        for t in H[1:]:
            f = g[[b for b in g.index if b + L <= t]].sum() + sum(v for h, v in coh.items() if h + L <= t)
            g = g[[b for b in g.index if b + L > t]]
            coh = {h: v for h, v in coh.items() if h + L > t}
            coh[t] = f
            rows.append(f)
        return rows

    def design(L=20):                                              # early retirement at a cost, cap = max(cap, aged out)
        ice = grp * 95.0
        bev = pd.Series({2024: 5.0})
        coh = {}                                                   # model-built ZEV cohorts
        forced_l, early_l, zev_l = [0.0], [0.0], [5.0]
        for t in H[1:]:
            f_ice = ice[[b for b in ice.index if b + L <= t]].sum()
            f_bev = bev[[b for b in bev.index if b + L <= t]].sum() + sum(v for h, v in coh.items() if h + L <= t)
            ice = ice[[b for b in ice.index if b + L > t]]
            bev = bev[[b for b in bev.index if b + L > t]]
            coh = {h: v for h, v in coh.items() if h + L > t}
            forced = f_ice + f_bev
            upper = max(CAP, forced)
            early = min(upper - forced, ice.sum())
            left = early
            for b in sorted(ice.index):                            # oldest combustion cars first
                take = min(ice[b], left)
                ice[b] -= take
                left -= take
            coh[t] = forced + early                                # all new vehicles zero-emission
            forced_l.append(forced)
            early_l.append(early)
            zev_l.append(100.0 - ice.sum())
        return forced_l, early_l, zev_l

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 3.9), facecolor="white", gridspec_kw={"width_ratios": [0.75, 1.25, 1.25]})
    ax = axes[0]
    labels = ["2005-09", "2010-14", "2015-19", "2020-22"]
    ax.bar(labels, 100 * grp.values, color=C_ICE_OLD, edgecolor="white")
    for i, v in enumerate(100 * grp.values):
        ax.text(i, v + 0.8, f"{v:.0f}%", ha="center", fontsize=8)
    ax.set_title("A  Fleet in 2025 by build year\n    (ACEA 2024, PR #960 processing)", fontsize=9, loc="left")
    ax.set_ylabel("% of the fleet")
    ax.set_ylim(0, 50)

    ax = axes[1]
    x = np.arange(len(H))
    m15, m20 = mustrun(15), mustrun(20)
    for off, vals, c, lab in ((-0.2, m15, "#9a9a9a", "maximum age 15 y (PR #960)"), (0.2, m20, "#4d4d4d", "maximum age 20 y")):
        bars = ax.bar(x + off, vals, width=0.38, color=c, edgecolor="white", label=lab)
        for xi, v in zip(x + off, vals):
            if v > CAP + 0.5:
                ax.text(xi, v + 1, f"{v:.0f}", ha="center", fontsize=7.5, color=ORANGE, weight="bold")
    ax.bar(x[0] - 0.2, m15[0], width=0.38, color="none", edgecolor="#555", hatch="///", lw=0)
    ax.axhline(CAP, color=BLUE, lw=1.6, ls="--")
    ax.text(5.45, CAP + 1, "17 M new cars/yr (2019 peak ≈ 16 M)", color=BLUE, fontsize=7.5, ha="right")
    ax.annotate("cars older than 15 y replaced\nat once in the base year", xy=(-0.2, m15[0]), xytext=(0.35, 50),
                fontsize=7, color=INK2, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.7))
    ax.set_xticks(x, [str(h) for h in H])
    ax.set_ylim(0, 62)
    ax.set_ylabel("% of the fleet retired (= new vehicles)")
    ax.set_title("B  Without early retirement: new vehicles = cars reaching the\n    maximum age (lower bound); peaks above the market (orange)", fontsize=9, loc="left")
    ax.legend(frameon=False, fontsize=7.5, loc="upper right", bbox_to_anchor=(1.0, 0.86))

    ax = axes[2]
    FLOOR, CAPR = 4.4 * 5, 5.3 * 5                                  # % of the fleet per horizon (renewal_min, renewal_max)
    ax.bar(x[1:], [FLOOR] * 5, width=0.6, color="#4d4d4d", edgecolor="white",
           label="floor 4.4 %/yr: normal turnover, oldest first (≈ free)")
    ax.bar(x[1:], [CAPR - FLOOR] * 5, bottom=[FLOOR] * 5, width=0.6, color=ORANGE_PALE, edgecolor=ORANGE, hatch="//",
           label="faster renewal up to the cap 5.3 %/yr: residual value paid")
    ax.axhline(CAPR, color=BLUE, lw=1.6, ls="--")
    ax2 = ax.twinx()
    zf = [min(100, 5 + FLOOR * k) for k in range(6)]
    zc = [min(100, 5 + CAPR * k) for k in range(6)]
    ax2.plot(x, zf, color=GREEN, marker="o", ms=4, lw=1.6, label="ZEV share at the floor (all new ZEV)")
    ax2.plot(x, zc, color=GREEN, marker="o", ms=4, lw=1.0, ls="--", label="ZEV share at the cap")
    ax2.plot(x, [5, 28, 61, 89, 100, 100], color=INK, ls=":", lw=1.2, label="paper fast path")
    ax2.set_ylim(0, 105)
    ax2.set_ylabel("zero-emission share, %", color=GREEN)
    ax2.spines[["top"]].set_visible(False)
    ax.set_xticks(x, [str(h) for h in H])
    ax.set_ylim(0, 62)
    ax.set_ylabel("% of the fleet renewed per horizon")
    ax.set_title("C  This branch: renewal between a floor (normal turnover)\n    and a cap (vehicle market); no age waves", fontsize=9, loc="left")
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, frameon=False, fontsize=6.6, loc="upper left")
    for a in axes:
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    save(fig, "lte_turnover.png")


if __name__ == "__main__":
    concept()
    code_map()
    time_averaging()
    turnover()
    results()
