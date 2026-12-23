#!/bin/bash
# CONST-1 Stage B (docs/research/const-1-proposal.md §6.III: Stage A passed -> CTX trajectories under LANG-2b §5.2's
# rules). Runner: MBX's cascade.py with the CONST arms added additively (FIXED rows identical before/after the edit).
# Arms: FIXED (= B0), B1 (DECOMPOSE), K-A, K-SB, K-SC, K-SABC (the mechanisms that passed Stage A), and B1+K-SABC
# (reported interaction). 8 sessions, 10 reference seconds, accounting = rei/work.py's version (v7), recorded per run.
# Archive layout: data/dev (development io), data/io (spent F io, custodian).
# Backend: the CONST-1 prereg fixes none for Stage B. native2 (as LANG-2b Stage B) ONLY after the native session has
# confirmed that zero-arity literal operators c_<n> take the Python fallback cleanly under native2; otherwise python.
# Usage (archive root): bash experiments/CONST-COMPOSE-1/verda_const1_stageB.sh smoke|dev|F|gate BACKEND [WORKERS]
#   smoke  FIXED + K-SABC, one dev stream, 2 sessions, smoke task subset, 10 s: the job runs and K-SABC uses the stage
#   dev    7 arms x 4 dev rotations (S0-S3: XYZW, ZWXY, YZWX, WXYZ) x 8 sessions
#   F      7 arms x 2 spent-F streams (F0-F3:XYZW, F4-F7:XYZW) x 8 sessions
#   gate   Stage B gate per K arm on dev (4 streams) and, reported, on F
set -e
M=$1; B=$2; W=${3:-28}
[ "$B" = native2 ] || [ "$B" = python ] || { echo "BACKEND must be native2 or python"; exit 2; }
X=experiments/MBX-A0-S0-diagnostics; C="python3 -I $X/cascade.py"; G="python3 -I experiments/CONST-COMPOSE-1/stage_b_gate_const.py"
ARMS=FIXED,B1,K-A,K-SB,K-SC,K-SABC,B1+K-SABC
O=results/const1B; mkdir -p $O
if [ "$M" = gate ]; then
  for A in K-A K-SB K-SC K-SABC B1+K-SABC; do
    $G $O/dev --arm $A --dev-streams 4 --out $O/gate-dev-$A.json > /dev/null
    [ -d $O/F ] && $G $O/F --arm $A --dev-streams 4 --out $O/gate-F-$A.json > /dev/null
    python3 -c "import json; g=json.load(open('$O/gate-dev-$A.json')); print('$A', g['verdict'], g['exam totals'], g['CONST-1 counts'])"
  done
  exit 0
fi
bash native/harness/build_linux.sh        # always: tests.test_v7 needs the native module even for BACKEND=python
D=$O/$M; mkdir -p $D; lscpu | grep 'Model name' > $D/cpu.txt; echo $B > $D/backend.txt; L=$D/run.log
python3 -m unittest tests.test_const_compose tests.test_v7 tests.test_work > $D/check.log 2>&1
grep -q "^OK" $D/check.log
if [ "$M" = smoke ]; then
  $C $D run --arms FIXED,K-SABC --io data/dev --sets DEV --streams S0-S3:XYZW --smoke --sessions 2 --secs 10 --backend $B --workers 2 > $L 2>&1
  python3 -c "
import json
k=[json.loads(l) for l in open('$D/K-SABC__S0-S3_XYZW.jsonl')]; f=[json.loads(l) for l in open('$D/FIXED__S0-S3_XYZW.jsonl')]
s=[r for r in k if r['kind']=='solve']
print('FIXED solves', sum(r['kind']=='solve' for r in f), 'K-SABC solves', len(s), 'const1-route', sum(bool(r.get('const1')) for r in s),
      'learn', [r.get('const_learn') for r in k if r['kind']=='session'])
assert sum(bool(r.get('const1')) for r in s) > 0, 'the CONST stage never solved: check the install'"
elif [ "$M" = dev ]; then
  $C $D run --arms $ARMS --io data/dev --sets DEV --streams "S0-S3:XYZW,S0-S3:ZWXY,S0-S3:YZWX,S0-S3:WXYZ" --orders XYZW,ZWXY,YZWX,WXYZ --backend $B --secs 10 --workers $W > $L 2>&1
  $C $D analyze > $D/analysis.md 2>> $L
else
  $C $D run --arms $ARMS --io data/io --sets F --streams "F0-F3:XYZW,F4-F7:XYZW" --backend $B --secs 10 --workers $W > $L 2>&1
  $C $D analyze > $D/analysis.md 2>> $L
fi
tail -n 8 $L
