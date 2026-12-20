#!/usr/bin/env bash
# Round 2: configs/large-scale, default budget, 1s scrape so the last scrape misses less.
# Part 1: QPS 1000, 5 rounds, order alternating per round, logs off.
# Part 2: QPS 50 (harness default), 1 round, logs off, to see the regime where preemption is frequent.
set -u
B=$HOME/.cache/kueue-refill-bench; WT=$B/wt; OUT=$B/large-scale-r2
cd "$WT"
run() { # name refill(0/1) qps
  local name=$1 refill=$2 qps=$3; local -a env=(SCALABILITY_ENABLE_FAIR_SHARING=1 NO_SCALABILITY_KUEUE_LOGS=1 SCALABILITY_SCRAPE_INTERVAL=1s "ARTIFACTS=$OUT/$name")
  local extra=""; [ "$qps" = 1000 ] && extra="--qps=1000 --burst=2000"
  [ "$refill" = 1 ] && env+=(SCALABILITY_ENABLE_FAIR_SHARING_REFILL=1)
  echo "$(date -Is) start $name load=$(cut -d' ' -f1-3 /proc/loadavg)" >> "$OUT/progress.log"
  env "${env[@]}" SCALABILITY_EXTRA_ARGS="$extra" make run-large-scale-performance-scheduler > "$OUT/$name.log" 2>&1
  echo "$(date -Is) end   $name exit=$? load=$(cut -d' ' -f1-3 /proc/loadavg)" >> "$OUT/progress.log"
}
for i in 1 2 3 4 5; do
  if [ $((i % 2)) = 1 ]; then run q1000-r$i-off 0 1000; run q1000-r$i-on 1 1000
  else run q1000-r$i-on 1 1000; run q1000-r$i-off 0 1000; fi
done
run q50-r1-off 0 50; run q50-r1-on 1 50
