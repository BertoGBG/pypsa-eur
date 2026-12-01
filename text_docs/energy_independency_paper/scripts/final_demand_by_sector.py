"""
Final energy of each end-use sector by carrier, without double counting
(2026-12-01), for the main-text figure on how final demand is supplied.

    pixi run python text_docs/energy_independency_paper/scripts/final_demand_by_sector.py out.csv results/core_a1 ...

Accounting
- End-use sectors: buildings, services and agriculture (electricity and
  machinery); heat for buildings (incl. district heat); industrial process
  heat (links whose output is an industrial heat bus); steel (BOF, DRI, EAF,
  H2 DRI, gas DRI; own sector since 2026-12-01); other industrial processes
  (all other industry links and loads); land transport, shipping, aviation.
- Conversion sectors (power plants, CHP, electrolysis, SMR, synthetic and
  biogenic fuel plants, Haber-Bosch, methanolisation, CO2 removal) are not
  counted as consumers: their products (electricity, hydrogen, liquids,
  methanol, ammonia) are counted once, where they are consumed.
- District heat from CHP is counted in buildings heat as "heat from CHP"
  (heat output of the CHP links); its fuel stays with the power sector.
- Hydrogen consumed by an end-use sector is written as "hydrogen"; the
  "_hydrogen" rows give the SMR share of the hydrogen supply and the methane
  input per MWh of SMR hydrogen, so that the plot can show the hydrogen of
  end uses in its own panel, by route (SMR with its imported gas, or
  electrolysis), instead of in the end-use panels.
- Gas and oil are split into fossil and non-fossil parts by the fossil share
  of their bus supply.

Auxiliary rows (sector starting with "_") give what the plot needs for the
imported content: electricity output and CHP heat output by fuel
("_electricity", "_chp_heat"), and solid biomass use and imports
("_biomass").
Output columns: run, year, sector, input, TWh. Years: all horizons.
"""
import sys

import pandas as pd
import pypsa

out, runs = sys.argv[1], sys.argv[2:]
INPUT = {"AC": "electricity", "low voltage": "electricity", "H2": "hydrogen", "gas": "gas", "oil": "oil",
         "methanol": "methanol", "solid biomass": "solid biomass", "biogas": "biogas", "coal": "coal",
         "lignite": "lignite", "NH3": "ammonia", "unsustainable bioliquids": "non-fossil liquids"}
CONVERSION = ("electrolysis", "smr", "sabatier", "fischer", "methanolisation", "biomass to liquid",
              "electrobiofuels", "biogas to gas", "biomass to methanol", "biomass-to-methanol", "h2 fuel cell",
              "bioliquids", "dac", "biochar", "afforestation", "perennials", "rock weathering",
              "co2", "ccgt", "ocgt", "chp", "nuclear", "allam", "geothermal", "h2 turbine", "pipeline",
              "distribution", "battery", "storage", "refining", "water", "discharger", "charger", "v2g",
              "evaporation", "expansion", "compression", "liquefaction", "import")


STEEL = {"BOF", "DRI", "EAF", "H2 DRI", "gas DRI"}  # endogenous steel routes (2026-12-01: own sector)


def sector(link_carrier, out_bus_carrier):
    k = link_carrier.lower()
    if "bev charger" in k or "land transport" in k: return "Land transport"
    if "kerosene" in k or "aviation" in k: return "Aviation"
    if "shipping" in k or "liquefaction" in k: return "Shipping"  # LNG is used only by shipping
    if "agriculture" in k: return "Buildings, services and agriculture"
    if "industry" in str(out_bus_carrier) and "heat" in str(out_bus_carrier): return "Industrial process heat"
    if k in ("dc", "ac") or any(s in k for s in CONVERSION): return None
    if link_carrier in STEEL: return "Steel"
    if any(s in k for s in ["industry", "bof", "dri", "eaf", "cement", "clinker", "naphtha", "steel", "hvc",
                            "process emissions", "haber"]):  # ammonia is a product: Haber-Bosch is an industrial process
        return "Other industrial processes"
    if any(s in k for s in ["boiler", "heat pump", "resistive heater", "solar thermal"]):
        return "Heat for buildings"
    return None


def bus_share(n, w, fuel, fossil_tag):
    """Fossil share of the supply of the gas or oil buses."""
    bc = n.buses.carrier
    buses = n.buses.index[bc == fuel]
    sup = fos = 0.0
    for k in range(1, 6):
        col = f"bus{k}"
        if col not in n.links.columns: break
        L = n.links.index[n.links[col].isin(buses) & ~n.links.carrier.str.contains("pipeline")]
        if L.empty: continue
        eff = n.links.loc[L, "efficiency" if k == 1 else f"efficiency{k}"]
        v = (n.links_t.p0[L].mul(w, axis=0)).sum() * eff
        v = v[v > 0]; sup += v.sum()
        if fossil_tag != "gen": fos += v[n.links.loc[v.index, "carrier"] == fossil_tag].sum()
    G = n.generators.index[n.generators.bus.isin(buses)]
    gv = (n.generators_t.p[G].mul(w, axis=0)).sum(); sup += gv.sum()
    if fossil_tag == "gen": fos += gv[n.generators.loc[G, "carrier"] == fuel].sum()
    return fos / sup if sup > 0 else 1.0


