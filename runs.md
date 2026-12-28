# FairSharingRefill scheduler-cost runs

Raw results for the `FairSharingRefill` scheduling-cost validation in kubernetes-sigs/kueue issue 21055.

- Harness: kubernetes-sigs/kueue PR 21399 at commit `31305a3ae`.
- All runs use Fair Sharing and `--qps=1000 --burst=2000`, except the two `q50-*` runs.
- Machine: see `machine.txt`. The machine also runs other services.

## Layout

| Folder | Config | Runs |
|---|---|---|
| `raw/large-scale-r2` | `configs/large-scale` | `q1000-r{1..5}-{off,on}`: refill off vs default budget, logs off. `q50-r1-{off,on}`: harness default QPS |
| `raw/large-scale-sweep` | `configs/large-scale` | `t{1..3}-{off,0,2,4,8,64}`: timing runs, logs off. `v3-*`: one V(3) run per setting |
| `raw/large-scale-long` | `configs/large-scale-long` (in this branch): `configs/large-scale` with runtimes of 3 / 4 / 6 s | `t{1..3}-{off,0,8}`: timing runs, logs off. `v3-*`: one V(3) run per setting |
| `raw/large-scale-long-noqueuecheck` | same | `t{1..3}-0`: budget 0 on a build with `scripts/noqueuecheck.patch` applied |
| `raw/large-scale-long-fix` | same | `t{1..5}-{off,0,8}`: timing runs, logs off, on the fix for issue 21671 (PR 21681 at `1c997960b`), `scripts/run-fix.sh` |

`off` is Fair Sharing without refill. `on` is refill with the default budget (8). A number is the refill budget.

Each run folder has `summary.yaml`, `cqStates.csv`, `minimalkueue.stats.yaml` and a gzipped `wlStates.csv`, as written by the harness.
Each group folder has `progress.log` (start and end time, exit code and load average of every run) and `summary.json`, the per-run numbers extracted by `scripts/summarize.py` from the last metrics scrape. `tails.json` holds the number of cycles above each histogram bucket boundary.

`scripts/` has the run and summary scripts.

The metrics dumps and logs are not included because of their size.

The `large-scale-long` runs record a CPU calibration (`scripts/calib.py`, single process / 16 processes, in seconds) in `progress.log`. `scripts/run-v2.sh` also runs configs that are not in this branch.
