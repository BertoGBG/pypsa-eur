#!/usr/bin/env bash
# Extractions for the restructured paper (2026-12-01) on the three main runs, in parallel.
set -o pipefail
cd /home/albal/workspace/pypsa-eur_AA/pypsa-eur
export KMP_AFFINITY=disabled
S=text_docs/energy_independency_paper/scripts; O=text_docs/main_extract; mkdir -p $O
R="results/main_a1 results/main_bf1 results/main_bt1"
PY="$HOME/.pixi/bin/pixi run python"
echo "Start $(date) on $(hostname)"
$PY $S/final_demand_by_sector.py $O/final_demand_main.csv $R > $O/final_demand.log 2>&1 &
$PY $S/nodal_price_stats.py $O/nodal_prices_main $R > $O/nodal_prices.log 2>&1 &
$PY $S/analyse_core_runs.py "results/main_*" $O/main_summary.csv > $O/summary.log 2>&1 &
$PY $S/industry_energy_cost.py "results/main_*" $O/industry_energy_cost_main.csv > $O/industry.log 2>&1 &
wait
echo "End $(date)"; tail -n 2 $O/*.log
