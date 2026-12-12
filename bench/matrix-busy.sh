#!/usr/bin/env bash
# Little idle time (main loop held 14 ms out of 16), and a 2% RSS threshold on !1137.
cd "$(dirname "$0")/.."
run() { # run BUILD NAME EXTRA_ENV BUSY_MS
    [ -s "out/$2/probe.json" ] && return
    GJS_LIB=$PWD/build-$1 EXTRA_ENV="$3" CHURN_BUSY_MS=$4 CHURN_BALLAST_MB=100 CHURN_RATE=400 bench/run.sh "$2" 120 >/dev/null 2>&1
    echo "$(date +%T) $2"
}
for r in 1 2; do
    run master b-master-r$r "" 14
    run v1     b-v1-r$r "GJS_GC_SLICE_MS=3" 14
    run mslice b-mguard-r$r "GJS_GC_SLICE_MS=3" 14
    run tslice g-tguard2-r$r "GJS_GC_SLICE_MS=3 GJS_GC_RSS_GROWTH_PERCENT=2" 0
done
echo matrix-done
