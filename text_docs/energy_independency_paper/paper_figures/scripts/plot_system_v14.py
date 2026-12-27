"""
v14 version (2026-12-27): data/v14 (prepare_data_v14.py), the four systems of paper v14 (current policies without and
with the land-sink correction, independence by 2036 and 2045). Usage: python3 plot_system_v14.py data_dir out.png v14 [full|lasting]

v12 version (2026-12-15): data/v12, runs ui_v12, ui_current_policies, early_v12. Previous: v11 version (2026-12-13): same figure from data/v11 (runs ui_v11, early_v11, ind2045_v11; secure production of the v11
runs, secure2026 values). Usage: python3 plot_system_v11.py data_dir out.png v11 [full|lasting]

Fig. 3 of paper v10 (2026-12-03; from plot_system_differences.py, run with fast|slow|main|main2045; main = the main cases
ui_slow, early_fast, late_slow since 2026-12-06, main2045 once ind2045_slow is extracted): how each sector is supplied in the three
scenarios, and how much of it is made from imported fuels. Reworked from plot_final_demand.py.

Columns: unlimited imports, energy security, energy security per fuel (main runs: LULUCF
correction, fast electrification of land transport, CO2 storage 250 Mt/yr).
Rows: electricity generation and low-temperature heat (buildings, agriculture, industry below
100 C) and industrial heat above 100 C by technology (supply); steel, other industrial processes,
land transport, shipping and aviation by carrier (final energy). Hydrogen is an intermediate
carrier, shown where it is used.
Hatched: made from imported fuels: fossil gas, oil and hard coal times their import share
D_c = max(0, use_c - P_c) / use_c (P_c: European secure production, build_energy_limit_per_carrier);
lignite 0; solid biomass imports / use; electricity and hydrogen used by a sector: the imported
share of their generation and production.
Inputs: data/main/final_demand_main.csv (final_demand_by_sector.py), data/main/main_summary.csv.
Writes data/main/system_import_shares.csv.
Usage: python3 plot_system_differences.py data_dir out.png
"""
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch

src, outfile = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from paper_style import CARRIER_COLORS as CC

fd = pd.read_csv(f"{src}/v14/final_demand_v14.csv")
_g = {"__file__": os.path.join(HERE, "build_energy_limit_per_carrier.py"), "__name__": "lim"}
_argv = sys.argv; sys.argv = [_g["__file__"], os.path.join(os.path.dirname(outfile) or ".", "_lim")]
import contextlib, io  # noqa: E401
try:
    with contextlib.redirect_stdout(io.StringIO()):
        exec(open(_g["__file__"]).read(), _g)
finally:
    sys.argv = _argv
# European secure production as used by the v10 runs (fossil_import_cap_domestic of the configs, MtCO2 -> TWh), not the
# later update of build_fossil_supply_security.py (Sodir, NSTA 2026-12-07), which would mark part of the post-independence
# use as imported (2026-12-08)
import yaml  # noqa: E402
# v11: European secure production of the v11 runs (fossil_import_cap_domestic of config/test_ei/scenarios_v11.yaml,
# secure2026 values, MtCO2)
_P10 = {"gas": {2025: 297.5, 2030: 230.3, 2035: 186.9, 2040: 151.0, 2045: 115.9, 2050: 92.4},
        "oil": {2025: 410.1, 2030: 310.3, 2035: 244.4, 2040: 189.2, 2045: 138.8, 2050: 105.2},
        "coal": {y: 127.8 for y in (2025, 2030, 2035, 2040, 2045, 2050)},
        "lignite": {y: 303.8 for y in (2025, 2030, 2035, 2040, 2045, 2050)}}
_EPS = {"gas": 0.198, "oil": 0.2571, "coal": 0.3361, "lignite": 0.4069}
SECURE = {c: (lambda c: (lambda y: float(np.interp(y, list(_P10[c]), list(_P10[c].values()))) / _EPS[c]))(c)
          for c in ("gas", "oil", "coal", "lignite")}
summ = pd.read_csv(f"{src}/v14/summary_v14.csv")
dep = pd.DataFrame([{"run": r.run, "year": r.year,
                     **{f"D_{c}": (max(0.0, getattr(r, f"{c}_TWh") - SECURE[c](r.year)) / getattr(r, f"{c}_TWh")
                                   if getattr(r, f"{c}_TWh") > 0 else 0.0) for c in ("gas", "oil", "coal", "lignite")}}
                    for r in summ.itertuples()]).set_index(["run", "year"])
