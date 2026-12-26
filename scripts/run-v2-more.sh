#!/usr/bin/env bash
# Rounds 6-10 for high-priority-burst (long runtimes), same procedure as run-v2.sh.
set -u
B=$HOME/.cache/kueue-refill-bench; WT=$B/wt
cal() { (cd "$B" && uv run --quiet python -I calib.py); }
run() { local OUT=$B/v2-$1 cfg=$B/scenarios-v2/$1/generator.yaml name=$2 s=$3
  local -a env=(SCALABILITY_ENABLE_FAIR_SHARING=1 NO_SCALABILITY_KUEUE_LOGS=1 SCALABILITY_SCRAPE_INTERVAL=1s "ARTIFACTS=$OUT/$name" "SCALABILITY_LARGE_SCALE_GENERATOR_CONFIG=$cfg")
  [ "$s" != off ] && env+=(SCALABILITY_ENABLE_FAIR_SHARING_REFILL=1 SCALABILITY_REFILL_BUDGET=$s)
  local c0; c0=$(cal)
  echo "$(date -Is) start $name load=$(cut -d' ' -f1-3 /proc/loadavg) cal=$c0" >> "$OUT/progress.log"
  (cd "$WT" && env "${env[@]}" SCALABILITY_EXTRA_ARGS="--qps=1000 --burst=2000" make run-large-scale-performance-scheduler > "$OUT/$name.log" 2>&1)
  echo "$(date -Is) end   $name exit=$? load=$(cut -d' ' -f1-3 /proc/loadavg) cal=$(cal)" >> "$OUT/progress.log"
}
sc=high-priority-burst
for i in 6 7 8 9 10; do if [ $((i % 2)) = 1 ]; then run $sc r$i-off off; run $sc r$i-on 8; else run $sc r$i-on 8; run $sc r$i-off off; fi; done
