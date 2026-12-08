"""
Per-carrier energy-security limits, import-allowance formulation
(2026-11-24; replaces the self-sufficiency-share formulation L = P/f).

For each fossil carrier c (gas, oil, hard coal, lignite):

    L_c(t) = P_c(t) + M_c(t)
    M_c(t) = M_c(2025) + [M_c^target - M_c(2025)] * s((t-2025)/25)
    M_c(2025) = C_c(2024) - P_c(2025)            (today's imports)
    M_c^target = P_c(2050) * (1/f_target - 1)    (imports allowed in 2050)
    s(x) = 3x^2 - 2x^3

P_c is the European-safe production (Norway, UK, EU coal and lignite) and
C_c the 2024 gross inland consumption. The limit equals today's use in 2025
and the target in 2050; in between, the IMPORT volume follows the smooth
curve, so depletion of the secure supply reduces the limit one-to-one
(not amplified by 1/f as in L = P/f). The self-sufficiency share
f_c(t) = P_c(t) / L_c(t) is a derived quantity.

Solid biomass: domestic biomass (ENSPRESO medium, one resource) is limited
only by its potential; imports start from today's real extra-EU imports
(21.5 TWh of wood pellets in 2024) and decline in proportion to the total
fossil import allowance of the same target.

Writes energy_limit_per_carrier.png and energy_limit_per_carrier_stacked.png
and prints the config values (MtCO2/yr for the fossil carriers, TWh/yr for
biomass imports) for the 100 % and 60 % targets.

Usage: python3 build_energy_limit_per_carrier.py [out_dir]
"""
import contextlib
import io
import os
import sys

import matplotlib.pyplot as plt
import numpy as np
import yaml

out_dir = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(out_dir, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))

with open(os.path.join(HERE, "..", "..", "..", "..", "config", "plotting.default.yaml")) as f:
    TECH_COLORS = yaml.safe_load(f)["plotting"]["tech_colors"]

# secure-production curves and biomass potentials from the sibling script
_g = {"__file__": os.path.join(HERE, "build_fossil_supply_security.py")}
with open(_g["__file__"]) as f, contextlib.redirect_stdout(io.StringIO()):
    exec(compile(f.read(), _g["__file__"], "exec"), _g)

YEARS = [2025, 2030, 2035, 2040, 2045, 2050]
years_fine = np.linspace(2025, 2050, 101)
TARGETS = {"100%": 1.0, "60%": 0.6}
TARGET_STYLE = {"100%": "-", "60%": "--"}

SECURE_TWH = {
    "gas": lambda y: (_g["no_gas_energy_mwh"](y) + _g["uk_gas_energy_mwh"](y)) / 1e6,
    "oil": lambda y: (_g["no_oil_energy_mwh"](y) + _g["uk_oil_energy_mwh"](y)) / 1e6,
    "coal": lambda y: _g["hard_coal_energy_mwh"](y) / 1e6,
    "lignite": lambda y: _g["lignite_energy_mwh"](y) / 1e6,
}
FOSSIL = ["gas", "oil", "coal", "lignite"]
LABEL = {"gas": "Natural gas", "oil": "Oil", "coal": "Hard coal", "lignite": "Lignite",
         "biomass": "Solid biomass"}
COLOR = {"gas": TECH_COLORS.get("gas", "#e05b09"), "oil": TECH_COLORS.get("oil", "#c9c9c9"),
         "coal": TECH_COLORS.get("coal", "#545454"), "lignite": TECH_COLORS.get("lignite", "#826837"),
         "biomass": TECH_COLORS.get("solid biomass", "#baa741")}
INTENSITY = {"gas": 0.198, "oil": 0.2571, "coal": 0.3361, "lignite": 0.4069}

# 2024 gross inland consumption, TWh (Eurostat nrg_bal_c, UK via DESNZ DUKES
# 1.1.1, Western Balkans 2023; see literature/eurostat_desnz_GIC_fossil_2024_scope.csv)
CONSUMPTION_2024_TWH = {"gas": 3878.7, "oil": 6432.9, "coal": 861.9, "lignite": 626.7}

