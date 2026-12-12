#!/usr/bin/env python3
"""Attribute each main-loop stall of a bench run to garbage collection.

  attribute.py out/NAME      -> one line per stall, then a one-line summary

Reads probe.json (stalls, wall clock), shell-start (wall clock at launch) and
the JS_GC_PROFILE lines of shell.log (timestamps relative to process start).
A stall is "GC" when major GC slices cover at least half of it.
"""
import json, sys, os, re
d = sys.argv[1]; quiet = len(sys.argv) > 2
probe = json.load(open(f"{d}/probe.json"))
t0 = float(open(f"{d}/shell-start").read())
off = probe["start_wall"] - t0            # probe time 0 in shell time
slices = []; churn = None
for l in open(f"{d}/shell.log", errors="replace"):
    if l.startswith("MajorGC:") and "Timestamp" not in l and "TOTALS" not in l:
        f = l.split(); nums = [int(t) for t in f[8:] if t.isdigit()]
        slices.append((float(f[3]), nums[-9], f[4]))     # start, total ms, reason
SLACK = 0.08
gc_n = other_n = 0; worst_gc = worst_other = 0.0
for t, dur in probe["stalls"]:
    a = t + off; b = a + dur / 1e3
    # A profile timestamp is taken inside the slice, and process start is known
    # to about 50 ms: match with that slack on both sides.
    near = [(s, tot, r) for s, tot, r in slices if tot > 0 and s - tot / 1e3 - SLACK < b and s + SLACK > a]
    cov = sum(tot for _, tot, _ in near) / 1e3
    reasons = sorted({r for _, _, r in near})
    is_gc = cov * 1e3 >= dur / 2
    if is_gc: gc_n += 1; worst_gc = max(worst_gc, dur)
    else: other_n += 1; worst_other = max(worst_other, dur)
    if not quiet: print(f"  shell t={a:7.2f}s {dur:6.1f} ms  {'GC ' + ','.join(reasons) if is_gc else 'other'}")
print(f"{os.path.basename(d):14s} p99 {probe['p99_ms']:5.2f} ms | GC stalls {gc_n:2d} (worst {worst_gc:5.1f} ms) | other stalls {other_n:2d} (worst {worst_other:5.1f} ms)")
