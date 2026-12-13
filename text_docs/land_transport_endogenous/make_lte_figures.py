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
    box(ax, 0.17, 0.50, 0.14, 0.06, "BEV charger (30 y)\ncost: charging infra.", fc=YELLOW_PALE, ec=YELLOW, fs=7.4)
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
    box(ax, 0.55, 0.05, 0.17, 0.07, "ICE vintages (existing fleet)\nACEA ages, max. age 20 y (soft)", fc=GREY_PALE, ec=C_ICE, lw=1.2, fs=7.4, ls="--")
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
    label(ax, 0.33, 0.462, "chargers ≥ cars × 11 kW × BEV share (all cohorts); store, V2G = lt_ratio × their BEV cohort", color="#8a6a00", fs=7.0)
    save(fig, "lte_concept.png")


# ---------------------------------------------------------------------------------------------------------------------
def tag(ax, x, y, text, kind, w=0.19, fs=6.6):
    """Cost tag under a component: capital (capital_cost), marginal (marginal_cost), objective (extra term in
    solve_network), none (no cost on the component)."""
    fc, ec = {"capital": (YELLOW_PALE, YELLOW), "marginal": (PINK_PALE, PINK), "objective": (ORANGE_PALE, ORANGE),
              "none": (GREY_PALE, GREY)}[kind]
    box(ax, x, y, w, 0.04, text, fc=fc, ec=ec, lw=0.9, fs=fs)


