"""For a V(3) run with refill on: count refills and deferrals of refilled Workloads,
and for each deferral (and each refilled attempt skipped without one) find the Workload's next scheduling attempt (the next
"Attempting to schedule workload" in a later cycle), how many cycles and how
much time passed, and what that attempt did.

Usage: deferrals.py <minimalkueue.err.log>"""
import sys, re, json, collections, datetime, statistics

WL = re.compile(r'"workload": \{"name":"([^"]+)","namespace":"([^"]+)"\}')
PRE = re.compile(r'"preemptingWorkload": \{"name":"([^"]+)","namespace":"([^"]+)"\}')
CYC = re.compile(r'"schedulingCycle": (\d+)')
MODE = re.compile(r'"mode": "?([A-Za-z0-9]+)"?')
STATUS = re.compile(r'"status": "([^"]*)", "reason": "([^"]*)"')


def ts(s):
    d, f = s[:-6].split(".") if "." in s else (s[:-6], "0")
    return datetime.datetime.fromisoformat(d + s[-6:]).timestamp() + float("0." + f)


def key(rx, line):
    m = rx.search(line)
    return (m.group(2), m.group(1))


def cls(k):
    return k[1].split("-")[0]


refills = []            # (wl, cycle)
stops = 0
deferrals = []          # (wl, cycle, mode, time)
attempts = collections.defaultdict(list)   # wl -> [(cycle, time)]
evaluated = {}          # (wl, cycle) -> (status, reason)
preempting = collections.Counter()         # (wl, cycle) -> number of targets
nofit = set()
cycles = set()
for line in open(sys.argv[1], errors="replace"):
    p = line.split("\t")
    if len(p) < 6:
        continue
    m, c = p[4], CYC.search(line)
    if not c:
        continue
    c = int(c.group(1))
    if m == "Scheduling cycle starts":
        cycles.add(c)
    elif m == "Attempting to schedule workload":
        attempts[key(WL, line)].append((c, ts(p[0])))
    elif m.startswith("Refilled the ClusterQueue's next workload"):
        refills.append((key(WL, line), c))
    elif m == "Refill stopped after an admission":
        stops += 1
    elif m.startswith("Refilled workload cannot act"):
        deferrals.append((key(WL, line), c, MODE.search(line).group(1), ts(p[0])))
    elif m == "Workload evaluated for admission":
        s = STATUS.search(line)
        evaluated[(key(WL, line), c)] = (s.group(1), s.group(2))
    elif m == "Preempted":
        preempting[(key(PRE, line), c)] += 1
    elif m == "Skipping workload as FlavorAssigner assigned NoFit mode":
        nofit.add((key(WL, line), c))

refilled = set(refills)
deferred = {(w, c) for w, c, _, _ in deferrals}


def outcome(w, c):
    status, reason = evaluated.get((w, c), ("?", ""))
    if status == "assumed":
        return "admitted"
    if (w, c) in deferred:
        return "deferred again"
    if preempting[(w, c)]:
        return "issued preemptions"
    if (w, c) in nofit:
        return "NoFit"
    return "%s: %s" % (status or "pending", re.sub(r"\d+", "N", reason)[:90])


def dist(values, edges):
    out = collections.OrderedDict()
    lo = None
    for e in edges:
        label = str(e) if lo is None or e == lo + 1 else "%d-%d" % (lo + 1, e)
        out[label] = sum(1 for v in values if (lo is None or v > lo) and v <= e)
        lo = e
    out[">%d" % lo] = sum(1 for v in values if v > lo)
    return {k: v for k, v in out.items() if v}


def quant(values):
    if not values:
        return None
    s = sorted(values)
    return {"median": statistics.median(s), "p90": s[int(0.9 * (len(s) - 1))], "max": s[-1]}


res = collections.OrderedDict()
res["cycles"] = len(cycles)
res["refills"] = len(refills)
res["refills by class"] = collections.Counter(cls(w) for w, _ in refills)
res["refill stops after an admission"] = stops
res["refilled attempts admitted in the same cycle"] = sum(1 for w, c in refills if evaluated.get((w, c), ("",))[0] == "assumed")
res["deferrals"] = len(deferrals)
res["deferrals by mode"] = collections.Counter(m for _, _, m, _ in deferrals)
res["deferrals by class and mode"] = collections.Counter("%s/%s" % (cls(w), m) for w, _, m, _ in deferrals)
res["distinct Workloads deferred"] = len({w for w, _, _, _ in deferrals})

def follow(group):
    r = collections.OrderedDict()
    r["count"] = len(group)
    gaps, secs, outs, via, none = [], [], collections.Counter(), collections.Counter(), 0
    by_mode = collections.defaultdict(collections.Counter)
    to_admit = []
    for w, c, mode, t in group:
        nxt = next(((c2, t2) for c2, t2 in attempts[w] if c2 > c), None)
        if nxt is None:
            none += 1
            continue
        c2, t2 = nxt
        gaps.append(c2 - c)
        secs.append(t2 - t)
        o = outcome(w, c2)
        outs[o] += 1
        by_mode[mode][o] += 1
        via["refilled again" if (w, c2) in refilled else "popped as a queue head"] += 1
        adm = next((c3 for c3, _ in attempts[w] if c3 > c and evaluated.get((w, c3), ("",))[0] == "assumed"), None)
        if adm is not None:
            to_admit.append(adm - c)
    r["deferrals with no later attempt"] = none
    r["cycles until next attempt"] = dist(gaps, [1, 2, 3, 5, 10, 20, 50])
    r["cycles until next attempt (summary)"] = quant(gaps)
    r["seconds until next attempt (summary)"] = {k: round(v, 3) for k, v in (quant(secs) or {}).items()}
    r["next attempt entered the cycle as"] = via
    r["outcome of next attempt"] = outs
    r["outcome of next attempt by deferral mode"] = by_mode
    r["cycles from deferral to admission (summary)"] = quant(to_admit)
    r["deferrals followed by an admission"] = len(to_admit)
    return r


res["deferred refilled attempts: next attempt"] = follow(deferrals)
# Refilled attempts that were neither admitted nor deferred (skipped in Fit mode).
attempt_time = {(w, c): t for w, a in attempts.items() for c, t in a}
skipped = [(w, c, evaluated.get((w, c), ("?", ""))[0] or "pending", attempt_time.get((w, c), 0.0)) for w, c in refills
           if (w, c) not in deferred and evaluated.get((w, c), ("",))[0] != "assumed"]
res["refilled attempts skipped without a deferral: next attempt"] = follow(skipped)
print(json.dumps(res, indent=1))
