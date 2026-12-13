#!/usr/bin/env python3
"""Frame pacing of the running session, with late frames matched to GC slices.

  real-session/frame-check.py [SECONDS]     default 90; use the desktop meanwhile

Opens a small window that animates on every frame (so the compositor paints at
the monitor's rate), asks the shell for its Sysprof trace during that time
(tools/shell-trace.py), then lists the frames that came late and says whether a
garbage collection slice was running at that moment. The GC slices come from
the journal, so they are known only if the shell runs with JS_GC_PROFILE
(real-session/enable.sh N profile). Read-only: nothing in the session changes.
"""
import json, os, subprocess, sys, time
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, "tools"))
from syscap import marks

secs = sys.argv[1] if len(sys.argv) > 1 else "90"
out = os.path.join(R, "out", "real-frames"); os.makedirs(out, exist_ok=True)
cap = os.path.join(out, time.strftime("%Y%m%d-%H%M%S.syscap"))
env = {k: v for k, v in os.environ.items() if k not in ("LD_LIBRARY_PATH", "GJS_GC_SLICE_MS", "JS_GC_PROFILE")}

ANIM = """
import gi, math
gi.require_version('Gtk', '4.0')
from gi.repository import Gtk
def draw(a, cr, w, h, st=[0]):
    st[0] += 0.05
    cr.set_source_rgb(0.16, 0.47, 0.84); cr.arc(w / 2 + math.cos(st[0]) * w / 3, h / 2 + math.sin(st[0]) * h / 3, 12, 0, 6.3); cr.fill()
def on(app):
    w = Gtk.ApplicationWindow(application=app, title='gjs-frame-gc: frame check', default_width=240, default_height=240)
    a = Gtk.DrawingArea(); a.set_draw_func(draw); a.add_tick_callback(lambda *_: (a.queue_draw(), True)[1]); w.set_child(a); w.present()
app = Gtk.Application(application_id='test.gjsframegc.anim'); app.connect('activate', on); app.run()
"""
anim = subprocess.Popen(["/usr/bin/python3", "-c", ANIM], env=env)
time.sleep(2)
t_from = time.clock_gettime(time.CLOCK_MONOTONIC)
try:
    subprocess.run(["/usr/bin/python3", os.path.join(R, "tools", "shell-trace.py"), cap, secs], env=env, check=True)
finally:
    anim.terminate()

# GC slices of the shell during the capture: (end time s, duration ms, reason, states)
gc = []
j = subprocess.run(["journalctl", "--user", "-u", "org.gnome.Shell@*.service", "--since", f"-{int(float(secs)) + 15}s",
                    "--no-pager", "-o", "json"], capture_output=True, text=True).stdout
for line in j.splitlines():
    e = json.loads(line); m = e.get("MESSAGE")
    if not isinstance(m, str) or not m.startswith("MajorGC:") or "Timestamp" in m or "TOTALS" in m:
        continue
    f = m.split(); nums = [int(t) for t in f[8:] if t.isdigit()]
    if len(nums) >= 14:
        gc.append((int(e["__MONOTONIC_TIMESTAMP"]) / 1e6, nums[-9], f[4], f"{f[5]}->{f[7]}"))

d = sorted(t / 1e9 for t, dur, pid, g, n, m in marks(cap) if n.startswith("Clutter::FrameClock::dispatch"))
iv = [(b, (b - a) * 1000) for a, b in zip(d, d[1:])]
if not iv:
    sys.exit("no frames in the capture")
per = sorted(x for _, x in iv)[len(iv) // 2]
# A late frame: the compositor was painting every frame (previous interval normal) and this one took 1.5 periods or more.
late = [(t, x) for (t, x), (_, prev) in zip(iv[1:], iv) if x >= 1.5 * per and prev < 1.25 * per and x < 500]
steady = sum(1 for _, x in iv if x < 1.25 * per)
print(f"{cap}\n{len(d)} frames, period {per:.2f} ms, {steady} at full rate, {len(late)} late; {len(gc)} GC slices logged"
      + ("" if gc else " (no JS_GC_PROFILE in the journal: late frames cannot be attributed)"))
ngc = 0
for t, x in late:
    hit = [g for g in gc if t - x / 1000 - 0.005 <= g[0] <= t + 0.010 and g[1] >= 2]
    ngc += bool(hit)
    print(f"  +{t - d[0]:7.2f} s  {x:6.1f} ms  " + (", ".join(f"GC slice {g[1]} ms ({g[2]} {g[3]})" for g in hit) or "no GC slice of 2 ms or more"))
print(f"late frames with a GC slice: {ngc} of {len(late)}; longest GC slice in the window: {max((g[1] for g in gc), default=0)} ms")
