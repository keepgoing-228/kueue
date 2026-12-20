import sys, os, re, tarfile, glob, yaml, json
out = sys.argv[1]
def last_scrape(d):
    with tarfile.open(os.path.join(d, "metricsDump.tgz")) as t:
        names = sorted(n for n in t.getnames() if n.endswith(".prometheus"))
        return t.extractfile(names[-1]).read().decode(), len(names)
def quantile(buckets, q):
    total = buckets[-1][1]; target = q * total; prev_le, prev_c = 0.0, 0
    for le, c in buckets:
        if c >= target:
            if le == float("inf"): return prev_le
            return prev_le + (le - prev_le) * (target - prev_c) / max(c - prev_c, 1)
        prev_le, prev_c = le, c
rows = {}
for name in sorted(n for n in os.listdir(out) if os.path.isdir(os.path.join(out, n))):
    d = os.path.join(out, name, "run-large-scale-performance-scheduler")
    txt, nscr = last_scrape(d)
    r = {"scrapes": nscr}
    cnt = {}; s = {}; b = {}
    for line in txt.splitlines():
        if line.startswith("#"): continue
        m = re.match(r'(\w+)\{(.*)\} (\S+)$', line)
        if not m: continue
        metric, labels, val = m.group(1), dict(re.findall(r'(\w+)="([^"]*)"', m.group(2))), float(m.group(3))
        if metric == "kueue_admission_attempt_duration_seconds_count": cnt[labels["result"]] = val
        elif metric == "kueue_admission_attempt_duration_seconds_sum": s[labels["result"]] = val
        elif metric == "kueue_admission_attempt_duration_seconds_bucket":
            le = float(labels["le"].replace("+Inf", "inf")); b[le] = b.get(le, 0) + val
        elif metric == "kueue_evicted_workloads_total": r["evicted_metric"] = r.get("evicted_metric", 0) + val
        elif metric == "kueue_quota_reserved_workloads_total": r["admissions"] = r.get("admissions", 0) + val
    buckets = sorted(b.items())
    r["cycles"] = sum(cnt.values()); r["cycles_inadm"] = cnt.get("inadmissible", 0)
    r["time_in_cycles_s"] = round(sum(s.values()), 2)
    r["mean_ms"] = round(1000 * sum(s.values()) / max(r["cycles"], 1), 2)
    for q in (0.5, 0.9, 0.99): r[f"p{int(q*100)}_ms"] = round(1000 * quantile(buckets, q), 1)
    r["max_bucket_le"] = next((le for le, c in buckets if c >= buckets[-1][1]), None)
    st = yaml.safe_load(open(os.path.join(d, "minimalkueue.stats.yaml")))
    r["wall_s"] = round(st["wallMs"] / 1000, 1); r["cpu_s"] = round((st["userMs"] + st["sysMs"]) / 1000, 1); r["rss_mib"] = round(st["maxrss"] / 1024)
    sm = yaml.safe_load(open(os.path.join(d, "summary.yaml")))
    r["dropped"] = sm["droppedWorkloadEvents"]
    for c, v in sm["workloadClasses"].items():
        r[f"tta_{c}_s"] = round(v["averageTimeToAdmissionMs"] / 1000, 1); r[f"evict_{c}"] = v["totalEvictions"]; r[f"n_{c}"] = v["count"]
    log = os.path.join(d, "minimalkueue.err.log")
    if name.startswith("v3") and os.path.exists(log):
        reasons = {}; refills = 0
        for line in open(log, errors="replace"):
            if "Refilled the ClusterQueue's next workload" in line: refills += 1
            elif "Refill stopped after an admission" in line:
                m = re.search(r'"reason": ?"(\w+)"', line)
                if m: reasons[m.group(1)] = reasons.get(m.group(1), 0) + 1
        r["refills"] = refills; r["stop_reasons"] = reasons
    rows[name] = r
keys = []
for r in rows.values():
    for k in r:
        if k not in keys: keys.append(k)
for k in keys: print(f"{k:18}", *[f"{str(rows[n].get(k, '')):>14}" for n in rows])
print(" " * 18, *[f"{n:>14}" for n in rows])
json.dump(rows, open(os.path.join(out, "summary.json"), "w"), indent=1)
