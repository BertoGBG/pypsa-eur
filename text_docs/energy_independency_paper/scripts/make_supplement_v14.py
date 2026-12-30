"""
Supplement of paper v14 (2026-12-27): writes supplemental_body_v14.tex in the paper repository from the shared
supplemental_body.tex (notes S1-S15 of v12/v13), with the notes that v14 changes rewritten and a new Note S16 (the land
sink). Numbers of Notes S8, S10, S14 and S16 are computed here from data/v14, the solved shock runs and the v14 fit, so
that the text follows the data.
Usage (from text_docs/energy_independency_paper): python3 scripts/make_supplement_v14.py <paper_repo>
"""
import os
import sys

import numpy as np
import pandas as pd

P = sys.argv[1]
s = open(os.path.join(P, "supplemental_body.tex")).read()
D = "data/v14"
MAIN = ["lulucfoff_ui_current_policies", "ui_current_policies", "early_v12", "ind2045_v12"]
LAB = {"lulucfoff_ui_current_policies": "Current policies", "ui_current_policies": "Current policies + land-sink correction",
       "early_v12": "Independent by 2036", "ind2045_v12": "Independent by 2045",
       "lulucfoff_early_v12": "Independent by 2036, no correction", "lulucfoff_ind2045_v12": "Independent by 2045, no correction",
       "ui_v12": "Least-cost path, unlimited imports", "lulucfoff_ui_v12": "Least-cost path, unlimited imports, no correction",
       "cp_ind2045_v12": "Current policies + correction, independent by 2045"}
summ = pd.read_csv(f"{D}/summary_v14.csv").set_index(["run", "year"])
cost = summ.system_cost_bn.unstack("run")
cum = (cost * 5).sum() / 1e3
Y = [2025, 2030, 2035, 2040, 2045, 2050]


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (old[:90], s.count(old))
    s = s.replace(old, new)


def section(n):
    a = s.index(f"\\section*{{Note S{n}.")
    b = s.index(f"\\section*{{Note S{n + 1}.") if f"\\section*{{Note S{n + 1}." in s else len(s)
    return a, b


def num(v, d=0):
    t = f"{v:,.{d}f}"
    return t.replace("-", "$-$") if v < 0 else t


# ---------------------------------------------------------------- S8: runs of v14 and their cost
rep("The runs of this version (v12) are preliminary", "The runs of this version (v14: the runs of v12 and three more) are preliminary")
rows = []
for r in ["ui_current_policies", "early_v12", "ind2045_v12", "lulucfoff_early_v12", "lulucfoff_ind2045_v12", "ui_v12",
          "lulucfoff_ui_v12", "cp_ind2045_v12"]:
    d = cost[r] - cost["lulucfoff_ui_current_policies"]
    c = cum[r] - cum["lulucfoff_ui_current_policies"]
    rows.append(f"    {LAB[r]} & " + " & ".join(num(d[y]) for y in Y) +
                f" & {num(c, 2)} ({num(100 * c / cum['lulucfoff_ui_current_policies'], 1)}\\%) \\\\")
tab8 = r"""
\subsection*{Runs of version 14}
Version 14 adds three runs on the climate path of the model without the land-sink correction (net zero in 2050): current
policies (lulucfoff\_ui\_current\_policies), the least-cost path with unlimited imports (lulucfoff\_ui\_v12) and, from the
sensitivities of \hyperref[note:S11]{Note S11}, independence by 2036 and by 2045 (lulucfoff\_early\_v12,
lulucfoff\_ind2045\_v12). The four systems of the main text are current policies without and with the correction
(lulucfoff\_ui\_current\_policies and ui\_current\_policies) and independence by 2036 and by 2045 with the correction
(early\_v12, ind2045\_v12). In Notes S1--S15, ``the reference'' is the least-cost path with unlimited imports and the
correction (ui\_v12), which version 14 keeps as a benchmark in the supplement, where it separates the effect of the sector
policies (current policies with the correction minus the reference, """ + num(cum["ui_current_policies"] - cum["ui_v12"], 2) + r"""~trillion euros) from that of
independence (independence by 2045 minus the reference, """ + num(cum["ind2045_v12"] - cum["ui_v12"], 2) + r"""~trillion euros).
Table~\ref{tab:v14_costs} gives every system against current policies.

\begin{table}[htbp]
  \centering
  \caption{System cost against current policies without the land-sink correction (""" + num(cum["lulucfoff_ui_current_policies"], 2) + r"""~trillion EUR over
  2025--2050), bn EUR/yr per planning horizon, and cumulative 2025--2050, trillion EUR (each horizon counted for five
  years, undiscounted).}
  \label{tab:v14_costs}
  \scriptsize
  \begin{tabular}{lrrrrrrr}
    \toprule
    System & 2025 & 2030 & 2035 & 2040 & 2045 & 2050 & cumulative \\
    \midrule
""" + "\n".join(rows) + r"""
    \bottomrule
  \end{tabular}
\end{table}

"""
rep("\\subsection*{Runs}\nTwelve runs.", tab8 + "\\subsection*{Runs of version 12}\nTwelve runs.")

# ---------------------------------------------------------------- S9: the fleet of the v14 systems
lte = pd.read_csv(f"{D}/lte_results_v14.csv")
lte["ZEV"] = 100 * (lte.BEV + lte.FCEV)
z = lte.pivot_table(index="year", columns="run", values="ZEV")
fig9 = r"""
Figure~\ref{fig:v14_transport} shows the fleet of the four systems of the main text of version 14. The two current-policy
systems have the same fleet, since the vehicle standards fix their sales and no vehicle is scrapped early: """ + \
    f"{z.loc[2035, 'ui_current_policies']:.0f}\\% zero-emission in 2035, {z.loc[2040, 'ui_current_policies']:.0f}\\% in 2040 and {z.loc[2050, 'ui_current_policies']:.0f}\\% in 2050. " + \
    f"With independence by 2045 the share is {z.loc[2035, 'ind2045_v12']:.0f}\\% in 2035 and {z.loc[2040, 'ind2045_v12']:.0f}\\% in 2040, " + \
    f"and with independence by 2036 {z.loc[2035, 'early_v12']:.0f}\\% and {z.loc[2040, 'early_v12']:.0f}\\%; both reach 100\\% in 2045." + r"""

\begin{figure}[htbp]
  \centering
  \includegraphics[width=0.85\textwidth]{si_v14_transport.png}
  \caption{Land transport in the four systems of the main text. (a) Zero-emission share of the fleet, chosen by the model
  with independence by 2036 and by 2045, and following the EU \co{} standards without early scrapping under current
  policies, without and with the land-sink correction (the two coincide). (b) New vehicles in each horizon as a share of
  the fleet, colours as in (a): vehicles reaching 20 years (solid) and early scrapping at the residual value (hatched),
  against the market cap of 6.7\% a year, about 20 million cars; the cap is never below the vehicles reaching 20 years, as
  in 2045 under current policies.}
  \label{fig:v14_transport}
\end{figure}

"""
# (fig9 is placed in Note S15, below)

