"""
Structure of the supplement of paper v14 (2026-12-27), applied by make_supplement_v14.py to the notes it generates:
Part I methods (S1 overview and scenarios, S2 the model sector by sector, S3 climate target, S4 independence limits,
S5 current policies, S6 mathematical formulation, S7 price-shock analysis), Part II sensitivity analysis (S8, all further
capacity-expansion runs), Part III supplementary results of the four systems (S9), Part IV data (S10), as in Neumann et al.
(2023, Joule). The old notes (S1-S16 of v12/v13) are cut into pieces and placed; references between notes are remapped.
"""
import re

OLD2NEW = {1: 4, 2: 3, 3: 4, 4: 3, 5: 2, 6: 2, 7: 2, 8: 1, 9: 2, 10: 7, 11: 8, 12: 2, 13: 9, 14: 9, 15: 5, 16: 8}


def split_notes(s):
    head = s[:s.index("\\section*{Note S1.")]
    parts = re.split(r"\\section\*\{Note S(\d+)\. ", s[len(head):])
    notes = {}
    for k in range(1, len(parts), 2):
        n, body = int(parts[k]), parts[k + 1]
        body = body[body.index("\\addcontentsline{toc}{section}"):]
        body = body[body.index("\n") + 1:]
        notes[n] = body
    return head, notes


def remap(t):
    t = re.sub(r"\\hyperref\[note:S(\d+)\]\{Note S(\d+)\}", lambda m: f"\\hyperref[note:S{OLD2NEW[int(m.group(1))]}]{{Note S{OLD2NEW[int(m.group(1))]}}}", t)
    t = re.sub(r"\\snote\{(\d+)\}", lambda m: f"\\snote{{{OLD2NEW[int(m.group(1))]}}}", t)
    # plain-text references (not inside a link), e.g. "(Note S15)" in a table
    t = re.sub(r"(?<![{\w])Note S(\d+)\b", lambda m: f"Note S{OLD2NEW[int(m.group(1))]}", t)
    return t


def between(t, a, b=None):
    i = t.index(a) + len(a)
    j = t.index(b, i) if b else len(t)
    return t[i:j]


def demote(t):
    return t.replace("\\subsection*{", "\\subsubsection*{")


def strip_clearpage(t):
    return t.replace("\\clearpage", "").rstrip() + "\n"


def table(t, label):
    i = t.index(f"\\label{{{label}}}")
    a = t.rfind("\\begin{table}", 0, i)
    b = t.index("\\end{table}", i) + len("\\end{table}")
    return t[a:b]


def note(n, title):
    return (f"\\section*{{Note S{n}. {title}}}\n\\phantomsection\\label{{note:S{n}}}\n"
            f"\\addcontentsline{{toc}}{{section}}{{Note S{n}. {title}}}\n\n")


def sub(code, title):
    return f"\\subsection*{{S{code} {title}}}\n\\phantomsection\\label{{note:S{code}}}\n\\addcontentsline{{toc}}{{subsection}}{{S{code} {title}}}\n"


def part(title):
    return (f"\\clearpage\n\\phantomsection\\addcontentsline{{toc}}{{part}}{{{title}}}\n"
            f"\\begin{{center}}\\Large\\textbf{{{title}}}\\end{{center}}\n\\vspace{{6pt}}\n\n")


