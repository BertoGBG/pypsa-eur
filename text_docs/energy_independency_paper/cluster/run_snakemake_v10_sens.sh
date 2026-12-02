#!/usr/bin/env bash
# Paper v10 sensitivities: CDR off, 400 Mt storage, grid x1.5 (early and late, fast) and per-fuel (early, fast).
set -eo pipefail
cd /home/albal/workspace/pypsa-eur_AA/pypsa-eur
export KMP_AFFINITY=disabled
echo "Starting at $(date) on $(hostname), commit $(git log --oneline -1)"
$HOME/.pixi/bin/pixi run snakemake all --profile profiles/default_DTU --rerun-incomplete --nolock --keep-going \
  --configfile config/config.ei_base.yaml config/config.weekend_batch_50_1095seg.yaml config/test_ei/v10_sens.yaml
echo "Finished at $(date)"
