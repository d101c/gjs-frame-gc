#!/usr/bin/env bash
# Frame pacing with a 60 Hz animation: stock and sliced, GJS 1.90.0, master and !1137.
cd "$(dirname "$0")/.."
export SYSPROF=1 CHURN_ANIMATE=1 CHURN_RATE=400 CHURN_BALLAST_MB=${BALLAST:-50}
S=${SECS:-120}; P=${PREFIX:-f}
GJS_LIB=$PWD/build-base   bench/run.sh $P-190 $S
GJS_LIB=$PWD/build-slice  EXTRA_ENV="GJS_GC_SLICE_MS=3" bench/run.sh $P-190-slice $S
GJS_LIB=$PWD/build-master bench/run.sh $P-master $S
GJS_LIB=$PWD/build-mslice EXTRA_ENV="GJS_GC_SLICE_MS=3" bench/run.sh $P-master-slice $S
GJS_LIB=$PWD/build-tog    bench/run.sh $P-1137 $S
GJS_LIB=$PWD/build-tslice EXTRA_ENV="GJS_GC_SLICE_MS=3" bench/run.sh $P-1137-slice $S
