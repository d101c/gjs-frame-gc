#!/usr/bin/env bash
# Same question on the branch of !1137 (rooting of wrappers is different
# there): master, master + slices, !1137, !1137 + slices, 60k and 120k kept actors.
cd "$(dirname "$0")/.."
for n in 60000 120000; do
    for v in master mslice tog tslice; do
        [ -s "out/w-$v-$n/probe.json" ] && continue
        env=""; case $v in mslice|tslice) env="GJS_GC_SLICE_MS=3";; esac
        GJS_LIB=$PWD/build-$v EXTRA_ENV="$env" CHURN_GOBJECTS=$n CHURN_BALLAST_MB=20 CHURN_RATE=100 bench/run.sh w-$v-$n 70 >/dev/null 2>&1
        echo "$(date +%T) w-$v-$n"
    done
done
echo matrix-done
