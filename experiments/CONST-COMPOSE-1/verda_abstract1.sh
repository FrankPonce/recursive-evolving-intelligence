#!/bin/bash
# ABSTRACT-1 one-run development check (docs/research/abstract-1-proposal.md §4-5; readings fixed before the run).
# Archive layout: data/dev (dev9 io, S0A..S3B), data/ext3/dev_native_all.jsonl (EXT-3's 77 converted development tasks,
# from D:\Repos\rei-build\ext3-data-converted\dev_native_all.jsonl).
# Static parts: Python reference (screen.py). Trajectories: cascade.py with BACKEND (native2 after the native session's
# differential on the X1 arm; else python), as CONST-1 Stage B.
# Usage (archive root): bash experiments/CONST-COMPOSE-1/verda_abstract1.sh smoke|static|traj|all BACKEND [WORKERS]
set -e
M=$1; B=$2; W=${3:-$(nproc)}
[ "$B" = native2 ] || [ "$B" = python ] || { echo "BACKEND must be native2 or python"; exit 2; }
X=experiments/CONST-COMPOSE-1; S="python3 -I $X/screen.py"; A="python3 -I $X/analyze.py"; C="python3 -I experiments/MBX-A0-S0-diagnostics/cascade.py"
O=results/abstract1; mkdir -p $O; lscpu | grep 'Model name' > $O/cpu-$M.txt; echo $B > $O/backend-$M.txt
bash native/harness/build_linux.sh
python3 -m unittest tests.test_abstract1 tests.test_const_compose tests.test_v7 tests.test_work > $O/check-$M.log 2>&1; grep -q "^OK" $O/check-$M.log
if [ "$M" = smoke ]; then
  $S $O/smoke-static --io data/dev --arms B0,OFF,B1,B1+X1 --secs 10 --stride 40 --workers $W > $O/smoke.log 2>&1
  $A $O/smoke-static --identity B0,OFF --json $O/smoke-static/analysis.json > /dev/null
  $C $O/smoke-traj run --arms B1+X1 --io data/dev --sets DEV --streams S0-S3:XYZW --smoke --sessions 2 --secs 10 --backend $B --workers 1 >> $O/smoke.log 2>&1
  python3 -c "
import json; r=json.load(open('$O/smoke-static/analysis.json')); print('identity', r['identity']['differing'], 'of', r['identity']['common']); print({k:(v['n'],v['H'],v['WF']) for k,v in r['arms'].items()})
k=[json.loads(l) for l in open('$O/smoke-traj/B1+X1__S0-S3_XYZW.jsonl')]; print('traj solves', sum(r['kind']=='solve' for r in k), 'abstract1', sum(bool(r.get('abstract1')) for r in k), 'schemas', [r.get('schemas') for r in k if r['kind']=='session'])"
  exit 0
fi
if [ "$M" = static ] || [ "$M" = all ]; then
  $S $O/static-dev --io data/dev --arms B0,OFF,B1,X1,B1+X1 --secs 10 --workers $W > $O/static.log 2>&1
  $A $O/static-dev --identity B0,OFF --json $O/static-dev/analysis.json > /dev/null
  $S $O/static-ext3 --jsonl data/ext3/dev_native_all.jsonl --arms B0,B1,X1,B1+X1 --secs 10 --workers $W >> $O/static.log 2>&1
  $A $O/static-ext3 --json $O/static-ext3/analysis.json > /dev/null
fi
if [ "$M" = traj ] || [ "$M" = all ]; then
  $C $O/traj run --arms FIXED,B1,X1,B1+X1 --io data/dev --sets DEV --streams "S0-S3:XYZW,S0-S3:ZWXY,S0-S3:YZWX,S0-S3:WXYZ" --orders XYZW,ZWXY,YZWX,WXYZ --backend $B --secs 10 --workers 16 > $O/traj.log 2>&1
  $C $O/traj analyze > $O/traj/analysis.md 2>> $O/traj.log
  python3 -I $X/abstract1_report.py $O > $O/report.json
fi
tail -n 4 $O/*.log
