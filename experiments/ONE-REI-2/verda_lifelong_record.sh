#!/bin/bash
# lifelong number of record on main 77db0c3: ONE REI (new default) and the earlier default, 8 streams each, work 10 s, native3
set -e
O=results/lifelong-record; mkdir -p $O; ORD="XYZW,ZWXY,YZWX,WXYZ,WZYX,YXWZ,ZYXW,XWZY"; ST="S0-S3:${ORD//,/,S0-S3:}"
sha256sum data/dev/S*-io.json > $O/data_sha256.txt; { lscpu | grep 'Model name'; nproc; python3 --version; } > $O/env.txt
bash native/harness/build_linux.sh > $O/native_build.log 2>&1
python3 -m unittest tests.test_lifelong_one tests.test_relative1 tests.test_one_rei2 > $O/unit.log 2>&1 || { tail -n 30 $O/unit.log; exit 1; }
one() { python3 -I experiments/ONE-REI-2/run.py $O/one$1 --io $PWD/data/dev --arms ONE --streams "$2" --orders "$ORD" --backend native3 --secs $3 --sessions $4 --workers $5 $6 > $O/one$1.log 2>&1; }
ll() { python3 -I experiments/MBX-A0-S0-diagnostics/cascade.py $O/ll$1 run --arms FIXED --io $PWD/data/dev --sets DEV --streams "$2" --orders "$ORD" --backend native3 --secs $3 --sessions $4 --workers $5 $6 > $O/ll$1.log 2>&1; }
both() { one "$@" & A=$!; REI_LIFELONG=ll ll "$@" & B=$!; R=0; wait $A || R=1; wait $B || R=1; [ $R = 0 ] || { tail -n 15 $O/one$1.log $O/ll$1.log; exit 1; }; }
both _smoke "S0-S3:XYZW" 1 2 1 --smoke; echo "smoke done"
W=$(( $(nproc) / 2 )); [ $W -le 8 ] || W=8; both "" "$ST" 10 8 $W ""; tail -n 3 $O/one.log $O/ll.log; echo "LIFELONG RECORD DONE"
