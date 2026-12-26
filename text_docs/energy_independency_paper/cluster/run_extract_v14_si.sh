#!/usr/bin/env bash
# Supplement of paper v14 (2026-12-27): causes table (analyse_causes_v10.py: liquid-fuel routes, electrolysis and H2
# pipelines by build year) and the CDR merit order of 2050 for the three runs without the land-sink correction.
# Reading the solved networks only.
set -o pipefail
cd /home/albal/workspace/pypsa-eur_AA/pypsa-eur
export KMP_AFFINITY=disabled OMP_NUM_THREADS=1
P=$HOME/.pixi/bin/pixi
RUNS="lulucfoff_ui_current_policies,lulucfoff_early_v12,lulucfoff_ind2045_v12"
mkdir -p text_docs/v12_extract
$P run python text_docs/energy_independency_paper/scripts/analyse_causes_v10.py text_docs/v12_extract/causes_v14lulucf.csv \
  $RUNS 2030,2035,2040,2045,2050
for r in ${RUNS//,/ }; do
  $P run python text_docs/energy_independency_paper/paper_figures/scripts/cdr_myopic/plot_CDR_merit_order.py $r --horizon 2050 && \
  cp results/$r/graphics/CDR_merit_order_2050.pdf text_docs/v12_extract/cdr_merit_$r.pdf
done
ls -la text_docs/v12_extract/causes_v14lulucf.csv text_docs/v12_extract/cdr_merit_lulucfoff_*.pdf
