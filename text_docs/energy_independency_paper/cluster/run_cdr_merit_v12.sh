#!/usr/bin/env bash
# CDR merit order in 2050 (Note S14) for the four systems of the paper; plotting on the solved networks only.
cd /home/albal/workspace/pypsa-eur_AA/pypsa-eur
P=$HOME/.pixi/bin/pixi
mkdir -p text_docs/v12_extract
for r in ui_v12 ui_current_policies early_v12 ind2045_v12; do
  $P run python text_docs/energy_independency_paper/paper_figures/scripts/cdr_myopic/plot_CDR_merit_order.py $r --horizon 2050 && \
  cp results/$r/graphics/CDR_merit_order_2050.pdf text_docs/v12_extract/cdr_merit_$r.pdf
done
ls -la text_docs/v12_extract/cdr_merit_*.pdf
