#!/usr/bin/env bash
# One V(3) run per final config, refill on with the default budget (8), on PR 21681 head, QPS 1000.
set -u
B=$HOME/.cache/kueue-refill-bench; WT=$B/wt-fix; OUT=$B/fix-v3-deferrals; mkdir -p "$OUT"
cal() { (cd "$B" && uv run --quiet python -I calib.py); }
for s in high-priority-burst reclaim-burst fair-sharing; do
  C=$B/pr-wt/test/performance/scheduler/configs/preemption-$s/generator.yaml
  echo "$(date -Is) start $s load=$(cut -d' ' -f1-3 /proc/loadavg) cal=$(cal)" >> "$OUT/progress.log"
  (cd "$WT" && SCALABILITY_ENABLE_FAIR_SHARING=1 SCALABILITY_ENABLE_FAIR_SHARING_REFILL=1 SCALABILITY_REFILL_BUDGET=8 SCALABILITY_SCRAPE_INTERVAL=1s ARTIFACTS=$OUT/$s SCALABILITY_LARGE_SCALE_GENERATOR_CONFIG=$C SCALABILITY_EXTRA_ARGS="--qps=1000 --burst=2000 --withLogsLevel=3" make run-large-scale-performance-scheduler > "$OUT/$s.log" 2>&1)
  echo "$(date -Is) end   $s exit=$? load=$(cut -d' ' -f1-3 /proc/loadavg) cal=$(cal)" >> "$OUT/progress.log"
done
echo done
