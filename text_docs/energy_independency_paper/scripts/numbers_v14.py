"""
Numbers cited in paper v14 (2026-12-27), all from data/v14 (prepare_data_v14.py), the solved shock runs
(../dispatch_v12, ../dispatch_v14) and the v14 shock fit (data/shock_fit_v14.csv). Writes data/v14/numbers_v14.md;
every number of the v14 text is read from it.
Usage (from text_docs/energy_independency_paper): python3 scripts/numbers_v14.py
"""
import pandas as pd

D = "data/v14"
MAIN = ["lulucfoff_ui_current_policies", "ui_current_policies", "early_v12", "ind2045_v12"]
NAME = {"lulucfoff_ui_current_policies": "CP", "ui_current_policies": "CP+corr", "early_v12": "Ind2036", "ind2045_v12": "Ind2045",
        "lulucfoff_early_v12": "Ind2036 nocorr", "lulucfoff_ind2045_v12": "Ind2045 nocorr", "ui_v12": "LC ref",
        "lulucfoff_ui_v12": "LC ref nocorr", "cp_ind2045_v12": "CP+corr Ind2045"}
ALL = list(NAME)
Y = [2025, 2030, 2035, 2040, 2045, 2050]
YS = [2030, 2035, 2040, 2045, 2050]
out = []


def md(df, title, fmt="{:.0f}"):
    d = df.copy()
    for c in d.columns:
        if pd.api.types.is_numeric_dtype(d[c]):
            d[c] = d[c].map(lambda v: "" if pd.isna(v) else fmt.format(v))
    out.append(f"\n### {title}\n\n" + d.to_markdown())


s = pd.read_csv(f"{D}/summary_v14.csv").set_index(["run", "year"])
cost = s.system_cost_bn.unstack("run")
cum = (cost * 5).sum() / 1e3
t = pd.DataFrame({"cum trn": cum[ALL], "vs CP trn": cum[ALL] - cum["lulucfoff_ui_current_policies"],
                  "vs CP %": 100 * (cum[ALL] / cum["lulucfoff_ui_current_policies"] - 1),
                  "vs CP+corr trn": cum[ALL] - cum["ui_current_policies"],
                  "vs CP+corr %": 100 * (cum[ALL] / cum["ui_current_policies"] - 1)}).rename(index=NAME)
md(t, "Cumulative system cost 2025-2050 (each horizon x5)", "{:.2f}")
steps = {"land-sink correction under CP (CP+corr - CP)": cum["ui_current_policies"] - cum["lulucfoff_ui_current_policies"],
         "land-sink correction, least-cost path (LC ref - LC ref nocorr)": cum["ui_v12"] - cum["lulucfoff_ui_v12"],
         "least-cost sector policies (LC ref - CP+corr)": cum["ui_v12"] - cum["ui_current_policies"],
         "independence 2045 on least-cost path (Ind2045 - LC ref)": cum["ind2045_v12"] - cum["ui_v12"],
         "independence 2036 on least-cost path (Ind2036 - LC ref)": cum["early_v12"] - cum["ui_v12"],
         "independence 2045 without correction (Ind2045 nocorr - LC ref nocorr)": cum["lulucfoff_ind2045_v12"] - cum["lulucfoff_ui_v12"],
         "independence 2036 without correction (Ind2036 nocorr - LC ref nocorr)": cum["lulucfoff_early_v12"] - cum["lulucfoff_ui_v12"],
         "independence 2045 under CP (CP+corr Ind2045 - CP+corr)": cum["cp_ind2045_v12"] - cum["ui_current_policies"],
         "Ind2045 nocorr - CP (both without correction)": cum["lulucfoff_ind2045_v12"] - cum["lulucfoff_ui_current_policies"],
         "Ind2036 nocorr - CP": cum["lulucfoff_early_v12"] - cum["lulucfoff_ui_current_policies"]}
md(pd.DataFrame({"trn": steps}), "Steps between systems, trn EUR (cumulative)", "{:.2f}")
md(cost.loc[Y, ALL].rename(columns=NAME), "Annual system cost, bn EUR")
md((cost.loc[Y, ALL].sub(cost.loc[Y, "lulucfoff_ui_current_policies"], axis=0)).rename(columns=NAME), "Annual cost vs CP, bn EUR")
md((cost.loc[Y, ALL].sub(cost.loc[Y, "ui_current_policies"], axis=0)).rename(columns=NAME), "Annual cost vs CP+corr, bn EUR")
md(s.capex_bn.unstack("run").loc[Y, MAIN].rename(columns=NAME), "Capital cost, bn EUR/yr")
md(s.opex_bn.unstack("run").loc[Y, MAIN].rename(columns=NAME), "Operating cost (fuels, variable), bn EUR/yr")
cols = {"oil_TWh": "oil", "gas_TWh": "gas", "coal_TWh": "coal", "lignite_TWh": "lignite", "biomass_import_TWh": "biomass imports",
        "fossil_MtCO2": "fossil MtCO2", "co2_price": "CO2 price", "mu_like_for_like": "LfL dual", "mu_import_cap": "import cap dual",
        "mu_sequestration": "storage dual", "dac_Mt": "DAC Mt", "co2_stored_Mt": "stored Mt", "cdr_afforestation_Mt": "afforestation",
        "cdr_perennials_Mt": "perennials", "cdr_biochar_Mt": "biochar", "cdr_rock weathering_Mt": "ERW"}
