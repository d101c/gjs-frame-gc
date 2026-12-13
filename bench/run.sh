#!/usr/bin/env bash
# One run of a headless GNOME Shell with a chosen libgjs, isolated from the
# real session (private HOME, XDG dirs and D-Bus session).
#
#   bench/run.sh NAME [SECONDS]
# Environment:
#   GJS_LIB=dir        directory holding libgjs.so.0 (default: system libgjs)
#   CHURN_BALLAST_MB   live JS ballast (default 0)   CHURN_RATE  widgets/s (default 50)
#   SYSPROF=1          also record a Sysprof capture of the shell (capture.syscap)
#   GJSPROF=1          start the shell with GJS's own profiler (gjs.syscap; samples at 1 kHz)
#   EXTRA_ENV="A=1 B=2"  extra variables for the shell
# Output in out/NAME/: shell.log (JS_GC_PROFILE lines), probe.json, probe.txt,
# rss.log (wall clock, resident kB, once per second)
set -u
B="$(cd "$(dirname "$0")" && pwd)"; R="$(dirname "$B")"
NAME="$1"; SECS="${2:-60}"; OUT="$R/out/$NAME"
T=$(mktemp -d /tmp/gfg.XXXX); RT="$T/rt"; mkdir -p "$RT" "$T/config" "$T/data/gnome-shell/extensions" "$OUT"; chmod 700 "$RT"
cp -r "$B/churn@test" "$T/data/gnome-shell/extensions/"
LIB=""; [ -n "${GJS_LIB:-}" ] && LIB="LD_LIBRARY_PATH=$GJS_LIB GI_TYPELIB_PATH=/usr/lib/x86_64-linux-gnu/gjs/girepository-1.0"
cat > "$T/inner.sh" <<IN
gsettings set org.gnome.shell enabled-extensions "['churn@test']"
gsettings set org.gnome.shell disable-user-extensions false
date +%s.%N > "$OUT/shell-start"
env $LIB JS_GC_PROFILE=0 ${GJSPROF:+GJS_TRACE_FD=9} ${EXTRA_ENV:-} gnome-shell --headless --wayland --no-x11 --virtual-monitor 1280x800 --wayland-display=wayland-gfg > "$OUT/shell.log" 2>&1 ${GJSPROF:+9>"$OUT/gjs.syscap"} &
SH=\$!
# The shell sometimes takes a minute to load extensions: measure only once the
# workload runs, then let start-up settle.
for _ in \$(seq 240); do grep -q 'churn\] ballast' "$OUT/shell.log" && break; sleep 0.5; done
sleep 15
( while kill -0 \$SH 2>/dev/null; do echo "\$(date +%s.%N) \$(awk '{print \$2*4}' /proc/\$SH/statm)"; sleep 1; done > "$OUT/rss.log" ) &
[ -n "${SYSPROF:-}" ] && { /usr/bin/python3 "$R/tools/shell-trace.py" "$OUT/capture.syscap" "$((SECS - 4))" > "$OUT/sysprof.log" 2>&1 & SP=\$!; sleep 1; }
grep -m1 libgjs /proc/\$SH/maps | awk '{print "libgjs:", \$6}' > "$OUT/probe.txt"
awk '/VmRSS/{print "rss_kb_start:", \$2}' /proc/\$SH/status >> "$OUT/probe.txt"
/usr/bin/python3 "$R/tools/stall-probe.py" "$SECS" --json "$OUT/probe.json" >> "$OUT/probe.txt" 2>&1
awk '/VmRSS/{print "rss_kb_end:", \$2}' /proc/\$SH/status >> "$OUT/probe.txt"
[ -n "${SYSPROF:-}" ] && wait \$SP 2>/dev/null
kill \$SH; wait \$SH 2>/dev/null
IN
env -u WAYLAND_DISPLAY -u DISPLAY -u DBUS_SESSION_BUS_ADDRESS -u LD_LIBRARY_PATH -u GJS_GC_SLICE_MS -u JS_GC_PROFILE \
  HOME="$T" XDG_CONFIG_HOME="$T/config" XDG_DATA_HOME="$T/data" XDG_CACHE_HOME="$T/cache" XDG_RUNTIME_DIR="$RT" \
  GSETTINGS_BACKEND=dconf CHURN_BALLAST_MB="${CHURN_BALLAST_MB:-0}" CHURN_RATE="${CHURN_RATE:-50}" CHURN_STARVE="${CHURN_STARVE:-0}" CHURN_BUSY_MS="${CHURN_BUSY_MS:-0}" CHURN_GOBJECTS="${CHURN_GOBJECTS:-0}" CHURN_ANIMATE="${CHURN_ANIMATE:-0}" \
  dbus-run-session -- bash "$T/inner.sh" > "$OUT/session.log" 2>&1
rm -rf "$T" 2>/dev/null
cat "$OUT/probe.txt"
