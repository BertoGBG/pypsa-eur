"""
Analysis for the v14 discussion (2026-12-26): the four themes of writing/paper_structure_v13.md §9, on the v12 runs with
and without the land-sink (LULUCF) correction. Writes a markdown report with the tables behind the key findings.
  T1 cost of independence vs resilience to price shocks
  T2 the land sink: what the correction changes (transition, 2050 system, imports, shock exposure); climate effect vs
     independence effect
  T3 prices in the independent systems and the constraints that set them
  T4 structure of the energy system and the 2050 systems
Usage (from text_docs/energy_independency_paper): python3 scripts/analysis_v14_themes.py <out_md>
"""
import glob
import os
import sys

import pandas as pd

pd.set_option("display.width", 250)
OUT = sys.argv[1] if len(sys.argv) > 1 else "data/v12/analysis_v14_themes.md"
D = "data/v12"
W = ["ui_v12", "ui_current_policies", "early_v12", "ind2045_v12"]            # with the correction (main runs)
N = ["lulucfoff_" + r for r in W]                                            # without the correction
NAME = {"ui_v12": "Reference", "ui_current_policies": "Current policies", "early_v12": "Indep. 2036", "ind2045_v12": "Indep. 2045"}
YEARS = [2025, 2030, 2035, 2040, 2045, 2050]
lines = []


def md(df, title, fmt="{:.0f}"):
    lines.append(f"\n### {title}\n")
    d = df.copy()
    for c in d.columns:
        if pd.api.types.is_numeric_dtype(d[c]):
            d[c] = d[c].map(lambda v: "" if pd.isna(v) else fmt.format(v))
    lines.append(d.to_markdown())


def cat(pattern_list, key=("run", "year")):
    fs = [f for p in pattern_list for f in glob.glob(os.path.join(D, p))]
    return pd.concat([pd.read_csv(f) for f in fs], ignore_index=True)


summ = cat(["summary_v12.csv", "summary_v12sens_all.csv", "summary_v12lulucf_*.csv"]).drop_duplicates(["run", "year"], keep="last")
S = summ.set_index(["run", "year"])
fd = cat(["final_demand_v12_all.csv", "final_demand_v12sens.csv", "final_demand_v12lulucf.csv"]).drop_duplicates(["run", "year", "sector", "input"], keep="last")
pr = cat(["nodal_prices_v12_carriers.csv", "nodal_prices_v12sens_carriers.csv", "nodal_prices_v12lulucf_carriers.csv"]).drop_duplicates(["run", "year", "carrier"], keep="last")
nv = cat(["network_volumes_v12.csv", "network_volumes_v12sens.csv", "network_volumes_v12lulucf.csv"]).drop_duplicates(["run", "year", "network"], keep="last")
co2f = cat(["co2_flows_v12.csv", "co2_flows_v12sens.csv", "co2_flows_v12lulucf.csv"])
fit = pd.read_csv("data/shock_fit_v12.csv").set_index(["system", "year"])
share = pd.read_csv("figures_shocks_v12/shock_share_of_system_cost_v12.csv").set_index(["system", "year"])

# imports and imports-only shock cost from the unshocked dispatch (as imports_only_shock_v12.py)
EPS = {"gas": 0.198, "oil": 0.2571}
DOM_MT = {"gas": {2030: 230.3, 2035: 186.9, 2040: 151.0, 2045: 115.9, 2050: 92.4},
          "oil": {2030: 310.3, 2035: 244.4, 2040: 189.2, 2045: 138.8, 2050: 105.2}}
imp_rows = []
for f in sorted(glob.glob("../dispatch_v12/*_20[0-9][0-9].csv")):
    d = pd.read_csv(f).set_index("case")
    if "model" not in d.index:
        continue
    m = d.loc["model"]
    y = int(m.year)
    imp = {k: max(float(m[f"{'oil primary' if k == 'oil' else k}_TWh"]) - DOM_MT[k][y] / EPS[k], 0.0) for k in ("gas", "oil")}
    imp["bio"] = float(m.get("solid biomass import_TWh", 0) or 0)
    imp_rows.append({"system": m.run, "year": y, "gas_imp": imp["gas"], "oil_imp": imp["oil"], "bio_imp": imp["bio"],
                     "imports_only_2022_bn": (126.0 * imp["gas"] + 14.0 * imp["oil"]) / 1e3,
                     "imports_only_all2_bn": (float(m.price_gas) * imp["gas"] + float(m["price_oil primary"]) * imp["oil"] + 54.01 * imp["bio"]) / 1e3})
