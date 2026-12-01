"""
Main-text figure: how each end-use sector is supplied, and how much of it is
imported (2026-12-01).

Rows: scenarios a, b-fuel, b-total, c-fuel (reference path, LULUCF correction).
Columns: end-use sectors. Bars: final energy by carrier (TWh/yr), each carrier
split into the part made from imported fuels (hatched) and the rest.
No double counting: conversion (power, CHP, hydrogen, synthetic fuels) is not a
sector; its products are counted once where they are consumed.

Imported part of each carrier (system level, per year):
  fossil gas, fossil oil, hard coal: import share D_c (import_dependency.csv);
  lignite: 0 (capped at European production);
  solid biomass: imports / use;
  electricity and heat from CHP: output from each fuel times its import share,
    over total output (fuel of nuclear plants not counted as imported);
  hydrogen and ammonia: split into "from SMR" (share of SMR in hydrogen supply;
    imported part = fossil share of gas x D_gas) and electrolytic (not imported);
  synthetic and biogenic fuels: not imported.
Inputs (data/): final_demand.csv (final_demand_by_sector.py), import_dependency.csv,
energy_inputs*.csv (LNG of shipping, when final_demand.csv lacks it).
Usage: python3 plot_final_demand.py data_dir out.png
"""
import os
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch

src, outfile = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from paper_style import CARRIER_COLORS as CC

fd = pd.read_csv(f"{src}/final_demand.csv")
dep = pd.read_csv(f"{src}/import_dependency.csv").set_index(["run", "year"])
ei = pd.concat([pd.read_csv(f"{src}/{f}") for f in ("energy_inputs.csv", "energy_inputs_imp.csv")
                if os.path.exists(f"{src}/{f}")])
Y = [2025, 2030, 2035, 2040, 2045, 2050]
SCEN = [("core_a1", "a: climate target only"), ("core_b1", "b-fuel"), ("imp_b1", "b-total"), ("core_c1", "c-fuel")]
SECT = [("Buildings, services\nand agriculture", ["Buildings, services and agriculture"]),
        ("Heat for buildings", ["Heat for buildings"]),
        ("Industrial process heat", ["Industrial process heat"]),
        ("Other industrial processes\n(steel, cement, chemicals)", ["Other industrial processes"]),
        ("Transport\n(land, shipping, aviation)", ["Land transport", "Shipping", "Aviation"])]
CAR = [  # (label, colour)
    ("electricity", "#1f77b4"), ("heat from CHP", "#d62728"),
    ("fossil oil", CC["oil"]), ("synthetic and biogenic liquids", "#2ca02c"),
    ("fossil gas", CC["gas"]), ("biomethane and synthetic methane", "#fdae6b"),
    ("hard coal and lignite", CC["coal"]), ("solid biomass", CC["biomass"]),
    ("hydrogen and ammonia from SMR", "#c5b0d5"), ("hydrogen, ammonia, methanol (electrolytic and other)", "#9467bd")]
COL = dict(CAR)


def aux(run, year, sector, inp, default=0.0):
    m = fd[(fd.run == run) & (fd.year == year) & (fd.sector == sector) & (fd.input == inp)].TWh
    return float(m.sum()) if len(m) else default


def D(run, year, c):
    v = dep.loc[(run, year), f"D_{c}"] if (run, year) in dep.index else 0.0
    return 0.0 if pd.isna(v) else float(min(max(v, 0.0), 1.0))


def shares(run, year):
    bio_use = aux(run, year, "_biomass", "use")
    d = {"fossil gas": D(run, year, "gas"), "fossil oil": D(run, year, "oil"), "coal": D(run, year, "coal"),
         "lignite": 0.0, "solid biomass": aux(run, year, "_biomass", "imports") / bio_use if bio_use > 0 else 0.0}
    for k, sec in [("electricity", "_electricity"), ("heat from CHP", "_chp_heat")]:
        rows = fd[(fd.run == run) & (fd.year == year) & (fd.sector == sec) & (fd.input != "total")]
        tot = aux(run, year, sec, "total") if k == "electricity" else rows.TWh.sum()
        imp = sum(v * d.get(i, 0.0) for i, v in zip(rows.input, rows.TWh))
        d[k] = imp / tot if tot > 0 else 0.0
    f_smr = aux(run, year, "_hydrogen", "SMR share")
    d["hydrogen and ammonia from SMR"] = aux(run, year, "_hydrogen", "fossil share of gas", 1.0) * d["fossil gas"]
    d["hard coal and lignite"] = None  # handled per part
    return d, f_smr


