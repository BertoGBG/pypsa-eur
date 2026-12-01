"""
Figures of the core runs (2026-11-26) from core_summary.csv
(analyse_core_runs.py). Usage: python3 plot_core_results.py summary.csv out_dir [19]

Scenario a: climate target only; b: carrier-specific security (curve B);
c: early independency (curve D1); 0: no LULUCF correction, 1: EEA correction.
"""
import os
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml

csv, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
TC = yaml.safe_load(open(os.path.join(HERE, "..", "..", "..", "config", "plotting.default.yaml")))["plotting"]["tech_colors"]
df = pd.read_csv(csv)
df["scen"] = df.run.str[-2]
df["lulucf"] = df.run.str[-1] == "1"
P19 = len(sys.argv) > 3 and sys.argv[3] == "19"
SC = {"a": ("climate target only", "tab:gray"),
      "b": ("imports end with the climate target (C)" if P19 else "imports end with the climate target (B)", "tab:blue"),
      "c": ("early independence (D2)" if P19 else "early independence (D1)", "tab:red")}
SUFFIX = "_19" if P19 else ""
LS = {False: "-", True: "--"}
Y = sorted(df.year.unique())


def lines(ax, col, scale=1.0, ylabel="", title=""):
    for s, (lab, colr) in SC.items():
        for lu in (False, True):
            d = df[(df.scen == s) & (df.lulucf == lu)].sort_values("year")
            if d.empty:
                continue
            ax.plot(d.year, d[col] * scale, color=colr, ls=LS[lu], marker="o", ms=3.5,
                    label=f"{s}: {lab}" + (", LULUCF" if lu else ""))
    ax.set_xticks(Y); ax.grid(alpha=.3); ax.set_ylabel(ylabel); ax.set_title(title, fontsize=10)


# ---- 1: system cost and difference to a
fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 4.6))
lines(a1, "system_cost_bn", ylabel="bn EUR/yr", title="Total annual system cost")
for s in ["b", "c"]:
    for lu in (False, True):
        d = df[(df.scen == s) & (df.lulucf == lu)].set_index("year").system_cost_bn
        ref = df[(df.scen == "a") & (df.lulucf == lu)].set_index("year").system_cost_bn
        diff = (d - ref).dropna()
        cum = (diff * 5).sum()
        a2.plot(diff.index, diff.values, color=SC[s][1], ls=LS[lu], marker="o", ms=3.5,
                label=f"{s}{' LULUCF' if lu else ''}: {cum:.0f} bn EUR over 2025-2050")
a2.axhline(0, color="k", lw=.7); a2.set_xticks(Y); a2.grid(alpha=.3)
a2.set_ylabel("bn EUR/yr"); a2.set_title("Extra cost against scenario a (same LULUCF case)", fontsize=10)
a2.legend(fontsize=7.5); a1.legend(fontsize=7)
fig.tight_layout(); fig.savefig(f"{out}/core_cost{SUFFIX}.png", dpi=170); plt.close(fig)

# ---- 2: fossil use per carrier, stacked, per scenario
FOS = [("oil", "oil"), ("gas", "gas"), ("coal", "coal"), ("lignite", "lignite")]
fig, axes = plt.subplots(2, 3, figsize=(14, 7.5), sharey=True)
for j, s in enumerate(["a", "b", "c"]):
    for i, lu in enumerate((False, True)):
        ax = axes[i, j]
        d = df[(df.scen == s) & (df.lulucf == lu)].set_index("year").sort_index()
        bottom = np.zeros(len(d))
        for c, tc in FOS:
            ax.bar(d.index, d[f"{c}_MtCO2"], 3.2, bottom=bottom, color=TC[tc], label=c, edgecolor="white", lw=.4)
            bottom += d[f"{c}_MtCO2"].values
        ax.set_title(f"{s}{', LULUCF' if lu else ''}: {SC[s][0]}", fontsize=9.5)
        ax.set_xticks(Y); ax.grid(alpha=.3, axis="y")
        if j == 0: ax.set_ylabel("MtCO2/yr (carbon content)")
axes[0, 0].legend(fontsize=8)
fig.suptitle("Fossil fuel use per carrier"); fig.tight_layout()
fig.savefig(f"{out}/core_fossil_use{SUFFIX}.png", dpi=170); plt.close(fig)

# ---- 3: shadow prices
fig, (a1, a2, a3) = plt.subplots(1, 3, figsize=(16, 4.6))
lines(a1, "co2_price", ylabel="EUR/tCO2", title="CO2 price")
lines(a2, "mu_oil", scale=-1, ylabel="EUR/tCO2", title="Shadow price of the oil limit")
lines(a3, "mu_gas", scale=-1, ylabel="EUR/tCO2", title="Shadow price of the gas limit")
a1.legend(fontsize=7)
fig.tight_layout(); fig.savefig(f"{out}/core_shadow_prices{SUFFIX}.png", dpi=170); plt.close(fig)

# ---- 4: carrier prices
fig, axs = plt.subplots(1, 3, figsize=(16, 4.6))
for ax, (c, t) in zip(axs, [("price_electricity", "Electricity"), ("price_hydrogen", "Hydrogen"), ("price_methane", "Methane")]):
    lines(ax, c, ylabel="EUR/MWh", title=f"{t}, demand-weighted price")
axs[0].legend(fontsize=7)
fig.tight_layout(); fig.savefig(f"{out}/core_prices{SUFFIX}.png", dpi=170); plt.close(fig)

# ---- 5: storage and removals
fig, axs = plt.subplots(1, 3, figsize=(16, 4.6))
lines(axs[0], "co2_stored_Mt", ylabel="MtCO2/yr", title="CO2 injected into geological storage")
lines(axs[1], "dac_Mt", ylabel="MtCO2/yr", title="Direct air capture")
df["land_cdr"] = df[["cdr_afforestation_Mt", "cdr_perennials_Mt", "cdr_rock weathering_Mt", "cdr_biochar_Mt"]].sum(axis=1)
lines(axs[2], "land_cdr", ylabel="MtCO2/yr", title="Afforestation, perennials, rock weathering, biochar")
axs[0].legend(fontsize=7)
fig.tight_layout(); fig.savefig(f"{out}/core_removals{SUFFIX}.png", dpi=170); plt.close(fig)
print("figures written to", out)
