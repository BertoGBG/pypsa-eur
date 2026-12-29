#!/usr/bin/env bash
# 2025 starting point of Fig 2b (2026-12-30): the 2022-type shock (gas +126, oil +14 EUR/MWh) on the 2025 networks of the
# five systems of Fig 2, with capacities fixed (dispatch_price_shock.py, cases model and v11_2022 only). One task per system.
# Usage (repo root): sbatch --array=0-4 --partition=short,normal --account=albal --time=12:00:00 --cpus-per-task=8 --mem=48G \
#        -J dispatch-2025 -o log_snakemake/dispatch-2025-%A_%a.out text_docs/energy_independency_paper/cluster/run_dispatch_2025_v14.sh
set -o pipefail
cd /home/albal/workspace/pypsa-eur_AA/pypsa-eur
export KMP_AFFINITY=disabled
SC=(lulucfoff_ui_current_policies ui_current_policies early_v12 ind2045_v12 cp_ind2045_v12)
s=${SC[${SLURM_ARRAY_TASK_ID:-0}]}
OUT=text_docs/dispatch_v12
echo "Start $s 2025 $(date) on $(hostname), commit $(git log --oneline -1)"
$HOME/.pixi/bin/pixi run python text_docs/energy_independency_paper/scripts/dispatch_price_shock.py \
  --year 2025 --cases model v11_2022 --out $OUT/${s}_2025.csv results/$s
echo "End $(date)"