def sector_bars(run, year, secs):
    q = fd[(fd.run == run) & (fd.year == year) & fd.sector.isin(secs)].groupby("input").TWh.sum()
    g = lambda k: float(q.get(k, 0.0))
    d, f_smr = shares(run, year)
    out = {}  # carrier -> (total, imported)
    out["electricity"] = (g("electricity"), g("electricity") * d["electricity"])
    out["heat from CHP"] = (g("heat from CHP"), g("heat from CHP") * d["heat from CHP"])
    gas_f, gas_n = g("fossil gas"), g("biomethane and synthetic methane")
    if "Shipping" in secs and fd[(fd.run == run) & (fd.year == year) & (fd.sector == "Shipping") &
                                 fd.input.isin(["fossil gas", "biomethane and synthetic methane"])].empty:
        s = ei[(ei.run == run) & (ei.year == year) & (ei.sector == "Shipping")]
        gas_f += s[s.input == "fossil gas"].TWh.sum()
        gas_n += s[s.input == "biogas and synthetic methane"].TWh.sum()
    out["fossil oil"] = (g("fossil oil"), g("fossil oil") * d["fossil oil"])
    out["synthetic and biogenic liquids"] = (g("non-fossil liquids"), 0.0)
    out["fossil gas"] = (gas_f, gas_f * d["fossil gas"])
    out["biomethane and synthetic methane"] = (gas_n, 0.0)
    out["hard coal and lignite"] = (g("coal") + g("lignite"), g("coal") * d["coal"])
    out["solid biomass"] = (g("solid biomass"), g("solid biomass") * d["solid biomass"])
    h2 = g("hydrogen") + g("ammonia")
    out["hydrogen and ammonia from SMR"] = (h2 * f_smr, h2 * f_smr * d["hydrogen and ammonia from SMR"])
    out["hydrogen, ammonia, methanol (electrolytic and other)"] = (h2 * (1 - f_smr) + g("methanol"), 0.0)
    return out


share_rows = []
fig, axes = plt.subplots(len(SCEN), len(SECT), figsize=(16, 3.1 * len(SCEN) + 1.6), sharex=True, sharey="col")
for i, (run, rlab) in enumerate(SCEN):
    for j, (slab, secs) in enumerate(SECT):
        ax = axes[i, j]
        bottom = np.zeros(len(Y))
        imp_tot = np.zeros(len(Y)); tot = np.zeros(len(Y))
        for car, col in CAR:
            vals = [sector_bars(run, y, secs)[car] for y in Y]
            dom = np.array([v[0] - v[1] for v in vals]); imp = np.array([v[1] for v in vals])
            ax.bar(Y, dom, 3.6, bottom=bottom, color=col, edgecolor="white", lw=.3); bottom += dom
            ax.bar(Y, imp, 3.6, bottom=bottom, color=col, edgecolor="black", lw=.3, hatch="////", alpha=.85)
            bottom += imp; imp_tot += imp; tot += dom + imp
        for x, t, im in zip(Y, tot, imp_tot):
            share_rows.append({"run": run, "sector": slab.replace("\n", " "), "year": x, "TWh": t, "imported_TWh": im,
                               "imported_share": im / t if t > 0 else 0.0})
            if t > 0 and im / t >= .005:
                ax.text(x, t * 1.01, f"{100 * im / t:.0f}%", ha="center", va="bottom", fontsize=6.5)
        if i == 0: ax.set_title(slab, fontsize=9.5)
        if j == 0: ax.set_ylabel(f"{rlab}\nTWh/yr", fontsize=9)
        ax.set_xticks(Y); ax.set_xticklabels([str(y) for y in Y], fontsize=7, rotation=90); ax.grid(alpha=.3, axis="y")
for ax in axes[0]:
    ax.set_ylim(0, ax.get_ylim()[1] * 1.08)
handles = [Patch(color=c, label=l) for l, c in CAR]
handles.append(Patch(facecolor="white", edgecolor="black", hatch="////", label="made from imported fuels (label: % of the sector)"))
fig.legend(handles=handles, loc="lower center", ncol=4, fontsize=8, frameon=False)
fig.suptitle("Final energy of each end-use sector by carrier and the part made from imported fuels, "
             "reference path with LULUCF correction", fontsize=11.5)
fig.tight_layout(rect=(0, .09, 1, .97))
fig.savefig(outfile, dpi=170); plt.close(fig)
pd.DataFrame(share_rows).to_csv(f"{src}/final_demand_import_shares.csv", index=False)
print("written")
