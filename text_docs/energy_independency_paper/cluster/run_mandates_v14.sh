#!/usr/bin/env bash
# Paper v14 (2026-12-27), Note S15: the three mandate constraints of current policies evaluated on the four systems of v14
# and on current policies with independence by 2045 (policy_mandate_check_v12.py; the independence runs, which have no
# mandates, are evaluated with the shares of current policies). Reading the solved networks only.
set -o pipefail
cd /home/albal/workspace/pypsa-eur_AA/pypsa-eur
export KMP_AFFINITY=disabled OMP_NUM_THREADS=1
P=$HOME/.pixi/bin/pixi
S=text_docs/energy_independency_paper/scripts/policy_mandate_check_v12.py
mkdir -p text_docs/v12_extract
$P run python $S text_docs/v12_extract/policy_mandates_v14_a.csv ui_current_policies early_v12 lulucfoff_ui_current_policies cp_ind2045_v12
$P run python $S text_docs/v12_extract/policy_mandates_v14_b.csv ui_current_policies ind2045_v12
ls -la text_docs/v12_extract/policy_mandates_v14_*.csv
