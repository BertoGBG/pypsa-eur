#!/usr/bin/env bash
# Endogenous land transport tests, local execution inside ONE SLURM allocation (no per-rule sub-jobs): the normal
# partition had ~12,000 pending jobs and the per-rule requests (8 cpu, 16 GB, 2 days) were not backfilled.
# Submit: sbatch --partition=normal --account=albal --time=2-00:00:00 --cpus-per-task=16 --mem=96G -J lte-local ...
set -eo pipefail
cd /home/albal/workspace/pypsa-eur_AA/pypsa-eur
export KMP_AFFINITY=disabled
echo "Starting at $(date) on $(hostname), commit $(git log --oneline -1)"
T=""
for r in lte_regression lte_endogenous lte_early; do
  for y in 2025 2030 2035 2040 2045 2050; do T="$T results/$r/networks/solved_$y.nc"; done
  T="$T results/$r/csvs/costs.csv"
done
$HOME/.pixi/bin/pixi run snakemake $T --cores 16 --resources mem_mb=94000 --rerun-incomplete --nolock --keep-going \
  --storage-cached-http-skip-remote-checks ${FORCERUN:+--forcerun $FORCERUN} \
  --configfile config/config.ei_base.yaml config/config.weekend_batch_50_1095seg.yaml config/test_ei/lte.yaml
echo "Finished at $(date)"
