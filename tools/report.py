#!/usr/bin/env python3
"""Pause and memory table for bench runs: report.py out/run-a out/run-b ...

Per run, steady state only (shutdown collections left out):
  longest   longest single major GC slice: the time the main loop is held in one go
  >frame    slices longer than one frame at 60 Hz (16.7 ms)
  full GCs  full collections completed
  gc ms/s   main-loop time spent in major GC per second of run
  rss end   resident memory, mean of the last 30 s (MB)
  rss max   highest resident memory seen (MB)
  growth    rss end minus the mean of the first 10 s (MB)
"""
import os, sys

FRAME = 1000 / 60
print(f"{'run':18s} {'longest':>8s} {'>frame':>6s} {'full GCs':>8s} {'gc ms/s':>8s} {'rss end':>8s} {'rss max':>8s} {'growth':>7s}")
for d in sys.argv[1:]:
    sl = []; full = 0
    for l in open(os.path.join(d, "shell.log"), errors="replace"):
        if not l.startswith("MajorGC:") or "Timestamp" in l or "TOTALS" in l:
            continue
        f = l.split()
        if f[4] in ("COMPONENT_UTILS", "DESTROY_RUNTIME") or float(f[3]) < 15:
            continue
        nums = [int(t) for t in f[8:] if t.isdigit()]
        sl.append((float(f[3]), nums[-9]))
        if f[7] == "0":
            full += 1
    rss = [float(l.split()[1]) / 1024 for l in open(os.path.join(d, "rss.log")) if l.strip()]
    if not rss:
        print(f"{os.path.basename(d):18s} no memory samples"); continue
    end = sum(rss[-30:]) / len(rss[-30:]); first = sum(rss[:10]) / len(rss[:10])
    span = len(rss)        # one memory sample per second of measured run
    print(f"{os.path.basename(d):18s} {max((p for _, p in sl), default=0):5d} ms {sum(1 for _, p in sl if p > FRAME):6d} {full:8d} "
          f"{sum(p for _, p in sl) / max(span, 1):8.1f} {end:8.0f} {max(rss):8.0f} {end - first:+7.0f}")
