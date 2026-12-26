#!/usr/bin/env bash
# usage: run-scen.sh <rounds> <scenario>...   QPS 1000, logs off, 1s scrape, alternating order.
set -u
B=$HOME/.cache/kueue-refill-bench; WT=$B/wt; rounds=$1; shift
cd "$WT"
run() { # scen name refill
  local scen=$1 name=$2 refill=$3 OUT=$B/scen-$1; mkdir -p "$OUT"
  local -a env=(SCALABILITY_ENABLE_FAIR_SHARING=1 NO_SCALABILITY_KUEUE_LOGS=1 SCALABILITY_SCRAPE_INTERVAL=1s "ARTIFACTS=$OUT/$name" "SCALABILITY_LARGE_SCALE_GENERATOR_CONFIG=$B/scenarios/$scen/generator.yaml")
  [ "$refill" = 1 ] && env+=(SCALABILITY_ENABLE_FAIR_SHARING_REFILL=1)
  echo "$(date -Is) start $name load=$(cut -d' ' -f1-3 /proc/loadavg)" >> "$OUT/progress.log"
  env "${env[@]}" SCALABILITY_EXTRA_ARGS="--qps=1000 --burst=2000" make run-large-scale-performance-scheduler > "$OUT/$name.log" 2>&1
  echo "$(date -Is) end   $name exit=$? load=$(cut -d' ' -f1-3 /proc/loadavg)" >> "$OUT/progress.log"
}
for s in "$@"; do for i in $(seq "${START:-1}" "$rounds"); do
  if [ $((i % 2)) = 1 ]; then run $s r$i-off 0; run $s r$i-on 1; else run $s r$i-on 1; run $s r$i-off 0; fi
done; done
