#!/usr/bin/env bash
# Price-shock dispatch on the main cases for 2030, 2040, 2045, 2050 (2035 runs separately).
# Waits until the solved networks of all three cases exist and have not changed for 15 minutes
# (so a network still being written is never read), then runs the year.
set -o pipefail
cd /home/albal/workspace/pypsa-eur_AA/pypsa-eur
export KMP_AFFINITY=disabled
RUNS="main_a1 main_bf1 main_bt1"
echo "Start $(date) on $(hostname)"
for y in 2030 2040 2045 2050; do
  while true; do
    ok=1
    for r in $RUNS; do
      f=results/$r/networks/solved_$y.nc
      if [ ! -f "$f" ] || [ $(( $(date +%s) - $(stat -c %Y "$f") )) -lt 900 ]; then ok=0; fi
    done
    [ $ok -eq 1 ] && break
    sleep 600
  done
  echo "=== $y: networks ready at $(date)"
  $HOME/.pixi/bin/pixi run python text_docs/energy_independency_paper/scripts/dispatch_price_shock.py \
    --year $y --out text_docs/dispatch_main_$y.csv $(for r in $RUNS; do echo results/$r; done) \
    || echo "=== $y: dispatch FAILED"
  echo "=== $y: done at $(date)"
done
echo "End $(date)"
