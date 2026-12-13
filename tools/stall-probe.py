#!/usr/bin/env python3
"""Main-loop stall probe for a running GNOME Shell.

Calls org.gnome.Mutter.IdleMonitor.GetIdletime every PERIOD ms. The method is
answered in C on the compositor's main loop, without running JavaScript, so
the round-trip time is how long the main loop took to come back to its
sources. Read-only: it changes nothing in the session.

  stall-probe.py [SECONDS] [--period MS] [--threshold MS] [--json FILE]
"""
import argparse, json, sys, time
from gi.repository import Gio, GLib

ap = argparse.ArgumentParser()
ap.add_argument("seconds", nargs="?", type=float, default=60)
ap.add_argument("--period", type=float, default=4)
ap.add_argument("--threshold", type=float, default=8.0)
ap.add_argument("--json")
a = ap.parse_args()

bus = Gio.bus_get_sync(Gio.BusType.SESSION)
def call():
    bus.call_sync("org.gnome.Mutter.IdleMonitor", "/org/gnome/Mutter/IdleMonitor/Core",
                  "org.gnome.Mutter.IdleMonitor", "GetIdletime", None,
                  GLib.VariantType("(t)"), Gio.DBusCallFlags.NO_AUTO_START, 2000, None)
call()
t0 = time.monotonic(); wall0 = time.time()
lat, stalls = [], []
while (now := time.monotonic()) - t0 < a.seconds:
    call()
    d = (time.monotonic() - now) * 1e3
    lat.append(d)
    if d >= a.threshold:
        stalls.append((round(now - t0, 3), round(d, 1)))
    time.sleep(a.period / 1e3)
lat.sort()
q = lambda p: round(lat[min(len(lat) - 1, int(len(lat) * p))], 2)
res = {"start_wall": wall0, "seconds": a.seconds, "samples": len(lat), "p50_ms": q(.5), "p99_ms": q(.99),
       "max_ms": q(1), "threshold_ms": a.threshold, "stalls": stalls}
if a.json: json.dump(res, open(a.json, "w"))
print(f"{len(lat)} samples, p50 {res['p50_ms']} ms, p99 {res['p99_ms']} ms, max {res['max_ms']} ms")
print(f"{len(stalls)} stalls >= {a.threshold} ms:")
for t, d in stalls: print(f"  t={t:8.3f}s  {d:6.1f} ms")
