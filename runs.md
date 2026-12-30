# FairSharingRefill scheduler-cost runs: preemption-heavy scenarios

Raw results for kubernetes-sigs/kueue issue 21055.

- Harness commit `31305a3ae`, Fair Sharing on, `--qps=1000 --burst=2000`, 1 s scrape. Machine: see `machine.txt`.
- `off` is Fair Sharing without refill, `on` is refill with the default budget (8), `b<n>` is refill with budget n.
- `configs/final` holds the configs as they are in PR 21662 now, `configs/v1` the configs as the PR was first opened, and `configs/experiments` single-change variants of `v1`.
- `r<i>-*` are timing runs with logs off. `v3-*` are single runs with V(3) logs.

| Folder | Config | Runs |
|---|---|---|
| `raw/reclaim-burst` | `configs/v1/preemption-reclaim-burst` | `r{1..5}-{off,on}`, `v3-{off,on}` |
| `raw/fair-sharing` | `configs/v1/preemption-fair-sharing` | `r{1..5}-{off,on}`, `v3-{off,on}` |
| `raw/high-priority-burst` | `configs/v1/preemption-high-priority-burst` | `r{1..10}-{off,on}`, `v3-{off,on}` |
| `raw/fair-sharing-budget-sweep` | `configs/v1/preemption-fair-sharing` | `r{1..5}-b{0,2,4,8}` |
| `raw/reclaim-burst-fix` | `configs/v1/preemption-reclaim-burst`, unchanged | `r{1..5}-{off,on}`, on PR 21681 at `1c997960b` |
| `raw/reclaim-burst-noborrow` | `configs/experiments/reclaim-burst-noborrow`: `borrowingLimit: 0` for the reclaimers | `r{1..5}-{off,on}`, `v3-{off,on}`, on PR 21681 at `1c997960b` |
| `raw/high-priority-burst-noborrow` | `configs/experiments/high-priority-burst-noborrow`: `borrowingLimit: 0`. Same settings as `configs/final/preemption-high-priority-burst` | `r{1..5}-{off,on}`, `v3-{off,on}`, on PR 21681 at `1c997960b` |
| `raw/final-reclaim-burst` | `configs/final/preemption-reclaim-burst` | `r{1..5}-{off,on}`, on PR 21681 at `1c997960b` |
| `raw/final-fair-sharing` | `configs/final/preemption-fair-sharing` | `r{1..5}-{off,on}`, on PR 21681 at `1c997960b` |
| `raw/v3-deferrals` | `configs/final/preemption-{high-priority-burst,reclaim-burst,fair-sharing}` | one V(3) run per config, refill on with budget 8, on PR 21681 at `4e8010d55` |

Each run folder has `summary.yaml`, `cqStates.csv`, `minimalkueue.stats.yaml` and a gzipped `wlStates.csv`, as written by the harness.
Each group folder has `progress.log` (start and end time, exit code, load average, and for `reclaim-burst` and `high-priority-burst` a CPU calibration from `scripts/calib.py`: single process / 16 processes, in seconds), `summary.json` (per-run numbers from the last metrics scrape) and `tails.json` (cycles above each histogram bucket boundary).

`scripts/refill-evict.py <minimalkueue.err.log>` classifies the evictions of a `reclaim-burst` V(3) run by whether the evicted admission was a refill and whether it left the ClusterQueue above its nominal quota.

The scripts refer to the scenarios by their working names (`fair-sharing-preemption`, and a `scenarios` / `scenarios-v2` folder for the configs). The metrics dumps and logs are not included because of their size, except in `raw/v3-deferrals`.

`raw/v3-deferrals/<config>` also has the gzipped V(3) log `minimalkueue.err.log.gz` (the local checkout path is stripped from stack traces, nothing else is changed) and two files derived from it:
- `deferrals.json` from `scripts/deferrals.py <minimalkueue.err.log>`: refills, deferrals of refilled Workloads by mode, and for each deferral (and each refilled attempt skipped without one) the cycles and time until the Workload's next scheduling attempt and what that attempt did.
- `refill-outcomes.json` from `scripts/refill-outcomes.py <minimalkueue.err.log>`: the same-cycle outcome of every refilled attempt and the refill stop reasons.

`scripts/run-v3.sh` ran them.