# ---------------------------------------------------------------- S10: price shocks with the v14 cases and fit
fit = pd.read_csv("data/shock_fit_v14.csv").set_index(["system", "year"])
fm = fit.loc[[(r, y) for r in MAIN for y in (2030, 2035, 2040, 2045, 2050)]]
e22 = (fm.v11_2022_fit_bn - fm.v11_2022_actual_bn).abs()
r22 = e22 / fm.v11_2022_actual_bn
late = fm.index.get_level_values(1) >= 2035
g4 = ((fm.v11_gob4_fit_bn - fm.v11_gob4_actual_bn).abs() / fm.v11_gob4_actual_bn)
g130 = ((fm.v14_g130_fit_bn - fm.v14_g130_actual_bn).abs() / fm.v14_g130_actual_bn)
sh = pd.read_csv("figures_v14/si_shocks/shock_share_of_system_cost_v14.csv").set_index(["system", "year"])
srows = []
for r in MAIN:
    for k, y in enumerate((2030, 2035, 2040, 2045, 2050)):
        x = sh.loc[(r, y)]
        srows.append(f"    {LAB[r] if k == 0 else ''} & {y} & " + " & ".join(f"{x[c]:.1f}" for c in
                     ("gas x2 %", "oil x2 %", "biomass x2 %", "all x2 %", "all x4 %", "2022 %")) + r" \\")
s10 = r"""\section*{Note S10. Fuel price shocks}
\phantomsection\label{note:S10}
\addcontentsline{toc}{section}{Note S10. Fuel price shocks}

\subsection*{Method}
For every system and planning horizon 2030--2050, the capacities of the solved network are fixed and the operation is
re-optimised with higher fuel prices; all constraints of the capacity optimisation stay active (import limits, \co{} limit,
like-for-like). To avoid infeasibility from numerical residues of fixed capacities, every bus gets load shedding and a load
sink at 100\,000~EUR/MWh. In the four systems of the main text these slacks cost at most 1.2~billion euros, in the
system independent by 2036 in 2035, where they occur also without a shock, mostly as a sink for surplus oil; they change the
cost of a shock by at most 0.9~billion euros, less than 1\% of it.
Two constraints on line losses that bind only when the lines are fixed are removed, so that the loss model is the one of the
capacity optimisation. Each system and year has thirteen cases from version 12: the model prices; gas, oil and solid biomass
each at twice and four times the model price; the three pairs at four times; all three at twice and at four times; and the
2022 shock, gas at +126~EUR/MWh and oil at +14~EUR/MWh in real 2025 prices. Version 14 adds four gas cases for the four
systems of the main text and the two independence cases without the correction: gas at +65 and at +130~EUR/MWh, and gas at
+130~EUR/MWh together with oil at +40~EUR/MWh or with biomass at twice its price. The model price of gas, 24--28~EUR/MWh, is
about half that of oil, 42--46~EUR/MWh, so four times the model price reached only about +75~EUR/MWh for gas against
+125~EUR/MWh for oil, while the gas shock of 2022 was +126~EUR/MWh; with the new cases both fuels are solved up to about
+130~EUR/MWh, and the maps of the main text show both on the same range. The shocks apply to European production and imports
alike, and raise European and imported biomass by the same increment, so that the transport premium of imported biomass is
kept. Coal and lignite keep their prices.

\subsection*{Response surface}
Per system and year, the extra operating cost is fitted as $\Delta C \approx q^{\top}\Delta p + \frac{1}{2}\Delta p^{\top}H\Delta
p$, with $q$ the fuel volumes of the unshocked operation, the exact gradient, and $H$ symmetric, estimated by least squares
from all single-fuel and paired cases (nine of version 12 and, where solved, the four gas cases of version 14). For the four
systems of the main text the fit reproduces the solved 2022 shock, which is not used in the fit, within """ + \
    f"{e22[late].max():.1f}~billion euros ({100 * r22[late].max():.1f}\\%) from 2035 and within {100 * r22[~late].max():.1f}\\% in 2030; the fourfold shock of all three fuels within {100 * g4.max():.1f}\\%; and the gas shock of +130~EUR/MWh, which is in the fit, within {100 * g130.max():.1f}\\%. " + \
    f"In version 12, without the gas cases, the fit underestimated the 2022 shock of current policies with the correction in 2045 by about 20\\%, 69 instead of 87~billion euros; it now gives {fit.loc[('ui_current_policies', 2045), 'v11_2022_fit_bn']:.0f}. " + \
    r"""The fitted cost is concave, as the cost of a linear programme in its prices must be, up to small positive eigenvalues of $H$
(at most """ + f"${fm.H_max_eigenvalue.max() * 1e4:.1f}\\times10^{{-4}}$" + r"""~bn~EUR per (EUR/MWh)$^2$, in 2030 and in two later years) that change the
fitted cost by less than 2~billion euros over the solved range. Figure~\ref{fig:v14_shock_maps_all} shows the surface over the prices of gas and oil for the four systems
and every year, Figure~\ref{fig:shock_ternary} the cost of one price doubling shared between the three fuels, and
Figure~\ref{fig:shock_hist} the historical shocks replayed on each system.

\subsection*{Results}
Table~\ref{tab:shock_share} gives the cost of the solved shocks as a share of the annual system cost. In 2030 the systems
hardly differ: the fourfold shock of all three fuels would cost """ + \
    f"{sh.loc[[(r, 2030) for r in MAIN], 'all x4 %'].min():.0f}--{sh.loc[[(r, 2030) for r in MAIN], 'all x4 %'].max():.0f}\\% of the system cost and the 2022 shock {sh.loc[[(r, 2030) for r in MAIN], '2022 %'].min():.0f}--{sh.loc[[(r, 2030) for r in MAIN], '2022 %'].max():.0f}\\%. " + \
    f"By 2050 the fourfold shock costs {sh.loc[[(r, 2050) for r in MAIN], 'all x4 %'].min():.0f}--{sh.loc[[(r, 2050) for r in MAIN], 'all x4 %'].max():.0f}\\% and the 2022 shock {sh.loc[[(r, 2050) for r in MAIN], '2022 %'].min():.0f}--{sh.loc[[(r, 2050) for r in MAIN], '2022 %'].max():.0f}\\%, least in the independent systems. " + \
    f"Current policies without the correction are the most exposed in 2050: a doubling of the biomass price costs them {sh.loc[('lulucfoff_ui_current_policies', 2050), 'biomass x2 %']:.1f}\\% of the system cost, as they import 663~TWh of solid biomass, and a 2022-type shock {sh.loc[('lulucfoff_ui_current_policies', 2050), '2022 %']:.1f}\\%, as they burn 1,025~TWh of gas; with the correction the shares are {sh.loc[('ui_current_policies', 2050), 'biomass x2 %']:.1f} and {sh.loc[('ui_current_policies', 2050), '2022 %']:.1f}\\%. " + \
    r"""Independence by 2036 lowers the cost of oil shocks from 2035, independence by 2045 from 2040, and from their target year the
independent systems are exposed only through the world price of their European production. Valued on imports only, the extra
price on European fuels being a transfer to European producers, the independent systems are not exposed from their target
year (main text).

\begin{table}[htbp]
  \centering
  \caption{Cost of one-year price shocks (solved) as a share of the annual system cost of the capacity run, \%, for the four
  systems of the main text.}
  \label{tab:shock_share}
  \small
  \begin{tabular}{llrrrrrr}
    \toprule
    System & Year & gas $\times$2 & oil $\times$2 & biomass $\times$2 & all $\times$2 & all $\times$4 & 2022 \\
    \midrule
""" + "\n".join(srows) + r"""
    \bottomrule
  \end{tabular}
\end{table}

\begin{figure}[htbp]
  \centering
  \includegraphics[width=\textwidth,height=0.9\textheight,keepaspectratio]{si_v14_shock_fuels_all.png}
  \caption{As Figure 3 of the main text, every planning horizon 2030--2050: (a) extra system cost of a one-year shock over
  the prices of gas and oil, biomass at its model price (fitted surface on the solved shocks, small dots); (b) cost of
  doubling one fuel price, \% of the annual system cost.}
  \label{fig:v14_shock_maps_all}
\end{figure}

\begin{figure}[htbp]
  \centering
  \includegraphics[width=\textwidth]{si_v14_shock_ternary.png}
  \caption{Cost of one price doubling shared between gas, oil and solid biomass, by system and year (left: how to read the
  triangles; fitted surface). The worst mix moves from the oil corner in 2030--2035 to the biomass corner from 2040; with
  independence by 2036 already in 2035.}
  \label{fig:shock_ternary}
\end{figure}

\begin{figure}[htbp]
  \centering
  \includegraphics[width=\textwidth]{si_v14_shock_historical.png}
  \caption{Historical gas and oil shocks replayed on each system and year (real 2025 EUR/MWh increments of the shock year
  over the two years before, World Bank annual prices \citep{worldbank_cmo_2026}; 2026, the Hormuz crisis: average of
  January--November 2026 over 2024--2025, monthly prices \citep{worldbank_cmo_monthly_2026} deflated with the 2025 factor;
  fitted surface, the 2022 shock also solved).}
  \label{fig:shock_hist}
\end{figure}

"""
a, b = section(10)
s = s[:a] + s10 + s[b:]

