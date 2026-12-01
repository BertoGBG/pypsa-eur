#!/usr/bin/env bash
# Sensitivities of the three main runs (no LULUCF correction, no novel CDR, CO2 storage 400 Mt/yr).
set -eo pipefail
cd /home/albal/workspace/pypsa-eur_AA/pypsa-eur
export KMP_AFFINITY=disabled
echo "Starting at $(date) on $(hostname), commit $(git log --oneline -1)"
$HOME/.pixi/bin/pixi run snakemake all --profile profiles/default_DTU --rerun-incomplete --nolock --keep-going \
  --configfile config/config.ei_base.yaml config/config.weekend_batch_50_1095seg.yaml config/test_ei/sens.yaml
echo "Finished at $(date)"
