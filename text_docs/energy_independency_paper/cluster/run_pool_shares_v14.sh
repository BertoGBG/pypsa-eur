#!/usr/bin/env bash
# Non-fossil shares of the oil, gas and methanol pools of the v14 systems (2026-12-29), for the uniform attribution of
# the policy-profile figure (scripts/pool_shares_v14.py). Reads solved networks only, no optimisation.
# Usage (repo root): sbatch --partition=short,normal --account=albal --time=2:00:00 --cpus-per-task=2 --mem=24G \
#        -J pool-shares -o log_snakemake/pool-shares-%j.out text_docs/energy_independency_paper/cluster/run_pool_shares_v14.sh
set -o pipefail
cd /home/albal/workspace/pypsa-eur_AA/pypsa-eur
export KMP_AFFINITY=disabled
echo "Start $(date) on $(hostname), commit $(git log --oneline -1)"
$HOME/.pixi/bin/pixi run python text_docs/energy_independency_paper/scripts/pool_shares_v14.py \
  text_docs/energy_independency_paper/data/v14/pool_shares_v14.csv \
  results/lulucfoff_ui_current_policies results/ui_current_policies results/early_v12 results/ind2045_v12 results/cp_ind2045_v12
echo "End $(date)"
