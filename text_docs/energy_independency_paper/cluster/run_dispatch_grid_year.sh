#!/usr/bin/env bash
# Gas x oil price grid (dispatch) for one year on the three main runs. Usage: sbatch ... run_dispatch_grid_year.sh <year>
set -o pipefail
cd /home/albal/workspace/pypsa-eur_AA/pypsa-eur
export KMP_AFFINITY=disabled
y=$1
echo "Start $y $(date) on $(hostname)"
$HOME/.pixi/bin/pixi run python text_docs/energy_independency_paper/scripts/dispatch_price_shock.py \
  --year $y --cases grid --out text_docs/dispatch_grid_$y.csv results/main_a1 results/main_bf1 results/main_bt1
echo "End $(date)"
