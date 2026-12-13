#!/usr/bin/env python3
"""Why frames are late in the running session.

  real-session/deep-check.py [SECONDS] [--no-anim]     default 180; use the desktop meanwhile

Like frame-check.py, plus, for every frame gap:
  - what the shell's main thread did meanwhile, from /proc/PID/task/PID/schedstat
    sampled every 4 ms: on a CPU, waiting for a CPU, or asleep;
  - the longest Mutter marks inside the gap (input event, layout, paint, swap);
  - the GC slices from the journal;
  - whether the animated client itself skipped a frame.
Read-only. Writes out/real-frames/<stamp>.{syscap,sched,client}.
"""
import json, os, subprocess, sys, threading, time
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, "tools"))
from syscap import marks

args = [a for a in sys.argv[1:] if not a.startswith("--")]
secs = args[0] if args else "180"
out = os.path.join(R, "out", "real-frames"); os.makedirs(out, exist_ok=True)
base = os.path.join(out, time.strftime("%Y%m%d-%H%M%S"))
cap = base + ".syscap"
env = {k: v for k, v in os.environ.items() if k not in ("LD_LIBRARY_PATH", "GJS_GC_SLICE_MS", "JS_GC_PROFILE")}
pid = subprocess.run(["pgrep", "-u", str(os.getuid()), "-x", "gnome-shell"], capture_output=True, text=True).stdout.split()[0]

ANIM = """
import gi, math, sys
gi.require_version('Gtk', '4.0')
from gi.repository import Gtk
log = open(sys.argv[1], 'w', buffering=1)
def draw(a, cr, w, h, st=[0]):
    st[0] += 0.05
    cr.set_source_rgb(0.16, 0.47, 0.84); cr.arc(w / 2 + math.cos(st[0]) * w / 3, h / 2 + math.sin(st[0]) * h / 3, 12, 0, 6.3); cr.fill()
def tick(a, clock):
    log.write('%d\\n' % clock.get_frame_time()); a.queue_draw(); return True
def on(app):
    w = Gtk.ApplicationWindow(application=app, title='gjs-frame-gc: frame check', default_width=240, default_height=240)
    a = Gtk.DrawingArea(); a.set_draw_func(draw); a.add_tick_callback(tick); w.set_child(a); w.present()
app = Gtk.Application(application_id='test.gjsframegc.anim'); app.connect('activate', on); app.run()
"""
anim = None
if "--no-anim" not in sys.argv:
    anim = subprocess.Popen(["/usr/bin/python3", "-c", ANIM, base + ".client"], env=env)
    time.sleep(2)

stop = False
samples = []   # (monotonic ns, run ns, wait ns, state, majflt)
def sampler():
    p = f"/proc/{pid}/task/{pid}/"
    while not stop:
        try:
            s = open(p + "schedstat").read().split()
            st = open(p + "stat").read().rsplit(")", 1)[1].split()
            samples.append((time.clock_gettime_ns(time.CLOCK_MONOTONIC), int(s[0]), int(s[1]), st[0], int(st[9])))
        except OSError:
            pass
        time.sleep(0.004)
th = threading.Thread(target=sampler, daemon=True); th.start()
try:
    subprocess.run(["/usr/bin/python3", os.path.join(R, "tools", "shell-trace.py"), cap, secs], env=env, check=True)
finally:
    stop = True; th.join()
    if anim:
        anim.terminate()
with open(base + ".sched", "w") as f:
    for s in samples:
        f.write("%d %d %d %s %d\n" % s)
print(base)
subprocess.run(["/usr/bin/python3", os.path.join(R, "tools", "why-late.py"), base, secs])
