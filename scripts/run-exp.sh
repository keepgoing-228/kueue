#!/usr/bin/env bash
# Experiment: budget 0 with the HasQueuedWorkloads call removed from the budget stop, large-scale-long config.
set -u
B=$HOME/.cache/kueue-refill-bench; WT=$B/wt-exp; OUT=$B/v2-exp-noqueuecheck; mkdir -p "$OUT"
for i in 1 2 3; do name=t$i-0
  c0=$(cd $B && uv run --quiet python -I calib.py)
  echo "$(date -Is) start $name load=$(cut -d' ' -f1-3 /proc/loadavg) cal=$c0" >> "$OUT/progress.log"
  (cd "$WT" && env SCALABILITY_ENABLE_FAIR_SHARING=1 SCALABILITY_ENABLE_FAIR_SHARING_REFILL=1 SCALABILITY_REFILL_BUDGET=0 NO_SCALABILITY_KUEUE_LOGS=1 SCALABILITY_SCRAPE_INTERVAL=1s "ARTIFACTS=$OUT/$name" "SCALABILITY_LARGE_SCALE_GENERATOR_CONFIG=$B/scenarios-v2/large-scale-long/generator.yaml" SCALABILITY_EXTRA_ARGS="--qps=1000 --burst=2000" make run-large-scale-performance-scheduler > "$OUT/$name.log" 2>&1)
  echo "$(date -Is) end   $name exit=$? load=$(cut -d' ' -f1-3 /proc/loadavg)" >> "$OUT/progress.log"
done
