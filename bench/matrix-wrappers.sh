#!/usr/bin/env bash
# Does the pause follow the number of live GObject wrappers? GJS 1.90.0,
# stock behaviour against 3 ms slices, 0 / 20k / 60k kept actors.
cd "$(dirname "$0")/.."
for n in 0 20000 60000 120000; do
    for v in base slice; do
        [ -s "out/w-$v-$n/probe.json" ] && continue
        env=""; [ $v = slice ] && env="GJS_GC_SLICE_MS=3"
        GJS_LIB=$PWD/build-real EXTRA_ENV="$env" CHURN_GOBJECTS=$n CHURN_BALLAST_MB=20 CHURN_RATE=100 bench/run.sh w-$v-$n 70 >/dev/null 2>&1
        echo "$(date +%T) w-$v-$n"
    done
done
echo matrix-done
