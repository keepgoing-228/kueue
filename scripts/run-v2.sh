#!/usr/bin/env bash
# Reruns with runtimes of 3 s or more, QPS 1000, CPU calibration before and after every run.
set -u
B=$HOME/.cache/kueue-refill-bench; WT=$B/wt
cal() { (cd "$B" && uv run --quiet python -I calib.py); }
run() { # group config name setting v3
  local OUT=$B/v2-$1 cfg=$B/scenarios-v2/$2/generator.yaml name=$3 s=$4 v3=$5; mkdir -p "$OUT"
  local -a env=(SCALABILITY_ENABLE_FAIR_SHARING=1 SCALABILITY_SCRAPE_INTERVAL=1s "ARTIFACTS=$OUT/$name" "SCALABILITY_LARGE_SCALE_GENERATOR_CONFIG=$cfg")
  local extra="--qps=1000 --burst=2000"
  [ "$s" != off ] && env+=(SCALABILITY_ENABLE_FAIR_SHARING_REFILL=1 SCALABILITY_REFILL_BUDGET=$s)
  if [ "$v3" = 1 ]; then extra="$extra --withLogsLevel=3"; else env+=(NO_SCALABILITY_KUEUE_LOGS=1); fi
  local c0; c0=$(cal)
  echo "$(date -Is) start $name load=$(cut -d' ' -f1-3 /proc/loadavg) cal=$c0" >> "$OUT/progress.log"
  (cd "$WT" && env "${env[@]}" SCALABILITY_EXTRA_ARGS="$extra" make run-large-scale-performance-scheduler > "$OUT/$name.log" 2>&1)
  echo "$(date -Is) end   $name exit=$? load=$(cut -d' ' -f1-3 /proc/loadavg) cal=$(cal)" >> "$OUT/progress.log"
}
# Task 2 first: large-scale with long runtimes, off / budget 0 / budget 8, 3 rounds rotating.
ls=(off 0 8)
for i in 1 2 3; do for j in 0 1 2; do s=${ls[$(( (i + j) % 3 ))]}; run large-scale-long large-scale-long t$i-$s $s 0; done; done
# Task 1: two scenarios, off vs budget 8, 5 rounds alternating, then V(3).
for sc in reclaim-burst high-priority-burst; do
  for i in 1 2 3 4 5; do if [ $((i % 2)) = 1 ]; then run $sc $sc r$i-off off 0; run $sc $sc r$i-on 8 0; else run $sc $sc r$i-on 8 0; run $sc $sc r$i-off off 0; fi; done
  run $sc $sc v3-off off 1; run $sc $sc v3-on 8 1
done
for s in off 0 8; do run large-scale-long large-scale-long v3-$s $s 1; done