ei = pd.DataFrame(columns=["run", "year", "sector", "input", "TWh"])  # shipping LNG is in the main extraction
Y = [2030, 2035, 2040, 2045, 2050]  # 2025 left out: the same starting point in all scenarios
WHICH = sys.argv[3] if len(sys.argv) > 3 else "fast"
SCEN = {"fast": [("ui_fast", "Unlimited imports"), ("early_fast", "Early independence (2036)"), ("late_fast", "Late independence (2050)")],
        "slow": [("ui_slow", "Unlimited imports, slow"), ("late_slow", "Late independence (2050), slow")],
        # main cases of the paper (2026-12-06): reference = unlimited imports with today's (slow) policies
        "main": [("ui_slow", "Unlimited imports, slow policies"), ("early_fast", "Independent by 2036, fast policies"),
                 ("late_slow", "Independent by 2050, slow policies")],
        "main2045": [("ui_slow", "Unlimited imports, slow policies"), ("early_fast", "Independent by 2036, fast policies"),
                     ("ind2045_slow", "Independent by 2045, slow policies")],
        "v11": [("ui_v11", "Unlimited imports (reference)"), ("early_v11", "Independent by 2036"),
                ("ind2045_v11", "Independent by 2045")],
        "v12": [("ui_v12", "Unlimited imports (reference)"), ("ui_current_policies", "Unlimited imports,\ncurrent policies"),
                ("early_v12", "Independent by 2036"),
                ("ind2045_v12", "Independent by 2045")],
        "v14": [("lulucfoff_ui_current_policies", "Current policies"),
                ("ui_current_policies", "Current policies +\nland-sink correction"),
                ("early_v12", "Independent by 2036 +\nland-sink correction"), ("ind2045_v12", "Independent by 2045 +\nland-sink correction")]}[WHICH]
CAT = [  # category, colour: official PyPSA-Eur tech_colors (config/plotting.default.yaml) since 2026-12-08
    ("wind", "#235ebc"), ("solar", "#f9d002"), ("hydro", "#298c81"), ("nuclear", "#ff8c00"),
    ("electricity", "#110d63"), ("hydrogen", "#bf13a0"),
    ("fossil gas", "#e05b09"), ("biomethane and synthetic methane", "#e3d37d"),
    ("fossil oil", "#c9c9c9"), ("synthetic and biogenic liquids", "#ff0000"), ("methanol", "#FF7B00"),
    ("hard coal", "#545454"), ("lignite", "#826837"), ("solid biomass and biogas", "#baa741"),
    ("other (geothermal, waste heat of fuel\nplants, by-product hydrogen)", "#bbbbbb")]


