#!/bin/bash
# DEFAULTS-1 interference check (owner decision 2026-12-20): do DECOMPOSE-on-every-solve and STORE_TRANSLATE interfere?
# Development rotations S0-S3 x 4 orders, 8 sessions, 10 reference s, native2, accounting v7 (layout as
# experiments/LANG-2b/verda_lang2b_stageB.sh; data/dev = development io).
#   legacy/FIXED   REI_LEGACY_DEFAULTS=1: the pre-2026-12-20 defaults (old schedule, no translation)
#   legacy/B1      REI_LEGACY_DEFAULTS=1 + cascade arm B1: DECOMPOSE on every solve, no translation
#   new/FIXED      the new defaults: DECOMPOSE on every solve + STORE_TRANSLATE  (= B1 + store translation)
# Usage (archive root): bash experiments/DEFAULTS-1/verda_interference.sh
set -e
bash native/harness/build_linux.sh
X=experiments/MBX-A0-S0-diagnostics; R=results/defaults1; mkdir -p $R; lscpu | grep 'Model name' > $R/cpu.txt
python3 -m unittest tests.test_store1 tests.test_v7 tests.test_work tests.test_solver > $R/check.log 2>&1
grep -q "^OK" $R/check.log
S="S0-S3:XYZW,S0-S3:ZWXY,S0-S3:YZWX,S0-S3:WXYZ"
COMMON="--io data/dev --sets DEV --streams $S --orders XYZW,ZWXY,YZWX,WXYZ --backend native2 --secs 10 --workers 8"
REI_LEGACY_DEFAULTS=1 python3 -I $X/cascade.py $R/legacy run --arms FIXED,B1 $COMMON > $R/legacy.log 2>&1
python3 -I $X/cascade.py $R/new run --arms FIXED $COMMON > $R/new.log 2>&1
REI_LEGACY_DEFAULTS=1 python3 -I $X/cascade.py $R/legacy analyze > $R/legacy/analysis.md 2>> $R/legacy.log
python3 -I $X/cascade.py $R/new analyze > $R/new/analysis.md 2>> $R/new.log
tail -n 3 $R/legacy.log $R/new.log
