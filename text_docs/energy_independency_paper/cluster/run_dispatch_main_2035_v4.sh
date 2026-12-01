#!/usr/bin/env bash
set -eo pipefail
cd /home/albal/workspace/pypsa-eur_AA/pypsa-eur
export KMP_AFFINITY=disabled
echo "Start $(date) on $(hostname)"
$HOME/.pixi/bin/pixi run python text_docs/energy_independency_paper/scripts/dispatch_price_shock.py \
  --year 2035 --out text_docs/dispatch_main_2035_v4.csv results/main_a1 results/main_bf1 results/main_bt1
echo "End $(date)"
