#!/usr/bin/env bash
# Price-shock dispatch (model, 60/60, 120/120) of the main cases, one year, with congestion,
# nodal shadow prices, and the solved dispatch networks saved for maps.
# Usage: sbatch ... run_dispatch_nodal.sh <year>
set -o pipefail
cd /home/albal/workspace/pypsa-eur_AA/pypsa-eur
export KMP_AFFINITY=disabled
y=$1
echo "Start $y $(date) on $(hostname)"
$HOME/.pixi/bin/pixi run python text_docs/energy_independency_paper/scripts/dispatch_price_shock.py \
  --year $y --out text_docs/dispatch_nodal/dispatch_main_$y.csv --save-dir text_docs/dispatch_nodal/networks \
  results/main_a1 results/main_bf1 results/main_bt1
echo "End $(date)"
