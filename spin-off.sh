#!/usr/bin/env bash
set -euo pipefail

chorales=(bwv254 bwv255 bwv256 bwv257 bwv258 bwv259 bwv260 bwv261 bwv262 bwv263 bwv264)
tolerances=(1 2 3 4)
max_jobs=4   # adjust to taste

declare -a pids=()
declare -A job_labels=()
failures=0

launch_job() {
  local chorale="$1" tolerance="$2"
  echo "Launching $chorale tol=$tolerance"
  python new-tune-midi.py "$chorale" \
    --save_chorale_in_cents \
    --tolerance "$tolerance" \
    --limit_max 29 \
    --max_gap 30 \
    --max_attempts 4000 \
    --max_same_score 8 \
    --initial_temperature 2.5 \
    --cooling_rate 0.999 \
    --r_value 0.2 \
    --elbow_percent 0.35 \
    --rolls 8 \
    --spread 5 \
    --max_intervals 15 &
  local pid=$!
  pids+=("$pid")
  job_labels["$pid"]="$chorale tol=$tolerance"
}

wait_for_pid() {
  local pid="$1"
  local rc=0
  if wait "$pid"; then
    echo "Finished ${job_labels[$pid]}"
  else
    status=$?
    echo "Run ${job_labels[$pid]} failed with status $status" >&2
    ((failures++))
    rc=$status
  fi
  unset "job_labels[$pid]"
  return 0
}

drain_if_needed() {
  if (( ${#pids[@]} >= max_jobs )); then
    wait_for_pid "${pids[0]}"
    pids=("${pids[@]:1}")
  fi
}

for chorale in "${chorales[@]}"; do
  for tolerance in "${tolerances[@]}"; do
    launch_job "$chorale" "$tolerance"
    drain_if_needed
  done
done

for pid in "${pids[@]}"; do
  wait_for_pid "$pid"
done

if (( failures > 0 )); then
  echo "$failures job(s) failed" >&2
  exit 1
fi

echo "All runs completed successfully."