IMP = pd.DataFrame(imp_rows).set_index(["system", "year"])

sysc = summ.pivot_table(index="year", columns="run", values="system_cost_bn")
cum = (sysc * 5).sum() / 1e3

lines.append("# Analysis for the v14 discussion (v12 runs, with and without the land-sink correction)\n")
lines.append("Main runs include the correction of the climate path for the projected shortfall of the land sink (2050 limit "
             "-129 Mt); 'no correction' = net zero in 2050. Shocks: whole supply (European production at the shocked price) "
             "unless stated; 2022-type shock solved, others fitted.")

# ---------------------------------------------------------------- T2 the land sink
lines.append("\n## T2 The land sink: what the correction changes\n")
t = pd.DataFrame({"with correction": cum[W].values, "without": cum[N].values}, index=[NAME[r] for r in W])
t["difference (with - without)"] = t["with correction"] - t["without"]
md(t, "Cumulative system cost 2025-2050, trillion EUR", "{:.2f}")
rows = []
for r in W:
    for tag, rr in (("with", r), ("without", "lulucfoff_" + r)):
        for y in (2035, 2040, 2045, 2050):
            x = S.loc[(rr, y)]
            rows.append({"system": NAME[r], "correction": tag, "year": y, "oil TWh": x.oil_TWh, "gas TWh": x.gas_TWh,
                         "coal+lignite TWh": x.coal_TWh + x.lignite_TWh, "fossil MtCO2": x.fossil_MtCO2,
                         "biomass import TWh": x.biomass_import_TWh, "DAC Mt": x.dac_Mt, "stored Mt": x.co2_stored_Mt,
                         "land removals Mt": x.cdr_afforestation_Mt + x.cdr_perennials_Mt + x.cdr_biochar_Mt,
                         "ERW Mt": x["cdr_rock weathering_Mt"], "CO2 price": x.co2_price, "LfL price": -x.mu_like_for_like,
                         "system cost bn": x.system_cost_bn})
T2 = pd.DataFrame(rows).set_index(["system", "correction", "year"])
md(T2, "Fuel use, imports of biomass, removals and carbon prices")
rows = []
for r in W:
    for tag, rr in (("with", r), ("without", "lulucfoff_" + r)):
        for y in (2035, 2040, 2045, 2050):
            if (rr, y) not in IMP.index:
                continue
            i = IMP.loc[(rr, y)]
            rows.append({"system": NAME[r], "correction": tag, "year": y, "gas imports TWh": i.gas_imp, "oil imports TWh": i.oil_imp,
                         "biomass imports TWh": i.bio_imp, "2022 shock bn (whole supply, solved)": fit.loc[(rr, y), "v11_2022_actual_bn"],
                         "2022 shock % sys": share.loc[(rr, y), "2022 %"], "2022 shock bn (imports only)": i.imports_only_2022_bn,
                         "oil x2 %": share.loc[(rr, y), "oil x2 %"], "gas x2 %": share.loc[(rr, y), "gas x2 %"],
                         "biomass x2 %": share.loc[(rr, y), "biomass x2 %"], "all x2 %": share.loc[(rr, y), "all x2 %"]})