# ---------------------------------------------------------------- S11: pointer to S16
rep("in every system (\\mainfig{fig:prices}{a}{4}).", "in every system (\\mainfig{fig:prices}{a}{4}). \\hyperref[note:S16]{Note S16} compares every pathway with and without the\ncorrection for the land sink.")

# ---------------------------------------------------------------- S13: maps and system of the v14 systems
nv = pd.read_csv(f"{D}/network_volumes_v14.csv").pivot_table(index=["run", "year"], columns="network", values="TWkm")
h2 = lambda r, y: nv.loc[(r, y), "H2 pipeline (new)"]
s13_par = r"""The power grid grows at its volume limit from 2035 on in every scenario, to about 284~TWkm in 2035 and 325~TWkm in 2050,
including the DC links. The hydrogen network differs most: independence by 2036 builds """ + \
    f"{h2('early_v12', 2035):.0f}~TWkm of new pipelines by 2035 and {h2('early_v12', 2050):.0f}~TWkm by 2050, independence by 2045 {h2('ind2045_v12', 2035):.0f} and {h2('ind2045_v12', 2050):.0f}~TWkm, against {h2('lulucfoff_ui_current_policies', 2035):.0f} and {h2('lulucfoff_ui_current_policies', 2050):.0f}~TWkm under current policies and {h2('ui_current_policies', 2035):.0f} and {h2('ui_current_policies', 2050):.0f}~TWkm with the land-sink correction. " + \
    r"""\co{} pipelines reach 21--24~TWkm in 2050 in these systems; independence by 2036 builds none until 2035, when its \co{} price is
zero. Figure~\ref{fig:maps_v14} shows the balance of electricity, hydrogen and stored \co{} by region in 2050 in the four
systems of the main text, on colour scales set so that no region falls outside them. Electricity costs about the same
everywhere in the four systems, a median of 64--65~EUR/MWh across regions; hydrogen a median of 80--83~EUR/MWh; and a tonne of
stored \co{} is worth more in the independent systems, a median of 139--141~EUR/t across regions against 122--126~EUR/t
under current policies, because their \co{} price is higher. Figure~\ref{fig:system_full} shows how every sector is
supplied in the four systems, including the sectors that independence changes little (electricity, heat, other industry,
shipping) and the liquid fuels by origin.

\begin{figure}[htbp]
  \centering
  \includegraphics[width=\textwidth,height=0.88\textheight,keepaspectratio]{si_v14_system_full.png}
  \caption{How each sector is supplied in the four systems of the main text.
  (a) Electricity generation
  by technology; (b) heat supplied to buildings and industry (low-temperature heat and industrial heat above
  100~\textdegree C; heat pumps and electric heaters shown as electricity); (c--g) steel, other industry and transport by
  carrier; (h) liquid hydrocarbons by origin; (i) carbon dioxide removal by type, with the shortfall of the land sink
  (black marks); (j) \co{} injected into geological storage by the origin of the
  captured \co{}, allocated in proportion to the European capture by origin over the year. Hatched, with label: the part made from imported fuels.}
  \label{fig:system_full}
\end{figure}

\begin{figure}[htbp]
  \centering
  \includegraphics[width=\textwidth,height=0.85\textheight,keepaspectratio]{si_maps_v14.png}
  \caption{The four systems of the main text in 2050: balance of electricity (top), hydrogen (middle) and stored \co{}
  (bottom) by region, supply above and consumption below the circle centre, with the networks and the average marginal
  price of each region (stored \co{}: the \co{} price minus the price of stored \co{}, the value of storing a tonne), on
  common colour scales.}
  \label{fig:maps_v14}
\end{figure}
"""
a, b = section(13)
body = s[a:b]
i0 = body.index("The power grid grows at its volume limit")
i1 = body.index("The power lines are loaded alike")
s = s[:a] + body[:i0] + s13_par + "\n" + body[i1:].replace("feasible scenarios (top: least-cost path;", "feasible scenarios of version 12 (top: least-cost path;") + s[b:]

