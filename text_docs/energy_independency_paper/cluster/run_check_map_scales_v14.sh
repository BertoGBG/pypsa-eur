#!/usr/bin/env bash
# Check of the v14 2050 balance maps: regions outside the colour scales (check_map_scales_v14.py). Reading only.
set -o pipefail
cd /home/albal/workspace/pypsa-eur_AA/pypsa-eur
export KMP_AFFINITY=disabled OMP_NUM_THREADS=1
$HOME/.pixi/bin/pixi run python text_docs/energy_independency_paper/cluster/check_map_scales_v14.py \
  lulucfoff_ui_current_policies ui_current_policies early_v12 ind2045_v12 lulucfoff_early_v12 lulucfoff_ind2045_v12
