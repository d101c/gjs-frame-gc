#!/usr/bin/env python3
"""Late frames seen by the bench workload (CHURN_ANIMATE=1): late.py out/run ...

Reads the "[frames]" lines of shell.log: frames painted, intervals of 25 ms or
more between two frames (a 60 Hz frame is 16.7 ms), the longest, and the list.
"""
import sys, os, re
print(f"{'run':16s} {'frames':>7s} {'late':>5s} {'longest':>8s}  late intervals (ms)")
for d in sys.argv[1:]:
    n = 0; late = []
    for l in open(os.path.join(d, "shell.log"), errors="replace"):
        m = re.search(r"\[frames\] (\d+) \S+(.*)", l)
        if m:
            n = int(m.group(1)); late += [float(x.split(":")[1]) for x in m.group(2).split()]
    print(f"{os.path.basename(d):16s} {n:7d} {len(late):5d} {max(late, default=0):6.1f} ms  {' '.join(f'{x:.0f}' for x in late[:40])}")
