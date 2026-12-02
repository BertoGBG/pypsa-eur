#!/usr/bin/env bash
# Price-shock dispatch for paper v10 (array job): one task per scenario x year.
# Usage (repo root): sbatch --array=0-24%8 --partition=short --account=albal --time=04:00:00 \
#        --cpus-per-task=4 --mem=24G -J dispatch-v10 text_docs/energy_independency_paper/cluster/run_dispatch_v10.sh
# Task i -> scenario i/5, year i%5 (the %8 keeps the Gurobi licence below its 10 sessions).
set -o pipefail
cd /home/albal/workspace/pypsa-eur_AA/pypsa-eur
export KMP_AFFINITY=disabled
SC=(${DISPATCH_SC:-ui_fast ui_slow early_fast late_fast late_slow})  # override: sbatch --export=ALL,DISPATCH_SC=perfuel_early --array=0-4
YR=(2030 2035 2040 2045 2050)
i=${SLURM_ARRAY_TASK_ID:-0}
s=${SC[$((i / 5))]}
y=${YR[$((i % 5))]}
mkdir -p text_docs/dispatch_v10
echo "Start $s $y $(date) on $(hostname)"
$HOME/.pixi/bin/pixi run python text_docs/energy_independency_paper/scripts/dispatch_price_shock.py \
  --year $y --cases v10 --out text_docs/dispatch_v10/${s}_${y}.csv results/$s
echo "End $(date)"
