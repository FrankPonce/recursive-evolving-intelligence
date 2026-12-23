#!/bin/bash
# LANG-2b Stage B (docs/research/lang-2b-prereg.md section 3.2): full CTX trajectories with the arm switch on every
# solve. Arms: FIXED (= B0), B1 (DECOMPOSE), B2X2 / B2X4 (diagnostic extra compute), I1 (body induction). 8 sessions,
# 10 reference seconds, native2. DIAGNOSTIC: development and spent material.
# Archive layout: data/dev (development io), data/io (spent F io).
# Usage (archive root): bash experiments/LANG-2b/verda_lang2b_stageB.sh dev|F "STREAM1,STREAM2,..." [ARMS]
#   e.g. dev "S0-S3:XYZW,S0-S3:ZWXY,S0-S3:YZWX,S0-S3:WXYZ"   F "F0-F3:XYZW,F4-F7:XYZW"   (ARMS default FIXED,B1,B2X2,B2X4,I1)
#   development orders XYZW,ZWXY,YZWX,WXYZ are passed with --orders (the cyclic rotations; default runs use XYZW,ZWXY)
set -e
bash native/harness/build_linux.sh
X=experiments/MBX-A0-S0-diagnostics; M=$1; S=$2; A=${3:-FIXED,B1,B2X2,B2X4,I1}
if [ "$M" = dev ]; then IO=data/dev; SETS=DEV; else IO=data/io; SETS=F; fi
O=results/lang2bB/$M; mkdir -p $O; lscpu | grep 'Model name' > $O/cpu.txt; L=$O/stageB.log
python3 -m unittest tests.test_induce tests.test_v7 tests.test_work > $O/check.log 2>&1
grep -q "^OK" $O/check.log
if [ "$M" = dev ]; then ORD="--orders XYZW,ZWXY,YZWX,WXYZ"; else ORD=""; fi
# backend fixed by the prereg (section 2: "native2 backend"); accounting: the version in rei/work.py (v7), recorded per run
python3 -I $X/cascade.py $O run --arms $A --io $IO --sets $SETS --streams $S $ORD --backend native2 --secs 10 --workers 8 > $L 2>&1
python3 -I $X/cascade.py $O analyze > $O/analysis.md 2>> $L
tail -n 8 $L