def restructure(s, v):
    """s: the generated supplement with the old notes; v: numbers computed by make_supplement_v14.py."""
    head, N = split_notes(s)
    N = {k: remap(b) for k, b in N.items()}
    o8, o10, o12, o15 = N[8], N[10], N[12], N[15]
    config = between(o8, "\\subsection*{Configuration}", "\\subsection*{Hydrogen ramp}")
    config = config.replace("The runs of this version (v14: the runs of v12 and three more) are preliminary", "The runs are preliminary")
    config = config.replace("are described in Notes S1, S2 and S4.", "are described in Notes S3 and S4.")
    config = config.replace("Notes S5--S6)", "Note S2)")
    h2ramp = between(o8, "\\subsection*{Hydrogen ramp}", "\\subsection*{Runs of version 14}")
    costs_tab = table(o8, "tab:v14_costs")
    years_tab = table(o8, "tab:independence_year")
    shock_method = between(o10, "\\subsection*{Method}", "\\subsection*{Response surface}")
    shock_fit = between(o10, "\\subsection*{Response surface}", "\\subsection*{Results}")
    shock_results = between(o10, "\\subsection*{Results}")
    for a, b in (("Each system and year has thirteen cases from version 12:", "Each system and year has thirteen basic cases:"),
                 ("Version 14 adds four gas cases", "Four gas cases are added"),
                 ("(nine of version 12 and, where solved, the four gas cases of version 14)", "(the nine basic cases and, where solved, the four gas cases)"),
                 ("In version 12, without the gas cases, the fit underestimated", "Without the gas cases, a fit to the basic cases alone underestimated")):
        shock_method, shock_fit = shock_method.replace(a, b), shock_fit.replace(a, b)
    shock_fit = shock_fit.replace("Figure~\\ref{fig:v14_shock_maps_all} shows the surface over the prices of gas and oil for the four systems\nand every year, Figure~\\ref{fig:shock_ternary} the cost of one price doubling shared between the three fuels, and\nFigure~\\ref{fig:shock_hist} the historical shocks replayed on each system.",
                                  "The results are in \\hyperref[note:S9.5]{Note S9.5}.")
    industry_method = o12[:o12.index("\\subsection*{Results}")]
    # 2026-12-29: high-value chemicals moved to the introduction of S2.4; the formula named levelised cost of production
    hvc = "\nHigh-value chemicals are not included in the cost comparison: their only\ninput in the model is naphtha from the oil bus, so their cost follows the\nprice of oil (\\mainfig{fig:prices}{}{4}).\n"
    assert industry_method.count(hvc) == 1, "high-value chemicals paragraph not found"
    industry_method = industry_method.replace(hvc, "")
    ch = "\\subsection*{Endogenous and exogenous choices}\n"
    assert industry_method.count(ch) == 1, "industry choices heading not found"
    industry_method = industry_method.replace(ch, ch + "Table~\\ref{tab:industry_repr} lists, for each product, what the model chooses and what is fixed.\n")
    for a, b in (("\\subsection*{Formula}\nFor a product $k$, the production chain $\\mathcal{L}_k$ is the set of links",
                  "\\subsection*{Levelised cost of production}\nFor a product $k$, the levelised cost of production $C_k$ is computed over its production chain\n$\\mathcal{L}_k$, the set of links"),):
        assert industry_method.count(a) == 1, a[:40]
        industry_method = industry_method.replace(a, b)
    cp_results = between(o15, "\\subsection*{Results}", "\\paragraph{How the sectors would have to change.}")
    cp_sectors = "\\paragraph{How the sectors would have to change.}" + between(o15, "\\paragraph{How the sectors would have to change.}")
    three = "\\paragraph{From one constraint per sector to three constraints.}" + between(o15, "\\paragraph{From one constraint per sector to three constraints.}", "\\paragraph{Buildings, power and carbon removal.}")
    three = three.replace("""Table~\\ref{tab:cp_bind} (Results) evaluates them on every system of the paper""", """Table~\\ref{tab:cp_bind} (\\hyperref[note:S9.6]{Note S9.6}) evaluates them on every system of the paper""")
    N[9] = re.sub(r"In the runs of this\s+version the model chooses", "The model chooses", N[9])
    lte = N[9].replace("in the scenario with current policies it sells exactly that share (\\snote{5}).", "in the scenario with current policies it sells exactly that share (\\hyperref[note:S5]{Note S5}).")
    # 2026-12-29: the cultivation emissions of first-generation biofuels stated briefly, as an assumption
    old_ef = N[6][N[6].index("The biofuels are not carbon-neutral:"):N[6].index("Food and feed production lost on converted\nland is not modelled.")]
    N[6] = N[6].replace(old_ef, (
        "For first-generation biofuels we assume emission factors for growing their crops: 0.091~\\tco{}e/MWh for bioethanol\n"
        "and 0.066~\\tco{}e/MWh for biodiesel, mixed per node by the national production (field N$_2$O, soil acidification and\n"
        "imported nitrogen fertiliser, the parts the model does not count elsewhere; EU-average inputs of the JRC data for the\n"
        "RED default values \\citep{edwards_jrc_2019}). Solid biomass and biogas carry no such factor. "))
    afforestation = demote(N[5]).replace("This note improves the afforestation method of Fernandes et al.", "We improve the afforestation method of Fernandes et al.")
    lines = demote(N[13]).replace("feasible scenarios of version 12 (top: least-cost path;", "all feasible runs (top: least-cost path;")
    out = [head.rstrip() + "\n\n"]

    # ================================================================== Part I
    out.append(part("Part I. Supplemental experimental procedures"))
    out.append(note(1, "Model overview and scenarios"))
    out.append(r"""This supplement first describes the model and the methods (Notes S1--S7), then the sensitivity analysis with all further
capacity-expansion runs (Note S8), the supplementary results of the four systems of the main text (Note S9) and the input
data (Note S10).

\subsection*{Model and configuration}
""" + config.strip() + r"""

\subsection*{Existing work and what this paper adds}
The model is PyPSA-Eur in its sector-coupled form, and several of its components come from earlier work. Table~\ref{tab:components}
gives the setting of each component in this paper, with the work it builds on; what this paper adds or changes is marked as
such. \hyperref[note:S2]{Note S2} describes the sectors and \hyperref[note:S6]{Note S6} gives the formulation.

\begin{table}[htbp]
  \centering
  \caption{Components of the model and their setting in this paper. What this paper adds or changes is marked as new or changed.}
  \label{tab:components}
  \scriptsize
  \begin{tabularx}{\textwidth}{>{\raggedright\arraybackslash}p{2.7cm}>{\raggedright\arraybackslash}X}
    \toprule
    Component & Setting in this paper \\
    \midrule
    Electricity, heat, networks & PyPSA-Eur \citep{horsch_pypsa-eur_2018,brown_synergies_2018,victoria_speed_2022}, with hydrogen and \co{} networks \citep{neumann_potential_2023,hofmann_networks_2025}; brownfield pathway 2025--2050 with myopic foresight; power grid at most 1.25 times today's volume by 2050; hydrogen ramp (S2.5) \\
    Land transport & choice of powertrain \citep{kalweit_endogenous_2025} and fleet turnover \citep{zeyen_burdens_2025,pypsa_eur_pr960}; \emph{changed in this paper:} renewal of the fleet chosen by the model, with early scrapping at the residual value and a market cap; vehicle standards as a European minimum; chargers sized with the fleet and costed; vehicle costs as differences (S2.2) \\
    Shipping & \emph{new in this paper:} endogenous choice of oil, methanol and LNG, with liquefaction and methane slip for LNG; in PyPSA-Eur the fuel shares are set exogenously (S2.3) \\
    Aviation & kerosene from the European pool of liquid hydrocarbons, as in PyPSA-Eur \\
    Industry & process heat by temperature \citep{pypsa_eur_pr611,pypsa_eur_pr1943} and routes of steel and cement \citep{pypsa_eur_pr1719}, as in PyPSA-Eur; for the analysis, the levelised cost of production of ammonia, steel and cement (S2.4) \\
    Biomass and first-generation biofuels & potentials of PyPSA-Eur \citep{ruiz_enspreso_2015}; first-generation biofuels capped at their 2019 use and used only if chosen, with assumed emission factors for growing their crops; they share their land with perennial crops \citep{fernandes_cdr_2026} (S2.6) \\
    Carbon dioxide removal & afforestation, perennialisation, rock weathering and biochar \citep{fernandes_cdr_2026,kalweit_cdr_mga_2026}, direct air capture and bioenergy with carbon capture of PyPSA-Eur; \emph{changed in this paper:} afforestation potential from the growth of new forest per region, with rotation age, cost and crediting, instead of national carbon densities of existing forests (S2.7) \\
    Climate path & \co{} limit of PyPSA-Eur, about 1.7\,\textdegree C; \emph{new in this paper:} correction for the projected shortfall of the land sink and like-for-like balance of fossil carbon (S3) \\
    Energy independence & \emph{new in this paper:} total import cap, limits per fuel from the target year, limit on biomass imports, no imports of hydrogen derivatives (S4) \\
    Current policies & \emph{set up for this paper:} a mix of defaults of PyPSA-Eur, the assumptions of the endogenous sectors above and new constraints (S5) \\
    Price shocks & \emph{new in this paper:} dispatch with fixed capacities, response surface, measures of exposure (S7) \\
    Techno-economic data & technology-data \citep{technology_data}, costs in euros of 2025 (S10) \\
    \bottomrule
  \end{tabularx}
\end{table}

\subsection*{Scenarios and runs}
The main text compares four systems: current policies, current policies with the land-sink correction, and independence by
2036 and by 2045, both with the correction and with every sector on its least-cost path. In this supplement, independence by
2036 and by 2045 are these two runs unless stated otherwise, and \emph{the least-cost reference} is the least-cost path with
unlimited imports and the land-sink correction, which separates the effect of the sector policies from that of
independence. Table~\ref{tab:runs} lists all capacity-expansion runs and where they are used; for independence in 2040 and
2045 the \co{} limit for fuels is shifted up so that it meets the European secure production in the target year
(\hyperref[note:S4]{Note S4}).

\begin{table}[htbp]
  \centering
  \caption{Capacity-expansion runs. Main: the four systems of the main text. All runs share the configuration above.}
  \label{tab:runs}
  \scriptsize
  \begin{tabularx}{\textwidth}{>{\raggedright\arraybackslash}p{4.6cm}>{\raggedright\arraybackslash}X>{\raggedright\arraybackslash}p{2.0cm}}
    \toprule
    Run (name in the code) & Description & Used in \\
    \midrule
    Current policies (lulucfoff\_ui\_current\_policies) & unlimited imports, policies in force (S5), climate path without the land-sink correction & main, S8, S9 \\
    Current policies + land-sink correction (ui\_current\_policies) & as above, corrected climate path & main, S8, S9 \\
    Independent by 2036 + land-sink correction (early\_v12) & least-cost sectors, imports end in 2036 & main, S8, S9 \\
    Independent by 2045 + land-sink correction (ind2045\_v12) & least-cost sectors, imports end in 2045 & main, S8, S9 \\
    \midrule
    Least-cost reference (ui\_v12) & least-cost sectors, unlimited imports, corrected climate path & S8, S9 \\
    Independent by 2040, by 2050 (ind2040\_v12, late\_v12) & least-cost sectors, imports end in 2040 or 2050 & S8.1 \\
    Land transport at current policies (ui\_v12\_ltcp) & least-cost reference with only the policy for cars & S8.2 \\
    Current policies + correction, independent by 2050, by 2045 (cp\_late\_v12, cp\_ind2045\_v12) & import limits imposed on current policies & S8.2, main Fig.~2 \\
    Cars 87.5\% (ui\_current\_policies\_ep875, ui\_v12\_ltcp\_ep875, cp\_ind2045\_v12\_ep875) & car standard voted by the European Parliament in December 2026 & S8.2 \\
    Without the land-sink correction (lulucfoff\_ui\_v12, lulucfoff\_early\_v12, lulucfoff\_ind2045\_v12) & least-cost reference and both independence pathways, climate path without the correction & S8.3 \\
    Levers (cdroff\_, s400\_, grid15\_ with early\_v12 and ind2045\_v12) & no novel removals, \co{} storage of 400~\mtco/yr, power grid 1.5 times today's & S8.4 \\
    \bottomrule
  \end{tabularx}
\end{table}

""")
    # ------------------------------------------------------------------ S2 sectors
    out.append(note(2, "The model sector by sector"))
    out.append(r"""This note describes how each sector is represented, what comes from PyPSA-Eur and earlier work, and what this paper adds
(Table~\ref{tab:components}); the constraints are written out in \hyperref[note:S6]{Note S6}.

""" + sub("2.1", "Electricity, heat and networks") + r"""
Electricity, heating and the energy networks follow the sector-coupled PyPSA-Eur \citep{brown_synergies_2018,victoria_speed_2022}
at 90 regions: renewable and conventional generation, storage, the supply of heat in buildings and district heating, and the
networks of electricity, gas, hydrogen and \co{} \citep{neumann_potential_2023,hofmann_networks_2025}. The power grid may grow
by at most 4.6\% of its volume per planning horizon, 1.25 times today's volume by 2050; the hydrogen and \co{} networks are
not limited. The renovation of buildings is exogenous, as in PyPSA-Eur.

""" + sub("2.2", "Land transport") + lte.strip() + "\n\n" + sub("2.3", "Shipping and aviation") + r"""
In PyPSA-Eur the fuels of shipping follow exogenous shares. In this paper they are a result of the model: one shipping
demand per region, the fuel energy of today's shipping, is met in every time step by the cheapest mix of oil, methanol and
LNG. Gas can fuel ships only as LNG, through a liquefaction plant with its capital cost and its use of electricity; methanol
and liquid fuels can be fossil, biogenic or synthetic, and all fuels count against the \co{} limit like those of the other
sectors. Aviation uses kerosene from the European pool of liquid hydrocarbons, as in PyPSA-Eur.

""" + N[7].strip() + "\n\n" + sub("2.4", "Industry") + r"""
Industrial process heat is supplied by temperature level \citep{pypsa_eur_pr611,pypsa_eur_pr1943}, and the routes of steel
and cement are endogenous \citep{pypsa_eur_pr1719}; this paper does not change them. For the analysis we compute the levelised
cost of production of ammonia, steel and cement, as follows. High-value chemicals are not included: their only input in the
model is naphtha from the oil bus, so their cost follows the price of oil (\mainfig{fig:prices}{}{4}).

""" + demote(industry_method).strip() + "\n\n" + sub("2.5", "Hydrogen and the hydrogen ramp") + h2ramp.strip() + "\n\n" +
               sub("2.6", "Biomass, first-generation biofuels and perennialisation") + r"""
Solid biomass and biogas, their potentials and uses follow PyPSA-Eur and the ENSPRESO data \citep{ruiz_enspreso_2015};
imports of solid biomass are limited as described in \hyperref[note:S4]{Note S4}.

""" + N[6].strip() + "\n\n" + sub("2.7", "Carbon dioxide removal and geological storage") + r"""
Novel carbon removal follows Fernandes et al.\ \citep{fernandes_cdr_2026}: afforestation of transitional woodland and shrub
land, the perennialisation of first-generation biofuel cropland (S2.6), enhanced rock weathering and biochar, next to the
direct air capture and bioenergy with carbon capture of PyPSA-Eur. This paper changes the afforestation potential: instead of
the national carbon densities of existing forests, it uses the growth of new forest in each region, with its rotation age,
cost and crediting, as described below. Geological storage of \co{} is limited to 40, 100, 180 and 250~\mtco/yr in
2030--2045 and to 250~\mtco/yr in 2050, the default path of PyPSA-Eur.

""" + afforestation.strip() + "\n\n")
    # ------------------------------------------------------------------ S3 climate target
    out.append(note(3, "Climate target: the land-sink correction and the like-for-like balance"))
    out.append(r"""The climate path of PyPSA-Eur is corrected for the projected shortfall of the land sink (S3.1), and fossil carbon must be
balanced by geological storage or rock weathering (S3.2).

""" + sub("3.1", "The shortfall of the land sink") + demote(N[4]).strip() + "\n\n" + sub("3.2", "Like-for-like balance of fossil carbon") +
               demote(N[2]).strip() + "\n\n")
    # ------------------------------------------------------------------ S4 independence limits
    out.append(note(4, "Energy-independence limits"))
    out.append(sub("4.1", "Import limits") + demote(N[1]).replace("not used in the runs of this version", "not used in the runs").strip() + "\n\n" +
               sub("4.2", "Data for the security limits") + demote(N[3]).strip() + "\n\n")
    # ------------------------------------------------------------------ S5 current policies
    out.append(note(5, "Current policies"))
    out.append(r"""The scenario with current policies adds to the least-cost model the policies in force that act on the energy system. It is
not a new model: many of its settings are defaults of PyPSA-Eur, decided in the work cited in Table~\ref{tab:cp}, which we keep
and do not revisit; the representation of land transport is changed and discussed in this paper, which is responsible for it
and for the three new mandate constraints. Table~\ref{tab:cp} lists, for each sector, the legislation, its representation in
the model and where the representation comes from; the paragraphs below motivate each choice against the legislation. The policies apply from 2030, so that all runs share the base year 2025, and to all 34 countries, including
Norway and the United Kingdom, whose own policies are similar but not identical.

\begin{table}[htbp]
  \centering
  \caption{Current policies: legislation, representation in the model (2030, 2035, 2040, 2045, 2050; none in 2025) and its
  origin.}
  \label{tab:cp}
  \scriptsize
  \begin{tabularx}{\textwidth}{>{\raggedright\arraybackslash}p{1.9cm}>{\raggedright\arraybackslash}p{3.3cm}>{\raggedright\arraybackslash}X>{\raggedright\arraybackslash}p{2.6cm}}
    \toprule
    Sector & Legislation & In the model & Origin \\
    \midrule
    Climate & European Climate Law & \co{} limit of the climate path, net zero in 2050; with the land-sink correction, net $-129$~\mtco{} in 2050 (S3) & PyPSA-Eur path of about 1.7\,\textdegree C \citep{victoria_speed_2022}; correction new (S3) \\
    Cars, vans, trucks, buses & Regulations (EU) 2023/851, 2024/1610 & zero-emission share of new vehicles exactly 42, 82, 100, 100, 100\%; no early scrapping & this paper: minimum in all runs (S2.2), exact share and no scrapping in this scenario \\
    Aviation & ReFuelEU Aviation, Regulation (EU) 2023/2405 & non-fossil liquids $\geq s_{\mathrm{av}}$ = 6, 20, 34, 42, 70\% of aviation fuel (constraint 2) & new constraint on the aviation demand of PyPSA-Eur \citep{neumann_potential_2023} \\
    Shipping & FuelEU Maritime, Regulation (EU) 2023/1805 & well-to-wake GHG intensity cut by 6, 14.5, 31, 62, 80\% (no fuel share prescribed), modelled as non-fossil fuels $\geq s_{\mathrm{sh}}$ = 7.5, 18, 39, 77, 100\% of ship fuel with non-fossil fuel at 18~gCO$_2$e/MJ (constraint 3) & new constraint on the shipping demand of PyPSA-Eur \citep{neumann_potential_2023}, with the endogenous fuels of S2.3 \\
    Industrial hydrogen & RED~III, Directive (EU) 2023/2413, Art.~22a & electrolytic hydrogen $\geq q$ = 42, 60, 60, 60, 60\% of industrial hydrogen (constraint 1) & new constraint \\
    Steel, cement, chemicals & EU ETS & through the \co{} limit, routes endogenous & PyPSA-Eur \citep{neumann_potential_2023,pypsa_eur_pr1719} \\
    Buildings & EPBD (recast) & exogenous renovation & PyPSA-Eur \citep{zeyen_heat_2021} \\
    Power & RED~III renewables target & not imposed & PyPSA-Eur \\
    Removals, storage & CRCF; Net-Zero Industry Act & all removals allowed, none required; storage limit 40--250~\mtco/yr (S2.7) & removals \citep{fernandes_cdr_2026}; storage path of PyPSA-Eur \\
    \bottomrule
  \end{tabularx}
\end{table}

\paragraph{Climate.} The European Climate Law sets climate neutrality by 2050 for the whole economy, counting the net removals
of the land sink. All runs follow the \co{} limit of PyPSA-Eur, a path of about 1.7\,\textdegree C \citep{victoria_speed_2022}
that covers the modelled sectors; current policies are run
on this path and on the path corrected for the projected shortfall of the land sink (\hyperref[note:S3]{Note S3}). The first is
what energy-system models of Europe usually assume; the second is what the law requires of the energy system if the land sink
falls short as the Member States project.

\paragraph{Land transport.} The CO$_2$ standards require new cars and vans to emit on average 55\% (vans 50\%) less \co{} than
in 2021 by 2030 and 100\% less from 2035 \citep{eu_cars_2023}, and heavy-duty vehicles 45\%, 65\% and 90\% less in 2030, 2035
and 2040 \citep{eu_hdv_2024}. The standards regulate the average of the vehicles sold in the EU, not those of each country, so
the model imposes them as a minimum zero-emission share of the vehicles bought in each horizon, averaged over Europe and
weighted by the demand of each region: 42\% of the sales of 2026--2030, the share that meets the 2030 target if the other new
cars emit as today, 82\% of 2031--2035 and 100\% afterwards. This minimum belongs to the land-transport model of this paper
and applies to all runs (\hyperref[note:S2.2]{Note S2.2}); the least-cost runs may sell more. Under current policies the share
is also a maximum: today's sales lag behind the cost-optimal choice of the model, which would sell only zero-emission vehicles
from 2030, and the market follows the standards rather than running ahead of them. Vehicles are not scrapped early, because EU
policy has no scrappage scheme, so they leave the fleet only at 20 years. The model has one road fleet, so vans, trucks and
buses follow the path of cars, which is faster than the heavy-duty standards require. These choices are those of this paper,
whose model of land transport they belong to. The Commission's proposal to lower the
2035 target for cars to 90\% is under negotiation \citep{ec_automotive_2025}; the variant with the 87.5\% voted by the European
Parliament on 15 December 2026 \todo{cite the vote} is in \hyperref[note:S8]{Note S8}. With the standards in force the fleet is
14, 32, 56, 84 and 96\% zero-emission in 2030--2050 (Figure~\ref{fig:lte}b), and the model still chooses between
battery-electric and fuel-cell vehicles and builds the chargers and refuelling stations.

\paragraph{Aviation.} The demands of aviation, shipping and industry are those of PyPSA-Eur \citep{neumann_potential_2023}; the
mandates are new constraints on them. ReFuelEU Aviation requires a minimum share of sustainable aviation fuel in the fuel supplied at EU
airports: 6, 20, 34, 42 and 70\% in 2030, 2035, 2040, 2045 and 2050 \citep{eu_refueleu_2023}. The aviation demand of PyPSA-Eur
is the fuel sold at European airports, the scope of the regulation, so the share applies to all of it. All liquid hydrocarbons
are one European pool in the model and the fuel is not traced to the aircraft, so the mandate becomes a minimum annual
production of non-fossil liquid fuel (constraint~2 below); where it is burnt does not change emissions, since \co{} is counted
at combustion in every sector. Crop-based biofuels do not count, as in the regulation; the sub-quota for synthetic fuels (1.2\%
in 2030 rising to 35\% in 2050) is not modelled.

\paragraph{Shipping.} FuelEU Maritime limits the well-to-wake greenhouse-gas intensity of the energy used on board to the
reference $I_{\mathrm{ref}} = 91.16$~gCO$_2$e/MJ reduced by $r$ = 6, 14.5, 31, 62 and 80\% in 2030--2050, for all energy used
on voyages within the EU and half of the energy on voyages to and from it \citep{eu_fueleu_2023}. With fossil fuel at
$I_{\mathrm{ref}}$ and non-fossil fuel at $I_{g}$ = 18~gCO$_2$e/MJ, an 80\% saving (renewable fuels of non-biological origin
must save at least 70\% \citep{eu_red3_2023}), the intensity limit becomes a minimum non-fossil share of ship fuel,
$s_{\mathrm{sh}} = r\,I_{\mathrm{ref}}/(I_{\mathrm{ref}}-I_g)$: 7.5, 18, 39, 77 and 100\%. The regulation prescribes no fuel
share: the 100\% of 2050 follows from the assumed saving, and with non-fossil fuels that save 90\% the share would be 89\%,
while below an 80\% saving the cut of 2050 cannot be met with non-fossil fuels alone. It applies to the whole shipping
demand of the model, the fuel bunkered in Europe: if inbound and outbound voyages use similar energy, the energy the regulation
covers (intra-EU voyages plus half of the inbound and half of the outbound ones) equals the fuel bunkered in Europe (intra-EU
plus outbound). Ships keep their endogenous choice between oil, methanol and LNG (\hyperref[note:S2.3]{Note S2.3}); non-fossil
liquids, biomethane and synthetic methane, counted through the gas grid so that bio-LNG is included, and non-fossil methanol
count (constraint~3). The multiplier of 2 for renewable fuels of non-biological origin until 2033 and their conditional
sub-target from 2034 are not modelled.

\paragraph{Industrial hydrogen.} Renewable fuels of non-biological origin must supply at least 42\% of the hydrogen used in
industry by 2030 and 60\% by 2035 \citep[Art.~22a]{eu_red3_2023}. Hydrogen is one pool per region, fed by electrolysis and
gas reforming, so the quota becomes a minimum annual production of electrolytic hydrogen (constraint~1), on top of the
hydrogen of all synthetic fuels, which must be electrolytic to count as non-fossil in constraints~2 and~3. All electrolytic
hydrogen counts as renewable: the rules on additional, temporally and geographically correlated electricity are not modelled,
and the possible reduction of the quota by 20\% is not used.

\paragraph{Industry, buildings, power, removals and storage.} EU law sets no route for steel, cement or chemicals; the EU ETS
acts through the price of \co{}, which the \co{} limit gives in all runs, so the routes stay endogenous. The recast Energy
Performance of Buildings Directive \citep{eu_epbd_2024} sets zero-emission new buildings from 2030 and a phase-out of fossil
boilers by 2040 as a national objective; the exogenous renovation of PyPSA-Eur \citep{zeyen_heat_2021} is kept, and the \co{}
limit drives the boilers.
The renewables target of 42.5\% for 2030 \citep{eu_red3_2023} is not imposed, as in the other runs. EU law sets no volume for
carbon removals: the certification framework \citep{eu_crcf_2024} has methodologies for direct air capture and bioenergy with
storage, biochar and carbon farming including afforestation \citep{eu_crcf_da_2026}, and enhanced rock weathering is under
review, so all removals of the model are allowed and none is required \citep{fernandes_cdr_2026}. Geological storage follows
the default path of PyPSA-Eur, 40~\mtco/yr in 2030 rising to 250~\mtco/yr from 2045, as in all runs; the Net-Zero Industry Act
targets an injection capacity of 50~\mtco/yr by 2030 \citep{eu_nzia_2024}.

""" + three.strip() + "\n\n")
    # ------------------------------------------------------------------ S6 formulation
    out.append(note(6, "Mathematical formulation"))
    out.append(r"""PyPSA-Eur \citep{horsch_pypsa-eur_2018,brown_pypsa_2018} minimises, in each planning horizon $t$, the annualised cost of the
capacities $G_n$ added in that horizon and of the operation $g_{n,s}$ of all assets in the time steps $s$ with weights $w_s$:
\begin{equation}
  \min_{G,\,g}\ \sum_n c_n G_n + \sum_s w_s \sum_n o_n\, g_{n,s},
\end{equation}
with $c_n$ the annualised capital cost and $o_n$ the marginal cost. With myopic foresight the capacities of earlier horizons
are given and retire at the end of their lifetime. The energy balance holds at every bus and time step, the dispatch is
bounded by the installed capacity times the availability, and storage obeys its state of charge \citep{brown_pypsa_2018,
neumann_potential_2023}. On top of these, the runs of this paper add the following constraints, each motivated in the note
given.

\paragraph{Climate.} With $\bar E(t)$ the \co{} limit of the climate path of PyPSA-Eur and $\Delta(t)$ the projected
shortfall of the land sink (\hyperref[note:S3]{Note S3}), the net \co{} emissions of the modelled sectors obey
\begin{equation}
  \sum_s w_s \sum_n e_n\, g_{n,s} \;\le\; \bar E(t) - \Delta(t),
\end{equation}
with $\Delta=0$ in the runs without the correction. Fossil carbon is balanced like for like (S3.2),
$G(t) - D(t) \le \bar E(t)$, with $G$ the fossil carbon used and $D$ the \co{} stored geologically or removed by rock
weathering, and geological storage is limited, $\sum_s w_s S^{\mathrm{geo}}_s \le \bar S(t)$ (S2.7).

\paragraph{Energy independence.} With $F_c$ the annual supply of fossil fuel $c$ and $P_c$ its European secure production, both
in tonnes of \co{} (\hyperref[note:S4]{Note S4}), the imports are limited by one cap,
\begin{equation}
  \sum_c \max\big[0,\ F_c(t) - P_c(t)\big] \;\le\; M_s(t),
\end{equation}
which is equivalent to non-negative import variables $I_c \ge F_c - P_c$ with $\sum_c I_c \le M_s(t)$. From the independence
year every fuel stays within its own production, $F_c(t) \le P_c(t)$, and imports of solid biomass are limited,
$\sum_s w_s\, B^{\mathrm{imp}}_s \le B_s(t)$, with the allowances $M_s$ and $B_s$ of S4.1. Hydrogen and its derivatives cannot
be imported.

\paragraph{Pace of the transition.} The new capacity of low-carbon hydrogen production of a horizon, counted as hydrogen
output, is limited, $\sum_{l\,\mathrm{new}} \eta_l\, p_{\mathrm{nom},l} \le R = 100$~GW (S2.5). In land transport the shares of
all powertrains and vintages of a region add up to one, the vehicles bought in a horizon are at most
$\max(5\,\bar r,\ \text{share reaching 20 years})$ of the fleet, with $\bar r = 6.7\%$ a year, the zero-emission share of the
vehicles bought is at least the share $\sigma_t$ of the standards, averaged over Europe (equal to it under current policies),
and the charging power follows the battery-electric fleet (S2.2). The volume of the power grid grows by at most 4.6\% per
horizon (S2.1).

\paragraph{Land and current policies.} First-generation biofuels and perennial crops share their land,
$B_n/\bar B_n + C_n/(A_n s) \le 1$ in every region (S2.6). Under current policies, the three mandate constraints (1)--(3) of
\hyperref[note:S5]{Note S5} bound the production of electrolytic hydrogen and of non-fossil liquids, methane and methanol.

The price shocks are not part of this optimisation: they re-optimise the operation of the solved systems with their capacities
fixed (\hyperref[note:S7]{Note S7}).

""")
    # ------------------------------------------------------------------ S7 price shocks
    out.append(note(7, "Price-shock analysis"))
    out.append(sub("7.1", "Dispatch with fixed capacities") + shock_method.strip() + "\n\n" + sub("7.2", "Response surface") +
               shock_fit.strip() + "\n\n" + sub("7.3", "Measures of exposure") + r"""
\emph{Whole supply.} The extra operating cost $\Delta C$ of a shock, solved or read from the surface, values all the gas, oil and
biomass a system uses at the shocked price, since European producers can sell at the world price; this is the main measure of
the paper. \emph{Imports only.} If the extra price of European fuels is counted as a transfer to European producers, the cost
of a shock is, to first order, $\sum_f \Delta p_f\, I_f$ with $I_f = \max(0, F_f - P_f)$ the imports of fuel $f$ in the
unshocked operation and $P_f$ the European secure production; for solid biomass the imports of the model. \emph{Calm and shock
year.} The annual cost of a system in a shock year is the system cost of its capacity run plus $\Delta C$ of the same price
increments, applied to the prices of each system. \emph{Break-even frequency.} The extra system cost of a pathway in a year,
divided by the shock cost it avoids in that year, gives the number of shocks per year at which the pathway pays for itself.

""")
    # ================================================================== Part II
    out.append(part("Part II. Sensitivity analysis"))
    out.append(note(8, "Further capacity-expansion runs"))
    out.append(r"""Beyond the four systems of the main text, the runs of Table~\ref{tab:runs} test other independence years, variants of
current policies, the land-sink correction and four levers. Table~\ref{tab:v14_costs} (\hyperref[note:S9.1]{Note S9.1}) gives
the cost of every run against current policies.

""" + sub("8.1", "Other years of independence") + r"""
On the least-cost path every independence year from 2036 to 2050 is feasible. Against the least-cost reference, ending imports
costs 0.10~trillion euros by 2050, 0.21~trillion by 2045, 0.44~trillion by 2040 and 1.28~trillion by 2036
(Table~\ref{tab:independence_year}): the earlier the year, the more of the liquid fuels and hydrogen Europe must make itself
around it. Under current policies, independence is feasible by 2050 and 2045 and infeasible by 2040 and 2036 in its
independence year.

""" + years_tab + "\n\n" + sub("8.2", "Variants of current policies") + cp_results.strip() + "\n\n" +
               sub("8.3", "Without the land-sink correction") + strip_clearpage(N[16]).strip() + "\n\n" +
               sub("8.4", "Levers on independence") + N[11].strip() + "\n\n")
    # ================================================================== Part III
    out.append(part("Part III. Supplementary results"))
    out.append(note(9, "Supplementary results of the four systems"))
    out.append(r"""This note collects the results of the four systems of the main text to which the main text refers, each with a short
comment.

""" + sub("9.1", "Cost of all runs") + r"""
Table~\ref{tab:v14_costs} gives the annual and cumulative system cost of every run against current policies. Of the runs with
the land-sink correction, only the least-cost reference and independence by 2045 cost less than current policies without it;
independence by 2045 imposed on current policies costs the most, """ + v["cp_ind_vs_cp"] + r"""~trillion euros more than current
policies by 2050.

""" + costs_tab + "\n\n" + sub("9.2", "The energy systems and their infrastructure") + strip_clearpage(lines).strip() + "\n\n" +
               sub("9.3", "Carbon removal and geological storage in 2050") + strip_clearpage(demote(N[14])).strip() + "\n\n" +
               sub("9.4", "Prices and industrial products") + v["industry_text"] + "\n\n" +
               sub("9.5", "Price shocks") + shock_results.strip() + "\n\n" +
               sub("9.6", "Current policies and independence, sector by sector") + cp_sectors.strip() + "\n\n")
    # ================================================================== Part IV
    out.append(part("Part IV. Data and assumptions"))
    out.append(note(10, "Input data and techno-economic assumptions"))
    out.append(r"""Techno-economic data come from the technology-data repository \citep{technology_data} for the year of each planning horizon,
in euros of 2025, adjusted for inflation with the harmonised index of consumer prices of Eurostat; all costs and prices of
the paper are in euros of 2025. The weather year is 2013. The other input data are given where they are used: the secure
production of fossil fuels and the solid biomass supply (Table~\ref{tab:share2025}, \hyperref[note:S4.2]{Note S4.2}), the
projections of the land sink (Table~\ref{tab:lulucf}, \hyperref[note:S3.1]{Note S3.1}), the parameters of land transport
(Table~\ref{tab:lte}, \hyperref[note:S2.2]{Note S2.2}), the afforestation potentials and the cropland of first-generation
biofuels (\hyperref[note:S2.6]{Notes S2.6} and \hyperref[note:S2.7]{S2.7}; CO2-removal dataset \citep{co2_removal_data_2026}),
and the historical prices of oil and gas (World Bank \citep{worldbank_cmo_2026,worldbank_cmo_monthly_2026},
\hyperref[note:S7]{Note S7}). \todo{Zenodo DOI for the configuration files and solved networks.}

\clearpage
""")
    t = "".join(out)
    t = re.sub(r"runs of this\s+version", "runs", t)
    assert not re.search(r"this\s+version", t), re.search(r".{60}this\s+version.{30}", t, re.S).group(0)
    leftovers = [t[max(0, m.start() - 80):m.end() + 20] for m in re.finditer(r"Notes? S1[1-6]\b|note:S1[1-6]\b", t)]
    assert not leftovers, leftovers
    return t
