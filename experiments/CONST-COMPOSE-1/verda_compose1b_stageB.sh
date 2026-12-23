#!/bin/bash
# COMPOSE-1b Stage B (docs/research/compose-1b-stageB-prereg.md; approved arms B0 (FIXED), B1, P-1b, P-1b-NL).
# CTX trajectories via cascade.py (P arms added additively; FIXED rows identical before/after the edit).
# Archive layout: data/dev (development io), data/io (spent F io, custodian). BACKEND: native2 after the native session's
# P-1b differential, else python (the COMPOSE stage itself is Python either way).
# Usage (archive root): bash experiments/CONST-COMPOSE-1/verda_compose1b_stageB.sh smoke|dev|F|gate BACKEND [WORKERS]
set -e
M=$1; B=$2; W=${3:-16}
[ "$B" = native2 ] || [ "$B" = python ] || { echo "BACKEND must be native2 or python"; exit 2; }
C="python3 -I experiments/MBX-A0-S0-diagnostics/cascade.py"; G="python3 -I experiments/CONST-COMPOSE-1/stage_b_gate_compose.py"
ARMS=FIXED,B1,P-1b,P-1b-NL; O=results/compose1bB; mkdir -p $O
if [ "$M" = gate ]; then
  for A in P-1b P-1b-NL; do
    $G $O/dev --arm $A --dev-streams 4 --out $O/gate-dev-$A.json > /dev/null
    [ -d $O/F ] && $G $O/F --arm $A --dev-streams 4 --out $O/gate-F-$A.json > /dev/null
    python3 -c "import json; g=json.load(open('$O/gate-dev-$A.json')); print('$A', g['verdict'], g['exam totals'], g['COMPOSE-1b counts'])"
  done
  exit 0
fi
bash native/harness/build_linux.sh
D=$O/$M; mkdir -p $D; lscpu | grep 'Model name' > $D/cpu.txt; echo $B > $D/backend.txt; L=$D/run.log
python3 -m unittest tests.test_const_compose tests.test_v7 tests.test_work > $D/check.log 2>&1; grep -q "^OK" $D/check.log
if [ "$M" = smoke ]; then
  $C $D run --arms FIXED,P-1b --io data/dev --sets DEV --streams S0-S3:XYZW --smoke --sessions 2 --secs 10 --backend $B --workers 2 > $L 2>&1
  python3 -c "
import json
k=[json.loads(l) for l in open('$D/P-1b__S0-S3_XYZW.jsonl')]; s=[r for r in k if r['kind']=='solve']
print('P-1b solves', len(s), 'compose1-route', sum(bool(r.get('compose1')) for r in s))"
elif [ "$M" = dev ]; then
  $C $D run --arms $ARMS --io data/dev --sets DEV --streams "S0-S3:XYZW,S0-S3:ZWXY,S0-S3:YZWX,S0-S3:WXYZ" --orders XYZW,ZWXY,YZWX,WXYZ --backend $B --secs 10 --workers $W > $L 2>&1
  $C $D analyze > $D/analysis.md 2>> $L
else
  $C $D run --arms $ARMS --io data/io --sets F --streams "F0-F3:XYZW,F4-F7:XYZW" --backend $B --secs 10 --workers $W > $L 2>&1
  $C $D analyze > $D/analysis.md 2>> $L
fi
tail -n 6 $L
