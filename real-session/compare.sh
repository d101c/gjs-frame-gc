#!/usr/bin/env bash
# One side of the original/sliced comparison in the real session.
#
#   real-session/enable.sh 0 profile   then log out and in   -> compare.sh original
#   real-session/enable.sh 3 profile   then log out and in   -> compare.sh sliced
#   real-session/enable.sh 1 profile   then log out and in   -> compare.sh sliced 120 sliced-1ms
#
# Leave the desktop alone meanwhile (about 9 minutes): four runs of
# deep-check.py, 120 s each, power profile balanced, performance, balanced,
# performance; the profile found at the start is put back at the end.
# Needs a session at least 3 minutes old. Output: out/compare/LABEL/.
set -u
R="$(cd "$(dirname "$0")/.." && pwd)"
LABEL="${1:?original or sliced}"; SECS="${2:-120}"
O="$R/out/compare/${3:-$LABEL}"
PID=$(pgrep -u "$USER" -x gnome-shell | head -1)
AGE=$(ps -o etimes= -p "$PID" | tr -d ' ')
[ "$AGE" -ge 180 ] || { echo "The session is $AGE s old: wait until it is 3 minutes old."; exit 1; }
mkdir -p "$O"
{
    echo "label $LABEL, shell pid $PID, session age $AGE s, $(date -Is)"
    tr '\0' '\n' < "/proc/$PID/environ" | grep -E '^(GJS_GC_SLICE_MS|JS_GC_PROFILE|LD_LIBRARY_PATH)='
    grep -m1 libgjs "/proc/$PID/maps" | awk '{print $6}'
    gsettings get org.gnome.shell enabled-extensions | tr ',' '\n' | wc -l
} > "$O/setup.txt"
cat "$O/setup.txt"
MS=$(tr '\0' '\n' < "/proc/$PID/environ" | sed -n 's/^GJS_GC_SLICE_MS=//p')
tr '\0' '\n' < "/proc/$PID/environ" | grep -q '^JS_GC_PROFILE=' || { echo "This session has no GC journal: run enable.sh ... profile, then log out and in."; exit 1; }
case "$LABEL:$MS" in original:0|sliced:[1-9]*) ;; *) echo "Label $LABEL does not match this session (GJS_GC_SLICE_MS=$MS)."; exit 1;; esac
ORIG=$(powerprofilesctl get)
trap 'powerprofilesctl set "$ORIG"' EXIT
n=0
for profile in balanced performance balanced performance; do
    n=$((n + 1))
    powerprofilesctl set "$profile"; sleep 5
    echo "== run $n, $profile"
    gnome-session-inhibit --inhibit idle --reason "frame measurement" /usr/bin/python3 "$R/real-session/deep-check.py" "$SECS" 2>&1 | grep -v 'Gdk-WARNING' > "$O/run$n-$profile.txt"
    grep -E 'frames over|on CPU' "$O/run$n-$profile.txt"
done
/usr/bin/python3 "$R/tools/journal-gc.py" $((SECS * 4 / 60 + 2)) > "$O/gc.txt" 2>&1
head -6 "$O/gc.txt"
grep VmRSS "/proc/$PID/status" | tee -a "$O/setup.txt"
echo "done: $O"
