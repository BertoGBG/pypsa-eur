#!/usr/bin/env bash
set -eo pipefail
cd /home/albal/workspace/pypsa-eur_AA/pypsa-eur
export KMP_AFFINITY=disabled
echo "Start $(date) on $(hostname)"
RUNS="results/main_a1 results/main_bf1"
[ -f results/main_bt1/networks/solved_2030.nc ] && RUNS="$RUNS results/main_bt1"
echo "runs: $RUNS"
$HOME/.pixi/bin/pixi run python text_docs/energy_independency_paper/scripts/dispatch_price_shock.py \
  --year 2030 --out text_docs/dispatch_main_2030_v2.csv $RUNS
echo "End $(date)"
