#!/usr/bin/env bash
# Extractions for paper v10 (2026-12-03) on the 6 main runs and the sensitivities, in parallel.
# Usage (repo root): sbatch --partition=normal --account=albal --time=08:00:00 --cpus-per-task=8 --mem=64G \
#        -J extract-v10 text_docs/energy_independency_paper/cluster/run_extract_v10.sh  [extra run names...]
set -o pipefail
cd /home/albal/workspace/pypsa-eur_AA/pypsa-eur
export KMP_AFFINITY=disabled
S=text_docs/energy_independency_paper/scripts; O=${OUT:-text_docs/v10_extract}; mkdir -p $O   # v12: OUT=text_docs/v12_extract TAG=v12
NAMES=${@:-"ui_fast ui_slow early_fast early_slow late_fast late_slow perfuel_early cdroff_early cdroff_late s400_early s400_late grid15_early"}
R=""; for n in $NAMES; do R="$R results/$n"; done
TAG=${TAG:-v10}
PY="$HOME/.pixi/bin/pixi run python"
echo "Start $(date) on $(hostname): $NAMES"
$PY $S/final_demand_by_sector.py $O/final_demand_$TAG.csv $R > $O/final_demand_$TAG.log 2>&1 &
$PY $S/energy_inputs_by_sector.py $R $O/energy_inputs_$TAG.csv > $O/energy_inputs_$TAG.log 2>&1 &  # output path last
$PY $S/nodal_price_stats.py $O/nodal_prices_$TAG $R > $O/nodal_prices_$TAG.log 2>&1 &
$PY $S/industry_energy_cost.py $R $O/industry_energy_cost_$TAG.csv > $O/industry_$TAG.log 2>&1 &
$PY $S/co2_flows.py $O/co2_flows_$TAG.csv $R > $O/co2_flows_$TAG.log 2>&1 &
$PY $S/line_loading.py $O/line_loading_$TAG.csv $R > $O/line_loading_$TAG.log 2>&1 &
$PY $S/network_volumes.py $O/network_volumes_$TAG.csv $R > $O/network_volumes_$TAG.log 2>&1 &
$PY $S/grid_congestion.py $O/congestion_$TAG $R > $O/congestion_$TAG.log 2>&1 &
wait
for n in $NAMES; do $PY $S/analyse_core_runs.py "results/$n" $O/summary_${TAG}_$n.csv > $O/summary_${TAG}_$n.log 2>&1 & done
wait
echo "End $(date)"; tail -n 1 $O/*.log
