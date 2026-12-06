#!/usr/bin/env bash
# Paper v10: CDR-off robustness of independence by 2045 / 2050 with the slow policy set.
# Remote checks of the cached-http storage (Zenodo etc.) skipped: the input data are already on disk (Zenodo outage 2026-12-06).
# Retries up to 4 times, 30 min apart (e.g. when the Zenodo API is unavailable while the DAG is built).
set -o pipefail
cd /home/albal/workspace/pypsa-eur_AA/pypsa-eur
export KMP_AFFINITY=disabled
echo "Starting at $(date) on $(hostname), commit $(git log --oneline -1)"
for attempt in 1 2 3 4; do
  $HOME/.pixi/bin/pixi run snakemake all --profile profiles/default_DTU --rerun-incomplete --nolock --keep-going --storage-cached-http-skip-remote-checks \
    --configfile config/config.ei_base.yaml config/config.weekend_batch_50_1095seg.yaml config/test_ei/v10_cdroff_slow.yaml && break
  echo "attempt $attempt failed at $(date); retrying in 30 min"; sleep 1800
done
echo "Finished at $(date)"