# ---------------------------------------------------------------- S14: CDR merit order of the v14 systems
x50 = summ.xs(2050, level="year")
s14 = r"""\section*{Note S14. Carbon removal and geological storage in 2050}
\phantomsection\label{note:S14}
\addcontentsline{toc}{section}{Note S14. Carbon removal and geological storage in 2050}

Figure~\ref{fig:cdr_merit} orders the carbon removal options of the four systems of the main text in 2050 by their
levelised cost, per region, against the price of fossil \co{}. Geological storage fills its ceiling of 250~Mt\co{}/yr at
about 165--175~EUR/t, less than half that price: """ + \
    f"{x50.loc['lulucfoff_ui_current_policies', 'co2_price'] - x50.loc['lulucfoff_ui_current_policies', 'mu_like_for_like']:.0f}~EUR/t under current policies (the \\co{{}} limit, {x50.loc['lulucfoff_ui_current_policies', 'co2_price']:.0f}~EUR/t, plus the like-for-like price, {-x50.loc['lulucfoff_ui_current_policies', 'mu_like_for_like']:.0f}~EUR/t), {x50.loc['ui_current_policies', 'co2_price']:.0f}~EUR/t with the land-sink correction and {x50.loc['early_v12', 'co2_price']:.0f} and {x50.loc['ind2045_v12', 'co2_price']:.0f}~EUR/t in the independent systems; " + \
    r"""this is why a ceiling of 400~Mt lowers the cost (\hyperref[note:S11]{Note S11}). With the correction, afforestation (about
90--350~EUR/t) and enhanced rock weathering (about 240~EUR/t) are built in almost every region, """ + \
    f"{x50.loc['ui_current_policies', 'cdr_afforestation_Mt']:.0f} and {x50.loc['ui_current_policies', 'cdr_rock weathering_Mt']:.0f}~Mt\\co{{}}/yr in all three systems, and perennial crops {x50.loc['ui_current_policies', 'cdr_perennials_Mt']:.0f}~Mt\\co{{}}/yr, at costs up to the \\co{{}} price. " + \
    r"""Without the correction, under current policies, the like-for-like constraint binds and adds its price to the cost of every
land-based removal, which then only helps to meet the \co{} limit and cannot balance fossil carbon (dotted in panel a):
afforestation falls to """ + f"{x50.loc['lulucfoff_ui_current_policies', 'cdr_afforestation_Mt']:.0f} and perennial crops to {x50.loc['lulucfoff_ui_current_policies', 'cdr_perennials_Mt']:.0f}~Mt\\co{{}}/yr, while rock weathering, which balances fossil carbon, stays at {x50.loc['lulucfoff_ui_current_policies', 'cdr_rock weathering_Mt']:.0f}. " + \
    r"""Biochar is not built in any system, at 600--700~EUR/t with imports and 800~EUR/t and more in the independent systems, where
biomass is scarcer. The cost shown for geological storage is not that of a removal technology: it is the difference between
the \co{} price and the price of stored \co{} at each site, which bundles the cheapest capture and transport of a tonne to
that site, so its volume does not compete one to one with the removals.

\begin{figure}[htbp]
  \centering
  \includegraphics[width=0.92\textwidth,height=0.88\textheight,keepaspectratio]{si_v14_cdr_merit_2050.png}
  \caption{Merit order of carbon removal and geological \co{} storage in 2050: (a) current policies, (b) current policies
  with the land-sink correction, (c) independence by 2036, (d) independence by 2045. Each bar is one technology in one
  region; width: potential (Mt\co{}/yr), height: levelised cost without \co{} credit (EUR/t\co{}), from the solved dispatch
  and local prices. Hatched: not built, cost estimated at the mean local prices; dotted: the like-for-like price added to
  land-based removals. Dashed line: \co{} price plus the like-for-like price. Geological storage: \co{} price minus the price
  of stored \co{} at the site, i.e.\ the cost of capture, transport and injection of the marginal tonne.}
  \label{fig:cdr_merit}
\end{figure}

\clearpage
"""
a, b = section(14)
s = s[:a] + s14 + s[b:]

# ---------------------------------------------------------------- S15: current policies, results by sector
fd = pd.read_csv(f"{D}/final_demand_v14.csv")
S15R = ["lulucfoff_ui_current_policies", "ui_current_policies", "cp_ind2045_v12", "early_v12", "ind2045_v12"]
fd = fd[fd.run.isin(S15R)]
G = lambda sec, inp: fd[(fd.sector == sec) & fd.input.isin(inp)].groupby(["run", "year"]).TWh.sum()
lt_oil = G("Land transport", ["fossil oil"])
av_f, av_n = G("Aviation", ["fossil oil"]), G("Aviation", ["non-fossil liquids"])
# ship fuel (2026-12-30): oil, gas and methanol, without the electricity of LNG liquefaction; each pool's non-fossil share
# applies to every user (oil and gas split in final_demand_v14; methanol from pool_shares_v14.csv)
pool = pd.read_csv(f"{D}/pool_shares_v14.csv").set_index(["run", "year"])
sh_fuel = G("Shipping", ["fossil oil", "non-fossil liquids", "fossil gas", "biomethane and synthetic methane", "methanol"])
sh_nf = G("Shipping", ["non-fossil liquids", "biomethane and synthetic methane"]) \
    + G("Shipping", ["methanol"]).mul(pool.nonfossil_methanol, fill_value=0).reindex(sh_fuel.index, fill_value=0)
st_coal, st_h2 = G("Steel", ["coal"]), G("Steel", ["hydrogen"])
ely = {}
for r in S15R:
    c = pd.read_csv(f"{D}/capacities_{r}.csv")
    ely[r] = c[(c.iloc[:, 0] == "Link") & (c.iloc[:, 1] == "H2 Electrolysis")].iloc[0, 2:].astype(float) / 1e3
