#!/usr/bin/env bash
# usage: run-sweep.sh <scenario> <rounds>   budgets 0/2/4/8, refill on, QPS 1000, logs off; order rotates per round.
set -u
B=$HOME/.cache/kueue-refill-bench; WT=$B/wt; scen=$1; rounds=$2; OUT=$B/sweep-$scen; mkdir -p "$OUT"
cd "$WT"
budgets=(0 2 4 8)
for i in $(seq 1 "$rounds"); do for j in 0 1 2 3; do
  b=${budgets[$(( (i + j) % 4 ))]}; name=r$i-b$b
  echo "$(date -Is) start $name load=$(cut -d' ' -f1-3 /proc/loadavg)" >> "$OUT/progress.log"
  env SCALABILITY_ENABLE_FAIR_SHARING=1 SCALABILITY_ENABLE_FAIR_SHARING_REFILL=1 SCALABILITY_REFILL_BUDGET=$b NO_SCALABILITY_KUEUE_LOGS=1 SCALABILITY_SCRAPE_INTERVAL=1s "ARTIFACTS=$OUT/$name" "SCALABILITY_LARGE_SCALE_GENERATOR_CONFIG=$B/scenarios/$scen/generator.yaml" SCALABILITY_EXTRA_ARGS="--qps=1000 --burst=2000" make run-large-scale-performance-scheduler > "$OUT/$name.log" 2>&1
  echo "$(date -Is) end   $name exit=$? load=$(cut -d' ' -f1-3 /proc/loadavg)" >> "$OUT/progress.log"
done; done
