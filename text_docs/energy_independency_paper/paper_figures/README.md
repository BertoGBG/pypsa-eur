# Figures of the paper "Can Europe end its energy imports, and when?"

This folder holds the code that draws every figure in the paper and its Supplemental information (version 10 runs:
50 regions, two-week resolution, weather year 2013), and nothing else. Run

```bash
bash make_figures.sh [out_dir]        # default out_dir: out/
```

from any directory. It writes every figure under the file name the paper uses. The inputs are the extracted results in
`../data/` (tracked in this repository); the only exception is the balance maps of Fig. 7 and Fig. S7 (see below).
Python packages: numpy, pandas, matplotlib, pyyaml, scipy, pymupdf (all in the pypsa-eur environment).

The figures written by `make_figures.sh` are identical, pixel by pixel, to those in the paper (checked 2026-12-08).

| Figure | File | Script (in `scripts/`) | Inputs (in `../data/`) |
|---|---|---|---|
| Fig. 1 | `main_fig1_limits.png` | `build_limits_early_late_draft.py` (with `build_limit_options.py`, `build_energy_limit_per_carrier.py`, `build_fossil_supply_security.py`) | none: the limits are computed from the European secure production and the climate path |
| Fig. 2 | `main_fig2_cost.png` | `plot_cost_all_v10.py` | `v10/costs_<run>.csv` |
| Fig. 3 | `main_fig3_why.png` | `plot_why_v10.py` | `v10/final_demand_v10_all.csv`, `v10/summary_v10.csv`, `v10/causes_v10.csv`, `v10/causes_v10_2030.csv`, `biomass_potentials_v10/summary_TWh.csv` |
| Fig. 4 | `main_fig4_system.png` | `plot_system_v10.py ... main2045 lasting` | `v10/final_demand_v10_all.csv`, `v10/summary_v10.csv`, `v10/co2_flows_v10.csv`, `v10/causes_v10*.csv`, `cluster/scenarios_main.yaml` |
| Fig. 5 | `main_fig5_prices.png` | `plot_prices_v10.py` | `v10/summary_v10.csv`, `v10/nodal_prices_v10_carriers.csv`, `v10/industry_energy_cost_v10_nocredit.csv`, `v10/network_volumes_v10.csv`, `v10/capacities_<run>.csv` |
| Fig. 6 | `main_fig6_shocks.png` | `plot_shock_v10.py ... single` | `dispatch_v10/<run>_<year>.csv`, `v10/electrification_share_v10.csv`, `cluster/scenarios_main.yaml` |
| Fig. 7 | `main_fig7_maps.png` | `compose_2050_maps_grid.py` | balance maps `maps/common_<year>/<run>_<carrier>.pdf` (see below) |
| Fig. S1 | `lulucf_correction_eea2026.png` | `build_lulucf_figure.py` | `lulucf/EEA_TP2026_Fig3-2_LULUCF_EU27_MtCO2e.csv` (EEA, Trends and projections in Europe 2026, Fig. 3.2) |
| Figs. S2-S4 | `method_fig4_growth_crcf.png`, `method_fig6_credit_waterfall.png`, `affo_seasonal_map.png`, `method_fig10_node_potential.png` | CO2-removal package, `scripts/afforestation/` (Zenodo, doi:10.5281/zenodo.23954311) | the package's own inputs |
| Fig. S5 (Note S9) | `si_land_transport_corridor.png` | `plot_land_transport_corridor.py` | `land_transport/car_ages.csv` (ACEA 2024 ages, PR #960 processing; copy of `text_docs/land_transport_endogenous/car_ages.csv`) |
| Fig. S6 (was S5) | `si_shock_by_sector.png` | `shock_by_sector_v10.py` | `v10/final_demand_v10_all.csv`, `dispatch_v10/<run>_<year>.csv` |
| Fig. S6 | `si_system_full.png` | `plot_system_v10.py ... main2045 full` | as Fig. 4 |
| Fig. S7 | `si_maps_reference.png` | `compose_2050_maps_grid.py` | balance maps (see below) |
| Fig. S8 | `si_line_loading_v10.png` | `plot_line_loading_v10.py` | `v10/line_loading_v10.csv`, `v10/line_loading_summary_v10.csv` |
| Fig. S9 | `si_cdr_merit_2050.png` | `compose_cdr_merit_v10.py` | `cdr_merit_panels/cdr_merit_<run>.pdf`, drawn by `cdr_myopic/plot_CDR_merit_order.py <run> --horizon 2050` on the solved networks |

## Where the inputs come from

`../data/v10/` and `../data/dispatch_v10/` are extracted from the solved networks of the v10 runs by the scripts in
`../scripts/` (summaries, costs, final demand by sector, CO2 flows, nodal prices; `analyse_causes_v10.py` for the
liquid-fuel routes, biomass use and capacities by build year; `dispatch_price_shock.py` for the price shocks).
The scenario definitions are in `../cluster/` (`make_scenarios_v10*.py`, `v10*.yaml`).

**Balance maps (Fig. 7, Fig. S7).** They are drawn by the standard PyPSA-Eur rule `plot_balance_map`, with the same
colour scale in all maps of a carrier (`config/maps_common_scale.yaml`):

```bash
snakemake results/<run>/maps/static/balance_map_<carrier>_<year>.pdf --allowed-rules plot_balance_map \
  --forcerun plot_balance_map --configfile config/config.ei_base.yaml config/config.weekend_batch_50_1095seg.yaml \
  config/test_ei/v10.yaml text_docs/energy_independency_paper/paper_figures/config/maps_common_scale.yaml
```

for `<run>` in ui_slow, early_fast (`v10.yaml`) and ind2045_slow (`v10_years.yaml`), `<carrier>` in AC, H2, co2_stored
and `<year>` in 2035, 2050. Copy them to `../data/maps/common_<year>/<run>_<carrier>.pdf` (not tracked: 58 MB).

**European secure production.** `scripts/build_fossil_supply_security.py` is the version used by the v10 runs (before the
update to the Sodir annual base scenario and the NSTA October 2026 projection, commit 52aab164). The current version in
`../scripts/` gives the values of the next runs; with it, Fig. 1 would no longer match the v10 runs.
