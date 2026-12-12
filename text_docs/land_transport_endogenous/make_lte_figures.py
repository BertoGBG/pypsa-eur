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
    f = OUT / "lte_results.csv"
    if not f.exists():
        print("no", f, "- skipping results figure")
        return
    d = pd.read_csv(f)
    fig, axes = plt.subplots(1, 3, figsize=(12.5, 3.6), facecolor="white")
    for ax, run, title in zip(axes[:2], ["lte_regression", "lte_endogenous"],
                              ["A  lte_regression (ZEV share pinned to the slow path)", "B  lte_endogenous (free from 2030)"]):
        x = d[d.run == run].set_index("year")
        bottom = np.zeros(len(x))
        for col, c, lab in (("ICE existing", C_ICE_OLD, "ICE built in earlier horizons"),
                            ("ICE new", C_ICE, "ICE built this horizon"),
                            ("BEV", C_EV, "BEV"), ("FCEV", C_FC, "FCEV")):
            ax.bar(x.index, 100 * x[col], bottom=bottom, width=3.2, color=c, edgecolor="white", lw=1, label=lab)
            bottom += 100 * x[col].values
        for col, ls, lab in (("ZEV slow path", "--", "paper slow path (ui_slow)"), ("ZEV fast path", ":", "paper fast path (ui_fast)")):
            ax.plot(x.index, 100 * (1 - x[col]), color=INK, lw=1.2, ls=ls, marker="_", ms=10, label=f"ICE share, {lab}")
        ax.set_title(title, fontsize=9, loc="left"); ax.set_ylim(0, 100); ax.set_ylabel("% of distance driven")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, frameon=False, fontsize=7.5, loc="lower center", ncol=6, bbox_to_anchor=(0.36, -0.07))
    x = d.pivot(index="year", columns="run", values="objective bn")
    e = d[d.run == "lte_endogenous"].set_index("year")
    for run, c, ls in (("ui_slow", INK2, "--"), ("ui_fast", INK2, ":"), ("lte_regression", BLUE, "-"), ("lte_endogenous", GREEN, "-")):
        if run in x:
            axes[2].plot(x.index, x[run], marker="o", ms=3, color=c, ls=ls, label=run)
    axes[2].plot(e.index, e["objective bn"] - e["charger capex bn"], marker="o", ms=3, color=GREEN, ls="--",
                 label="lte_endogenous without chargers")
    axes[2].set_title("C  system cost per horizon (objective)", fontsize=9, loc="left"); axes[2].set_ylabel("bn EUR/yr")
    axes[2].legend(frameon=False, fontsize=7)
    for a in axes:
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    save(fig, "lte_results.png")


if __name__ == "__main__":
    concept()
    code_map()
    time_averaging()
    results()
