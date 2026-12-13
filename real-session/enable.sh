#!/usr/bin/env bash
# Make the real GNOME session load the patched libgjs 1.90.0 (build-real,
# built with the system's own paths) with sliced
# collections, from the next login. No root: a per-user systemd drop-in.
#
#   real-session/enable.sh [SLICE_MS] [profile|jsprofile]
#       default 3; 0 = patched library, original behaviour;
#       profile   = log every GC slice to the journal (verbose)
#       jsprofile = profile, plus GJS's JavaScript profiler for the whole session:
#                   ~/gjs-<pid>.syscap, about 2.5 MB a minute, read with tools/jsprof.py.
#                   For one short session; run enable.sh again without it afterwards.
#   real-session/disable.sh               back to the system libgjs
#
# The script first rehearses the start in a headless shell and stops if that
# fails. If the real shell fails anyway, the drop-in removes itself, so logging
# in a second time gets the stock session back. Manual way out: Ctrl+Alt+F3,
# log in, run disable.sh, log in again.
set -eu
R="$(cd "$(dirname "$0")/.." && pwd)"
MS="${1:-3}"
PROFILE=""; REHEARSE_ENV=""
[ "${2:-}" = profile ] && PROFILE="Environment=JS_GC_PROFILE=0"
[ "${2:-}" = jsprofile ] && { PROFILE="Environment=JS_GC_PROFILE=0 GJS_ENABLE_PROFILER=1"; REHEARSE_ENV="GJS_ENABLE_PROFILER=1"; }
export REHEARSE_ENV
LIB="$HOME/.local/lib/gjs-frame-gc"
UNIT="org.gnome.Shell@$(pgrep -u "$USER" -x gnome-shell -a | grep -o 'mode=[a-z]*' | head -1 | cut -d= -f2).service"
D="$HOME/.config/systemd/user/$UNIT.d"
mkdir -p "$LIB" "$D"
# Never touch the session before a headless shell has started with exactly
# this library, this mode and these extensions.
ln -sf libgjs.so.0.0.0 "$R/build-real/libgjs.so.0"
"$R/real-session/rehearse.sh" "$R/build-real" "$MS" 45 || { echo "Rehearsal failed: nothing was changed."; exit 1; }
# Never write over the installed library: a running shell may have it mapped,
# and truncating a mapped library crashes that shell. Copy beside it, then
# rename, which leaves the old file to whoever still has it open.
cp "$R/build-real/libgjs.so.0.0.0" "$LIB/.libgjs.so.0.0.0.new"
mv -f "$LIB/.libgjs.so.0.0.0.new" "$LIB/libgjs.so.0.0.0"
ln -sf libgjs.so.0.0.0 "$LIB/libgjs.so.0"
cat > "$D/50-gjs-frame-gc.conf" <<CONF
[Service]
Environment=LD_LIBRARY_PATH=$LIB
Environment=GJS_GC_SLICE_MS=$MS
$PROFILE
# Safety net: if the shell ever exits with a failure, remove this file so
# that the next login uses the system libgjs again.
ExecStopPost=/bin/sh -c '[ "\$\$SERVICE_RESULT" = success ] || rm -f "$D/50-gjs-frame-gc.conf"'
CONF
systemctl --user daemon-reload
echo "Drop-in written: $D/50-gjs-frame-gc.conf (takes effect at next login)"
