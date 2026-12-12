#!/usr/bin/env bash
# Memory-guarantee matrix: normal load (g-*) and starved main loop (s-*),
# two repetitions. Skips runs that already have a probe result.
cd "$(dirname "$0")/.."
run() { # run BUILD NAME EXTRA_ENV STARVE
    [ -s "out/$2/probe.json" ] && return
    GJS_LIB=$PWD/build-$1 EXTRA_ENV="$3" CHURN_STARVE=$4 CHURN_BALLAST_MB=100 CHURN_RATE=400 bench/run.sh "$2" 120 >/dev/null 2>&1
    echo "$(date +%T) $2"
}
for r in 1 2; do
    run master g-master-r$r "" 0
    run mslice g-mguard-r$r "GJS_GC_SLICE_MS=3" 0
    run tog    g-tog-r$r "" 0
    run tslice g-tguard-r$r "GJS_GC_SLICE_MS=3" 0
    run tslice g-tguard5-r$r "GJS_GC_SLICE_MS=3 GJS_GC_RSS_GROWTH_PERCENT=5" 0
    run master s-master-r$r "" 1
    run v1     s-v1-r$r "GJS_GC_SLICE_MS=3" 1
    run mslice s-mguard-r$r "GJS_GC_SLICE_MS=3" 1
    run tslice s-tguard5-r$r "GJS_GC_SLICE_MS=3 GJS_GC_RSS_GROWTH_PERCENT=5" 1
done
echo matrix-done
