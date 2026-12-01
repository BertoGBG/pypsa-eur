# Energy-independence paper: analysis and figures

Code and extracted data behind every figure and table of the paper
(Joule draft, repository `13_energy_independency_paper/energy_independency_paper`).

```
energy_independency_paper/
  scripts/          extraction (run on the cluster, on solved networks) and plotting (local)
  data/             extracted results (CSV, committed); data/inputs/ external input data
  data/official/    per-run costs.csv and weighted_prices.csv from the official summary (not committed)
  data/maps/        2050 map tiles made on the cluster (not committed)
  figures/          output of make_figures.sh (not committed)
  make_figures.sh   regenerates all figures and the rows of Table S9
```

## Workflow

1. **Solve** the runs on the cluster (configs under `config/test_ei/`, launch scripts `run_snakemake_*.sh`).
2. **Extract** on the cluster from the pypsa-eur root (`pixi run python ...`), then copy the CSVs into `data/`:

   | Script | Output | Content |
   |---|---|---|
   | `analyse_core_runs.py "results/<set>_*" <set>_summary.csv` | `<set>_summary.csv` (total-cap runs: `imp_summary_v2.csv`, with the import-cap dual) | system cost, fuel use, constraint duals, prices, removals per run and year |
   | `energy_inputs_by_sector.py` | `energy_inputs*.csv` | energy input per sector and carrier |
   | `fossil_use_by_sector.py` | `fossil_by_sector.csv` | fossil use per sector |
   | `fuel_production.py` | `fuel_production*.csv` | synthetic and biogenic liquids and methane |
   | `grid_and_transport.py` | `grid_transport*.csv` | grid and pipeline volumes, land-transport energy |
   | `industry_energy_cost.py` | `industry_energy_cost*.csv` | levelised cost of ammonia, steel, cement |
   | `sector_supply.py` | `sector_supply.csv` | supply of each final demand |
   | `final_demand_by_sector.py` | `final_demand_v2.csv` (runs a1, b1, b-total 1, c1) | final energy of industry and transport by carrier; supply of electricity, hydrogen and heat by technology and input fuel; what the imported share needs |
   | `plot_balance_map_co2_cdr.py` | `data/maps/<set>/` | 2050 balance maps (AC, H2, CO2 stored incl. land removals) |
   | `cdr_myopic/plot_CDR_merit_order.py` | `cdr_merit_order_2050.png` | supply curve of CO2 removal (Note S11) |

   Main runs of v9: `main_a1` (unlimited imports), `main_bt1` (energy security), `main_bf1` (energy security
   per fuel); all extractions in one job: `cluster/run_extract_main.sh` (-> `text_docs/main_extract/`, copy to
   `data/main/`); price shocks: `cluster/run_dispatch_main_years.sh`, gas x oil grid `cluster/run_dispatch_grid_year.sh <year>`.

   Run sets: `core` (a, b-fuel, c-fuel), `imp` (b-total, c-total), `tr` (fast land transport),
   `gr` (grid x1.5), `s250` (CO2 storage 250 Mt), `c19` (1.9 C path), `agg` (old fossil-use cap, side result).
   Suffix 0/1 = without/with LULUCF correction.
3. **Plot** locally: `bash text_docs/energy_independency_paper/make_figures.sh [paper/figures]`.

## Limits

`build_fossil_supply_security.py` (European-safe production per fuel) ->
`build_energy_limit_per_carrier.py` (P_c in TWh and MtCO2) ->
`build_limit_options.py` (curves B and D1, per-fuel split, `scenarios.limits_split.yaml`).
The total-import-cap values (`config/test_ei/imp_values.yaml`) use the same P_c and allowance M.

## Figures

| Paper | File | Script |
|---|---|---|
| **v9 (1 Dec 2026)** Fig. 1 | `main_fig1_limits.png` | `build_limits_figure_v3.py` |
| Fig. 2 | `main_fig2_cost.png` | `plot_cost_security.py` (data/main/costs_*.csv) |
| Fig. 3 | `main_fig3_system.png` | `plot_system_differences.py` (data/main/final_demand_main.csv, main_summary.csv) |
| Table 2 | network volumes and congestion rents | `network_volumes.py`, `grid_congestion.py` (data/networks/) |
| Fig. 4 | `main_fig4_prices.png` | `plot_prices_v3.py` (data/main/nodal_prices_main_carriers.csv from `nodal_price_stats.py`) |
| Fig. 5 | `main_fig5_shocks.png` | `plot_shock_table.py` (data/dispatch/, from `dispatch_price_shock.py`) |
| v8 Fig. 1 | `intro_limits_ref.png` | `build_intro_limits_figure.py` |
| Fig. 2 (only cost figure) | `lever_comparison.png` | `plot_lever_comparison.py` |
| Fig. 3 | `liquid_gap.png` | `plot_liquid_gap.py` |
| Fig. 4 | `final_demand.png` | `plot_final_demand.py` (writes `data/final_demand_import_shares.csv`) |
| Fig. 5 | `fig5_prices_main.png` | `plot_paper_figures.py` |
| S1 | `limits_aggregate.png`, `limits_split.png` | `plot_limit_design.py` |
| S4 | `lulucf_correction_eea2026.png` | `build_lulucf_figure.py` (EEA 2026 data in `data/inputs/`) |
| S10 | `fig2_costs.png` (S7), `fig3_fuels.png`, `fig4_prices.png` (S9), `import_structure.png` (S10), `fuels_by_sector.png`, `sector_supply.png` | `plot_paper_figures.py`, `plot_import_structure.py`, `plot_energy_inputs.py`, `plot_sector_supply.py` |
| S11 | `fuel_markups.png`, `fuel_limit_duals.png`, Table S9 rows (`co2_lfl_rows.tex`) | `plot_fuel_markups.py`, `plot_fuel_limit_duals.py`, `table_co2_lfl.py` |
| S12 | `grid_transport.png` | `plot_grid_transport.py` |
| S13 | `maps_2050_lulucf.png`, `maps_2050_lulucf_tr.png` | `compose_2050_maps.py` (tiles from the cluster) |
| S14 | `industry_energy_cost.png` | `plot_industry_energy_cost.py` |
| S15 | `core_*_19.png`, `intro_limits_19.png` | `plot_core_results.py ... 19`, `build_intro_limits_figure.py ... 19` |

The afforestation figures of Note S5 (`method_fig*`, `affo_seasonal_map.png`) come from the
afforestation PR material (`text_docs/afforestation_PR/`).

Colours of the fuels: `scripts/paper_style.py`. All results are preliminary (50 nodes,
336-hour averaging, weather 2013) until the 90-node production runs.
