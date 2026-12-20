#!/usr/bin/env bash
# configs/large-scale, QPS 1000: refill off + budgets 0/2/4/8/64.
# Part 1: 3 interleaved timing rounds (logs off, 1s scrape), order rotates per round.
# Part 2: one V(3) run per setting for cycle counts, refill counts and stop reasons.
set -u
B=$HOME/.cache/kueue-refill-bench; WT=$B/wt; OUT=$B/large-scale-sweep; mkdir -p "$OUT"
cd "$WT"
settings=(off 0 2 4 8 64)
run() { # name setting v3(0/1)
  local name=$1 s=$2 v3=$3; local -a env=(SCALABILITY_ENABLE_FAIR_SHARING=1 SCALABILITY_SCRAPE_INTERVAL=1s "ARTIFACTS=$OUT/$name")
  local extra="--qps=1000 --burst=2000"
  [ "$s" != off ] && env+=(SCALABILITY_ENABLE_FAIR_SHARING_REFILL=1 SCALABILITY_REFILL_BUDGET=$s)
  if [ "$v3" = 1 ]; then extra="$extra --withLogsLevel=3"; else env+=(NO_SCALABILITY_KUEUE_LOGS=1); fi
  echo "$(date -Is) start $name load=$(cut -d' ' -f1-3 /proc/loadavg)" >> "$OUT/progress.log"
  env "${env[@]}" SCALABILITY_EXTRA_ARGS="$extra" make run-large-scale-performance-scheduler > "$OUT/$name.log" 2>&1
  echo "$(date -Is) end   $name exit=$? load=$(cut -d' ' -f1-3 /proc/loadavg)" >> "$OUT/progress.log"
}
for i in 1 2 3; do for j in 0 1 2 3 4 5; do s=${settings[$(( (i * 2 + j) % 6 ))]}; run t$i-$s $s 0; done; done
for s in "${settings[@]}"; do run v3-$s $s 1; done