md(pd.DataFrame(rows).set_index(["system", "correction", "year"]), "Imports and exposure to price shocks", "{:.1f}")
# climate effect vs independence effect
rows = []
for y in (2040, 2045, 2050):
    a, b, c = "ui_v12", "lulucfoff_ui_v12", "ind2045_v12"
    for lab, (x1, x0) in (("climate effect: correction (reference with - without)", (a, b)),
                          ("independence effect: indep. 2045 - reference (with correction)", (c, a)),
                          ("independence effect without correction", ("lulucfoff_ind2045_v12", b))):
        rows.append({"year": y, "effect": lab,
                     "fossil MtCO2": S.loc[(x1, y), "fossil_MtCO2"] - S.loc[(x0, y), "fossil_MtCO2"],
                     "oil+gas TWh": (S.loc[(x1, y), "oil_TWh"] + S.loc[(x1, y), "gas_TWh"]) - (S.loc[(x0, y), "oil_TWh"] + S.loc[(x0, y), "gas_TWh"]),
                     "gas+oil imports TWh": (IMP.loc[(x1, y), "gas_imp"] + IMP.loc[(x1, y), "oil_imp"]) - (IMP.loc[(x0, y), "gas_imp"] + IMP.loc[(x0, y), "oil_imp"]),
                     "biomass imports TWh": IMP.loc[(x1, y), "bio_imp"] - IMP.loc[(x0, y), "bio_imp"],
                     "2022 shock bn (whole supply)": fit.loc[(x1, y), "v11_2022_actual_bn"] - fit.loc[(x0, y), "v11_2022_actual_bn"],
                     "2022 shock bn (imports only)": IMP.loc[(x1, y), "imports_only_2022_bn"] - IMP.loc[(x0, y), "imports_only_2022_bn"],
                     "system cost bn": sysc.loc[y, x1] - sysc.loc[y, x0]})
md(pd.DataFrame(rows).set_index(["year", "effect"]), "Climate effect vs independence effect (differences)")
# 2050 system detail
secs = ["Steel", "Aviation", "Shipping", "Land transport", "Other industrial processes"]
q = fd[fd.run.isin(W + N) & (fd.year == 2050) & fd.sector.isin(secs)].pivot_table(index=["sector", "input"], columns="run", values="TWh", aggfunc="sum")
q = q.reindex(columns=[c for c in W + N if c in q.columns]).round(0)
q = q[(q > 5).any(axis=1)]
q.columns = [NAME.get(c, NAME.get(c.replace("lulucfoff_", ""), c) + (" (no corr.)" if c.startswith("lulucfoff_") else "")) for c in q.columns]
md(q, "2050 final energy by sector and input, TWh")
el = fd[fd.run.isin(W + N) & fd.sector.str.startswith("_supply|Electricity")].groupby(["run", "year"]).TWh.sum().unstack().reindex(W + N)
md(el[[2035, 2050]].rename(index=lambda c: c.replace("lulucfoff_", "no corr. ")), "Electricity generation, TWh")
nvt = nv[nv.run.isin(W + N) & (nv.year == 2050) & nv.network.isin(["AC lines", "DC", "H2 pipeline (new)", "CO2 pipeline"])].pivot_table(index="run", columns="network", values="TWkm").reindex(W + N)
md(nvt.rename(index=lambda c: c.replace("lulucfoff_", "no corr. ")), "Networks in 2050, TWkm")
co = co2f[co2f.run.isin(W + N) & (co2f.year == 2050)]
if "kind" in co.columns:
    st = co[co.kind.str.contains("stor", case=False, na=False)].pivot_table(index="group", columns="run", values="MtCO2", aggfunc="sum")
    md(st.reindex(columns=[c for c in W + N if c in st.columns]).rename(columns=lambda c: c.replace("lulucfoff_", "nc ")), "CO2 stored by origin, 2050, Mt")

# ---------------------------------------------------------------- T1 cost vs resilience
lines.append("\n## T1 Cost of independence vs resilience to shocks\n")
rows = []
for world, ref, inds in (("with correction", "ui_v12", ["early_v12", "ind2045_v12"]),
                         ("without correction", "lulucfoff_ui_v12", ["lulucfoff_early_v12", "lulucfoff_ind2045_v12"])):
    for s_ in inds:
        rows.append({"world": world, "pathway": NAME[s_.replace("lulucfoff_", "")], "cumulative premium vs reference, trn": cum[s_] - cum[ref],
                     "vs current policies, trn": cum[s_] - cum["ui_current_policies" if world == "with correction" else "lulucfoff_ui_current_policies"]})
