#!/usr/bin/env python3
"""Summarise the JS_GC_PROFILE=0 lines of a shell log: one row per major GC
slice at or above a duration. """
import sys, re
path, floor = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 6
rows = []
for l in open(path, errors="replace"):
    if not l.startswith("MajorGC:") or "Timestamp" in l or "TOTALS" in l: continue
    f = l.split()
    ts, reason, states = float(f[3]), f[4], f"{f[5]}->{f[7]}"
    tail = f[8:]
    flags = "".join(t for t in tail if not t.isdigit())
    nums = [int(t) for t in tail if t.isdigit()]
    budget = str(nums[5]) if len(nums) == 15 else "none"
    total, mark, sweep = nums[-9], nums[-4], nums[-3]
    rows.append((ts, reason, budget, total, mark, sweep, states + " " + flags))
big = [r for r in rows if r[3] >= floor]
print(f"{len(rows)} slices, {len(big)} >= {floor} ms, worst {max((r[3] for r in rows), default=0)} ms")
for r in big: print("  t=%9.3f %-20s budget=%-5s total=%-5g mark=%-4s sweep=%-4s %s" % r)
