#!/bin/bash
set -euo pipefail

cools=(0.999 0.9995)
tolerances=(2 4)

limit_max=29
initial_temperature=2.5
rolls=9

total_runs=$(( ${#cools[@]} * ${#tolerances[@]} ))
run_num=0

for cool in "${cools[@]}"; do
  for tolerance in "${tolerances[@]}"; do
    echo "=== limit_max=$limit_max cool=$cool temp=$initial_temperature rolls=$rolls tolerance=$tolerance ==="
    python new-tune-midi.py bwv261 \
      --save_chorale_in_cents \
      --tolerance "$tolerance" --max_gap 33 \
      --limit_max "$limit_max" \
      --initial_temperature "$initial_temperature" \
      --cooling_rate "$cool" \
      --max_attempts 4000 \
      --max_same_score 8 \
      --r_value 0.2 \
      --elbow_percent 0.35 \
      --max_intervals 12 \
      --rolls "$rolls" \
      --spread 5
    run_num=$((run_num + 1))
    echo "Completed run $run_num / $total_runs"
  done
done