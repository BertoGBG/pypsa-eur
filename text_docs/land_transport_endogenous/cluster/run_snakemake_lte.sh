#!/usr/bin/env bash
# Endogenous land transport tests (2026-12-12): lte_regression and lte_endogenous, v10 setup (50 nodes, 336h, 2013).
set -eo pipefail
cd /home/albal/workspace/pypsa-eur_AA/pypsa-eur
export KMP_AFFINITY=disabled
echo "Starting at $(date) on $(hostname), commit $(git log --oneline -1)"
T=""
for r in lte_regression lte_endogenous; do
  for y in 2025 2030 2035 2040 2045 2050; do T="$T results/$r/networks/solved_$y.nc"; done
  T="$T results/$r/csvs/costs.csv"
done
$HOME/.pixi/bin/pixi run snakemake $T --profile profiles/default_DTU --rerun-incomplete --nolock --keep-going \
  --storage-cached-http-skip-remote-checks \
  --configfile config/config.ei_base.yaml config/config.weekend_batch_50_1095seg.yaml config/test_ei/lte.yaml
echo "Finished at $(date)"