def components():
    """All PyPSA components of endogenous land transport at one node, and where each cost enters."""
    fig, ax = new_ax(13.5, 9.0)
    ax.text(0.01, 0.99, "Endogenous land transport: PyPSA components of one node (prepare_sector_network, "
            "_add_land_transport_endogenous) and where the costs enter", fontsize=10.5, weight="bold", va="top")
    for i, (k, t) in enumerate((("capital", "capital_cost (per MW and year)"), ("marginal", "marginal_cost (per MWh)"),
                                ("objective", "extra objective term (solve_network)"), ("none", "no cost"))):
        tag(ax, 0.01 + i * 0.2, 0.905, t, k, w=0.185, fs=7)
    ax.text(0.82, 0.925, "bold box: Bus\n(Link), (Store): component type", fontsize=7, color=INK2, va="center")
    yE, yH, yO = 0.77, 0.44, 0.22                     # rows: electricity, hydrogen, oil
    T1, T2 = 0.058, 0.103                             # offsets of the first and second cost tag below a box
    BW, BH = 0.12, 0.075
    # energy buses of the rest of the model
    for y, t in ((yE, "AC bus\n(low voltage, node)"), (yH, "H2 bus"), (yO, "oil bus\n(EU or regional)")):
        box(ax, 0.01, y, BW, BH, t, weight="bold", fs=7.8)
        ax.text(0.07, y - 0.022, "fuel price: rest of the model", fontsize=6.4, color=INK2, ha="center", style="italic")
    box(ax, 0.01, 0.06, BW, 0.06, "co2 atmosphere", weight="bold", fs=7.4)
    # infrastructure links
    LX, LW = 0.165, 0.19
    box(ax, LX, yE, LW, BH, "BEV charger (Link)\nAC → EV battery, η 0.9\np_max_pu: plugged-in share", fs=7)
    tag(ax, LX, yE - T1, "74 €/MWh × E_BEV / P_full;  life 30 y", "capital")
    yV = yE - 0.165
    box(ax, LX, yV, LW, 0.065, "V2G (Link)\nEV battery → AC, η 0.9", fs=7)
    tag(ax, LX, yV - 0.05, "none (as add_EVs)", "none")
    box(ax, LX, yH, LW, BH + 0.01, "H2 refuelling (Link)\nH2 → H2 refuelling (bus1)\nAC −0.09 per MWh H2 (bus2)", fs=7)
    tag(ax, LX, yH - T1 + 0.005, "station capex, annuity;  life 30 y", "capital")
    tag(ax, LX, yH - T2 + 0.005, "maintenance 0.3 €/kg ≈ 9 €/MWh", "marginal")
    box(ax, LX, yO, LW, BH + 0.01, "land transport oil (Link)\noil → land transport oil (bus1)\nCO2 → co2 atmosphere (bus2)", fs=7)
    tag(ax, LX, yO - T1 + 0.005, "none (upstream PyPSA-Eur)", "none")
    arrow(ax, 0.13, yE + 0.035, LX, yE + 0.035)
    arrow(ax, LX, yV + 0.03, 0.10, yE - 0.03, rad=-0.2)
    arrow(ax, 0.13, yH + 0.04, LX, yH + 0.04)
    arrow(ax, 0.045, yE - 0.03, 0.045, yH + 0.085, ls="--", color=GREY)
    label(ax, 0.045, yH + 0.15, "electricity\n(bus2)", fs=6.4)
    arrow(ax, 0.13, yO + 0.04, LX, yO + 0.04)
    arrow(ax, LX + 0.02, yO - 0.06, 0.10, 0.125, color=GREY)
    # intermediate buses
    MX, MW = 0.39, 0.12
    box(ax, MX, yE, MW, BH, "EV battery bus", weight="bold", fs=7.6)
    yS = yE - 0.16
    box(ax, MX, yS, MW, 0.075, "EV battery (Store)\ne_min_pu: SOC at 7 am\nsmart charging", fs=6.8)
    tag(ax, MX, yS - T1 + 0.005, "none (as add_EVs)", "none", w=MW)
    box(ax, MX, yH, MW, BH, "H2 refuelling bus", weight="bold", fs=7.6)
    box(ax, MX, yO, MW, BH, "land transport\noil bus", weight="bold", fs=7.6)
    arrow(ax, LX + LW, yE + 0.035, MX, yE + 0.035)
    arrow(ax, MX + 0.02, yE, LX + LW, yV + 0.04, rad=-0.1)
    ax.plot([MX + MW / 2, MX + MW / 2], [yE, yS + 0.075], color=INK2, lw=1)
    arrow(ax, LX + LW, yH + 0.04, MX, yH + 0.04)
    arrow(ax, LX + LW, yO + 0.04, MX, yO + 0.04)
    # powertrain links, one per cohort
    PX, PW = 0.555, 0.22

    def stack(y, title, body, color):
        for k in (2, 1):
            box(ax, PX + 0.008 * k, y + 0.012 * k, PW, 0.08, "", fc="white", ec=color, lw=1.0)
        box(ax, PX, y, PW, 0.08, title + "\n" + body, fc="white", ec=color, lw=2.0, fs=6.9)

    stack(yE, "land transport EV-<build year> (Link), one per cohort",
          "EV battery → land transport, efficiency 0\np_min_pu = p_max_pu = F_EV(t) / max F_EV", C_EV)
    tag(ax, PX, yE - T1, "vehicle: none (BEV price = ICE price)", "none", w=PW)
    tag(ax, PX, yE - T2, "retired before 20 y: residual value", "objective", w=PW)
    stack(yH, "land transport fuel cell-<build year> (Link)",
          "H2 refuelling → land transport, efficiency 0\np_min_pu = p_max_pu = F_FC(t) / max F_FC", C_FC)
    tag(ax, PX, yH - T1, "FCEV − ICE vehicle premium (tech-data)", "capital", w=PW)
    tag(ax, PX, yH - T2, "retired before 20 y: residual value", "objective", w=PW)
    stack(yO, "land transport ICE-<build year> (Link), incl. existing\nfleet groups 2010, 2015, 2020, 2024 (ACEA ages)",
          "land transport oil → land transport, efficiency 0, profile", C_ICE)
    tag(ax, PX, yO - T1, "vehicle: none (reference)", "none", w=PW)
    tag(ax, PX, yO - T2, "retired before 20 y: residual value", "objective", w=PW)
    arrow(ax, MX + MW, yE + 0.04, PX, yE + 0.04)
    arrow(ax, MX + MW, yH + 0.04, PX, yH + 0.04)
    arrow(ax, MX + MW, yO + 0.04, PX, yO + 0.04)
    # land transport bus
    box(ax, 0.83, 0.42, 0.16, 0.17, "land transport bus\n(carrier 'land transport')\nno load: every link into\nit has efficiency 0;\nit groups the cohorts\nof the node",
        weight="bold", fs=7.2)
    for y in (yE + 0.04, yH + 0.04, yO + 0.04):
        arrow(ax, PX + PW + 0.018, y, 0.83, 0.505, color=GREY, lw=0.9)
    # constraints
    box(ax, 0.30, 0.005, 0.69, 0.095, "", fc=GREEN_PALE, ec=GREEN)
    ax.text(0.31, 0.093, "Constraints per node (solve_network, extra_functionality)", fontsize=7.4, weight="bold", va="top")
    ax.text(0.31, 0.072, "1  Σ cohorts p_nom / max F = 1  (shares add up to one)\n"
            "2  zero-emission min / max as bounds on the ICE share\n"
            "3  new vehicles ≤ 6 %/yr × years  (market cap)\n"
            "4  overdue cohorts (≥ 20 y) retire for free, up to the cap", fontsize=6.9, va="top", linespacing=1.35)
    ax.text(0.64, 0.072, "5  retired = p_nom_max − p_nom ≥ 0; residual value × retired in the objective\n"
            "6  Σ chargers (all build years) ≥ cars × 11 kW × BEV share (all cohorts)\n"
            "7  EV battery store, V2G = lt_ratio × p_nom of their BEV cohort\n"
            "     (they retire with it; chargers stay, 30 y)", fontsize=6.9, va="top", linespacing=1.35)
    save(fig, "lte_components.png")


