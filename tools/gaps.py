#!/usr/bin/env python3
"""gaps.py CAPTURE [MS]: frame gaps of MS (default 40) or more in a shell trace,
with the Compositor marks of 8 ms or more that overlap each one."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from syscap import marks
thr = float(sys.argv[2]) if len(sys.argv) > 2 else 40
m = [x for x in marks(sys.argv[1]) if x[3] == 'Compositor']
fr = [x for x in m if x[4] == 'Clutter::FrameClock::dispatch()']
t0 = fr[0][0]
iv = [(b[0] - a[0]) / 1e6 for a, b in zip(fr, fr[1:])]
print(f"{len(fr)} frames; gaps >=25 ms: {sum(1 for x in iv if x >= 25)}, >=40: {sum(1 for x in iv if x >= 40)}, >=60: {sum(1 for x in iv if x >= 60)}, longest {max(iv):.0f} ms")
for a, b in zip(fr, fr[1:]):
    if b[0] - a[0] < thr * 1e6: continue
    inside = [x for x in m if a[0] - 5e6 <= x[0] <= b[0] and x[1] > 8e6 and x[4] not in ('Clutter::FrameListener::frame()',)]
    desc = "; ".join(f"{x[4].split('::')[-1]} {x[1]/1e6:.0f}ms {x[5][:24]}" for x in inside[:4]) or "(nothing marked: main loop busy outside frames)"
    print(f"  +{(a[0]-t0)/1e9:6.2f}s {(b[0]-a[0])/1e6:4.0f} ms  {desc}")
