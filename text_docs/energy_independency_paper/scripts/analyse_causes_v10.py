"""
Causes of the main results of the energy-independence paper (v10, 2026-12-07). Reusable: change RUNS / YEARS.

Reads the solved networks results/<run>/networks/solved_<year>.nc and writes causes_v10.csv (long format) with
  kind=balance:  annual energy balance (TWh) of every bus carrier related to liquid fuels, biomass, hydrogen, coal and
                 steel ("oil" in the carrier name, "bio" in the name, H2, steel, coal, hbi, methanol ...), by component
                 and carrier; positive = supply into the bus, negative = withdrawal. Shows which routes make the liquid
                 fuels (Fischer-Tropsch, biomass to liquid, electrobiofuels, fossil oil), how much biomass is used, and
                 which steel route runs.
  kind=capacity: capacity (p_nom_opt, MW) and transmission volume (TWkm) by carrier and build year (column comp) in
                 2035 and 2050, for electrolysis, H2 pipelines and the steel routes: what is built when, and what built
                 for independence is still there in 2050 (lock-in of myopic brownfield pathways).
Used for the causal statements of the results section (why the slow policies fail before 2045, why coal stays in steel
and the hydrogen network is larger in 2050). Run on GenomeDK from the pypsa-eur root:
  KMP_AFFINITY=disabled ~/.pixi/bin/pixi run python text_docs/energy_independency_paper/scripts/analyse_causes_v10.py
(about 30 min for 6 runs x 4 horizons on the login node), then copy causes_v10.csv to data/v10/.
Optional arguments: out.csv run1,run2 2030,2035 (e.g. causes_v10_2030.csv ui_slow,early_fast,ind2045_slow 2030).
"""
import warnings; warnings.filterwarnings("ignore")
import logging; logging.disable(logging.WARNING)
import pandas as pd, pypsa
R = "results"
RUNS = ["ui_slow", "early_fast", "ind2040_fast", "ind2045_slow", "early_h2slow", "ind2040_h2slow"]
YEARS = [2035, 2040, 2045, 2050]
CAPACITY_YEARS = (2035, 2050)
# optional arguments: output file, comma-separated runs, comma-separated years
import sys
OUT = sys.argv[1] if len(sys.argv) > 1 else "causes_v10.csv"
if len(sys.argv) > 2: RUNS = sys.argv[2].split(",")
if len(sys.argv) > 3: YEARS = [int(v) for v in sys.argv[3].split(",")]
out = []
def bal(n, bc):
    w = n.snapshot_weightings.generators
    rows = {}
    for c in ("Link", "Generator", "Store", "StorageUnit", "Load"):
        df = n.static(c) if hasattr(n, "static") else getattr(n, n.components[c]["list_name"])
        if df.empty: continue
        pt = n.dynamic(c) if hasattr(n, "dynamic") else getattr(n, n.components[c]["list_name"] + "_t")
        ports = [k[3:] for k in df.columns if k.startswith("bus")] if c == "Link" else [""]
        for p in ports:
            col = "bus" + p if c == "Link" else "bus"
            on = df.index[df[col].map(n.buses.carrier) == bc] if col in df else []
            if len(on) == 0: continue
            key = "p" + p if c == "Link" else "p"
            if key not in pt or pt[key].empty: continue
            v = pt[key].reindex(columns=on).fillna(0).mul(w, axis=0).sum()
            sign = -1 if c == "Link" else (-1 if c == "Load" else 1)
            for car, x in (v * sign).groupby(df.loc[on, "carrier"]).sum().items():
                rows[(c, car)] = rows.get((c, car), 0) + x / 1e6
    return rows
for run in RUNS:
    for y in YEARS:
        try:
            n = pypsa.Network(f"{R}/{run}/networks/solved_{y}.nc")
        except Exception as e:
            continue
        for bc in sorted(set(n.buses.carrier)):
            if bc in ("oil", "renewable oil", "methanol", "solid biomass", "unsustainable solid biomass", "H2", "steel",
                      "coal", "hbi", "industry methanol", "shipping oil", "kerosene for aviation", "naphtha for industry",
                      "land transport oil") or "oil" in bc or "bio" in bc:
                for (c, car), x in bal(n, bc).items():
                    if abs(x) > 0.5: out.append({"run": run, "year": y, "kind": "balance", "bus": bc, "comp": c, "carrier": car, "value": x})
        if y in CAPACITY_YEARS:
            L = n.links
            sel = L.carrier.str.contains("H2 Electrolysis|H2 pipeline|BF-BOF|DRI|EAF|steel|blast|coke|HBI|hbi", case=False, regex=True)
            for (car, by), g in L[sel].groupby(["carrier", "build_year"]):
                pn = g.p_nom_opt.sum(); tw = (g.p_nom_opt * g.length).sum() / 1e6
                out.append({"run": run, "year": y, "kind": "capacity", "bus": "", "comp": str(int(by)), "carrier": car, "value": pn,
                            "twkm": tw, "lifetime": g.lifetime.mean()})
        print(run, y, flush=True)
pd.DataFrame(out).to_csv(OUT, index=False)