for c, lab in cols.items():
    v = s[c].unstack("run").loc[Y, ALL].rename(columns=NAME)
    if c in ("mu_like_for_like", "mu_import_cap"):
        v = -v
    if c == "mu_sequestration":
        v = v.abs()
    md(v, lab)
lfl = (-s.mu_like_for_like.fillna(0)).clip(lower=0)
md((s.co2_price.fillna(0).clip(lower=0) + lfl).unstack("run").loc[Y, ALL].rename(columns=NAME), "Fossil CO2 price = CO2 limit + like-for-like, EUR/t")
# shocks (solved) and imports
EPS = {"gas": 0.198, "oil": 0.2571}
DOM = {"gas": {2030: 230.3, 2035: 186.9, 2040: 151.0, 2045: 115.9, 2050: 92.4},
       "oil": {2030: 310.3, 2035: 244.4, 2040: 189.2, 2045: 138.8, 2050: 105.2}}
rows = []
for r in ALL:
    for y in YS:
        try:
            d = pd.read_csv(f"../dispatch_v12/{r}_{y}.csv").set_index("case")
        except FileNotFoundError:
            continue
        m = d.loc["model"]
        gi = max(float(m.gas_TWh) - DOM["gas"][y] / EPS["gas"], 0)
        oi = max(float(m["oil primary_TWh"]) - DOM["oil"][y] / EPS["oil"], 0)
        bi = float(m.get("solid biomass import_TWh", 0) or 0)
        sh = float(d.loc["v11_2022", "opex_bn"] - m.opex_bn) if "v11_2022" in d.index else float("nan")
        rows.append({"run": NAME[r], "year": y, "gas imports TWh": gi, "oil imports TWh": oi, "biomass imports TWh": bi,
                     "2022 shock bn (solved, whole supply)": sh, "2022 shock % of system cost": 100 * sh / cost.loc[y, r],
                     "2022 first-order bn": (126 * float(m.gas_TWh) + 14 * float(m["oil primary_TWh"])) / 1e3,
                     "2022 imports-only bn": (126 * gi + 14 * oi) / 1e3})
sh = pd.DataFrame(rows).set_index(["run", "year"])
sh["switching %"] = 100 * (1 - sh["2022 shock bn (solved, whole supply)"] / sh["2022 first-order bn"])
md(sh, "Imports and the 2022-type shock (solved)", "{:.1f}")
# 2026-12-30: starting point of Fig 2b, the 2022-type shock on the 2025 networks (run_dispatch_2025_v14.sh)
s25 = {}
for r in ALL:
    try:
        d = pd.read_csv(f"../dispatch_v12/{r}_2025.csv").set_index("case")
    except FileNotFoundError:
        continue
    assert d.loc["model", "condition"] == "optimal" and d.loc["v11_2022", "condition"] == "optimal", r
    s25[NAME[r]] = {"2022 shock bn (2025)": float(d.loc["v11_2022", "opex_bn"] - d.loc["model", "opex_bn"]),
                    "% of system cost 2025": 100 * float(d.loc["v11_2022", "opex_bn"] - d.loc["model", "opex_bn"]) / cost.loc[2025, r]}
md(pd.DataFrame(s25).T, "2022-type shock in 2025 (starting point of Fig 2b)", "{:.1f}")
calm = cost.loc[YS, MAIN].sub(cost.loc[YS, "lulucfoff_ui_current_policies"], axis=0)
shock = calm.copy()
for r in MAIN:
    for y in YS:
        shock.loc[y, r] = calm.loc[y, r] + sh.loc[(NAME[r], y), "2022 shock bn (solved, whole supply)"] - sh.loc[("CP", y), "2022 shock bn (solved, whole supply)"]
