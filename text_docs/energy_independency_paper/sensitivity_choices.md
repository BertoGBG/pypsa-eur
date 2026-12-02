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
