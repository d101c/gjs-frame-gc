#!/usr/bin/env bash
# Slice budget: 1 ms against 3 ms, the session's own build (GJS 1.90.0 + patch),
# runs interleaved so both budgets see the same machine.
#   normal  400 labels/s, 50 MB heap, 60 Hz animation, 120 s, twice
#   big     200 MB heap            busy   main loop held 8 ms out of 16
#   wrap    60 000 live actors
cd "$(dirname "$0")/.."
export SYSPROF=1 CHURN_ANIMATE=1 GJS_LIB=$PWD/build-real
one() {  # name seconds [VAR=value ...]
    local name=$1 secs=$2; shift 2
    for ms in 1 3; do
        [ -s "out/k-$name-ms$ms/probe.json" ] && continue
        env "$@" EXTRA_ENV="GJS_GC_SLICE_MS=$ms" bench/run.sh "k-$name-ms$ms" "$secs" > /dev/null 2>&1
        echo "$(date +%T) k-$name-ms$ms"
    done
}
one normal1 120 CHURN_RATE=400 CHURN_BALLAST_MB=50
one big     120 CHURN_RATE=400 CHURN_BALLAST_MB=200
one busy    120 CHURN_RATE=400 CHURN_BALLAST_MB=50 CHURN_BUSY_MS=8
one wrap    100 CHURN_RATE=100 CHURN_BALLAST_MB=20 CHURN_GOBJECTS=60000
one normal2 120 CHURN_RATE=400 CHURN_BALLAST_MB=50
echo matrix-done
