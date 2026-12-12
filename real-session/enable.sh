#!/usr/bin/env bash
# Make the real GNOME session load the patched libgjs 1.90.0 with sliced
# collections, from the next login. No root: a per-user systemd drop-in.
#
#   real-session/enable.sh [SLICE_MS]     default 3; 0 = patched library, original behaviour
#   real-session/disable.sh               back to the system libgjs
#
# If the session does not come up: Ctrl+Alt+F3, log in, run disable.sh (or
# delete the drop-in directory printed below), then log in again.
set -eu
R="$(cd "$(dirname "$0")/.." && pwd)"
MS="${1:-3}"
LIB="$HOME/.local/lib/gjs-frame-gc"
UNIT="org.gnome.Shell@$(pgrep -u "$USER" -x gnome-shell -a | grep -o 'mode=[a-z]*' | head -1 | cut -d= -f2).service"
D="$HOME/.config/systemd/user/$UNIT.d"
mkdir -p "$LIB" "$D"
cp "$R/build-slice/libgjs.so.0.0.0" "$LIB/"
ln -sf libgjs.so.0.0.0 "$LIB/libgjs.so.0"
cat > "$D/50-gjs-frame-gc.conf" <<CONF
[Service]
Environment=LD_LIBRARY_PATH=$LIB
Environment=GJS_GC_SLICE_MS=$MS
CONF
systemctl --user daemon-reload
echo "Drop-in written: $D/50-gjs-frame-gc.conf (takes effect at next login)"