md(pd.concat({"calm year": calm.rename(columns=NAME), "2022-type year": shock.rename(columns=NAME)}, axis=1), "Annual cost vs CP in a calm and a 2022-type year, bn EUR")
fit = pd.read_csv("data/shock_fit_v14.csv").set_index(["system", "year"])
h = pd.DataFrame({NAME[r]: [fit.loc[(r, y), "hist_2026 Hormuz_bn"] for y in YS] for r in MAIN}, index=YS)
md(h, "Hormuz 2026 (fitted, v14 surface), bn EUR")
md(pd.DataFrame({NAME[r]: [fit.loc[(r, y), "v11_2022_fit_bn"] - fit.loc[(r, y), "v11_2022_actual_bn"] for y in YS] for r in MAIN}, index=YS),
   "v14 fit minus solved, 2022 case, bn EUR", "{:.1f}")
md(pd.DataFrame({NAME[r]: [fit.loc[(r, y), "ternary_worst_mix_g_o_b"] for y in YS] for r in MAIN}, index=YS), "Worst mix of one doubling (g/o/b shares)")
# prices
p = pd.read_csv(f"{D}/nodal_prices_v14_carriers.csv").set_index(["run", "carrier", "year"])["mean"]
for c, lab in (("AC", "electricity"), ("H2", "hydrogen"), ("gas", "methane"), ("kerosene for aviation", "oil products incl CO2"),
               ("shipping", "shipping fuel"), ("heat500+ industry", "heat >500C"), ("coal", "hard coal")):
    md(pd.DataFrame({NAME[r]: [p.get((r, c, y)) for y in Y] for r in ALL if (r, c, 2030) in p.index}, index=Y), f"Price: {lab}, EUR/MWh")
ic = pd.read_csv(f"{D}/industry_energy_cost_v14_nocredit.csv")
ic = ic[(ic.category != "internal") & ~ic.category.str.startswith("memo")]
I = ic.groupby(["product", "run", "year"]).EUR_per_unit.sum()
for prod in ("ammonia", "steel", "cement"):
    md(pd.DataFrame({NAME[r]: [I.get((prod, r, y)) for y in Y] for r in MAIN}, index=Y), f"Levelised cost {prod}, EUR/t (no credits)")
# structure
fd = pd.read_csv(f"{D}/final_demand_v14.csv")
for sec, inputs in (("Steel", ["coal", "hydrogen", "electricity", "fossil gas"]), ("Aviation", ["fossil oil", "non-fossil liquids"]),
                    ("Shipping", ["fossil gas", "biomethane and synthetic methane", "methanol", "electricity"]),
                    ("Land transport", ["fossil oil", "non-fossil liquids", "electricity"])):
    q = fd[(fd.sector == sec) & fd.input.isin(inputs) & fd.run.isin(MAIN)].groupby(["input", "run", "year"]).TWh.sum().unstack("year")
    q = q.rename(index=NAME, level=1)
    md(q[YS], f"{sec}, TWh")
el = fd[fd.run.isin(ALL) & fd.sector.str.startswith("_supply|Electricity")].groupby(["run", "year"]).TWh.sum().unstack("year")
md(el.rename(index=NAME)[Y], "Electricity generation, TWh")
nv = pd.read_csv(f"{D}/network_volumes_v14.csv")
md(nv[nv.run.isin(ALL) & (nv.year == 2050)].pivot_table(index="run", columns="network", values="TWkm").rename(index=NAME), "Networks 2050, TWkm", "{:.0f}")
for r in MAIN:
    c = pd.read_csv(f"{D}/capacities_{r}.csv")
    e = c[(c.iloc[:, 0] == "Link") & (c.iloc[:, 1] == "H2 Electrolysis")].iloc[0, 2:].astype(float) / 1e3
    out.append(f"\nElectrolysis capacity GW (electricity input), {NAME[r]}: " + ", ".join(f"{k} {v:.0f}" for k, v in e.items()))
lte = pd.read_csv(f"{D}/lte_results_v14.csv")
lte["ZEV %"] = 100 * (lte.BEV + lte.FCEV)
md(lte[lte.run.isin(MAIN)].pivot_table(index="year", columns="run", values="ZEV %").rename(columns=NAME), "Zero-emission share of the car fleet, %", "{:.1f}")
md(lte[lte.run.isin(MAIN)].pivot_table(index="year", columns="run", values="retired early").mul(100).rename(columns=NAME), "Early scrapping, % of fleet", "{:.1f}")
md(lte[lte.run.isin(MAIN)].pivot_table(index="year", columns="run", values="land transport oil TWh").rename(columns=NAME), "Land transport oil TWh (lte)", "{:.0f}")
ex = pd.read_csv("figures_v14/main_v14_fig3_exposure.csv").set_index(["system", "year"])
md(ex.rename(index=NAME, level=0), "Fig 3b: doubling one fuel, % of annual system cost", "{:.1f}")
open(f"{D}/numbers_v14.md", "w").write("# Numbers of paper v14 (generated by scripts/numbers_v14.py)\n" + "\n".join(out))
print("wrote", f"{D}/numbers_v14.md", len(out), "blocks")
