#!/usr/bin/env python3
"""Drive the VM's desktop like a user, through QEMU's QMP socket.

  activity.py SECONDS

One round, about 20 s: open the overview, launch a terminal by name, type in
it, open the overview again, launch Files, switch windows, close both. Windows
opening and closing, the overview and the app grid are where the shell creates
and drops most of its actors.
"""
import json, socket, sys, time
s = socket.socket(socket.AF_UNIX); s.connect("/data/vm-test/gjs-gc/run/qmp.sock"); f = s.makefile("rw")
def cmd(c, **a):
    f.write(json.dumps({"execute": c, "arguments": a}) + "\n"); f.flush()
    while True:
        r = json.loads(f.readline())
        if "return" in r or "error" in r: return r
json.loads(f.readline()); cmd("qmp_capabilities")
def key(combo, pause=0.15):
    cmd("send-key", keys=[{"type": "qcode", "data": k} for k in combo.split("+")]); time.sleep(pause)
def text(t):
    for ch in t: key({" ": "spc"}.get(ch, ch), 0.08)
end = time.time() + float(sys.argv[1]); rounds = 0
while time.time() < end:
    key("esc", 0.4); key("esc", 0.6)        # leave the overview if a round ended inside it
    key("meta_l", 1.5); text("terminal"); time.sleep(1.6); key("ret", 3.0)
    text("ls"); key("ret", 1.0)
    key("meta_l", 1.5); text("files"); time.sleep(1.6); key("ret", 3.0)
    key("alt+tab", 1.0); key("alt+tab", 1.0)
    key("meta_l+a", 2.0); key("esc", 0.5); key("esc", 1.0)
    key("alt+f4", 1.5); key("alt+f4", 1.5)
    rounds += 1
print(f"{rounds} rounds")
