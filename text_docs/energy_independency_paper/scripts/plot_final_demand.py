"""
Main-text figure: how energy is supplied to each sector, and how much of it is
made from imported fuels (2026-12-01, version 2).

Rows: scenarios a, b-fuel, b-total, c-fuel (reference path, LULUCF correction).
Columns:
  Electricity generation and hydrogen production, by technology (TWh of
    electricity or hydrogen). Electricity and hydrogen are intermediate
    carriers: they appear again as inputs of the sectors that use them.
  Low-temperature heat (buildings, agriculture and industrial heat below
    100 C, which share the same heat buses) and industrial process heat above
    100 C (100-200, 200-500, above 500 C): heat delivered, by technology (TWh
    of heat; the demand is exogenous and constant).
  Other industrial processes (steel, cement, ammonia, chemicals) and transport
    (land, shipping, aviation): final energy by carrier (TWh). Transport falls
    over time because electric vehicles need about a third of the energy per
    km of combustion vehicles; the transport service is constant.
Hatched: the part made from imported fuels, per year at system level:
  fossil gas, oil, hard coal: import share D_c (import_dependency.csv), gas
    plants and boilers also times the fossil share of the gas supply;
  lignite: 0 (capped at European production); solid biomass: imports / use;
  electricity and hydrogen used by a sector: the imported share of their
    generation and production in that year; nuclear fuel not counted.
Inputs (data/): final_demand_v2.csv (final_demand_by_sector.py), import_dependency.csv,
energy_inputs*.csv (LNG of shipping, when the extraction lacks it).
Writes data/final_demand_import_shares.csv.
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

fd = pd.read_csv(f"{src}/final_demand_v2.csv")
dep = pd.read_csv(f"{src}/import_dependency.csv").set_index(["run", "year"])
ei = pd.concat([pd.read_csv(f"{src}/{f}") for f in ("energy_inputs.csv", "energy_inputs_imp.csv")
                if os.path.exists(f"{src}/{f}")])
Y = [2030, 2035, 2040, 2045, 2050]  # 2025 left out: the same starting point in all scenarios
SCEN = [("core_a1", "a: climate target only"), ("core_b1", "b-fuel"), ("imp_b1", "b-total"), ("core_c1", "c-fuel")]
CAT = [  # category, colour
    ("wind", "#235ebc"), ("solar", "#f9d002"), ("hydro", "#298c81"), ("nuclear", "#ff8c00"),
    ("electricity", "#6baed6"), ("hydrogen", "#9467bd"),
    ("fossil gas", CC["gas"]), ("biomethane and synthetic methane", "#fdae6b"),
    ("fossil oil", CC["oil"]), ("synthetic and biogenic liquids", "#2ca02c"), ("methanol", "#c5b0d5"),
    ("hard coal", CC["coal"]), ("lignite", "#c49c94"), ("solid biomass and biogas", CC["biomass"]),
    ("other (geothermal, waste heat of fuel plants, by-product hydrogen)", "#bbbbbb")]
COL = dict(CAT)
# low-temperature heat: buildings, agriculture and industrial heat below 100 C share the same heat buses
# (rural, urban decentral, urban central heat), so they are one panel; industrial heat above 100 C is the other
PANELS = ["Electricity generation", "Hydrogen production",
          "Low-temperature heat (buildings,\nagriculture, industry <100 °C)",
          "Industrial process heat\nabove 100 °C",
          "Other industrial processes\n(steel, cement, ammonia, chemicals)", "Transport\n(land, shipping, aviation)"]


def val(run, year, sector, inp, default=0.0):
    m = fd[(fd.run == run) & (fd.year == year) & (fd.sector == sector) & (fd.input == inp)].TWh
    return float(m.sum()) if len(m) else default


def D(run, year, c):
    v = dep.loc[(run, year), f"D_{c}"] if (run, year) in dep.index else 0.0
    return 0.0 if pd.isna(v) else float(min(max(v, 0.0), 1.0))


def tech_category(tech, fuel):
    t, f = tech.lower(), str(fuel).lower()
    if any(k in t for k in ("haber", "fischer", "methanolisation", "sabatier")):
        return "other"  # waste heat of ammonia and synthetic-fuel plants delivered to district heating
    if "heat pump" in t or "resistive" in t or "electric boiler" in t or "electrolysis" in t or f == "electricity":
        return "electricity"
    words = t.replace("-", " ").split()
    if "wind" in t: return "wind"
    if "solar" in t: return "solar"
    # hydrogen before hydro ("hydrogen" contains "hydro"), biomass before oil ("boiler" contains "oil")
    if f == "hydrogen" or "h2" in words or "hydrogen" in t: return "hydrogen"
    if "hydro" in words or "hydroelectricity" in t or "reservoir" in t or "river" in t or t == "ror": return "hydro"
    if "nuclear" in t or f == "uranium": return "nuclear"
    if "biomass" in f or "biomass" in t or "biogas" in t or f == "biogas": return "solid biomass and biogas"
    if f == "gas" or "gas" in words or "smr" in t: return "gas"
    if f == "oil" or "oil" in words: return "fossil oil"
    if f == "lignite" or "lignite" in t: return "lignite"
    if f == "coal" or "coal" in t: return "hard coal"
    if "methanol" in t or f == "methanol": return "methanol"
    return "other"


CAT = [(("other" if l.startswith("other") else l), c, l) for l, c in CAT]
LABEL = {k: l for k, _, l in CAT}
CAT = [(k, c) for k, c, _ in CAT]


def supply(run, year, grp):
    """{category: (TWh, imported TWh)} for a supply group; gas split into fossil and non-fossil."""
    q = fd[(fd.run == run) & (fd.year == year) & fd.sector.str.startswith(f"_supply|{grp}|")]
    fos = val(run, year, "_hydrogen", "fossil share of gas", 1.0)
    bio_use = val(run, year, "_biomass", "use")
    d_bio = val(run, year, "_biomass", "imports") / bio_use if bio_use > 0 else 0.0
    out = {}

    def add(c, v, imp):
        t, i = out.get(c, (0.0, 0.0)); out[c] = (t + v, i + imp)

    for sec, tech, v in zip(q.sector, q.input, q.TWh):
        # "H2 for industry" is a negative load (industrial by-product hydrogen net of demand): a supply
        c = "other" if tech == "H2 for industry" else tech_category(tech, sec.split("|")[2])
        if c == "gas":
            add("fossil gas", v * fos, v * fos * D(run, year, "gas"))
            add("biomethane and synthetic methane", v * (1 - fos), 0.0)
        elif c == "fossil oil":
            add(c, v, v * D(run, year, "oil"))
        elif c == "hard coal":
            add(c, v, v * D(run, year, "coal"))
        elif c == "solid biomass and biogas":
            add(c, v, v * d_bio)
        else:
            add(c, v, 0.0)
    return out


def share(run, year, grp):
    s = supply(run, year, grp)
    tot = sum(v[0] for v in s.values())
    return sum(v[1] for v in s.values()) / tot if tot > 0 else 0.0


def final_energy(run, year, secs):
    q = fd[(fd.run == run) & (fd.year == year) & fd.sector.isin(secs)].groupby("input").TWh.sum()
    g = lambda k: float(q.get(k, 0.0))
    bio_use = val(run, year, "_biomass", "use")
    d_bio = val(run, year, "_biomass", "imports") / bio_use if bio_use > 0 else 0.0
    gas_f, gas_n = g("fossil gas"), g("biomethane and synthetic methane")
    if "Shipping" in secs and fd[(fd.run == run) & (fd.year == year) & (fd.sector == "Shipping") &
                                 fd.input.isin(["fossil gas", "biomethane and synthetic methane"])].empty:
        s = ei[(ei.run == run) & (ei.year == year) & (ei.sector == "Shipping")]
        gas_f += s[s.input == "fossil gas"].TWh.sum()
        gas_n += s[s.input == "biogas and synthetic methane"].TWh.sum()
    return {"electricity": (g("electricity"), g("electricity") * share(run, year, "Electricity")),
            "hydrogen": (g("hydrogen"), g("hydrogen") * share(run, year, "Hydrogen")),
            "fossil gas": (gas_f, gas_f * D(run, year, "gas")),
            "biomethane and synthetic methane": (gas_n, 0.0),
            "fossil oil": (g("fossil oil"), g("fossil oil") * D(run, year, "oil")),
            "synthetic and biogenic liquids": (g("non-fossil liquids"), 0.0),
            "methanol": (g("methanol"), 0.0),
            "hard coal": (g("coal"), g("coal") * D(run, year, "coal")),
            "lignite": (g("lignite"), 0.0),
            "solid biomass and biogas": (g("solid biomass") + g("biogas"), g("solid biomass") * d_bio)}


def panel(run, year, j):
    if j == 0: return supply(run, year, "Electricity")
    if j == 1: return supply(run, year, "Hydrogen")
    if j == 2: return supply(run, year, "Heat for buildings")
    if j == 3: return supply(run, year, "Industrial process heat")
    if j == 4: return final_energy(run, year, ["Other industrial processes"])
    return final_energy(run, year, ["Land transport", "Shipping", "Aviation"])


share_rows = []
fig, axes = plt.subplots(len(SCEN), len(PANELS), figsize=(18, 3.1 * len(SCEN) + 1.8), sharex=True, sharey="col")
for i, (run, rlab) in enumerate(SCEN):
    for j, plab in enumerate(PANELS):
        ax = axes[i, j]
        data = [panel(run, y, j) for y in Y]
        bottom = np.zeros(len(Y)); imp_tot = np.zeros(len(Y)); tot = np.zeros(len(Y))
        for cat, col in CAT:
            v = np.array([d.get(cat, (0.0, 0.0))[0] for d in data]); im = np.array([d.get(cat, (0.0, 0.0))[1] for d in data])
            if v.sum() <= 0: continue
            ax.bar(Y, v - im, 3.6, bottom=bottom, color=col, edgecolor="white", lw=.3); bottom += v - im
            ax.bar(Y, im, 3.6, bottom=bottom, color=col, edgecolor="black", lw=.3, hatch="////", alpha=.85)
            bottom += im; imp_tot += im; tot += v
        for x, t, im in zip(Y, tot, imp_tot):
            share_rows.append({"run": run, "panel": plab.replace("\n", " "), "year": x, "TWh": t, "imported_TWh": im,
                               "imported_share": im / t if t > 0 else 0.0})
            if t > 0 and im / t >= .005:
                ax.text(x, t * 1.01, f"{100 * im / t:.0f}%", ha="center", va="bottom", fontsize=6.5)
        if i == 0: ax.set_title(plab, fontsize=9.5)
        if j == 0: ax.set_ylabel(f"{rlab}\nTWh/yr", fontsize=9)
        ax.set_xticks(Y); ax.set_xticklabels([str(y) for y in Y], fontsize=7, rotation=90); ax.grid(alpha=.3, axis="y")
for ax in axes[0]:
    ax.set_ylim(0, ax.get_ylim()[1] * 1.08)
for ax in axes[:, 1]:  # separators: intermediate carriers | heat delivered | final energy
    pass
handles = [Patch(color=c, label=LABEL[l]) for l, c in CAT]
handles.append(Patch(facecolor="white", edgecolor="black", hatch="////", label="made from imported fuels (label: % of the bar)"))
fig.legend(handles=handles, loc="lower center", ncol=6, fontsize=8, frameon=False)
fig.suptitle("Supply of electricity, hydrogen and heat, final energy of industry and transport, and the part made "
             "from imported fuels; reference path with LULUCF correction", fontsize=11.5)
fig.tight_layout(rect=(0, .08, 1, .97))
fig.savefig(outfile, dpi=170); plt.close(fig)
pd.DataFrame(share_rows).to_csv(f"{src}/final_demand_import_shares.csv", index=False)
print("written")
