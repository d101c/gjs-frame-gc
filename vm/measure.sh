#!/usr/bin/env bash
# One measured desktop session in the VM.
#
#   vm/measure.sh NAME SLICE_MS [SECONDS] [LIBDIR]
#     SLICE_MS 0 = patched library with the original behaviour; n = n ms slices
#     LIBDIR   directory with the libgjs to load (default build-real)
#
# Installs the library and a systemd drop-in (JS_GC_PROFILE on), restarts the
# display manager (autologin), waits for the shell, then for SECONDS runs the
# stall probe inside the VM and the activity driver from the host.
# Output: out/vm-NAME/ with shell.log, probe.json, rss.log, shell-start.
set -u
R="$(cd "$(dirname "$0")/.." && pwd)"; NAME="$1"; MS="$2"; SECS="${3:-300}"; LIBDIR="${4:-$R/build-real}"
OUT="$R/out/vm-$NAME"; mkdir -p "$OUT"; V="$R/vm/ssh.sh"
SCP="scp -q -i /data/vm-test/keys/id_vm -P 2224 -o IdentitiesOnly=yes -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR"
$V 'mkdir -p ~/gfg/lib ~/gfg/tools'
$SCP "$LIBDIR/libgjs.so.0.0.0" tester@127.0.0.1:gfg/lib/.new && $V 'mv -f ~/gfg/lib/.new ~/gfg/lib/libgjs.so.0.0.0; ln -sf libgjs.so.0.0.0 ~/gfg/lib/libgjs.so.0'
$SCP "$R/tools/stall-probe.py" tester@127.0.0.1:gfg/tools/
UNIT=$($V 'cat /proc/$(pgrep -u $USER -x gnome-shell | head -1)/cgroup' | grep -o 'org.gnome.Shell@[a-z]*.service' | head -1)
$V "mkdir -p ~/.config/systemd/user/$UNIT.d && printf '[Service]\nEnvironment=LD_LIBRARY_PATH=/home/tester/gfg/lib\nEnvironment=GJS_GC_SLICE_MS=$MS\nEnvironment=JS_GC_PROFILE=0\n' > ~/.config/systemd/user/$UNIT.d/50-gjs-frame-gc.conf; sudo systemctl restart gdm"
sleep 25
for _ in $(seq 30); do $V 'pgrep -u $USER -x gnome-shell >/dev/null' 2>/dev/null && break; sleep 3; done
sleep 20      # let the session settle
# VM_PRE: a command run in the session before measuring, e.g. to open windows.
[ -n "${VM_PRE:-}" ] && { timeout 90 $V "export WAYLAND_DISPLAY=wayland-0; $VM_PRE" < /dev/null > /dev/null 2>&1; sleep 15; }
$V 'P=$(pgrep -u $USER -x gnome-shell | head -1); date -d "$(ps -o lstart= -p $P)" +%s > ~/gfg/shell-start; grep -m1 libgjs /proc/$P/maps | awk "{print \$6}"; tr "\0" "\n" < /proc/$P/environ | grep GJS_GC'
$V "P=\$(pgrep -u \$USER -x gnome-shell | head -1); ( for i in \$(seq $SECS); do echo \"\$(date +%s.%N) \$(awk '{print \$2*4}' /proc/\$P/statm)\"; sleep 1; done > ~/gfg/rss.log ) & python3 ~/gfg/tools/stall-probe.py $SECS --json ~/gfg/probe.json > ~/gfg/probe.txt 2>&1" &
python3 "$R/vm/activity.py" "$SECS" > "$OUT/activity.txt" 2>&1
wait
$V "journalctl --user _PID=\$(pgrep -u \$USER -x gnome-shell | head -1) --no-pager -o cat | grep -a "^MajorGC" > ~/gfg/shell.log; grep -c . ~/gfg/shell.log"
for f in shell.log probe.json probe.txt rss.log shell-start; do $SCP tester@127.0.0.1:gfg/$f "$OUT/"; done
tail -3 "$OUT/probe.txt" | head -1; cat "$OUT/activity.txt"
