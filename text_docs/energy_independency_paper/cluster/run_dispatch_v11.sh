#!/usr/bin/env bash
# Price-shock map for paper v11 (array job): one task per system x year, 12 cases each (--cases v11:
# base, each fuel x1.5 and x2, pairs and triple at x2, and the 2022 case; see V11_SPEC in dispatch_price_shock.py).
# Systems: early_v11 (independent by 2036), late_v11 (by 2050), ui_v11 (unlimited imports), ui_nobio_v11 (unlimited
# fossil imports, no solid biomass imports, as default PyPSA-Eur), perfuel_early_v11 (by 2036, same pace per fuel);
# years 2030-2050. ui_current_policies (2026-12-14): DISPATCH_SC=ui_current_policies with --array=0-4. Cases (2026-12-13): each fuel x2 and x4, pairs at x4, all three at x2 and x4, 2022.
# Usage (repo root): sbatch --array=0-24%10 --partition=short --account=albal --time=12:00:00 \
#        --cpus-per-task=8 --mem=48G -J dispatch-v11 -o log_snakemake/dispatch-v11-%A_%a.out \
#        text_docs/energy_independency_paper/cluster/run_dispatch_v11.sh
# v12: DISPATCH_SC="ui_v12 ui_current_policies late_v12 ind2045_v12 ind2040_v12 early_v12" DISPATCH_OUT=text_docs/dispatch_v12 --array=0-29%10
# v14 (2026-12-26): DISPATCH_CASES=v14 (gas-heavy cases, dispatch_price_shock.py V14_SPEC) DISPATCH_OUT=text_docs/dispatch_v14
# Task i -> system i/5, year i%5 (%10 keeps the Gurobi licence within its 10 sessions).
set -o pipefail
cd /home/albal/workspace/pypsa-eur_AA/pypsa-eur
export KMP_AFFINITY=disabled
SC=(${DISPATCH_SC:-early_v11 late_v11 ui_v11 ui_nobio_v11 perfuel_early_v11})
YR=(2030 2035 2040 2045 2050)
i=${SLURM_ARRAY_TASK_ID:-0}
s=${SC[$((i / 5))]}
y=${YR[$((i % 5))]}
OUT=${DISPATCH_OUT:-text_docs/dispatch_v11}   # v12 (2026-12-14): DISPATCH_OUT=text_docs/dispatch_v12
mkdir -p $OUT
echo "Start $s $y $(date) on $(hostname), commit $(git log --oneline -1)"
$HOME/.pixi/bin/pixi run python text_docs/energy_independency_paper/scripts/dispatch_price_shock.py \
  --year $y --cases ${DISPATCH_CASES:-v11} --out $OUT/${s}_${y}.csv results/$s
echo "End $(date)"
