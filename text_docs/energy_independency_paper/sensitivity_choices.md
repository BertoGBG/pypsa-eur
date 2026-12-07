# Sensitivities of paper v10: which cases, on which base, and why

Record of the choices (2026-12-03), to be updated when the main results are in. The sensitivities are
chosen after the main results; the first set below is the pre-result choice.

## Main set (6 capacity runs, 5 feasible)
ui_fast, ui_slow, early_fast, late_fast, late_slow solved all 6 years; early_slow is infeasible in 2035
(Gurobi: infeasible model), i.e. slow policy (333 TWh H2, standard land transport) cannot reach independence in 2036.

## First sensitivity set (launched 2026-12-03 after the price-shock dispatch)
| Run | Base | Change | Why this base |
|---|---|---|---|
| perfuel_early | early_fast | each fuel at its own pace (P_c + sigma_c M), not one total cap | the import split only matters while imports are allowed (before 2036); always needs the price shocks, because it moves the exposure between gas and oil |
| cdroff_early, cdroff_late | early_fast, late_fast | no novel CDR (afforestation, perennials, rock weathering, biochar) | CDRs only matter where the CO2 limit binds: in late independence the CO2 limit binds until 2050, in early independence from about 2040 |
| s400_early, s400_late | early_fast, late_fast | CO2 storage 400 instead of 250 Mt/yr | same reason as the CDR sensitivity; storage is the lever that substitutes for removals |
| grid15_early | early_fast | power grid x1.5 by 2050 (v1.085 per horizon) instead of x1.25 | the grid limit bites in the 2035-2040 transition of early independence; late independence does not have that squeeze, so no late run |

early_fast is the base of every lever because it is the most representative scenario for independence: its limits bind
hardest and earliest, so a lever has the most to show there. The slow policy and unlimited imports are not used as bases:
early_slow is infeasible, and unlimited imports has no import limit for the levers to relax.

Dispatch (price shocks) is run only for perfuel_early; for CDR, storage and grid the shock analysis adds little.

## To decide after the main results (not launched)
- A sensitivity on late_slow or ui_fast if the main results show a lever that matters there.
- Decomposition of the early_slow infeasibility: fast transport with slow H2, and slow transport with fast H2, up to 2035.
- Biomass import price supply curve and equal cost of fuelwood and solid biomass (production runs).

## Results of the first set (2026-12-03, cost of 2025-2050, linear between horizons, undiscounted)
| Run | vs base | Cumulative cost | Annual cost difference (bn EUR/yr, 2035 / 2040 / 2050) |
|---|---|---|---|
| perfuel_early | early_fast | +0.31 trillion (+1.3%) | +26 / +9 / +4 |
| cdroff_early | early_fast | +0.10 trillion (+0.4%) | 0 / +1 / +27 |
| cdroff_late | late_fast | +0.30 trillion (+1.3%) | +3 / +18 / +35 |
| s400_early | early_fast | -0.05 trillion (-0.2%) | 0 / 0 / -19 |
| s400_late | late_fast | -0.17 trillion (-0.8%) | -2 / -14 / -12 |
| grid15_early | early_fast | -0.04 trillion (-0.2%) | -2 / -3 / -2 |

Main runs: early_fast +1.37 trillion (+6.1%) over ui_fast (22.6 trillion; +147 bn/yr in 2035); late_fast only +0.05 (+0.2%);
ui_slow +0.9 trillion over ui_fast (+4%) from the slow policy alone. The choice of bases was confirmed: CDR and storage
matter about three times more in late independence (CDR off +1.3% vs +0.4%; 400 Mt -0.8% vs -0.2%), the grid x1.5 lever
is nearly irrelevant (-0.2%), and the per-fuel pace is the most expensive design (+1.3%).

## Added after these results: decomposition of the infeasible early_slow (launched 2026-12-03)
early_h2slow (fast land transport, slow H2) and early_trslow (slow land transport, fast H2), both as early_fast otherwise.
Reason: ui_slow shows the slow policy costs 4% even without import limits, and early_slow is infeasible; the decomposition
tells which of the two levers (hydrogen ramp or land-transport electrification) is the binding one for early independence,
which is the lever-ranking question of the paper.

## Results of the decomposition (2026-12-06)
early_h2slow (fast land transport, slow H2 ramp) is feasible: 24.31 trillion EUR, +0.35 (+1.5%) over early_fast
(+42 bn EUR/yr in 2035, +19 in 2040); electrolysis at the slow ramp in 2035 (62 GW) and 2040 (125 GW).
early_trslow (slow land transport, fast H2 ramp) is infeasible in 2035 (Gurobi: infeasible model), like early_slow.
Land-transport electrification decides whether early independence is feasible; the hydrogen ramp decides its cost.

## Independence in 2040 and 2045 (launched 2026-12-06)
ind2040_<fast|slow>, ind2045_<fast|slow>: same construction as early/late, the net CO2 limit for fuels shifted up so that it
meets European secure production in the target year (s = 458.1 Mt for 2040, 629.4 Mt for 2045). Question: from which year
can the slow policy set (standard land transport, 50 GW/horizon H2 ramp) reach independence? Price-shock dispatch chained.
First result (12:37): ind2040_slow is infeasible in 2040 (2025-2035 solve).

