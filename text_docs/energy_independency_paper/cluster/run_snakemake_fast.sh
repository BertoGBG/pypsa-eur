#!/usr/bin/env bash
# Fastest combination of the policy levers (grid x1.5, H2 ramp 100 GW/horizon, CO2 storage 400 Mt/yr,
# fast land transport, novel CDR, LULUCF correction) for the three scenarios.
set -eo pipefail
cd /home/albal/workspace/pypsa-eur_AA/pypsa-eur
export KMP_AFFINITY=disabled
echo "Starting at $(date) on $(hostname), commit $(git log --oneline -1)"
$HOME/.pixi/bin/pixi run snakemake all --profile profiles/default_DTU --rerun-incomplete --nolock --keep-going \
  --configfile config/config.ei_base.yaml config/config.weekend_batch_50_1095seg.yaml config/test_ei/fast.yaml
echo "Finished at $(date)"
