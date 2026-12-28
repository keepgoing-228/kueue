#!/usr/bin/env bash
# Runs on the fix for issue 21671 (PR 21681 head), QPS 1000, CPU calibration before and after every run.
set -u
B=$HOME/.cache/kueue-refill-bench; WT=$B/wt-fix
cal() { (cd "$B" && uv run --quiet python -I calib.py); }
run() { # group config name setting v3
  local OUT=$B/fix-$1 cfg=$2 name=$3 s=$4 v3=$5; mkdir -p "$OUT"
  local -a env=(SCALABILITY_ENABLE_FAIR_SHARING=1 SCALABILITY_SCRAPE_INTERVAL=1s "ARTIFACTS=$OUT/$name" "SCALABILITY_LARGE_SCALE_GENERATOR_CONFIG=$cfg")
  local extra="--qps=1000 --burst=2000"
  [ "$s" != off ] && env+=(SCALABILITY_ENABLE_FAIR_SHARING_REFILL=1 SCALABILITY_REFILL_BUDGET=$s)
  if [ "$v3" = 1 ]; then extra="$extra --withLogsLevel=3"; else env+=(NO_SCALABILITY_KUEUE_LOGS=1); fi
  local c0; c0=$(cal)
  echo "$(date -Is) start $name load=$(cut -d' ' -f1-3 /proc/loadavg) cal=$c0" >> "$OUT/progress.log"
  (cd "$WT" && env "${env[@]}" SCALABILITY_EXTRA_ARGS="$extra" make run-large-scale-performance-scheduler > "$OUT/$name.log" 2>&1)
  echo "$(date -Is) end   $name exit=$? load=$(cut -d' ' -f1-3 /proc/loadavg) cal=$(cal)" >> "$OUT/progress.log"
}
ls=(off 0 8); L=$B/scenarios-v2/large-scale-long/generator.yaml
for i in 1 2 3 4 5; do for j in 0 1 2; do s=${ls[$(( (i + j) % 3 ))]}; run large-scale-long $L t$i-$s $s 0; done; done
R=$B/scenarios-v3/reclaim-burst-noborrow/generator.yaml
for i in 1 2 3 4 5; do if [ $((i % 2)) = 1 ]; then run reclaim-burst-noborrow $R r$i-off off 0; run reclaim-burst-noborrow $R r$i-on 8 0; else run reclaim-burst-noborrow $R r$i-on 8 0; run reclaim-burst-noborrow $R r$i-off off 0; fi; done
run reclaim-burst-noborrow $R v3-off off 1; run reclaim-burst-noborrow $R v3-on 8 1
echo done
