#!/usr/bin/env bash
# One V(3) run per arm for each scenario, QPS 1000, default budget.
set -u
B=$HOME/.cache/kueue-refill-bench; WT=$B/wt
cd "$WT"
for s in "$@"; do OUT=$B/scen-$s; for arm in off on; do
  name=v3-$arm; env=(SCALABILITY_ENABLE_FAIR_SHARING=1 SCALABILITY_SCRAPE_INTERVAL=1s "ARTIFACTS=$OUT/$name" "SCALABILITY_LARGE_SCALE_GENERATOR_CONFIG=$B/scenarios/$s/generator.yaml")
  [ "$arm" = on ] && env+=(SCALABILITY_ENABLE_FAIR_SHARING_REFILL=1)
  echo "$(date -Is) start $name load=$(cut -d' ' -f1-3 /proc/loadavg)" >> "$OUT/progress.log"
  env "${env[@]}" SCALABILITY_EXTRA_ARGS="--qps=1000 --burst=2000 --withLogsLevel=3" make run-large-scale-performance-scheduler > "$OUT/$name.log" 2>&1
  echo "$(date -Is) end   $name exit=$? load=$(cut -d' ' -f1-3 /proc/loadavg)" >> "$OUT/progress.log"
done; done
