#!/usr/bin/env bash
# Headless clone of the running session (same mode, extensions and their
# settings, same patched libgjs) with GJS's JavaScript profiler, to name the
# JS that stalls the main loop. The real session is not touched.
#
#   real-session/clone.sh NAME [SETTLE_S] [PROFILE_S] [DRIVER]
# DRIVER: a command run inside the clone's D-Bus session during the profile.
set -u
R="$(cd "$(dirname "$0")/.." && pwd)"; NAME="$1"; SETTLE="${2:-60}"; SECS="${3:-60}"; DRIVER="${4:-true}"
OUT="$R/out/$NAME"; rm -rf "$OUT"; mkdir -p "$OUT"
MODE=$(pgrep -u "$USER" -x gnome-shell -a | grep -o 'mode=[a-z]*' | head -1 | cut -d= -f2)
T=$(mktemp -d /tmp/gfg-clone.XXXX); mkdir -p "$T/rt" "$T/config" "$T/data/gnome-shell"; chmod 700 "$T/rt"
cp -r "$HOME/.local/share/gnome-shell/extensions" "$T/data/gnome-shell/" 2>/dev/null
dconf dump / > "$T/dconf.ini"
cat > "$T/inner.sh" <<IN
dconf load / < "$T/dconf.ini"
${CLONE_EXT:+gsettings set org.gnome.shell enabled-extensions "$CLONE_EXT"}
env ${CLONE_SHIM:+LD_PRELOAD=$R/tools/profshim/profshim.so} GJS_ENABLE_PROFILER=1 LD_LIBRARY_PATH=$HOME/.local/lib/gjs-frame-gc GJS_GC_SLICE_MS=3 JS_GC_PROFILE=0 \
  gnome-shell --mode=${MODE:-user} --headless --wayland --no-x11 --virtual-monitor 1920x1080 --wayland-display=wayland-clone > "$OUT/shell.log" 2>&1 &
SH=\$!
sleep $SETTLE
date +%s.%N > "$OUT/t0"
( $DRIVER ) > "$OUT/driver.log" 2>&1 &
sleep $SECS
${CLONE_SHIM:+kill -USR2 \$SH; sleep 3}
kill \$SH 2>/dev/null; wait \$SH 2>/dev/null
IN
env -u WAYLAND_DISPLAY -u DISPLAY -u DBUS_SESSION_BUS_ADDRESS HOME="$T" XDG_CONFIG_HOME="$T/config" XDG_DATA_HOME="$T/data" \
  XDG_CACHE_HOME="$T/cache" XDG_RUNTIME_DIR="$T/rt" GSETTINGS_BACKEND=dconf dbus-run-session -- bash "$T/inner.sh" > "$OUT/session.log" 2>&1
cp "$T"/gjs-*.syscap "$OUT/gjs.syscap" 2>/dev/null; rm -rf "$T"; ls -la "$OUT"; grep -c "MajorGC" "$OUT/shell.log"; grep "profshim\|JS ERROR" "$OUT/shell.log" | cut -c1-160 | head