# biomass: domestic potential (one resource) and today's extra-EU imports
BIO = _g["BIOMASS_POTENTIAL_TWH"]
_bio_years = sorted(BIO)
_bio_vals = [BIO[y]["sustainable"] + BIO[y]["unsustainable"] for y in _bio_years]
BIOMASS_IMPORTS_2024_TWH = 21.5  # extra-EU wood pellet imports 2024 (USDA 2025), 4.48 Mt at 4.8 MWh/t


def biomass_domestic(y):
    return float(np.interp(max(y, _bio_years[0]), _bio_years, _bio_vals))


def smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return 3 * x**2 - 2 * x**3


def imports(y, c, target):
    m0 = CONSUMPTION_2024_TWH[c] - SECURE_TWH[c](2025)
    mt = SECURE_TWH[c](2050) * (1 / target - 1)
    return m0 + (mt - m0) * smoothstep((y - 2025) / 25)


def limit(y, c, target):
    return SECURE_TWH[c](y) + imports(y, c, target)


def share(y, c, target):
    return SECURE_TWH[c](y) / limit(y, c, target)


def fossil_import_ratio(y, target):
    """Total positive fossil import allowance relative to 2025."""
    tot = lambda yy: sum(max(imports(yy, c, target), 0.0) for c in FOSSIL)
    return tot(y) / tot(2025)


def biomass_imports(y, target):
    return BIOMASS_IMPORTS_2024_TWH * fossil_import_ratio(y, target)


# ---------------------------------------------------------------------------
# Figure 1: one panel per fossil carrier + one for biomass
fig, axes = plt.subplots(3, 2, figsize=(12, 12))
for ax, c in zip(axes.flat[:4], FOSSIL):
    ax.plot(years_fine, [SECURE_TWH[c](y) for y in years_fine], color="black", ls=":", lw=1.5,
            label="European-safe production")
    for tl, t in TARGETS.items():
        ax.plot(years_fine, [limit(y, c, t) for y in years_fine], color=COLOR[c], ls=TARGET_STYLE[tl],
                lw=2.3, label=f"Limit, {tl} self-sufficiency in 2050")
    ax.scatter([2025], [CONSUMPTION_2024_TWH[c]], color="black", zorder=5, s=30, label="Use in 2024")
    for y in YEARS:
        v = limit(y, c, 1.0)
        ax.annotate(f"{v:.0f}", (y, v), textcoords="offset points", xytext=(0, 6), fontsize=7, ha="center")
    ax2 = ax.twinx()
    for tl, t in TARGETS.items():
        ax2.plot(years_fine, [100 * share(y, c, t) for y in years_fine], color="grey", ls=TARGET_STYLE[tl],
                 lw=1, label=f"Self-sufficiency, {tl}")
    ax2.set_ylim(0, 130 if c == "lignite" else 105)
    ax2.set_ylabel("Self-sufficiency (%)", color="grey", fontsize=8)
    ax.set_ylim(0, None)
    ax.set_xlim(2025, 2050)
    ax.set_ylabel("TWh/yr")
    ax.set_title(f"{LABEL[c]} (2025 self-sufficiency {100 * share(2025, c, 1.0):.0f}%)")
    ax.grid(alpha=0.3)
    if c == "gas":
        h1, l1 = ax.get_legend_handles_labels()
        h2, l2 = ax2.get_legend_handles_labels()
        ax.legend(h1 + h2, l1 + l2, fontsize=7, loc="upper right")

ax = axes.flat[4]
ax.plot(years_fine, [biomass_domestic(y) for y in years_fine], color=COLOR["biomass"], lw=2.3,
        label="Domestic potential (ENSPRESO medium)")
ax.set_ylabel("Domestic potential (TWh/yr)")
ax.set_ylim(0, 1800)
ax.set_xlim(2025, 2050)
ax.grid(alpha=0.3)
ax2 = ax.twinx()
for tl, t in TARGETS.items():
    ax2.plot(years_fine, [biomass_imports(y, t) for y in years_fine], color="#8a7d3a", ls=TARGET_STYLE[tl],
             lw=2, label=f"Import limit, {tl}")
