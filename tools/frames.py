#!/usr/bin/env python3
"""Frame pacing from a shell trace (tools/shell-trace.py): frames.py CAPTURE [CAPTURE ...]

A frame is one "Clutter::FrameClock::dispatch()" mark. Per capture: frames,
the interval between two dispatches (median, p99, longest), intervals over
1.5 and 2.5 frame periods (one and two refresh cycles missed), and the longest
dispatch. Only meaningful while something animates on every frame.
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from syscap import marks

print(f"{'capture':28s} {'frames':>7s} {'median':>7s} {'p99':>7s} {'longest':>8s} {'missed>=1':>9s} {'missed>=2':>9s} {'dispatch max':>12s}")
for path in sys.argv[1:]:
    d = sorted((t, dur) for t, dur, pid, g, n, m in marks(path) if n.startswith("Clutter::FrameClock::dispatch"))
    iv = sorted((b[0] - a[0]) / 1e6 for a, b in zip(d, d[1:]))
    if not iv:
        print(f"{path:28s} no frames"); continue
    per = iv[len(iv) // 2]
    name = os.path.basename(os.path.dirname(path)) or path
    print(f"{name:28s} {len(d):7d} {per:7.2f} {iv[int(len(iv) * .99)]:7.2f} {iv[-1]:8.2f} "
          f"{sum(1 for x in iv if x > 1.5 * per):9d} {sum(1 for x in iv if x > 2.5 * per):9d} {max(x[1] for x in d) / 1e6:12.2f}")
