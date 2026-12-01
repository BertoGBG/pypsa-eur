#!/usr/bin/env bash
set -eo pipefail
cd /home/albal/workspace/pypsa-eur_AA/pypsa-eur
export KMP_AFFINITY=disabled
echo "Start $(date) on $(hostname)"
$HOME/.pixi/bin/pixi run python text_docs/energy_independency_paper/scripts/dispatch_price_shock.py \
  --year 2035 --cases model --out text_docs/dispatch_validate3_2035.csv results/imp_b1 results/tr_b1 results/tr_a1
echo "End $(date)"
