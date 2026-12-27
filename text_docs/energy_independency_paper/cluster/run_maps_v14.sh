#!/usr/bin/env bash
# Balance maps of 2050 (AC, H2, stored CO2) for paper v14 (2026-12-26): the four systems of the main text (current
# policies with and without the land-sink correction, independence by 2036 and 2045) and the two independence
# cases without the correction (supplement); scales fitted to 2050 (maps_scale_2050_v14.yaml). Plotting only.
set -o pipefail
cd /home/albal/workspace/pypsa-eur_AA/pypsa-eur
export KMP_AFFINITY=disabled OMP_NUM_THREADS=1
P=$HOME/.pixi/bin/pixi
RUNS="lulucfoff_ui_current_policies ui_current_policies early_v12 ind2045_v12 lulucfoff_early_v12 lulucfoff_ind2045_v12"
T=""
for r in $RUNS; do for c in AC H2 co2_stored; do T="$T results/$r/maps/static/balance_map_${c}_2050.pdf"; done; done
$P run snakemake $T --cores ${SLURM_CPUS_PER_TASK:-8} --allowed-rules plot_balance_map --forcerun plot_balance_map --nolock --rerun-incomplete \
  --configfile config/config.ei_base.yaml config/config.weekend_batch_50_1095seg.yaml config/test_ei/v11.yaml \
  text_docs/energy_independency_paper/paper_figures/config/maps_scale_2050_v14.yaml
mkdir -p text_docs/v12_extract/maps_v14
for r in $RUNS; do for c in AC H2 co2_stored; do
  cp results/$r/maps/static/balance_map_${c}_2050.pdf text_docs/v12_extract/maps_v14/${r}_2050_${c}.pdf; done; done
ls text_docs/v12_extract/maps_v14
# check (2026-12-26): regions outside the scales, computed as in the maps
$P run python text_docs/energy_independency_paper/cluster/check_map_scales_v14.py $RUNS