lte14 = pd.read_csv(f"{D}/lte_results_v14.csv").set_index(["run", "year"])
cap = (-summ.mu_import_cap).fillna(0)


def zev(r, y):
    rr = "ui_current_policies" if r == "cp_ind2045_v12" else r     # the vehicle standards fix the fleet of current policies
    return 100 * (lte14.loc[(rr, y), "BEV"] + lte14.loc[(rr, y), "FCEV"])


def scrap(r, y):
    rr = "ui_current_policies" if r == "cp_ind2045_v12" else r
    v = lte14.loc[(rr, y), "retired early"]
    return 0.0 if pd.isna(v) else 100 * v              # no early scrapping under current policies


IND = [("Zero-emission share of the car fleet, \\%", (2035, 2040), zev, 0),
       ("Fleet scrapped early, \\%", (2035, 2040), scrap, 0),
       ("Fossil oil in land transport, TWh", (2035, 2040), lambda r, y: lt_oil.get((r, y), 0.0), 0),
       ("Non-fossil share of aviation fuel, \\%", (2035, 2040, 2050), lambda r, y: 100 * av_n.get((r, y), 0) / (av_n.get((r, y), 0) + av_f.get((r, y), 0)), 0),
       ("Non-fossil share of ship fuel, \\%", (2035, 2040, 2050), lambda r, y: 100 * sh_nf.get((r, y), 0) / sh_fuel[(r, y)], 0),
       ("Electrolysis, GW of electricity input", (2035, 2040, 2050), lambda r, y: ely[r][str(y)], 0),
       ("Coal in steel, TWh", (2035, 2040, 2045), lambda r, y: st_coal.get((r, y), 0.0), 0),
       ("Hydrogen in steel, TWh", (2035, 2040, 2050), lambda r, y: st_h2.get((r, y), 0.0), 0),
       ("Direct air capture, \\mtco", (2050,), lambda r, y: summ.loc[(r, y), "dac_Mt"], 0),
       ("Price of the import cap, EUR/t\\co{}", (2035, 2040, 2045), lambda r, y: cap.get((r, y), 0.0), 0)]
trs = []
for lab, yrs, f, dd in IND:
    for k, y in enumerate(yrs):
        trs.append(f"    {lab if k == 0 else ''} & {y} & " + " & ".join(num(f(r, y), dd) for r in S15R) + r" \\")
pm = pd.concat([pd.read_csv(f"{D}/policy_mandates_v14.csv"), pd.read_csv("data/v12/policy_mandates_v12.csv").query("run == 'ui_v12'")])
pm = pm.drop_duplicates(["run", "year"]).set_index(["run", "year"])
PMR = S15R + ["ui_v12"]
PLAB = {"lulucfoff_ui_current_policies": "Current policies", "ui_current_policies": "Current policies + correction",
        "cp_ind2045_v12": "Current policies + correction, independent by 2045", "early_v12": "Independent by 2036 + correction",
        "ind2045_v12": "Independent by 2045 + correction", "ui_v12": "Least-cost path, unlimited imports + correction"}
brows = []
for k, cl in ((1, "(1) electrolytic hydrogen"), (2, "(2) non-fossil liquids"), (3, "(3) non-fossil liquids, methane, methanol")):
    brows.append(f"    \\multicolumn{{6}}{{l}}{{\\textit{{{cl}}}}} \\\\")
    for r in PMR:
        cells = []
        for y in (2030, 2035, 2040, 2045, 2050):
            lhs, rhs = pm.loc[(r, y), f"lhs{k}"], pm.loc[(r, y), f"rhs{k}"]
            t = f"{lhs:,.0f} / {rhs:,.0f}"
            cells.append(f"\\textbf{{{t}}}" if lhs < rhs - 0.5 else t)
        brows.append(f"    \\quad {PLAB[r]} & " + " & ".join(cells) + r" \\")