# ---------------------------------------------------------------------------------------------------------------------
def code_map():
    fig, ax = new_ax(11.5, 7.2)
    steps = [
        ("config/config.default.yaml\nsector: land_transport_endogenous", "options: enable (false), electric, fuel_cell, ice, max/min_zero_emission_share, vehicle_lifetime (20),\n"
         "max_age_extension (5), renewal_max (6 %/yr), early_retirement, residual_value_life (20), car_ages_file,\n"
         "charging_infrastructure_cost (74 EUR/MWh), charger_lifetime (30), H2 station, discount_rate;  schema: sector.py", GREY_PALE),
        ("prepare_sector_network.py\nadd_land_transport()\n→ _add_land_transport_endogenous()", "per node: land transport bus; BEV / FCEV / ICE powertrain links (p_min_pu = p_max_pu = F_k / max F_k,\n"
         "efficiency 0, lifetime 20 + 5); BEV charger (capital cost, 30 y), EV battery store, V2G; H2 refuelling station.\n"
         "columns lt_peak, lt_max_age, lt_renew_max, lt_price, lt_value_life, lt_ratio, lt_charger_full, lt_ice_min/max", GREEN_PALE),
        ("add_existing_baseyear.py\nadd_existing_land_transport()", "base year only: existing ICE fleet as vintage links (car_ages.csv, ACEA), groups aligned with the horizons\n"
         "(2006-10 → 2010, ..., 2021-24 → 2024); cars 20 y or older (2005 and before) retired in the base year", BLUE_PALE),
        ("add_brownfield.py\n+ set_land_transport_retirement()", "previous horizon's links copied as fixed capacities, removed at build_year + lifetime (backstop);\n"
         "then existing cohorts retirable: overdue (≥ 20 y) for free, younger at their residual value (lt_retire_now);\n"
         "EV batteries and V2G of retirable BEV cohorts retirable with them; market cap of the horizon (lt_renew_max_share)", BLUE_PALE),
        ("solve_network.py  extra_functionality\nshare, ice, renewal,\nretirement_cost, ratio", "Σ shares = 1;  ICE bounds;  new ≤ cap;  overdue retire up to the cap (soft maximum age);\n"
         "retired = p_nom_max − p_nom with lt_retire_now × retired in the objective;\n"
         "Σ chargers ≥ cars × 11 kW × BEV share of all cohorts;  EV battery, V2G = lt_ratio × their BEV cohort", YELLOW_PALE),
    ]
    h, gap, y = 0.155, 0.03, 0.97
    for i, (title, body, fc) in enumerate(steps):
        y0 = y - h
        box(ax, 0.01, y0, 0.29, h, title, fc=fc, ec=INK2, fs=8, weight="bold")
        box(ax, 0.32, y0, 0.67, h, body, fc="white", ec=GREY, fs=7.6, ha="left")
        if i < len(steps) - 1:
            arrow(ax, 0.155, y0, 0.155, y0 - gap)
        y = y0 - gap
    ax.text(0.01, 0.015, "Data (text_docs/land_transport_endogenous/): build_existing_vehicle_ages.py (ACEA PDF → car_ages.csv, "
            "truck_ages.csv), charging_heuristic.py (→ 74 EUR/MWh at 30 y, 3.0 kW per MWh/yr), technology_data_vehicles_2025_2050.csv",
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
    """Fleet turnover: fleet groups of 2025, waves of a hard maximum age, and this branch's soft maximum age."""
    d = pd.read_csv(HERE / "car_ages.csv", index_col=0)
    sh = d.iloc[:, :-2]
    sh.columns = sh.columns.astype(int)
    sh = sh.div(sh.sum(axis=1), axis=0)
    w = d["Total"] / d["Total"].sum()
    eu = sh.mul(w, axis=0).sum().sort_index() * 100                # ACEA, PR #960 processing, fleet-weighted, %
    grp = eu.groupby(lambda y: min(2025 - 5 * ((2025 - y) // 5), 2024)).sum()   # groups aligned with the horizons
    H = [2025, 2030, 2035, 2040, 2045, 2050]
    HS = H[1:] + [2055, 2060]
    CAP = 6.0 * 5                                                   # % of the fleet per horizon (renewal_max 6 %/yr)

    def run(L, soft):
        """Cohorts reach the maximum age L; hard: all retire, the cap is raised; soft: they retire as far as the cap
        allows, the rest drives on. New vehicles replace exactly what retires (the floor is 0)."""
        co = {b: v * 0.95 for b, v in grp.items() if b + L > 2025}
        co[2024] = co.get(2024, 0) + 5.0                            # BEVs of 2025
        co[2025] = 100 - sum(co.values())                           # replaces the cars at or over L in 2025
        ret, late = [co[2025]], [0.0]
        for t in HS:
            due = sum(v for b, v in co.items() if b + L <= t)
            r = min(due, CAP) if soft else due
            left = r
            for b in sorted(co):                                    # overdue, then oldest first
                take = min(co[b], left)
                co[b] -= take
                left -= take
            ret.append(r)
            late.append(due - r)
            co[t] = r
        return ret, late

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 3.9), facecolor="white", gridspec_kw={"width_ratios": [0.8, 1.2, 1.3]})
    ax = axes[0]
    labels = ["≤2005", "2006-10", "2011-15", "2016-20", "2021-24"]
    vals = grp.values
    ax.bar(labels, vals, color=[ORANGE] + [C_ICE_OLD] * 4, edgecolor="white")
    for i, v in enumerate(vals):
        ax.text(i, v + 0.8, f"{v:.0f}%", ha="center", fontsize=8)
    ax.text(0, vals[0] + 5, "20 y or older:\nretired in 2025", ha="center", fontsize=7, color=ORANGE)
    ax.set_title("A  Fleet in 2025 by build year, groups aligned\n    with the horizons (ACEA 2024, PR #960 processing)", fontsize=9, loc="left")
    ax.set_ylabel("% of the fleet")
    ax.set_ylim(0, 40)
    ax.tick_params(axis="x", labelsize=7.5)

    ax = axes[1]
    xs = np.arange(len(H) + 2)
    lab = [str(h) for h in [2025] + HS]
    h15, _ = run(15, False)
    h20, _ = run(20, False)
    for off, vals, c, lb in ((-0.2, h15, "#9a9a9a", "maximum age 15 y (PR #960)"), (0.2, h20, "#4d4d4d", "maximum age 20 y")):
        ax.bar(xs + off, vals, width=0.38, color=c, edgecolor="white", label=lb)
        for xi, v in zip(xs + off, vals):
            if v > CAP + 0.5:
                ax.text(xi, v + 1, f"{v:.0f}", ha="center", fontsize=7.2, color=ORANGE, weight="bold")
    ax.axhline(CAP, color=BLUE, lw=1.6, ls="--")
    ax.text(xs[-1] + 0.45, CAP + 1, "cap 6 %/yr (road fleet record 5.0 %/yr)", color=BLUE, fontsize=7.3, ha="right")
    ax.set_xticks(xs, lab)
    ax.set_ylim(0, 62)
    ax.set_ylabel("% of the fleet renewed per horizon")
    ax.set_title("B  Hard maximum age: every vehicle reaching it\n    must go; waves above the market (orange)", fontsize=9, loc="left")
    ax.legend(frameon=False, fontsize=7.3, loc="upper left")

    ax = axes[2]
    r20, late20 = run(20, True)
    ax.bar(xs, r20, width=0.6, color="#4d4d4d", edgecolor="white", label="overdue vehicles retired (free) = new vehicles")
    ax.bar(xs, late20, bottom=r20, width=0.6, color="white", edgecolor=ORANGE, hatch="///",
           label="overdue, driving on into the next horizon")
    room = [max(CAP - r, 0) if i > 0 else 0 for i, r in enumerate(r20)]
    ax.bar(xs, room, bottom=r20, width=0.6, color=YELLOW_PALE, edgecolor=YELLOW, lw=0.6, alpha=0.8,
           label="room for early retirement (residual value)")
    ax.axhline(CAP, color=BLUE, lw=1.6, ls="--")
    for xi, v in zip(xs, late20):
        if v > 0.5:
            ax.text(xi, CAP + v + 1, f"+{v:.0f}", ha="center", fontsize=7.2, color=ORANGE)
    ax.set_xticks(xs, lab)
    ax.set_ylim(0, 62)
    ax.set_ylabel("% of the fleet renewed per horizon")
    ax.set_title("C  This branch: soft maximum age 20 y, cap 6 %/yr;\n    overdue vehicles leave first, as fast as the market allows", fontsize=9, loc="left")
    ax.legend(frameon=False, fontsize=6.8, loc="upper left")
    for a in axes:
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    save(fig, "lte_turnover.png")


if __name__ == "__main__":
    components()
    concept()
    code_map()
    time_averaging()
    turnover()
    results()