md(pd.DataFrame(rows).set_index(["world", "pathway"]), "Cumulative cost of independence", "{:.2f}")
rows = []
for world, ref, cp, inds in (("with", "ui_v12", "ui_current_policies", ["early_v12", "ind2045_v12"]),
                             ("without", "lulucfoff_ui_v12", "lulucfoff_ui_current_policies", ["lulucfoff_early_v12", "lulucfoff_ind2045_v12"])):
    for s_ in inds:
        for y in (2035, 2040, 2045, 2050):
            prem = sysc.loc[y, s_] - sysc.loc[y, ref]
            av = fit.loc[(ref, y), "v11_2022_actual_bn"] - fit.loc[(s_, y), "v11_2022_actual_bn"]
            av_imp = IMP.loc[(ref, y), "imports_only_2022_bn"] - IMP.loc[(s_, y), "imports_only_2022_bn"]
            calm_cp = sysc.loc[y, s_] - sysc.loc[y, cp]
            shock_cp = calm_cp + fit.loc[(s_, y), "v11_2022_actual_bn"] - fit.loc[(cp, y), "v11_2022_actual_bn"]
            rows.append({"correction": world, "pathway": NAME[s_.replace("lulucfoff_", "")], "year": y, "premium vs ref bn": prem,
                         "avoided 2022 bn (whole)": av, "avoided 2022 bn (imports)": av_imp,
                         "break-even per decade (whole)": 10 * prem / av if av > 0 and prem > 1 else float("nan"),
                         "vs cp, calm year bn": calm_cp, "vs cp, 2022 year bn": shock_cp})
md(pd.DataFrame(rows).set_index(["correction", "pathway", "year"]), "Premium, avoided shock cost, break-even, and position against current policies", "{:.1f}")

# ---------------------------------------------------------------- T3 prices and constraints
lines.append("\n## T3 Prices in the independent systems and the constraints that set them\n")
carr = {"AC": "electricity", "H2": "hydrogen", "gas": "methane", "oil": "oil (crude, excl. CO2)", "heat500+ industry": "heat >500 C"}
P = pr[pr.run.isin(W + N) & pr.carrier.isin(carr)].pivot_table(index=["carrier", "run"], columns="year", values="mean")
P = P.rename(index=carr, level=0).rename(index=lambda c: c.replace("lulucfoff_", "no corr. ") if isinstance(c, str) else c, level=1)
md(P[[2030, 2035, 2040, 2045, 2050]], "Demand-weighted mean prices, EUR/MWh")
rows = []
for r in W + N:
    for y in (2030, 2035, 2040, 2045, 2050):
        x = S.loc[(r, y)]
        oilp = pr[(pr.run == r) & (pr.year == y) & (pr.carrier == "oil")]["mean"]
        rows.append({"run": r.replace("lulucfoff_", "no corr. "), "year": y, "CO2 price": x.co2_price, "import cap": -x.mu_import_cap if pd.notna(x.mu_import_cap) else 0,
                     "like-for-like": -x.mu_like_for_like, "storage limit": abs(x.mu_sequestration) if pd.notna(x.mu_sequestration) else 0,
                     "oil products incl CO2": (oilp.iloc[0] if len(oilp) else float("nan")) + 0.2571 * (x.co2_price - x.mu_like_for_like)})
md(pd.DataFrame(rows).set_index(["run", "year"]), "Shadow prices of the binding constraints (EUR/t CO2) and oil products incl. carbon (EUR/MWh)")
ic = pd.concat([pd.read_csv(f) for f in glob.glob(f"{D}/industry_energy_cost_v12*_nocredit.csv") + glob.glob(f"{D}/industry_energy_cost_v12lulucf*.csv")], ignore_index=True)
ic = ic[(ic.category != "internal") & ~ic.category.str.startswith("memo")]
I = ic[ic.run.isin(W + N)].groupby(["product", "run", "year"]).EUR_per_unit.sum().unstack("year")
md(I.rename(index=lambda c: c.replace("lulucfoff_", "no corr. ") if isinstance(c, str) else c, level=1)[[2035, 2040, 2045, 2050]], "Levelised cost of industrial products, EUR/t (no carbon credit; no-correction runs: with credit if only that file exists)")

# ---------------------------------------------------------------- T4 structure
lines.append("\n## T4 Structure of the system over time\n")
for sec in ["Steel", "Aviation", "Shipping", "Land transport"]:
    q = fd[fd.run.isin(W) & (fd.sector == sec)].pivot_table(index=["input", "run"], columns="year", values="TWh", aggfunc="sum")
    q = q[(q[[2035, 2040, 2045, 2050]] > 5).any(axis=1)]
    md(q[[2030, 2035, 2040, 2045, 2050]], f"{sec}, TWh by input (main runs)")
open(OUT, "w").write("\n".join(lines))
print("wrote", OUT, len(lines), "blocks")