pmv = lambda r, y, k: (pm.loc[(r, y), f"lhs{k}"], pm.loc[(r, y), f"rhs{k}"])
p = lambda run, carrier, y: pd.read_csv(f"{D}/nodal_prices_v14_carriers.csv").set_index(["run", "carrier", "year"])["mean"][(run, carrier, y)]
res15 = r"""\subsection*{Results}
\paragraph{Cost of current policies.} Over 2025--2050, current policies with the land-sink correction cost """ + \
    f"{cum['ui_current_policies']:.2f}~trillion euros, {cum['ui_current_policies'] - cum['ui_v12']:.2f}~trillion ({100 * (cum['ui_current_policies'] / cum['ui_v12'] - 1):.1f}\\%) more than the least-cost path with unlimited imports and the same correction (the reference of the other notes); " + \
    r"""with only the policy for land transport the extra cost is 1.08~trillion euros, so the sector mandates for aviation, shipping
and industrial hydrogen add 0.04~trillion and almost all of the extra cost comes from the slower electrification of cars.
In the model run the zero-emission share of the fleet is 14, 31, 54, 84 and 96\% in 2030--2050, compared with 26, 49, 81,
100 and 100\% in the reference, and the price of fossil \co{} reaches 456~EUR/t in 2040, compared with 342. Without the
correction, current policies cost """ + f"{cum['lulucfoff_ui_current_policies']:.2f}" + r"""~trillion euros (\hyperref[note:S16]{Note S16}).
With the 2035 target for cars voted by the European Parliament, an 87.5\% cut instead of 100\% (zero-emission share of the
new vehicles 74.5\% in 2031--2035 and 87.5\% afterwards), the extra cost over the reference rises to 1.53~trillion euros,
5.3\%, of which 1.50~trillion with the policy for land transport alone. The fleet is then 29, 49, 75 and 85\% zero-emission in
2035--2050, land transport still uses 495~TWh of liquid fuels in 2050 (121~TWh with the standard in force), and the price of
fossil \co{} reaches 516~EUR/t in 2040. The final value will follow the agreement between Parliament and Council.

\paragraph{Independence imposed on current policies.} Combined with the import limits, independence under current policies
is feasible by 2050, at 0.12~trillion euros more than current policies with the correction, and by 2045, at """ + \
    f"{cum['cp_ind2045_v12'] - cum['ui_current_policies']:.2f}~trillion ({100 * (cum['cp_ind2045_v12'] / cum['ui_current_policies'] - 1):.1f}\\%); " + \
    r"""by 2040 and 2036 it is infeasible in its independence year. On the least-cost path the same targets cost 0.10, 0.21, 0.44 and
1.28~trillion euros against the reference (Table~\ref{tab:independence_year}): imposed on the sector policies in force,
independence by 2045 costs about twice as much. The difference is the car fleet, which the vehicle standards fix. In 2040,
when the import cap binds, land transport under current policies still burns """ + \
    f"{lt_oil[('cp_ind2045_v12', 2040)]:,.0f}~TWh of fossil oil, against {lt_oil[('ind2045_v12', 2040)]:,.0f}~TWh with independence by 2045 on the least-cost path; the cap is priced at {cap[('cp_ind2045_v12', 2040)]:.0f}~EUR/t\\co{{}} instead of {cap[('ind2045_v12', 2040)]:.0f}, " + \
    f"and hydrogen costs {p('cp_ind2045_v12', 'H2', 2040):.0f}~EUR/MWh and oil products {p('cp_ind2045_v12', 'kerosene for aviation', 2040):.0f}~EUR/MWh, against {p('ind2045_v12', 'H2', 2040):.0f} and {p('ind2045_v12', 'kerosene for aviation', 2040):.0f}. " + \
    f"Independence then adds {cost.loc[2040, 'cp_ind2045_v12'] - cost.loc[2040, 'ui_current_policies']:.0f}, {cost.loc[2045, 'cp_ind2045_v12'] - cost.loc[2045, 'ui_current_policies']:.0f} and {cost.loc[2050, 'cp_ind2045_v12'] - cost.loc[2050, 'ui_current_policies']:.0f}~billion euros a year to current policies in 2040, 2045 and 2050." + \
    r"""

\paragraph{How the sectors would have to change.} Table~\ref{tab:v14_sectors} compares, sector by sector, current policies
without and with the correction, current policies with independence by 2045, and the two independence pathways, in which
every sector follows its least-cost path; Figure~\ref{fig:v14_transport} shows the car fleet. Land transport changes most.
Under current policies the fleet is """ + f"{zev('ui_current_policies', 2035):.0f}\\% zero-emission in 2035 and {zev('ui_current_policies', 2040):.0f}\\% in 2040; with independence by 2045 it is {zev('ind2045_v12', 2035):.0f} and {zev('ind2045_v12', 2040):.0f}\\%, and with independence by 2036 {zev('early_v12', 2035):.0f} and {zev('early_v12', 2040):.0f}\\%. " + \
    r"""On the least-cost path the model sells only zero-emission vehicles from 2030, five years before the standards require it,
and it scraps old combustion cars at their residual value, """ + f"{scrap('ind2045_v12', 2035):.0f} and {scrap('ind2045_v12', 2040):.0f}\\% of the fleet in 2035 and 2040 for independence by 2045 and {scrap('early_v12', 2035):.0f} and {scrap('early_v12', 2040):.0f}\\% for independence by 2036; " + \
    r"""EU policy has no scrappage scheme. The fuel mandates need little change. Table~\ref{tab:cp_bind} evaluates their three
constraints on every system, the independent systems, which have no mandate, with the shares of current policies.
Independence by 2036 exceeds the minimum of constraint (2) from 2035, seven times over in that year
(""" + f"{pmv('early_v12', 2035, 2)[0]:,.0f} against {pmv('early_v12', 2035, 2)[1]:,.0f}~TWh), that of constraint (3) in 2035 and 2040 and that of constraint (1) from 2040; independence by 2045 falls short of all three before 2040. Both independent systems fall short of constraint (3) in 2045 and 2050, when they keep European gas in ships: {pmv('ind2045_v12', 2050, 3)[0]:,.0f}--{pmv('early_v12', 2050, 3)[0]:,.0f}~TWh of non-fossil liquids, methane and methanol in 2050 against a minimum of {pmv('ind2045_v12', 2050, 3)[1]:,.0f}~TWh. " + \
    r"""The fully non-fossil shipping that FuelEU Maritime requires by 2050 is thus the one mandate that conflicts with keeping
European gas, while the mandates for aviation fuel and industrial hydrogen are met without being imposed from 2040. Because the
fuels are pooled, the shares in the final demand of each sector (Table~\ref{tab:v14_sectors}) show where the fuels are burnt,
not whether a mandate is met. Electrolysis grows faster with independence by 2036, """ + f"{ely['early_v12']['2035']:.0f}~GW by 2035 against {ely['ui_current_policies']['2035']:.0f}~GW under current policies; " + \
    r"""steel stays on European coal in blast furnaces until 2045 in the independent systems, where the carbon price of current
policies moves it to hydrogen by 2040, so independence needs no early switch of steel but the coal mines and furnaces to keep
running; and the European oil that the independent systems keep in 2050 is balanced by """ + \
    f"{summ.loc[('early_v12', 2050), 'dac_Mt']:.0f}--{summ.loc[('ind2045_v12', 2050), 'dac_Mt']:.0f}~\\mtco{{}} of direct air capture, against {summ.loc[('lulucfoff_ui_current_policies', 2050), 'dac_Mt']:.0f}--{summ.loc[('ui_current_policies', 2050), 'dac_Mt']:.0f}~\\mtco{{}} under current policies, a volume for which EU law sets no target. " + \
    r"""To reach independence by 2045 at least cost, the sector policies would therefore have to change mainly for cars, with
zero-emission sales from 2030 and the scrapping of old combustion cars from 2035, and for removals from the air; to reach it
by 2036, every change would have to come earlier and be larger.

\begin{table}[htbp]
  \centering
  \caption{How the sectors differ between current policies and independence: current policies without (CP) and with the
  land-sink correction (CP+c), current policies with the correction and independence by 2045 (CP+c, I2045), and
  independence by 2036 and 2045 with the correction on the least-cost path (I2036, I2045). The fleet of current policies
  with independence is that of current policies, fixed by the vehicle standards. Shares of aviation and ship fuel: the
  non-fossil share of each pooled fuel (oil, gas, methanol), the same for every user of the pool; ship fuel without the
  electricity for LNG liquefaction (the mandates are met on the pooled fuels, Table~\ref{tab:cp_bind}).}
  \label{tab:v14_sectors}
  \resizebox{\textwidth}{!}{%
  \begin{tabular}{llrrrrr}
    \toprule
    Indicator & Year & CP & CP+c & CP+c, I2045 & I2036 & I2045 \\
    \midrule
""" + "\n".join(trs) + r"""
    \bottomrule
  \end{tabular}}
\end{table}

\begin{table}[htbp]
  \centering
  \caption{The three constraints of the mandates, production / minimum, TWh per year, on every system; the systems
  without mandates are evaluated with the shares of current policies. Bold: production below the minimum.}
  \label{tab:cp_bind}
  \scriptsize
  \begin{tabular}{lrrrrr}
    \toprule
    & 2030 & 2035 & 2040 & 2045 & 2050 \\
    \midrule
""" + "\n".join(brows) + r"""
    \bottomrule
  \end{tabular}
\end{table}
""" + "\n" + fig9[fig9.index("\\begin{figure}"):]
a, b = section(15)
body = s[a:b]
i0 = body.index("\\paragraph{Results.}")
i1 = body.index("\\begin{table}[htbp]\n  \\centering\n  \\caption{Mandates of the scenario")
j0 = body.index("\\begin{table}[htbp]", body.index("\\label{tab:cp}"))
j1 = body.index("\\end{table}", j0) + len("\\end{table}")
assert "tab:cp_bind" in body[j0:j1]
tabcp = body[i1:j0]
body = body[:i0] + tabcp.rstrip() + "\n\n" + res15 + body[j1:]
body = body.replace("""Table~\\ref{tab:cp_bind} compares them with the reference: the minima exceed the production of
the reference for hydrogen until 2045, where the minimum includes the electrolytic hydrogen of the synthetic fuels that the
scenario makes, and for aviation and shipping in every horizon; in 2050 only constraint~(3) falls short, and slightly, so
the 2050 systems stay comparable. In the current-policy run""", """Table~\\ref{tab:cp_bind} (Results) evaluates them on every system of the paper, each with its own use of
hydrogen and its own demand for aviation and ship fuel; the systems without mandates are evaluated with the shares of current
policies. In the current-policy run""")
assert "compares them with the reference" not in body
body = body.replace("Note S15. Scenario with current policies", "Note S15. Current policies: modelling, and the sector changes that independence requires")
s = s[:a] + body + s[b:]
# ---------------------------------------------------------------- S16: the land sink
PAIRS = [("ui_v12", "lulucfoff_ui_v12", "Least-cost path, unlimited imports"), ("ui_current_policies", "lulucfoff_ui_current_policies", "Current policies"),
         ("early_v12", "lulucfoff_early_v12", "Independent by 2036"), ("ind2045_v12", "lulucfoff_ind2045_v12", "Independent by 2045")]


