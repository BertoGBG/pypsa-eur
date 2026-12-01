#!/usr/bin/env bash
# Regenerate every figure (and Table S9 rows) of the energy-independence paper
# from the extracted results in data/. Run from anywhere:
#   bash text_docs/energy_independency_paper/make_figures.sh [paper_figures_dir]
# With paper_figures_dir, the figures are also copied into the paper repository.
# PYTHON defaults to "conda run -n pypsa-eur python".
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"; S="$D/scripts"; X="$D/data"; F="$D/figures"
PY=${PYTHON:-"conda run -n pypsa-eur python"}
mkdir -p "$F"
run() { echo ">> $(basename "$1") ${*:2}" | sed "s|$D/||g"; $PY "$@" 2>&1 | grep -vi "warn\|^\s*$" | tail -2 || true; }

# limits (Figure 1, Note S1) and LULUCF correction (Note S4)
# main text v9 (2026-12-01): three scenarios, main runs (data/main, data/networks, data/dispatch)
run "$S/build_limits_figure_v3.py" "$F"
run "$S/plot_cost_security.py" "$X" "$F"
run "$S/plot_system_differences.py" "$X" "$F/main_fig3_system.png"
run "$S/plot_prices_v3.py" "$X" "$F"
run "$S/plot_shock_table.py" "$X" "$F"
# earlier main-text figures (v8), now Supplemental or archive
run "$S/build_intro_limits_figure.py" "$F" ref
run "$S/build_intro_limits_figure.py" "$F" 19
run "$S/plot_limit_design.py" "$F"
run "$S/build_lulucf_figure.py" "$X/inputs/EEA_TP2026_Fig3-2_LULUCF_EU27_MtCO2e.csv" "$F"
# derived indicators (imports per fuel, sector exposure) -> data/
run "$S/import_dependency.py" "$X" "$X"
# main figures
run "$S/plot_lever_comparison.py" "$X" "$F"
run "$S/plot_import_structure.py" "$X" "$F/import_structure.png"
run "$S/plot_liquid_gap.py" "$X" "$F/liquid_gap.png"
run "$S/plot_final_demand.py" "$X" "$F/final_demand.png"
run "$S/plot_paper_figures.py" "$X" "$F"
# Supplemental
run "$S/plot_core_results.py" "$X/core_summary.csv" "$F"
run "$S/plot_core_results.py" "$X/c19_summary.csv" "$F" 19
run "$S/plot_energy_inputs.py" "$X/energy_inputs.csv" "$F"
run "$S/plot_sector_supply.py" "$X/sector_supply.csv" "$F/sector_supply.png"
run "$S/plot_fuel_markups.py" "$X" "$F"
run "$S/plot_fuel_limit_duals.py" "$X" "$F"
run "$S/plot_grid_transport.py" "$X" "$F"
run "$S/plot_industry_energy_cost.py" "$X/industry_energy_cost.csv" "$F"
run "$S/table_co2_lfl.py" "$X" "$F/co2_lfl_rows.tex"
# 2050 maps: composed from the map tiles made on the cluster (see README), if present
for set in "core:core_a1 core_b1 core_c1:maps_2050_lulucf" "tr:tr_a1 tr_b1 tr_c1:maps_2050_lulucf_tr"; do
  IFS=: read -r key runs name <<<"$set"
  if [ -d "$X/maps/$key" ]; then run "$S/compose_2050_maps.py" "$X/maps/$key" "$F/$name.png" $runs; fi
done

if [ $# -ge 1 ]; then
  cp "$F"/*.png "$1"/ && echo "copied $(ls "$F"/*.png | wc -l | tr -d ' ') figures to $1"
fi
