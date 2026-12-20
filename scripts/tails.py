import sys, os, re, tarfile, json
out = sys.argv[1]; res = {}
for name in sorted(n for n in os.listdir(out) if os.path.isdir(os.path.join(out, n))):
    with tarfile.open(os.path.join(out, name, "run-large-scale-performance-scheduler", "metricsDump.tgz")) as t:
        names = sorted(n for n in t.getnames() if n.endswith(".prometheus"))
        txt = t.extractfile(names[-1]).read().decode()
    b = {}
    for m in re.finditer(r'kueue_admission_attempt_duration_seconds_bucket\{([^}]*)\} (\S+)', txt):
        le = float(dict(re.findall(r'(\w+)="([^"]*)"', m.group(1)))["le"].replace("+Inf", "inf")); b[le] = b.get(le, 0) + float(m.group(2))
    tot = b[float("inf")]
    res[name] = {"total": tot, "les": sorted(b), **{f"gt_{le}": tot - b[le] for le in (0.1, 0.5, 1, 2.5, 5) if le in b}}
json.dump(res, open(os.path.join(out, "tails.json"), "w"), indent=1)
