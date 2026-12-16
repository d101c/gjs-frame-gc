#!/usr/bin/env python3
"""per-collection.py BASE...: frames around each forced collection of a deep-check run.

For every forced collection logged by JS_GC_PROFILE during the capture, the
longest interval between two frame dispatches from its first slice to its
last one; and, as a control, the same over 60 ms taken 5 s after each
collection when no collection runs there (same phase of any 5 s timer).
GC slices come from today's journal, so run it the same day as the capture.
"""
import bisect, json, os, statistics, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from syscap import marks
j = subprocess.run(["journalctl", "--user", "-u", "org.gnome.Shell@*.service", "--since", "today", "--no-pager", "-o", "json"], capture_output=True, text=True).stdout
allgc = []
for line in j.splitlines():
    e = json.loads(line); msg = e.get("MESSAGE")
    if not isinstance(msg, str) or not msg.startswith("MajorGC:") or "Timestamp" in msg or "TOTALS" in msg: continue
    f = msg.split(); nums = [int(t) for t in f[8:] if t.isdigit()]
    if len(nums) >= 14: allgc.append((int(e["__MONOTONIC_TIMESTAMP"]) * 1000, nums[-9]))
def longest(fr, a, b):
    i = max(bisect.bisect_right(fr, a) - 1, 0); k = bisect.bisect_left(fr, b) + 1
    return max(((q - p) / 1e6 for p, q in zip(fr[i:k], fr[i + 1:k])), default=0)
for base in sys.argv[1:]:
    fr = sorted(x[0] for x in marks(base + ".syscap") if x[3] == "Compositor" and x[4] == "Clutter::FrameClock::dispatch()")
    gc = [g for g in allgc if fr[0] + 3e8 <= g[0] <= fr[-1] - 3e8]
    cols = []
    for g in gc:
        if cols and g[0] - cols[-1][1] < 2e9: cols[-1][1] = g[0]
        else: cols.append([g[0] - g[1] * 1e6, g[0]])
    w = [longest(fr, a, b) for a, b in cols]
    wo = []
    for a, b in cols:
        for t in (a + 5e9,):
            if t + 2e8 < fr[-1] and not any(abs(c[0] - t) < 5e8 for c in cols): wo.append(longest(fr, t, t + 60e6))
    f = lambda v: f"{len(v):2d}, late (>=25 ms) {sum(1 for x in v if x >= 25):2d}, median {statistics.median(v):4.1f}, max {max(v):4.0f}  [{' '.join(f'{x:.0f}' for x in v)}]" if v else "none"
    print(base.split('/')[-1]); print("   collections:             ", f(w)); print("   5 s later, no collection:", f(wo))
