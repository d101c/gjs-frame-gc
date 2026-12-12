#!/usr/bin/env python3
"""Before/after table from bench runs: summary.py out/base-* out/slice3-*

For every run, from the engine's own log (exact, independent of machine load):
the forced full collections (reason slot of the Big Hammer), the longest time
one of them held the main loop in one go, and how long a whole cycle lasted.
From the probe: main-loop stalls attributed to GC."""
import sys, json, os, statistics, subprocess
HAMMER = "MEM_PRESSURE"     # JS_GC_PROFILE prints GJS's BIG_HAMMER reason slot under this name
print(f"{'run':15s} {'cycles':>6s} {'longest pause':>14s} {'median pause':>13s} {'cycle length':>13s} {'slices/cycle':>12s} {'GC stalls>=8ms':>15s} {'heap MB':>8s}")
for d in sys.argv[1:]:
    cyc = []; cur = None; heap = 0
    for l in open(f"{d}/shell.log", errors="replace"):
        if not l.startswith("MajorGC:") or "Timestamp" in l or "TOTALS" in l: continue
        f = l.split()
        if f[4] not in (HAMMER, "BG_TASK_FINISHED") : continue
        ts = float(f[3]); nums = [int(t) for t in f[8:] if t.isdigit()]; tot = nums[-9]
        if f[4] == HAMMER and f[5] == "0": cur = {"start": ts, "pauses": [], "end": ts}; cyc.append(cur)
        if cur is None: continue
        cur["pauses"].append(tot); cur["end"] = ts; heap = max(heap, nums[0])
        if f[7] == "0": cur = None
    cyc = [c for c in cyc if c["start"] > 5]
    if not cyc: print(f"{os.path.basename(d):15s} no forced collection"); continue
    longest = [max(c["pauses"]) for c in cyc]
    a = subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "attribute.py"), d, "q"], capture_output=True, text=True).stdout
    gc_stalls = a.split("GC stalls")[1].split("|")[0].strip() if "GC stalls" in a else "?"
    print(f"{os.path.basename(d):15s} {len(cyc):6d} {max(longest):11d} ms {statistics.median(longest):10.0f} ms {statistics.median((c['end']-c['start'])*1e3 + (c['pauses'][0] if len(c['pauses'])==1 else 0) for c in cyc):10.0f} ms {statistics.median(len(c['pauses']) for c in cyc):12.0f} {gc_stalls:>15s} {heap/1024:8.0f}")
