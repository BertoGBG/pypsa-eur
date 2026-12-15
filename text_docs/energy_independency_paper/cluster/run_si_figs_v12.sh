#!/usr/bin/env bash
# Supplement figures of paper v12 on the solved networks (plotting only): balance maps for Fig. S7, CDR merit order
# for Fig. S9.
set -o pipefail
cd /home/albal/workspace/pypsa-eur_AA/pypsa-eur
export KMP_AFFINITY=disabled
P=$HOME/.pixi/bin/pixi
T=""
for r in ui_v12 early_v12; do for y in 2035 2050; do for c in AC H2 co2_stored; do T="$T results/$r/maps/static/balance_map_${c}_${y}.pdf"; done; done; done
$P run snakemake $T --cores 8 --allowed-rules plot_balance_map --forcerun plot_balance_map --nolock --rerun-incomplete \
  --configfile config/config.ei_base.yaml config/config.weekend_batch_50_1095seg.yaml config/test_ei/v11.yaml \
  text_docs/energy_independency_paper/paper_figures/config/maps_common_scale.yaml
mkdir -p text_docs/v12_extract/maps
for r in ui_v12 early_v12; do for y in 2035 2050; do for c in AC H2 co2_stored; do
  cp results/$r/maps/static/balance_map_${c}_${y}.pdf text_docs/v12_extract/maps/${r}_${y}_${c}.pdf; done; done; done
for r in ui_v12 ui_current_policies early_v12; do
  $P run python text_docs/energy_independency_paper/paper_figures/scripts/cdr_myopic/plot_CDR_merit_order.py $r --horizon 2050 && \
  cp results/$r/graphics/CDR_merit_order_2050.pdf text_docs/v12_extract/cdr_merit_$r.pdf
done
ls text_docs/v12_extract/maps text_docs/v12_extract/cdr_merit_*.pdf
