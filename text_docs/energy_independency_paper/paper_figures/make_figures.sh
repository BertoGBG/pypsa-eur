#!/usr/bin/env bash
# Regenerates every figure of the energy-independence paper (v10 runs) under the file name used in the paper.
# Usage: bash make_figures.sh [out_dir]      (default: out/; run from any directory)
# Inputs: ../data (tracked in this repository), except the balance maps of Fig. 7 and Fig. S7, which are written by the
# PyPSA-Eur rule plot_balance_map on the solved networks (see README.md); without them those two figures are skipped.
# Python packages: numpy, pandas, matplotlib, pyyaml, scipy, pymupdf (the pypsa-eur environment has all of them).
set -euo pipefail
cd "$(dirname "$0")"
S=scripts; D=../data; O=${1:-out}; mkdir -p "$O"
run() { echo ">> $*"; python3 "$@" > /dev/null; }

run $S/build_limits_early_late_draft.py "$O" 2045                       # Fig. 1  main_fig1_limits.png
mv "$O/fig1_limits_2045.png" "$O/main_fig1_limits.png"
run $S/plot_cost_all_v10.py $D "$O"                                     # Fig. 2  main_fig2_cost.png
run $S/plot_why_v10.py $D "$O"                                          # Fig. 3  main_fig3_why.png
run $S/plot_system_v10.py $D "$O/main_fig4_system.png" main2045 lasting # Fig. 4  main_fig4_system.png
run $S/plot_prices_v10.py $D "$O"                                       # Fig. 5  main_fig5_prices.png
run $S/plot_shock_v10.py $D "$O" single                                 # Fig. 6  main_fig6_shocks.png
mv "$O/main_fig6_shocks_single.png" "$O/main_fig6_shocks.png"
if [ -d $D/maps/common_2035 ] && [ -d $D/maps/common_2050 ]; then       # Fig. 7 and Fig. S7 (balance maps)
  M=$(mktemp -d)
  for r in early_fast ind2045_slow ui_slow; do for y in 2035 2050; do for c in AC H2 co2_stored; do
    cp $D/maps/common_$y/${r}_$c.pdf $M/${r}_${y}_$c.pdf; done; done; done
  run $S/compose_2050_maps_grid.py $M "$O/main_fig7_maps" early_fast_2035 early_fast_2050 ind2045_slow_2035 ind2045_slow_2050 \
    "Independent by 2036, fast: 2035" "Independent by 2036, fast: 2050" "Independent by 2045, slow: 2035" "Independent by 2045, slow: 2050"
  run $S/compose_2050_maps_grid.py $M "$O/si_maps_reference" ui_slow_2035 ui_slow_2050 "Reference scenario: 2035" "Reference scenario: 2050"
  rm -rf "$M"
else
  echo "-- balance maps not found in $D/maps/common_{2035,2050}: Fig. 7 and Fig. S7 skipped (see README.md)"
fi
run $S/build_lulucf_figure.py $D/lulucf/EEA_TP2026_Fig3-2_LULUCF_EU27_MtCO2e.csv "$O"   # Fig. S1 lulucf_correction_eea2026.png
run $S/plot_land_transport_corridor.py $D "$O/si_land_transport_corridor.png"  # Fig. S5 (Note S9) si_land_transport_corridor.png
run $S/shock_by_sector_v10.py $D "$O"                                   # Fig. S5 si_shock_by_sector.png
run $S/plot_system_v10.py $D "$O/si_system_full.png" main2045 full      # Fig. S6 si_system_full.png
run $S/plot_line_loading_v10.py $D "$O"                                 # Fig. S8 si_line_loading_v10.png
cp $D/cdr_merit_panels/cdr_merit_*.pdf "$O/"                            # Fig. S9 si_cdr_merit_2050.png
run $S/compose_cdr_merit_v10.py "$O"
rm -f "$O"/cdr_merit_*.pdf; rm -rf "$O/_lim" "$O/_lo"
echo "done: $(ls "$O"/*.png | wc -l) figures in $O"