def shock2050(r):
    d = pd.read_csv(f"../dispatch_v12/{r}_2050.csv").set_index("case")
    return float(d.loc["v11_2022", "opex_bn"] - d.loc["model", "opex_bn"])


def land(r, y=2050):
    return sum(summ.loc[(r, y), c] for c in ("cdr_afforestation_Mt", "cdr_perennials_Mt", "cdr_biochar_Mt"))


trows = []
for w, wo, lab in PAIRS:
    vals = [(cum[wo], cum[w], 2)]
    for c in ("oil_TWh", "gas_TWh", "biomass_import_TWh", "dac_Mt"):
        vals.append((summ.loc[(wo, 2050), c], summ.loc[(w, 2050), c], 0))
    vals += [(land(wo), land(w), 0), (shock2050(wo), shock2050(w), 0)]
    trows.append(f"    {lab} & " + " & ".join(f"{num(a, dd)} / {num(b, dd)}" for a, b, dd in vals) + r" \\")
lfl = (-summ.mu_like_for_like).unstack("run").fillna(0)
s16 = r"""\section*{Note S16. The land sink: every pathway with and without the correction}
\phantomsection\label{note:S16}
\addcontentsline{toc}{section}{Note S16. The land sink: every pathway with and without the correction}

The main text compares current policies with and without the correction of the climate path for the projected shortfall of
the land sink (Experimental procedures, \hyperref[note:S4]{Note S4}). This note compares the four pathways of version 14
both ways: the least-cost path with unlimited imports, current policies, and independence by 2036 and by 2045
(Table~\ref{tab:landsink}, Figure~\ref{fig:landsink}). Without the correction, the climate path of the model reaches net zero
in 2050, and the like-for-like constraint (\hyperref[note:S2]{Note S2}) binds, because land-based removals would otherwise
balance fossil carbon: its price is """ + \
    f"{lfl.loc[2035:2050, 'lulucfoff_ui_v12'].min():.0f}--{lfl.loc[2035:2050, 'lulucfoff_ui_v12'].max():.0f}~EUR/t on the least-cost path and {lfl.loc[2035:2050, 'lulucfoff_ui_current_policies'].min():.0f}--{lfl.loc[2035:2050, 'lulucfoff_ui_current_policies'].max():.0f}~EUR/t under current policies from 2035, {lfl.loc[2035:2050, 'lulucfoff_ind2045_v12'].min():.0f}--{lfl.loc[2035:2050, 'lulucfoff_ind2045_v12'].max():.0f}~EUR/t with independence by 2045 and up to {lfl['lulucfoff_early_v12'].max():.0f}~EUR/t with independence by 2036 from 2045. " + \
    r"""With the correction, the land removals go into the shortfall of the sink and the constraint does not bind.

The correction costs """ + \
    f"{cum['ui_v12'] - cum['lulucfoff_ui_v12']:.2f}~trillion euros on the least-cost path, {cum['ui_current_policies'] - cum['lulucfoff_ui_current_policies']:.2f}~trillion under current policies, {cum['early_v12'] - cum['lulucfoff_early_v12']:.2f}~trillion with independence by 2036 and {cum['ind2045_v12'] - cum['lulucfoff_ind2045_v12']:.2f}~trillion with independence by 2045 over 2025--2050; " + \
    f"it costs less with independence, because the import cap already removes part of the fossil fuels that the tighter target would. The premium of independence over the least-cost path is accordingly smaller with the correction: {cum['ind2045_v12'] - cum['ui_v12']:.2f} against {cum['lulucfoff_ind2045_v12'] - cum['lulucfoff_ui_v12']:.2f}~trillion euros by 2045 and {cum['early_v12'] - cum['ui_v12']:.2f} against {cum['lulucfoff_early_v12'] - cum['lulucfoff_ui_v12']:.2f}~trillion by 2036. " + \
    r"""In 2050, the correction removes fossil oil from the least-cost path with unlimited imports, halves the gas of current
policies, and lowers the oil that the independent systems keep, while direct air capture and land-based removals grow in every
pathway. The imports of solid biomass hardly change on the least-cost path, which imports more than 500~TWh in 2050 either
way, and fall by a quarter under current policies. A 2022-type shock costs every pathway less with the correction in 2050,
most under current policies, where the gas falls most.

\begin{table}[htbp]
  \centering
  \caption{Every pathway without / with the land-sink correction: cumulative system cost 2025--2050 (trillion EUR) and, in
  2050, fossil oil and gas (TWh), imports of solid biomass (TWh), direct air capture (\mtco), land-based removals
  (afforestation, perennial crops and biochar, \mtco) and the extra cost of a 2022-type shock (solved, bn EUR).}
  \label{tab:landsink}
  \resizebox{\textwidth}{!}{%
  \begin{tabular}{lrrrrrrr}
    \toprule
    Pathway & Cost & Oil & Gas & Biomass imports & DAC & Land removals & 2022 shock \\
    \midrule
""" + "\n".join(trows) + r"""
    \bottomrule
  \end{tabular}}
\end{table}

\begin{figure}[htbp]
  \centering
  \includegraphics[width=\textwidth]{si_v14_landsink.png}
  \caption{Every pathway without (hatched) and with (filled) the land-sink correction: cumulative system cost 2025--2050 and,
  in 2050, fossil oil, fossil gas, imported solid biomass, direct air capture, land-based removals and the extra cost of a
  2022-type shock (solved).}
  \label{fig:landsink}
\end{figure}

\clearpage
"""
s = s.rstrip() + "\n\n" + s16
rep("  \\begin{tabular}{llrr}\n    \\toprule\n    Sensitivity & Independence by", "  \\resizebox{\\textwidth}{!}{%\n  \\begin{tabular}{llrr}\n    \\toprule\n    Sensitivity & Independence by")
a = s.index("Sensitivity & Independence by")
b = s.index("\\end{tabular}", a)
s = s[:b] + "\\end{tabular}}" + s[b + len("\\end{tabular}"):]


