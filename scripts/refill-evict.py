"""For a V(3) run of preemption-reclaim-burst: for each eviction, was the evicted
admission made via refill, and did it leave the ClusterQueue above its nominal quota?
ClusterQueue usage is rebuilt from the log: +request at "Workload assumed in the cache",
-request at the eviction event or 3 s (the runtime) after admission."""
import sys, re, json, collections, datetime, heapq
NOMINAL, RUNTIME = 20, 3.0
REQ = {"borrowed": 4, "reclaim": 2}
def ts(s):
    d, f = s[:-6].split(".") if "." in s else (s[:-6], "0")
    return datetime.datetime.fromisoformat(d + s[-6:]).timestamp() + float("0." + f)
ev = []  # (time, order, kind, key, cycle)
refilled = set()
wl = re.compile(r'"workload": \{"name":"([^"]+)","namespace":"([^"]+)"\}')
obj = re.compile(r'"object": \{"name":"([^"]+)","namespace":"([^"]+)"\}')
cyc = re.compile(r'"schedulingCycle": (\d+)')
for i, l in enumerate(open(sys.argv[1], errors="replace")):
    p = l.split("\t")
    if len(p) < 6: continue
    m = p[4]
    if m.startswith("Refilled the ClusterQueue"):
        w = wl.search(l); refilled.add((w.group(2), w.group(1), int(cyc.search(l).group(1))))
    elif m == "Workload assumed in the cache":
        w = wl.search(l); c = cyc.search(l)
        ev.append((ts(p[0]), i, "admit", (w.group(2), w.group(1)), int(c.group(1)) if c else -1))
    elif m == "Event occurred" and '"reason": "EvictedDueToPreempted"' in l:
        w = obj.search(l); ev.append((ts(p[0]), i, "evict", (w.group(2), w.group(1)), -1))
ev.sort()
usage = collections.Counter(); live = {}; pend = []  # pend: heap of (finish time, seq, key)
out = collections.defaultdict(collections.Counter); peak = collections.Counter()
adm = collections.defaultdict(collections.Counter)
def release(key):
    a = live.pop(key, None)
    if a: usage[key[0]] -= a["req"]
for t, i, kind, key, c in ev:
    while pend and pend[0][0] <= t:
        ft, seq, k = heapq.heappop(pend)
        if k in live and live[k]["seq"] == seq: release(k)
    cls = key[1].split("-")[0]
    if kind == "admit":
        release(key)
        usage[key[0]] += REQ[cls]
        via = (key[0], key[1], c) in refilled
        above = usage[key[0]] > NOMINAL
        live[key] = {"req": REQ[cls], "seq": i, "via": via, "above": above}
        heapq.heappush(pend, (t + RUNTIME, i, key))
        peak[cls] = max(peak[cls], usage[key[0]])
        adm[cls]["admissions"] += 1; adm[cls]["via refill"] += via; adm[cls]["above nominal"] += above
        adm[cls]["via refill and above nominal"] += via and above
    else:
        a = live.get(key)
        if a is None: out[cls]["no live admission found"] += 1
        else:
            out[cls]["evictions"] += 1
            out[cls]["ClusterQueue above nominal at eviction"] += usage[key[0]] > NOMINAL
            out[cls][("refill" if a["via"] else "normal") + (", above nominal" if a["above"] else ", within nominal")] += 1
        release(key)
print(json.dumps({"admissions": adm, "evictions": out, "peak ClusterQueue usage at admission": peak}, indent=1))
