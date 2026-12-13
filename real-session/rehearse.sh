#!/usr/bin/env bash
# Dress rehearsal before enable.sh: start a headless GNOME Shell the way the
# real session will, with only the variables the drop-in sets, the session's
# own mode and its enabled extensions (copied; the real ones are not touched).
#
#   real-session/rehearse.sh LIBDIR [SLICE_MS] [SECONDS]
# Exit 0 only if the shell starts, loads LIBDIR's libgjs and is still alive at the end.
set -u
LIB="$(cd "$1" && pwd)"; MS="${2:-3}"; SECS="${3:-45}"
MODE=$(pgrep -u "$USER" -x gnome-shell -a | grep -o 'mode=[a-z]*' | head -1 | cut -d= -f2)
EXT=$(gsettings get org.gnome.shell enabled-extensions)
T=$(mktemp -d /tmp/gfg-reh.XXXX); mkdir -p "$T/rt" "$T/config" "$T/data/gnome-shell"; chmod 700 "$T/rt"
cp -r "$HOME/.local/share/gnome-shell/extensions" "$T/data/gnome-shell/" 2>/dev/null
LOG="$T/shell.log"
cat > "$T/inner.sh" <<IN
gsettings set org.gnome.shell enabled-extensions "$EXT"
env LD_LIBRARY_PATH=$LIB GJS_GC_SLICE_MS=$MS JS_GC_PROFILE=0 ${REHEARSE_ENV:-} gnome-shell --mode=${MODE:-user} --headless --wayland --no-x11 --virtual-monitor 1280x800 --wayland-display=wayland-reh > "$LOG" 2>&1 &
SH=\$!
sleep $SECS
if kill -0 \$SH 2>/dev/null; then echo alive > "$T/alive"; grep -m1 libgjs /proc/\$SH/maps | awk '{print \$6}' > "$T/lib"; fi
kill \$SH 2>/dev/null; wait \$SH 2>/dev/null
IN
env -u WAYLAND_DISPLAY -u DISPLAY -u DBUS_SESSION_BUS_ADDRESS HOME="$T" XDG_CONFIG_HOME="$T/config" XDG_DATA_HOME="$T/data" \
  XDG_CACHE_HOME="$T/cache" XDG_RUNTIME_DIR="$T/rt" GSETTINGS_BACKEND=dconf dbus-run-session -- bash "$T/inner.sh" > "$T/session.log" 2>&1
ok=0
echo "mode: ${MODE:-user}, extensions: $(echo "$EXT" | tr ',' '\n' | wc -l)"
[ -e "$T/alive" ] && echo "shell alive after $SECS s" || { echo "FAIL: shell died"; ok=1; }
echo "libgjs loaded: $(cat "$T/lib" 2>/dev/null)"; [ "$(cat "$T/lib" 2>/dev/null)" = "$LIB/libgjs.so.0.0.0" ] || { echo "FAIL: wrong libgjs"; ok=1; }
grep -q "GNOME Shell started" "$LOG" && echo "shell reported started" || { echo "FAIL: shell never reported started"; ok=1; }
echo "sliced hammer slices: $(grep -c 'MajorGC.*MEM_PRESSURE' "$LOG")"
grep -m3 "JS ERROR\|Typelib\|symbol lookup\|Segmentation" "$LOG" | cut -c1-200
cp "$LOG" "$(dirname "$0")/../out/rehearse-last.log" 2>/dev/null; rm -rf "$T" 2>/dev/null
exit $ok
