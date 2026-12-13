#!/usr/bin/env python3
"""Ask the running gnome-shell for its own Sysprof trace (Mutter frame marks, GJS marks).

  shell-trace.py OUT.syscap SECONDS

Uses org.gnome.Sysprof3.Profiler on org.gnome.Shell, the interface `sysprof-cli
--gnome-shell` uses. The shell writes the capture itself; nothing else is touched.
"""
import os, sys, time
from gi.repository import Gio, GLib

out, secs = sys.argv[1], float(sys.argv[2])
bus = Gio.bus_get_sync(Gio.BusType.SESSION)
fd = os.open(out, os.O_RDWR | os.O_CREAT | os.O_TRUNC, 0o644)
fds = Gio.UnixFDList.new(); idx = fds.append(fd)
call = lambda m, p, l=None: bus.call_with_unix_fd_list_sync(
    "org.gnome.Shell", "/org/gnome/Sysprof3/Profiler", "org.gnome.Sysprof3.Profiler", m, p, None,
    Gio.DBusCallFlags.NONE, 10000, l, None)
call("Start", GLib.Variant("(a{sv}h)", ({}, idx)), fds)
try:
    time.sleep(secs)
finally:
    call("Stop", None)
time.sleep(2)          # the shell flushes its buffers from an idle callback after Stop
print(out, os.path.getsize(out), "bytes")
