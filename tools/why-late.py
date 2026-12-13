#!/usr/bin/env python3
"""why-late.py BASE [SECONDS] [MS]: classify the frame gaps of a deep-check run.

BASE.syscap (shell trace), BASE.sched (main thread schedstat samples),
BASE.client (frame times of the animated client, optional). GC slices come
from the journal, so run it soon after the capture.
"""
import bisect, collections, json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from syscap import marks

base = sys.argv[1]
secs = float(sys.argv[2]) if len(sys.argv) > 2 else 180
thr = float(sys.argv[3]) if len(sys.argv) > 3 else 30

m = sorted(x for x in marks(base + ".syscap") if x[3] == "Compositor")
fr = [x for x in m if x[4] == "Clutter::FrameClock::dispatch()"]
mt = [x[0] for x in m]
sched = [l.split() for l in open(base + ".sched")]
st = [int(s[0]) for s in sched]
client = []
if os.path.exists(base + ".client"):
    client = [int(l) * 1000 for l in open(base + ".client") if l.strip()]

gc = []
since = (fr[0][0] / 1e9, fr[-1][0] / 1e9)
j = subprocess.run(["journalctl", "--user", "-u", "org.gnome.Shell@*.service", "--since", f"-{int(secs) + 900}s",
                    "--no-pager", "-o", "json"], capture_output=True, text=True).stdout
for line in j.splitlines():
    e = json.loads(line); msg = e.get("MESSAGE")
    if not isinstance(msg, str) or not msg.startswith("MajorGC:") or "Timestamp" in msg or "TOTALS" in msg:
        continue
    f = msg.split(); nums = [int(t) for t in f[8:] if t.isdigit()]
    if len(nums) >= 14:
        gc.append((int(e["__MONOTONIC_TIMESTAMP"]) * 1000, nums[-9], f[4]))


def sched_between(a, b):
    i, k = max(bisect.bisect_right(st, a) - 1, 0), min(bisect.bisect_left(st, b), len(st) - 1)
    if k <= i:
        return None
    span = (st[k] - st[i]) / 1e6
    run = (int(sched[k][1]) - int(sched[i][1])) / 1e6
    wait = (int(sched[k][2]) - int(sched[i][2])) / 1e6
    flt = int(sched[k][4]) - int(sched[i][4])
    states = collections.Counter(s[3] for s in sched[i:k + 1])
    return span, run, wait, max(span - run - wait, 0), flt, states


SKIP = {"Clutter::FrameListener::frame()", "Clutter::FrameClock::dispatch()", "Meta::BackendSource::dispatch()",
        "Clutter::Stage::process_event()", "Clutter::Stage::emit_event()", "Clutter::Stage::process_queued_events()",
        "Clutter::FrameListener::before_frame()"}
iv = [(a, b, (b[0] - a[0]) / 1e6) for a, b in zip(fr, fr[1:])]
per = sorted(x for *_, x in iv)[len(iv) // 2]
n = len(iv)
print(f"{len(fr)} frames over {(fr[-1][0] - fr[0][0]) / 1e9:.0f} s, period {per:.2f} ms; gaps >=25 ms: {sum(1 for *_, x in iv if x >= 25)}, "
      f">={thr:.0f}: {sum(1 for *_, x in iv if x >= thr)}, >=60: {sum(1 for *_, x in iv if x >= 60)}, longest {max(x for *_, x in iv):.0f} ms")
cls = collections.Counter(); lost = collections.Counter()
rows = []
for a, b, x in iv:
    if x < thr or x > 1000:
        continue
    lo, hi = a[0], b[0] + b[1]          # from the start of the previous frame to the end of the late one
    inside = [y for y in m[bisect.bisect_left(mt, lo - 2_000_000):bisect.bisect_right(mt, hi)] if y[1] >= 5e6 and y[4] not in SKIP]
    inside.sort(key=lambda y: -y[1])
    sc = sched_between(a[0], b[0])
    g = [s for s in gc if lo - 5e6 <= s[0] <= hi + 5e6 and s[1] >= 2]
    cl = 0; ncl = 1
    if client:
        i = bisect.bisect_left(client, lo - 20e6); k = bisect.bisect_right(client, hi + 20e6)
        ncl = k - i
        cl = max(((q - p) / 1e6 for p, q in zip(client[i:k], client[i + 1:k])), default=0)
    ev = [y for y in inside if y[4] in ("Meta::Display::handle_event()", "Clutter::Stage::process_queued_events#e")]
    paint = [y for y in inside if y[4].startswith(("Meta::StageImpl::redraw", "Meta::StageImpl::swap", "Clutter::Stage::paint", "Cogl::", "Meta::OnscreenNative"))]
    later = [y for y in inside if y[4] == "Meta::Later::invoke()"]
    layout = [y for y in inside if "layout" in y[4] or "pick" in y[4]]
    wl = [y for y in inside if y[4].startswith("Meta::Wayland")]
    gcms = sum(s[1] for s in g)
    if sc is None:
        c = "no sched data"
    else:
        span, run, wait, sleep, flt, states = sc
        if client and ncl < 2:
            c = "test window not animating (hidden): not a stall"
        elif gcms >= 0.4 * (x - per) and run < gcms + 0.5 * (x - per):
            c = "GC"
        elif ev and ev[0][1] >= 0.4e6 * (x - per):
            c = "input handler: " + ev[0][5]
        elif later and later[0][1] >= 0.4e6 * (x - per):
            c = "JS before redraw (later)"
        elif paint and paint[0][1] >= 0.4e6 * (x - per):
            c = "paint/swap"
        elif layout and layout[0][1] >= 0.4e6 * (x - per):
            c = "layout/pick"
        elif wl and wl[0][1] >= 0.4e6 * (x - per):
            c = "wayland commit"
        elif run >= 0.5 * (x - per):
            c = "main thread busy, unmarked (JS timers, D-Bus, idle work)"
        elif wait >= 0.4 * (x - per):
            c = "main thread waiting for a CPU"
        elif cl >= 1.5 * per:
            c = "main thread asleep, client skipped a frame"
        else:
            c = "main thread asleep (GPU/KMS/other)"
    cls[c] += 1; lost[c] += x - per
    rows.append((a[0], x, c, sc, inside[:3], g, cl))
t0 = fr[0][0]
for t, x, c, sc, inside, g, cl in rows:
    s = f"cpu {sc[1]:4.0f} wait {sc[2]:3.0f} sleep {sc[3]:3.0f} flt {sc[4]}" if sc else ""
    d = "; ".join(f"{y[4].split('::', 1)[-1][:34]} {y[1] / 1e6:.0f}ms {y[5][:14]}" for y in inside)
    gs = " GC " + "+".join(str(q[1]) for q in g) if g else ""
    print(f"  +{(t - t0) / 1e9:7.2f}s {x:4.0f} ms | {s} | client {cl:3.0f} |{gs} {c} | {d}")
print("\ncause                                                         gaps  ms lost")
for c, k in sorted(cls.items(), key=lambda kv: -lost[kv[0]]):
    print(f"  {c:60s} {k:4d} {lost[c]:7.0f}")
if sched:
    span = (st[-1] - st[0]) / 1e9
    print(f"\nmain thread over the run: on CPU {100 * (int(sched[-1][1]) - int(sched[0][1])) / 1e9 / span:.0f}%, "
          f"waiting for a CPU {100 * (int(sched[-1][2]) - int(sched[0][2])) / 1e9 / span:.1f}%; sampler period median "
          f"{sorted(b - a for a, b in zip(st, st[1:]))[len(st) // 2] / 1e6:.1f} ms")
