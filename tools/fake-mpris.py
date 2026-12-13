#!/usr/bin/env python3
"""A fake MPRIS player that toggles Playing/Paused every PERIOD s (default 6), to exercise the shell's media handling."""
import sys
from gi.repository import Gio, GLib
period = int(sys.argv[1]) if len(sys.argv) > 1 else 6
XML = """<node><interface name='org.mpris.MediaPlayer2'><property name='Identity' type='s' access='read'/><property name='DesktopEntry' type='s' access='read'/><property name='CanRaise' type='b' access='read'/><method name='Raise'/></interface>
<interface name='org.mpris.MediaPlayer2.Player'><property name='PlaybackStatus' type='s' access='read'/><property name='Metadata' type='a{sv}' access='read'/><property name='CanPlay' type='b' access='read'/><property name='CanPause' type='b' access='read'/><property name='CanGoNext' type='b' access='read'/><property name='CanGoPrevious' type='b' access='read'/><method name='PlayPause'/><method name='Next'/><method name='Previous'/></interface></node>"""
state = ["Paused"]
def get(conn, sender, path, iface, prop):
    return {"Identity": GLib.Variant("s", "Fake"), "DesktopEntry": GLib.Variant("s", "fake"), "CanRaise": GLib.Variant("b", False),
            "PlaybackStatus": GLib.Variant("s", state[0]), "CanPlay": GLib.Variant("b", True), "CanPause": GLib.Variant("b", True),
            "CanGoNext": GLib.Variant("b", True), "CanGoPrevious": GLib.Variant("b", True),
            "Metadata": GLib.Variant("a{sv}", {"xesam:title": GLib.Variant("s", "Song"), "xesam:artist": GLib.Variant("as", ["Artist"])})}[prop]
def on_bus(conn, name):
    for i in Gio.DBusNodeInfo.new_for_xml(XML).interfaces:
        conn.register_object("/org/mpris/MediaPlayer2", i, lambda *a: a[-1].return_value(None), get, None)
    def flip():
        state[0] = "Playing" if state[0] == "Paused" else "Paused"
        conn.emit_signal(None, "/org/mpris/MediaPlayer2", "org.freedesktop.DBus.Properties", "PropertiesChanged",
                         GLib.Variant("(sa{sv}as)", ("org.mpris.MediaPlayer2.Player", {"PlaybackStatus": GLib.Variant("s", state[0])}, [])))
        print(GLib.get_monotonic_time(), state[0], flush=True)
        return True
    GLib.timeout_add_seconds(period, flip)
Gio.bus_own_name(Gio.BusType.SESSION, "org.mpris.MediaPlayer2.fake", 0, on_bus, None, None)
GLib.MainLoop().run()
