#!/usr/bin/env bash
# Balance maps of 2050 (AC, H2, stored CO2) for the five systems of paper v13: the four of the main text and the
# reference without the land-sink correction; common colour scales (maps_common_scale.yaml). Plotting only.
set -o pipefail
cd /home/albal/workspace/pypsa-eur_AA/pypsa-eur
export KMP_AFFINITY=disabled
P=$HOME/.pixi/bin/pixi
RUNS="ui_v12 ui_current_policies early_v12 ind2045_v12 lulucfoff_ui_v12"
T=""
for r in $RUNS; do for c in AC H2 co2_stored; do T="$T results/$r/maps/static/balance_map_${c}_2050.pdf"; done; done
$P run snakemake $T --cores 8 --allowed-rules plot_balance_map --forcerun plot_balance_map --nolock --rerun-incomplete \
  --configfile config/config.ei_base.yaml config/config.weekend_batch_50_1095seg.yaml config/test_ei/v11.yaml \
  text_docs/energy_independency_paper/paper_figures/config/maps_common_scale.yaml
mkdir -p text_docs/v12_extract/maps_v13
for r in $RUNS; do for c in AC H2 co2_stored; do
  cp results/$r/maps/static/balance_map_${c}_2050.pdf text_docs/v12_extract/maps_v13/${r}_2050_${c}.pdf; done; done
ls text_docs/v12_extract/maps_v13
