# Price-shock figures: proposals for review (2026-12-24)

Drafts, not in the paper. All from the v12 shock results (no new runs); script
`scripts/shock_visual_proposals_v12.py`, run from `text_docs/energy_independency_paper`:
`python3 scripts/shock_visual_proposals_v12.py figures_shocks_v12/proposals`.
All in one file for review: `shock_visual_proposals.pdf`. Pathways and colours as in Figures 2-6.

| File | Message | Encoding |
|---|---|---|
| `P0_headline_shock_cost.png` | The transition does most of the protecting; independence adds most around its target year | lines: cost of a 2022-type and a Hormuz-type shock year, % of system cost, 2030-2050 |
| `P1_sensitivity_per_10eur.png` | What every +10 EUR/MWh on gas, oil, biomass costs; independence cuts gas and oil earliest; the reference's biomass imports make it the most exposed to biomass by 2050 | lines per fuel (fuel volumes = exact first-order sensitivity), bn EUR/yr; 2040 and 2050 independence as faint context |
| `P2_exposure_trajectory_triangle.png` | How the exposure moves from oil towards biomass, and where each pathway ends (the redesign of the ternary plots) | one triangle, one path per pathway (2030 to 2050, arrows), point size = cost of doubling all three prices; each edge carries the 0-100 % scale of one fuel (oil bottom, biomass right, gas left), gridlines in the fuel's colour |
| `P2b_exposure_stack_by_fuel.png` | Same information as P2 without a triangle: total exposure and which fuel carries it | stacked areas per pathway, % of system cost |
| `P3_stress_curves_gas.png` | Cost grows with the size of the gas shock, less without imports; history (2021, 2022, Hormuz) marked | curves of extra cost vs gas price increase, per year; extrapolated part faded |
| `P4_history_replayed_heatmap.png` | If history repeated: every past shock on every pathway | heatmap: shock x year, % of system cost, per pathway |
| `P4b_history_benefit_heatmap.png` | What each pathway saves (or loses) against the reference when history repeats | diverging heatmap, bn EUR per shock year: blue = less exposed, red = more |
| `P6_calm_vs_shock_year.png` | Independence by 2045 is cheaper than current policies in calm and in shock years; the reference loses its lead in shock years | annual cost minus current policies in a calm, Hormuz-type and 2022-type year (used as Fig. 3 of the v13 draft) |
| `P5_payback_shocks_per_decade.png` | How often a 2022-type shock would have to recur to repay independence, against 1.2 per decade in history | bars, log scale, shocks per decade to break even |

## My recommendation for Figure 3

- **3a: P4b** (benefit heatmap). It shows the benefit of independence directly, per year and per historical
  shock including Hormuz, and compares the pathways side by side; the current-policy panel shows its higher oil
  exposure early and lower gas exposure later. Pair it with **P2b** if one evolution panel is wanted (simpler to read
  than the triangle; P2 is the more striking version of the same information).
- **3b: P5** (shocks per decade). Same result as today's payback panel, but in one number per bar that a policy
  reader understands, with history as the red line.
- **Supplement:** P0, P1, P3 and P4 (the full replay) next to today's maps; P2 if the triangle is kept.

## Caveats

- Shock costs of the historical events and P3 come from the fitted response surface; the 2022-type values in P0
  and P5 are solved. Beyond four times the model price (shaded in P3) the surface is extrapolated: the current-policy
  curve in 2045 bends down there, the known 20 % underestimate (Note S10).
- P5 leaves out the years in which independence costs less than 5 bn EUR (2030: the cap barely binds), where a
  break-even frequency is not meaningful.
- Values are whole-supply (European production priced at the shocked price), the main metric of the paper.

## Used in the v13 draft (24 Dec 2026)

Fig. 3 = P6, Fig. 4 = P2b, Fig. 5 = P4b (rendered without headers: `PAPER=1 python3 scripts/shock_visual_proposals_v12.py <dir>`); P0-P5 in Note S16. Fig. 2 of v13: `paper_figures/scripts/plot_v13.py`.