rows = []
for r in runs:
    run = r.rstrip("/").split("/")[-1]
    for y in [2025, 2030, 2035, 2040, 2045, 2050]:
        n = pypsa.Network(f"{r}/networks/solved_{y}.nc")
        w = n.snapshot_weightings.generators
        bc = n.buses.carrier
        share = {"gas": bus_share(n, w, "gas", "gen"), "oil": bus_share(n, w, "oil", "oil refining")}
        acc = {}

        def add_(sec, inp, twh):
            if twh > 0 and sec is not None:
                acc[(sec, inp)] = acc.get((sec, inp), 0.0) + twh

        def fuel_label(inp):
            return {"gas": "fossil gas", "oil": "fossil oil"}.get(inp, inp)

        def add(sec, inp, twh):
            if inp in ("gas", "oil"):
                add_(sec, f"fossil {inp}", twh * share[inp])
                add_(sec, "biomethane and synthetic methane" if inp == "gas" else "non-fossil liquids",
                     twh * (1 - share[inp]))
            else:
                add_(sec, inp, twh)

        # hydrogen supply mix: SMR output and its gas input
        h2_out = smr_out = smr_gas = 0.0
        for l in n.links.index[n.links.bus1.map(bc) == "H2"]:
            o = float((-n.links_t.p1[l].clip(upper=0)).mul(w).sum() / 1e6) if l in n.links_t.p1 else 0.0
            h2_out += o
            if n.links.at[l, "carrier"].lower().startswith("smr"):
                smr_out += o
                smr_gas += float(n.links_t.p0[l].clip(lower=0).mul(w).sum() / 1e6)
        f_smr = smr_out / h2_out if h2_out > 0 else 0.0
        gas_per_h2 = smr_gas / smr_out if smr_out > 0 else 0.0

        def add_h2(sec, twh):
            add_(sec, "hydrogen", twh)

        # link inputs of end-use technologies
        for k in range(0, 6):
            col, pk = f"bus{k}", f"p{k}"
            if col not in n.links.columns: break
            if pk not in n.links_t or n.links_t[pk].empty: continue
            L = n.links.index[n.links[col].astype(str) != ""].intersection(n.links_t[pk].columns)
            flows = n.links_t[pk][L].clip(lower=0).mul(w, axis=0).sum() / 1e6
            for l, twh in flows.items():
                if twh <= 0: continue
                inp = INPUT.get(bc.get(n.links.at[l, col]))
                if inp is None: continue
                sec = sector(n.links.at[l, "carrier"], bc.get(n.links.at[l, "bus1"]))
                if sec is None: continue
                add_h2(sec, twh) if inp == "hydrogen" else add(sec, inp, twh)
        # exogenous loads on final-energy buses
        pset = n.get_switchable_as_dense("Load", "p_set")
        for l in n.loads.index:
            inp = INPUT.get(bc.get(n.loads.at[l, "bus"]))
            if inp is None or inp == "ammonia": continue  # ammonia demand is met by Haber-Bosch, counted above
            twh = float((pset[l] * w).sum() / 1e6)
            c = n.loads.at[l, "carrier"].lower()
            sec = ("Land transport" if "land transport" in c else "Aviation" if "kerosene" in c or "aviation" in c
                   else "Shipping" if "shipping" in c else "Buildings, services and agriculture" if "agriculture" in c
                   else "Other industrial processes" if ("industry" in c or inp in ("hydrogen", "methanol", "ammonia",
                                                                                     "solid biomass", "coal"))
                   else "Buildings, services and agriculture" if inp == "electricity" else "Other industrial processes")
            add_h2(sec, twh) if inp == "hydrogen" else add(sec, inp, twh)
        # electricity and CHP heat by fuel, for the imported content
        el_tot = 0.0
        for k in range(1, 5):
            col, pk = f"bus{k}", f"p{k}"
            if col not in n.links.columns or pk not in n.links_t: continue
            L = n.links.index[n.links[col].map(bc).isin(["AC", "low voltage"])].intersection(n.links_t[pk].columns)
            L = L[~n.links.loc[L, "carrier"].str.contains("distribution|DC|battery|V2G|discharger|charger|AC",
                                                          regex=True)]
            o = (-n.links_t[pk][L].clip(upper=0)).mul(w, axis=0).sum() / 1e6
            for l, v in o.items():
                if v <= 0: continue
                fin = INPUT.get(bc.get(n.links.at[l, "bus0"]), "other")
                for lab, sh in ([(f"fossil {fin}", share[fin]), ("non-fossil " + fin, 1 - share[fin])]
                                if fin in ("gas", "oil") else [(fin, 1.0)]):
                    rows.append({"run": run, "year": y, "sector": "_electricity", "input": lab, "TWh": v * sh})
                el_tot += v
        G = n.generators.index[n.generators.bus.map(bc).isin(["AC", "low voltage"])]
        el_tot += float(n.generators_t.p[G].mul(w, axis=0).sum().sum() / 1e6)
        S = n.storage_units.index[n.storage_units.bus.map(bc) == "AC"]
        el_tot += float(n.storage_units_t.p[S].clip(lower=0).mul(w, axis=0).sum().sum() / 1e6) if len(S) else 0.0
        rows.append({"run": run, "year": y, "sector": "_electricity", "input": "total", "TWh": el_tot})
        chp = n.links.index[n.links.carrier.str.contains("CHP")]
        for l in chp:
            for k in range(1, 4):
                col, pk = f"bus{k}", f"p{k}"
                if col not in n.links.columns or l not in n.links_t[pk]: continue
                if "heat" not in str(bc.get(n.links.at[l, col])): continue
                v = float((-n.links_t[pk][l].clip(upper=0)).mul(w).sum() / 1e6)
                if v <= 0: continue
                fin = INPUT.get(bc.get(n.links.at[l, "bus0"]), "other")
                add_("Heat for buildings", "heat from CHP", v)
                for lab, sh in ([(f"fossil {fin}", share[fin]), ("non-fossil " + fin, 1 - share[fin])]
                                if fin in ("gas", "oil") else [(fin, 1.0)]):
                    rows.append({"run": run, "year": y, "sector": "_chp_heat", "input": lab, "TWh": v * sh})
        # solid biomass: total use and imports
        bio_imp = n.links.index[n.links.bus0 == "EU solid biomass import"]
        rows.append({"run": run, "year": y, "sector": "_biomass", "input": "imports",
                     "TWh": float(n.links_t.p0[bio_imp].mul(w, axis=0).sum().sum() / 1e6) if len(bio_imp) else 0.0})
        sb = n.buses.index[bc == "solid biomass"]
        use = 0.0
        for k in range(0, 5):
            col, pk = f"bus{k}", f"p{k}"
            if col not in n.links.columns or pk not in n.links_t: continue
            L = n.links.index[n.links[col].isin(sb)].intersection(n.links_t[pk].columns)
            L = L[~n.links.loc[L, "carrier"].str.contains("transport|import", regex=True)]
            use += float(n.links_t[pk][L].clip(lower=0).mul(w, axis=0).sum().sum() / 1e6)
        LB = n.loads.index[n.loads.bus.isin(sb)]
        use += float(pset[LB].mul(w, axis=0).sum().sum() / 1e6) if len(LB) else 0.0
        rows.append({"run": run, "year": y, "sector": "_biomass", "input": "use", "TWh": use})
        SUPPLY = {"Electricity": ["AC", "low voltage"], "Hydrogen": ["H2"],
                  "Heat for buildings": ["rural heat", "urban central heat", "urban decentral heat"],
                  "Industrial process heat": ["heat100-200 industry", "heat200-500 industry", "heat500+ industry"]}
        SKIP_EXACT = ("AC", "DC")
        SKIP_SUB = ("pipeline", "distribution", "battery", "H2 Store", "water tank", "water pit", "V2G", "BEV charger",
                    "Pumped Hydro", "PHS", "ptes", "Transmission", "transmission")
        inv = {nice: c for c, nice in n.carriers.nice_name.items() if isinstance(nice, str) and nice}
        for grp, bcs in SUPPLY.items():
            bcs = [b for b in bcs if b in bc.unique()]
            if not bcs: continue
            eb = n.statistics.energy_balance(bus_carrier=bcs, groupby="carrier")
            eb = eb.groupby(level=["component", "carrier"]).sum() / 1e6
            for (comp, car), v in eb.items():
                if v <= 0.05 or car in SKIP_EXACT or any(k in car for k in SKIP_SUB): continue
                c0 = inv.get(car, car)
                L = n.links.index[n.links.carrier == c0] if comp == "Link" else []
                if len(L):
                    b0 = bc.get(n.links.loc[L, "bus0"].iloc[0])
                    fuel = INPUT.get(b0, str(b0))
                else:
                    fuel = c0
                rows.append({"run": run, "year": y, "sector": f"_supply|{grp}|{fuel}", "input": car, "TWh": v})
        rows.append({"run": run, "year": y, "sector": "_hydrogen", "input": "SMR share", "TWh": f_smr})
        rows.append({"run": run, "year": y, "sector": "_hydrogen", "input": "gas per H2 of SMR", "TWh": gas_per_h2})
        rows.append({"run": run, "year": y, "sector": "_hydrogen", "input": "fossil share of gas", "TWh": share["gas"]})
        for (sec, inp), v in acc.items():
            rows.append({"run": run, "year": y, "sector": sec, "input": inp, "TWh": v})
        print(run, y, flush=True)
        pd.DataFrame(rows).to_csv(out, index=False)
print("wrote", out)