ax2.set_ylabel("Import limit (TWh/yr)", color="#8a7d3a")
ax2.set_ylim(0, 25)
h1, l1 = ax.get_legend_handles_labels()
h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, fontsize=7, loc="lower left")
ax.set_title("Solid biomass: domestic potential and import limit")
axes.flat[5].axis("off")
fig.suptitle("Per-carrier security limits: European-safe production plus a declining import allowance",
             fontsize=12)
fig.tight_layout(rect=(0, 0, 1, 0.97))
fig.savefig(f"{out_dir}/energy_limit_per_carrier.png", dpi=150)
plt.close(fig)

# ---------------------------------------------------------------------------
# Figure 2: limits stacked, TWh (left) and MtCO2 (right), 100 % target,
# with the CO2 limit and the process emissions of industry for reference
CO2LIMIT = _g["CO2LIMIT_1P9C"]
PROCESS = {2025: 128.8, 2030: 128.8, 2035: 120.9, 2040: 112.9, 2045: 104.6, 2050: 96.4}  # solved test networks, interpolated
fig, (axl, axr) = plt.subplots(1, 2, figsize=(16, 7))
for ax, unit in [(axl, "TWh/yr"), (axr, "MtCO2/yr")]:
    bottom = np.zeros(len(YEARS))
    carriers = FOSSIL + (["biomass"] if unit == "TWh/yr" else [])
    for c in carriers:
        if c == "biomass":
            vals = np.array([biomass_domestic(y) + biomass_imports(y, 1.0) for y in YEARS])
            lab = "Solid biomass (domestic + imports)"
        else:
            vals = np.array([limit(y, c, 1.0) * (INTENSITY[c] if unit != "TWh/yr" else 1) for y in YEARS])
            lab = LABEL[c]
        ax.bar(YEARS, vals, bottom=bottom, width=3, color=COLOR[c], label=lab)
        for i, y in enumerate(YEARS):
            if vals[i] > 0.03 * max(1, bottom.max() + vals.max()):
                ax.text(y, bottom[i] + vals[i] / 2, f"{vals[i]:.0f}", ha="center", va="center", fontsize=7)
        bottom += vals
    if unit != "TWh/yr":
        pe = np.array([PROCESS[y] for y in YEARS])
        ax.bar(YEARS, pe, bottom=bottom, width=3, color="white", edgecolor="black", hatch="///", lw=0.6,
               label="Process emissions of industry (not limited)")
        bottom += pe
        ax.plot(YEARS, [CO2LIMIT[y] for y in YEARS], "D-", color="purple", lw=2, label="CO2 limit (no LULUCF correction)")
    for i, y in enumerate(YEARS):
        ax.text(y, bottom[i] * 1.01, f"{bottom[i]:.0f}", ha="center", va="bottom", fontsize=8, fontweight="bold")
    ax.set_ylabel(unit)
    ax.set_xticks(YEARS)
    ax.set_xlim(2022, 2053)
    ax.grid(alpha=0.3, axis="y")
    ax.legend(fontsize=8, loc="upper right")
axl.set_title("Energy basis")
axr.set_title("Emissions basis (fossil carriers)")
fig.suptitle("Per-carrier limits stacked, 100% self-sufficiency in 2050", fontsize=12)
fig.tight_layout(rect=(0, 0, 1, 0.96))
fig.savefig(f"{out_dir}/energy_limit_per_carrier_stacked.png", dpi=150)
plt.close(fig)

# ---------------------------------------------------------------------------
print("=== Config values (energy_limit_per_carrier_values in MtCO2/yr; solid_biomass_import.max_amount in TWh/yr) ===")
for tl, t in TARGETS.items():
    print(f"\n-- {tl} --")
    for c in FOSSIL:
        vals = {y: round(limit(y, c, t) * INTENSITY[c], 1) for y in YEARS}
        print(f"  {c}: {vals}")
    print(f"  biomass_import: { {y: round(biomass_imports(y, t), 1) for y in YEARS} }")
    print("  TWh:", {c: [round(limit(y, c, t)) for y in YEARS] for c in FOSSIL})
    print("  share %:", {c: [round(100 * share(y, c, t)) for y in YEARS] for c in FOSSIL})
print("\nsecure TWh:", {c: [round(SECURE_TWH[c](y)) for y in YEARS] for c in FOSSIL})
print("domestic biomass TWh:", [round(biomass_domestic(y)) for y in YEARS])
