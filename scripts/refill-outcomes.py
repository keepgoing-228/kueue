"""Outcome, in the same cycle, of every refilled attempt, and the refill stop reasons.
Usage: refill-outcomes.py <minimalkueue.err.log>"""
import sys, re, json, collections
WL = re.compile(r'"workload": \{"name":"([^"]+)","namespace":"([^"]+)"\}')
CYC = re.compile(r'"schedulingCycle": (\d+)')
STATUS = re.compile(r'"status": "([^"]*)", "reason": "([^"]*)"')
REASON = re.compile(r'"(?:reason|stopReason)": "?([A-Za-z0-9 ]+)"?')
refills, ev, deferred, nofit, stops = [], {}, set(), set(), collections.Counter()
for line in open(sys.argv[1], errors="replace"):
    p = line.split("\t")
    if len(p) < 6: continue
    m = p[4]; c = CYC.search(line)
    if not c: continue
    c = int(c.group(1)); w = WL.search(line); k = (w.group(2), w.group(1), c) if w else None
    if m.startswith("Refilled the ClusterQueue's next workload"): refills.append(k)
    elif m == "Refill stopped after an admission":
        r = REASON.search(p[5]); stops[r.group(1) if r else p[5][:200]] += 1
    elif m.startswith("Refilled workload cannot act"): deferred.add(k)
    elif m == "Skipping workload as FlavorAssigner assigned NoFit mode": nofit.add(k)
    elif m == "Workload evaluated for admission":
        s = STATUS.search(line); ev[k] = (s.group(1), s.group(2))
out = collections.Counter()
for k in refills:
    st, rs = ev.get(k, ("not evaluated", ""))
    if st == "assumed": o = "admitted"
    elif k in deferred: o = "deferred (not Fit)"
    elif k in nofit: o = "NoFit"
    else: o = "%s: %s" % (st or "pending", re.sub(r"\d+", "N", rs)[:80])
    out[o] += 1
print(json.dumps({"refilled attempts": out, "refill stop reasons": stops}, indent=1))