## Decomposition of ind2040_slow (launched 2026-12-06, after the result above)
ind2040_h2slow (fast transport, slow H2) and ind2040_trslow (slow transport, fast H2), as for 2036. Why: in 2036 transport
decided feasibility and hydrogen the cost; if the same holds in 2040, the message "the vehicle path decides when Europe
can be independent" is robust to the target year; if hydrogen binds in 2040 instead, the bottleneck shifts with time.

## Results of the 2040/2045 runs (2026-12-06, cumulative cost 2025-2050 above ui_fast = 22.59 trillion EUR)
| Independence by | Fast policy set | Slow policy set |
|---|---|---|
| 2036 | +1.37 trn (+6.1%) | infeasible in 2035 |
| 2040 | +0.40 trn (+1.8%) | infeasible in 2040 |
| 2045 | +0.20 trn (+0.9%) | +1.43 trn (+6.3%); +0.49 trn (+2.1%) above ui_slow |
| 2050 | +0.05 trn (+0.2%) | +0.99 trn (+4.4%) |
ind2045_slow pays +108/+113 bn EUR/yr in 2040/2045 vs ui_fast; slow H2 ramp binds 2035 and 2040. ind2040_fast: fast ramp
binds in 2040 (+125 GW). At the pace of current policy the earliest tested independence year is 2045.

## Results of the 2040 decomposition (2026-12-06, ~16:00)
ind2040_h2slow (fast transport, slow H2) solves all six horizons; ind2040_trslow (slow transport, fast H2) is infeasible in
2040. Same as for 2036: land-transport electrification decides feasibility, whatever the target year. ind2040_h2slow costs
23.12 trn, +0.12 (+0.5%) over ind2040_fast, +2.3% over ui_fast (+22 bn EUR in 2040; electrolysis 74 GW in 2040, at the slow ramp).

## CDR-off robustness of the earliest independence years (launched 2026-12-06 ~17:30, orchestrator 11600192)
The paper will be restructured around the earliest feasible independence year of each policy set: 2036 (fast) and 2045
(slow). Are these years robust to novel CDR? Fast: already answered, cdroff_early (2036 without CDR) is feasible, +0.4%.
Slow: cdroff_ind2045_slow (2045 without CDR) and, in parallel in case it fails, cdroff_late_slow (2050 without CDR).

## CDR-off of the reference and the slow cases (2026-12-07)
| Run | vs base | Cumulative cost |
|---|---|---|
| cdroff_ui_slow | ui_slow (reference) | +0.54 trn (+2.3%) |
| cdroff_ind2045_slow | ind2045_slow | +0.31 trn (+1.3%) |
| cdroff_late_slow | late_slow | +0.59 trn (+2.5%) |
| cdroff_early | early_fast | +0.10 trn (+0.4%) |
CDRs are worth most to the systems that keep importing: without them the cost of independence relative to the reference
falls from +1.8% to 0.0% (2036, fast) and from +2.1% to +1.1% (2045, slow). Removals and fuel imports are partial
substitutes under the climate target. All CDR-off runs are feasible: the earliest independence years do not depend on CDR.
Like-for-like: its dual is zero in every v10 run and year (max |mu| 6e-7): it never binds.

## LULUCF-correction sensitivity (launched 2026-12-07, orchestrator 11827218)
lulucf_off_<ui_slow|early_fast|ind2045_slow>: lulucf_deviation false, import caps unchanged (fixed values), so only the
CO2 limit changes (looser by 70/96/113/129 Mt in 2030/35/40/50). Why: the correction is the largest of the three climate
assumptions (CDR, like-for-like, LULUCF) and had not been tested in v10.

## Result: independence by 2040, slow policies, without the LULUCF correction (2026-12-07)
lulucf_off_ind2040_slow solves 2025-2035 and is infeasible in 2040 (Gurobi: infeasible model), as with the correction.
The earliest independence year with the slow policies (2045) does not depend on the LULUCF correction. The orchestrator
(11827375) and the IIS solve (11834351) were cancelled after the result. Costs of the other three LULUCF-off runs pending.

## Result: the three runs without the LULUCF correction (2026-12-08)
All feasible in every horizon. Cumulative cost 2025-2050 (undiscounted, linear between horizons), with / without correction:
reference (ui_slow) 23.53 / 22.94 trn EUR, the correction costs 0.59 trn (2.6%); independence by 2036 (early_fast) 23.96 /
23.69, 0.27 trn (1.1%); independence by 2045 (ind2045_slow) 24.02 / 23.53, 0.49 trn (2.1%). Extra cost of independence
against the reference without the correction: +3.3% (2036) and +2.6% (2045), against +1.8% and +2.1% with it. The import
cap already pushes emissions below the climate limit (2036 path: no extra cost of the correction in 2035, CO2 price zero),
so a tighter climate target costs an independent system less: independence and the land-sink correction partly overlap.
With independence by 2040 under slow policies infeasible with and without the correction, the earliest independence
years do not depend on it. Data: data/v10/costs_lulucf_off_*.csv.
