"""Median [range] per arm and exact two-sided Mann-Whitney p against the first arm."""
import json, sys, statistics as st, itertools, collections, csv, glob, os
d = sys.argv[1]; arms = sys.argv[2].split(","); keys = sys.argv[3].split(",")
S = json.load(open(d + "/summary.json")); T = json.load(open(d + "/tails.json"))
def mw(a, b):
    def U(x, y): return sum((i > j) + 0.5 * (i == j) for i in x for j in y)
    u = U(a, b); n = len(a); allv = a + b; ext = 0; tot = 0; mid = len(a) * len(b) / 2
    for c in itertools.combinations(range(len(allv)), n):
        x = [allv[i] for i in c]; y = [allv[i] for i in range(len(allv)) if i not in c]
        tot += 1; ext += abs(U(x, y) - mid) >= abs(u - mid) - 1e-9
    return ext / tot
runs = collections.defaultdict(list)
for name in sorted(S):
    if name.startswith("v3"): continue
    arm = name.split("-", 1)[1]; r = dict(S[name]); r.update({k: v for k, v in T[name].items() if k.startswith("gt_")})
    ev = collections.Counter(); multi = 0
    f = glob.glob(f"{d}/{name}/*/wlStates.csv")[0]
    for w in csv.DictReader(open(f)):
        n = int(w["num evictions"]); ev[w["class name"]] += n; multi += n >= 2
    r["evictions"] = sum(ev.values()); r["evicted_2plus"] = multi
    for c, n in ev.items(): r["ev_" + c] = n
    runs[arm].append(r)
for k in keys:
    row = []
    for a in arms:
        v = [r[k] for r in runs[a]]
        cell = f"{st.median(v):g} [{min(v):g}-{max(v):g}]"
        if a != arms[0]: cell += f" p={mw([r[k] for r in runs[arms[0]]], v):.3f}"
        row.append(cell)
    print(f"{k:16s} | " + " | ".join(row))
print("n per arm:", {a: len(runs[a]) for a in arms})