def wrap(start):
    """Scale the table that starts with this line to the text width (tables slightly wider than the page)."""
    global s
    a = s.index(start)
    b = s.index("\\end{tabular}", a)
    s = s[:a] + "  \\resizebox{\\textwidth}{!}{%\n" + s[a:b] + "\\end{tabular}}" + s[b + len("\\end{tabular}"):]


for start in ("  \\begin{tabular}{lrrrrrrr}\n    \\toprule\n    Scenario & 2025",
              "  \\begin{tabular}{p{0.13\\textwidth}p{0.25\\textwidth}p{0.25\\textwidth}p{0.29\\textwidth}}",
              "  \\begin{tabular}{llrrrrrr}\n    \\toprule\n    System & Year & gas",
              "  \\begin{tabular}{lrrrrr}\n    \\toprule\n    & 2030 & 2035"):
    assert s.count(start) == 1, start[:60]
    wrap(start)
s = "\\sloppy\n" + s
s = "% Supplement of paper v14 (2026-12-27), written by make_supplement_v14.py (model repository) from supplemental_body.tex;\n% edit the generator, not this file.\n" + s
# ---------------------------------------------------------------- new structure (Parts I-IV, Notes S1-S10)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from supplement_v14_structure import restructure  # noqa: E402

icn = pd.read_csv(f"{D}/industry_energy_cost_v14_nocredit.csv")
icn = icn[(icn.category != "internal") & ~icn.category.str.startswith("memo")]
IC = icn.groupby(["product", "run", "year"]).EUR_per_unit.sum()
ic = lambda prod, r, y: f"{IC[(prod, r, y)]:,.0f}"
M4 = ["lulucfoff_ui_current_policies", "ui_current_policies", "early_v12", "ind2045_v12"]
rng = lambda prod, y, runs=M4: f"{min(IC[(prod, r, y)] for r in runs):,.0f}--{max(IC[(prod, r, y)] for r in runs):,.0f}"
industry_text = (
    r"""\mainfig{fig:prices}{}{4} gives the binding constraints, the prices of energy and the levelised cost of production of
ammonia, steel and cement of the four systems; the costs follow the fuel each product depends on and the price of fossil
carbon it pays. Ammonia follows hydrogen: in 2035 independence by 2036 raises it to """ + ic("ammonia", "early_v12", 2035) +
    r"""~EUR/t, against """ + rng("ammonia", 2035, M4[:2] + M4[3:]) + r"""~EUR/t in the other systems, and by 2050 all four are at """ +
    rng("ammonia", 2050) + r"""~EUR/t. Steel follows the price of fossil carbon on coal: it costs least where coal pays no \co{}
price, """ + ic("steel", "early_v12", 2035) + r"""~EUR/t with independence by 2036 in 2035, when the import cap binds instead of
the \co{} limit, and most under current policies without the correction in 2035, """ + ic("steel", "lulucfoff_ui_current_policies", 2035) +
    r"""~EUR/t, when the like-for-like constraint adds its price to coal; by 2050 it costs """ + rng("steel", 2050) +
    r"""~EUR/t in every system. Cement pays for the process \co{} of its kilns: """ + ic("cement", "ui_current_policies", 2040) +
    r"""~EUR/t in 2040 under current policies with the correction, where the \co{} price peaks at 456~EUR/t, against """ +
    f"{min(IC[('cement', r, 2040)] for r in M4 if r != 'ui_current_policies'):,.0f}--{max(IC[('cement', r, 2040)] for r in M4 if r != 'ui_current_policies'):,.0f}" +
    r"""~EUR/t in the other systems; in 2050 it is cheapest under current policies without the correction, """ +
    ic("cement", "lulucfoff_ui_current_policies", 2050) + r"""~EUR/t, and dearest in the independent systems, """ +
    f"{min(IC[('cement', r, 2050)] for r in ('early_v12', 'ind2045_v12')):,.0f}--{max(IC[('cement', r, 2050)] for r in ('early_v12', 'ind2045_v12')):,.0f}" +
    r"""~EUR/t, where the price of fossil \co{} is highest.""")
s = restructure(s, {"cp_ind_vs_cp": f"{cum['cp_ind2045_v12'] - cum['lulucfoff_ui_current_policies']:.2f}",
                    "industry_text": industry_text})
open(os.path.join(P, "supplemental_body_v14.tex"), "w").write(s)
print("wrote supplemental_body_v14.tex", len(s.splitlines()), "lines")
print(f"S10 check: 2022 fit error from 2035 max {e22[late].max():.2f} bn ({100 * r22[late].max():.2f}%), 2030 max {100 * r22[~late].max():.2f}%; gob4 {100 * g4.max():.2f}%; g130 {100 * g130.max():.2f}%; eig max {fm.H_max_eigenvalue.max():.2e}")
