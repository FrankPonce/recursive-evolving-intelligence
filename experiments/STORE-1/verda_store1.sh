#!/bin/bash
# STORE-1 (docs/research/store-1-prereg.md): development trajectories, B0 (FIXED) vs S (FIXED --store-translate), the
# four rotations, 8 sessions, 10 reference s, native2, accounting v7. Archive layout: data/dev = development io.
# Usage (archive root): bash experiments/STORE-1/verda_store1.sh [replicate]
set -e
bash native/harness/build_linux.sh
X=experiments/MBX-A0-S0-diagnostics; R=results/store1; mkdir -p $R; lscpu | grep 'Model name' > $R/cpu.txt
python3 -m unittest tests.test_store1 tests.test_v7 tests.test_work > $R/check.log 2>&1
grep -q "^OK" $R/check.log
S="S0-S3:XYZW,S0-S3:ZWXY,S0-S3:YZWX,S0-S3:WXYZ"; ORD="--orders XYZW,ZWXY,YZWX,WXYZ"
COMMON="--io data/dev --sets DEV --streams $S $ORD --backend native2 --secs 10 --workers 8"
if [ "$1" = replicate ]; then
  python3 -I $X/cascade.py $R/S_rep run --arms FIXED $COMMON --store-translate > $R/replicate.log 2>&1
else
  python3 -I $X/cascade.py $R/B0 run --arms FIXED $COMMON > $R/B0.log 2>&1
  python3 -I $X/cascade.py $R/S run --arms FIXED $COMMON --store-translate > $R/S.log 2>&1
  python3 -I experiments/STORE-1/store1_gate.py $R/B0 $R/S --out $R/gate.json > $R/gate.log 2>&1 || true
fi
tail -n 3 $R/*.log
