#!/bin/bash
# LIB-1 batched integration evaluation (experiments/LIB-1/PLAN.md). Archive layout as verda_lang2b_stageB.sh (data/dev).
# Usage (archive root): bash experiments/LIB-1/verda_lib1.sh [replicate]
set -e
bash native/harness/build_linux.sh
X=experiments/MBX-A0-S0-diagnostics; R=results/lib1; mkdir -p $R; lscpu | grep 'Model name' > $R/cpu.txt
python3 -m unittest tests.test_libbound tests.test_relate tests.test_consolidate_mem tests.test_store1 tests.test_v7 > $R/check.log 2>&1
grep -q "^OK" $R/check.log
S="S0-S3:XYZW,S0-S3:ZWXY,S0-S3:YZWX,S0-S3:WXYZ"
COMMON="--arms FIXED --io data/dev --sets DEV --streams $S --orders XYZW,ZWXY,YZWX,WXYZ --backend native2 --secs 10 --workers 8"
run() { python3 -I $X/cascade.py $R/$1 run $COMMON "${@:2}" > $R/$1.log 2>&1; python3 -I $X/cascade.py $R/$1 analyze > $R/$1/analysis.md 2>> $R/$1.log; }
if [ "$1" = replicate ]; then
  run ALL_rep --lib-bound --lib-structural --consolidate-mem
else
  run BASE
  run LB  --lib-bound
  run LBS --lib-bound --lib-structural
  run CM  --consolidate-mem
  run ALL --lib-bound --lib-structural --consolidate-mem
fi
tail -n 2 $R/*.log
