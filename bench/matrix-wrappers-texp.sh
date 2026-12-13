#!/usr/bin/env bash
# !1137 with full collections forced by a 1% RSS threshold (experiment
# build), in one go and sliced, with 60k and 120k kept actors.
cd "$(dirname "$0")/.."
for n in 60000 120000; do
    for v in full slice; do
        [ -s "out/w-texp-$v-$n/probe.json" ] && continue
        env="GJS_GC_RSS_GROWTH_PERCENT=1"; [ $v = slice ] && env="$env GJS_GC_SLICE_MS=3"
        GJS_LIB=$PWD/build-texp EXTRA_ENV="$env" CHURN_GOBJECTS=$n CHURN_BALLAST_MB=20 CHURN_RATE=400 bench/run.sh w-texp-$v-$n 90 >/dev/null 2>&1
        echo "$(date +%T) w-texp-$v-$n"
    done
done
echo matrix-done