def hatch_edge(col):
    """Hatch colour readable on the fill: white on dark colours, black on light ones."""
    r, g, b_ = (int(col.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return "white" if 0.299 * r + 0.587 * g + 0.114 * b_ < 0.45 else "black"
COL = dict(CAT)
# low-temperature heat: buildings, agriculture and industrial heat below 100 C share the same heat buses
# (rural, urban decentral, urban central heat), so they are one panel; industrial heat above 100 C is the other
PANELS = ["Electricity\ngeneration", "Low-temperature heat\n(buildings, agriculture,\nindustry <100 °C)",
          "Industrial heat\nabove 100 °C", "Steel", "Other industrial\nprocesses (cement,\nammonia, chemicals)",
          "Land transport", "Shipping", "Aviation",
          # 2026-12-14: heat supplied, low-temperature heat buses (buildings, agriculture, industry <100 C) plus the
          # industrial heat bands above 100 C; separate buses, so nothing is counted twice with the industry rows
          "Heat supply\n(buildings and\nindustry)"]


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


def merge(*parts):
    out = {}
    for part in parts:
        for c, (v, im) in part.items():
            t, i = out.get(c, (0.0, 0.0)); out[c] = (t + v, i + im)
    return out


def panel(run, year, j):
    if j == 8: return merge(supply(run, year, "Heat for buildings"), supply(run, year, "Industrial process heat"))
    if j == 0: return supply(run, year, "Electricity")
    if j == 1: return supply(run, year, "Heat for buildings")
    if j == 2: return supply(run, year, "Industrial process heat")
    return final_energy(run, year, [None, None, None, "Steel", "Other industrial processes", "Land transport",
                                    "Shipping", "Aviation"][j:j + 1])


share_rows = []
val_rows = []  # per category, for the text (2026-12-06)
# rows (2026-12-08): energy rows by their index in PANELS, then "liquids" (liquid fuels by origin), "ely" and "h2pipe"
# (electrolysis and hydrogen pipelines by build year), "cdr" (removals), "storage" (geological storage by origin).
# LAYOUT "full": every row (Supplemental Note S12); "lasting": the rows that independence changes (main Fig. 4).
LAYOUT = sys.argv[4] if len(sys.argv) > 4 else "full"
ROWS = {"full": [0, 8, 3, 4, 5, 6, 7, "liquids", "cdr", "storage"],  # heat rows merged (2026-12-14)
        # main figure (2026-12-14): electricity generation added, electrolysis by build year dropped
        "lasting": [0, 8, 3, 4, 5, 6, 7, "cdr", "storage"]}[LAYOUT]
RI = {r: k for k, r in enumerate(ROWS)}
used_cats = set()
fig, axes = plt.subplots(len(ROWS), len(SCEN), figsize=(3.6 * len(SCEN) + 2.4, 1.75 * len(ROWS) + 0.6), sharex=True, sharey="row")
for i, (run, rlab) in enumerate(SCEN):
    for j, plab in enumerate(PANELS):
        if j not in RI: continue
        ax = axes[RI[j], i]
        data = [panel(run, y, j) for y in Y]
        bottom = np.zeros(len(Y)); imp_tot = np.zeros(len(Y)); tot = np.zeros(len(Y))
        for cat, col in CAT:
            v = np.array([d.get(cat, (0.0, 0.0))[0] for d in data]); im = np.array([d.get(cat, (0.0, 0.0))[1] for d in data])
            val_rows += [{"run": run, "panel": plab.replace("\n", " "), "year": yy, "category": cat, "TWh": vv, "imported_TWh": ii}
                         for yy, vv, ii in zip(Y, v, im)]
            if v.sum() <= 0: continue
            used_cats.add(cat)
            ax.bar(Y, v - im, 3.6, bottom=bottom, color=col, edgecolor="white", lw=.3); bottom += v - im
            ax.bar(Y, im, 3.6, bottom=bottom, color=col, edgecolor=hatch_edge(col), lw=.3, hatch="////", alpha=.85)
            bottom += im; imp_tot += im; tot += v
        for x, t, im in zip(Y, tot, imp_tot):
            share_rows.append({"run": run, "panel": plab.replace("\n", " "), "year": x, "TWh": t, "imported_TWh": im,
                               "imported_share": im / t if t > 0 else 0.0})
            if t > 0 and im / t >= .005:
                ax.text(x, t * 1.01, f"{100 * im / t:.0f}%", ha="center", va="bottom", fontsize=6.5)
        if RI[j] == 0: ax.set_title(rlab, fontsize=10.5, fontweight="bold")
        if i == 0: ax.set_ylabel(f"{plab}\nTWh/yr", fontsize=8.5)
        ax.set_xticks(Y); ax.set_xticklabels([str(y) for y in Y], fontsize=8); ax.grid(alpha=.3, axis="y")
        ax.tick_params(axis="y", labelsize=8)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
# ---- carbon removal and geological storage (2026-12-07)
# Row 1, novel CDR as the CO2 flow taken from the atmosphere (summary_v11.csv, the quantity the CO2 limit counts); the
# black bars mark the LULUCF shortfall Delta, the part of the CO2 limit that land-based removals may balance under the
# like-for-like constraint (land-based removals below Delta: the constraint cannot bind).
# Row 2, CO2 injected into geological storage, split by the origin of the captured CO2 in proportion to the capture
# flows (co2_flows_v11.csv): the captured CO2 is pooled before storage or use, so the split is an allocation.
CDR = [("afforestation", "cdr_afforestation_Mt", "#22cc22"), ("perennial crops", "cdr_perennials_Mt", "#008ffc"),
       ("biochar", "cdr_biochar_Mt", "#005000"), ("enhanced rock weathering", "cdr_rock weathering_Mt", "#ab6ae9")]
# official colours of the capture technologies: gas for industry CC, cement emission CC, solid biomass, DAC
STO = [("fossil fuels", "fossil", "#692e0a"), ("industrial processes", "process", "#0C7489"),
       ("biomass (BECCS)", "biomass", "#baa741"), ("direct air capture", "air (DAC)", "#ff5270")]
LULUCF_EEA = {2025: 54.4, 2030: 69.5, 2035: 96.1, 2040: 112.8, 2045: 116.7, 2050: 129.3}
flows = pd.read_csv(f"{src}/v14/co2_flows_v14.csv")
cap = flows[flows.kind == "capture"].groupby(["run", "year", "group"]).MtCO2.sum()
sm = summ.set_index(["run", "year"])
cdr_rows = []
# liquid fuels by origin (2026-12-08): data/v10/causes_v10.csv (2035-2050) and causes_v11_2030.csv, supply into the "oil" bus
LIQ_ROUTES = [("fossil oil (refined)", "oil refining", "#c9c9c9"),
              ("electrobiofuels (biomass + H$_2$)", "electrobiofuels", "#ff0000"),
              ("crop-based biofuels", "unsustainable bioliquids", "#32CD32"),
              ("Fischer-Tropsch (CO$_2$ + H$_2$)", "Fischer-Tropsch", "#25c49a"),
              ("biomass to liquid", "biomass to liquid", "#1f9e1f")]
_cz = pd.concat([pd.read_csv(f) for f in (f"{src}/v12/causes_v12.csv", f"{src}/v14/causes_v14lulucf.csv") if os.path.exists(f)])
_cz = _cz[(_cz.kind == "balance") & (_cz.bus == "oil") & (_cz.value > 0)]
liq = _cz.groupby(["run", "year", "carrier"]).value.sum().to_dict()
# electrolysis and hydrogen pipelines by build year (2026-12-08): capacities of the 2050 networks by build year
# (analyse_causes_v10.py); in the brownfield runs a vintage keeps its capacity until its lifetime ends (18 years for
# electrolysis, 50 for pipelines), so the stock in horizon y is the sum of the vintages built up to y.
_cc = pd.concat([pd.read_csv(f) for f in (f"{src}/v12/causes_v12.csv", f"{src}/v14/causes_v14lulucf.csv") if os.path.exists(f)])
_cc = _cc[(_cc.kind == "capacity") & (_cc.year == 2050)]
VINT = [(2030, "built by 2030", "#ffe6f9"), (2035, "built in 2035", "#7a0d66"), (2040, "built in 2040", "#bf13a0"),
        (2045, "built in 2045", "#ff29d9"), (2050, "built in 2050", "#ffa8ee")]  # shades of the H2 Electrolysis colour
def vintage(run, carrier, col, y_built_lo, y_built_hi):
    q = _cc[(_cc.run == run) & (_cc.carrier == carrier)]
    by = q.comp.astype(int)
    return float(q[(by > y_built_lo) & (by <= y_built_hi)][col].sum())
dummy = plt.figure(); _free = dummy.add_subplot(); plt.close(dummy)
for i, (run, rlab) in enumerate(SCEN):
    lx = axes[RI["liquids"], i] if "liquids" in RI else _free
    ax, bx = axes[RI["cdr"], i], axes[RI["storage"], i]
    for rid, carrier, colname, scale, ylab in (("ely", "H2 Electrolysis", "value", 1e3, "Electrolysis\nby build year\nGW"),
                                               ("h2pipe", "H2 pipeline", "twkm", 1.0, "Hydrogen pipelines\nby build year\nTWkm")):
        if rid not in RI: continue
        ex = axes[RI[rid], i]; b = np.zeros(len(Y)); lo = 0
        for vy, vlab, vcol in VINT:
            v = np.array([vintage(run, carrier, colname, lo, vy) / scale if y >= vy else 0.0 for y in Y])
            ex.bar(Y, v, 3.6, bottom=b, color=vcol, edgecolor="white", lw=.3); b += v
            cdr_rows += [{"run": run, "row": rid, "year": y, "category": vlab, "MtCO2": x} for y, x in zip(Y, v)]
            lo = vy
        if i == 0: ex.set_ylabel(ylab, fontsize=8.5)
        ex.set_xticks(Y); ex.set_xticklabels([str(y) for y in Y], fontsize=8); ex.grid(alpha=.3, axis="y")
        ex.tick_params(axis="y", labelsize=8)
        for sp in ("top", "right"):
            ex.spines[sp].set_visible(False)
    b = np.zeros(len(Y))
    for lab, colname, col in CDR:
        v = np.array([float(sm.loc[(run, y), colname]) for y in Y])
        ax.bar(Y, v, 3.6, bottom=b, color=col, edgecolor="white", lw=.3); b += v
        cdr_rows += [{"run": run, "row": "removal", "year": y, "category": lab, "MtCO2": x} for y, x in zip(Y, v)]
    ax.plot(Y, [LULUCF_EEA[y] for y in Y], ls="", marker="_", ms=15, mew=2.2, color="black")
    b = np.zeros(len(Y))
    for lab, grp, col in STO:
        v = []
        for y in Y:
            c = cap.loc[(run, y)] if (run, y) in cap.index else pd.Series(dtype=float)
            tot = float(c.sum())
            v.append(float(sm.loc[(run, y), "co2_stored_Mt"]) * float(c.get(grp, 0.0)) / tot if tot > 0 else 0.0)
        v = np.array(v)
        bx.bar(Y, v, 3.6, bottom=b, color=col, edgecolor="white", lw=.3); b += v
        cdr_rows += [{"run": run, "row": "storage", "year": y, "category": lab, "MtCO2": x} for y, x in zip(Y, v)]
    # liquid hydrocarbons by origin: supply into the oil bus of the solved networks (analyse_causes_v10.py)
    b = np.zeros(len(Y))
    for lab, car, col in LIQ_ROUTES:
        v = np.array([liq.get((run, y, car), 0.0) for y in Y])
        if car == "oil refining":  # fossil oil, the imported part hatched as in the rows above
            im = np.array([vv * D(run, y, "oil") for vv, y in zip(v, Y)])
            lx.bar(Y, v - im, 3.6, bottom=b, color=col, edgecolor="white", lw=.3); b += v - im
            lx.bar(Y, im, 3.6, bottom=b, color=col, edgecolor=hatch_edge(col), lw=.3, hatch="////", alpha=.85); b += im
        else:
            lx.bar(Y, v, 3.6, bottom=b, color=col, edgecolor="white", lw=.3); b += v
        cdr_rows += [{"run": run, "row": "liquids", "year": y, "category": lab, "MtCO2": x} for y, x in zip(Y, v)]
    for a_, lab in [(a, l) for a, l in ((lx, "Liquid fuels\nby origin\nTWh/yr"), (ax, "Carbon dioxide\nremoval"),
                                         (bx, "Geological CO$_2$\nstorage by origin")) if a is not _free]:
        if i == 0: a_.set_ylabel(lab if a_ is lx else f"{lab}\nMtCO$_2$/yr", fontsize=8.5)
        a_.set_xticks(Y); a_.set_xticklabels([str(y) for y in Y], fontsize=8); a_.grid(alpha=.3, axis="y")
        a_.tick_params(axis="y", labelsize=8)
        for sp in ("top", "right"):
            a_.spines[sp].set_visible(False)
pd.DataFrame(cdr_rows).round(1).to_csv(f"{src}/v14/system_cdr_{WHICH}_{LAYOUT}.csv", index=False)
for row in axes:
    row[0].set_ylim(0, row[0].get_ylim()[1] * 1.12)
handles = [Patch(color=c, label=LABEL[l]) for l, c in CAT if LAYOUT == "full" or l in used_cats]
if "liquids" in RI:
    handles += [Patch(color=c, label=f"liquids: {l}") for l, _, c in LIQ_ROUTES[1:]]
if "ely" in RI:
    handles += [Patch(color=c, label=f"electrolysis {l}") for _, l, c in VINT]
handles += [Patch(color=c, label=f"removal: {l}") for l, _, c in CDR]
handles.append(plt.Line2D([], [], ls="", marker="_", ms=12, mew=2.2, color="black",
                          label="LULUCF shortfall (land-based\nremovals may balance it)"))
handles += [Patch(color=c, label=f"stored CO$_2$ from {l}") for l, _, c in STO]
handles.append(Patch(facecolor="white", edgecolor="black", hatch="////", label="made from imported fuels\n(label: % of the bar)"))
# row letters for the text (2026-12-08)
for j, row in enumerate(axes):
    row[0].text(-0.42, 1.04, "abcdefghijklmnop"[j], transform=row[0].transAxes, fontsize=12, fontweight="bold",
                va="bottom", ha="left")
fig.legend(handles=handles, loc="center left", bbox_to_anchor=(0.775, 0.5), ncol=1, fontsize=8, frameon=False,
           labelspacing=0.9)
fig.tight_layout(rect=(0, 0, 0.775, 1))
fig.savefig(outfile, dpi=170); plt.close(fig)
if LAYOUT == "full":
    pd.DataFrame(share_rows).to_csv(f"{src}/v14/system_import_shares_{WHICH}.csv", index=False)
    pd.DataFrame(val_rows).round(1).to_csv(f"{src}/v14/system_values_{WHICH}.csv", index=False)
print("written")
