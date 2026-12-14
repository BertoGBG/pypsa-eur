#!/usr/bin/env bash
# Paper v11 capacity runs (endogenous land transport, 90 nodes, 336 h), local execution inside one SLURM allocation
# (per-rule SLURM jobs wait for hours in the normal partition). Solved networks and cost summaries only (no maps).
# One case: sbatch --export=ALL,V11_RUNS=ui_current_policies ... (current policies, 2026-12-14).
# After code changes: sbatch --export=ALL,FORCERUN="add_existing_baseyear prepare_sector_network" ...
# Submit: sbatch --partition=normal --account=albal --time=4-00:00:00 --cpus-per-task=32 --mem=180G -J v11 \
#   -o log_snakemake/v11-%j.out -e log_snakemake/v11-%j.err text_docs/energy_independency_paper/cluster/run_snakemake_v11_local.sh
set -eo pipefail
cd /home/albal/workspace/pypsa-eur_AA/pypsa-eur
export KMP_AFFINITY=disabled
cp text_docs/energy_independency_paper/cluster/v11.yaml config/test_ei/v11.yaml
echo "Starting at $(date) on $(hostname), commit $(git log --oneline -1)"
T=""
for r in ${V11_RUNS:-ui_v11 ui_nobio_v11 early_v11 ind2040_v11 ind2045_v11 late_v11}; do
  for y in 2025 2030 2035 2040 2045 2050; do T="$T results/$r/networks/solved_$y.nc"; done
  T="$T results/$r/csvs/costs.csv"
done
# up to 4 solves in parallel (8 threads each); Gurobi WLS allows 10 sessions
$HOME/.pixi/bin/pixi run snakemake $T --cores 32 --set-threads solve_network=8 --resources mem_mb=175000 --rerun-incomplete --nolock --keep-going \
  --storage-cached-http-skip-remote-checks ${FORCERUN:+--forcerun $FORCERUN} \
  --configfile config/config.ei_base.yaml config/config.weekend_batch_50_1095seg.yaml config/test_ei/v11.yaml
echo "Finished at $(date)"
