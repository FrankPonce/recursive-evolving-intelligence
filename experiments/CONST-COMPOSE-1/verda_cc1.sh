#!/bin/bash
# CONST-1 / COMPOSE-1 Stage A static development screen on Verda (docs/research/const-1-proposal.md §6,
# compose-1-proposal.md §6; gates frozen 2026-12-20). Development material only: data/dev/S*-io.json (dev9 io).
# Python reference backend throughout (the new stages have no native counterpart yet; no native build needed).
# Usage (archive root): bash experiments/CONST-COMPOSE-1/verda_cc1.sh smoke|full|det|mem [W]
#   smoke  B0 + OFF + K-SABC + P-S on every 40th task, 10 s: checks the job runs and OFF == B0 (minutes)
#   full   all 18 arms on all 592 dev tasks, 10 s (about 19 CPU-h)
#   det    determinism replicate: K-SABC and P-S on every 4th task in fresh processes (compare with full)
#   mem    tracemalloc subsample: B0, B1 and P-S on every 4th task (memory guard; real cost only)
set -e
X=experiments/CONST-COMPOSE-1; S="python3 -I $X/screen.py"; A="python3 -I $X/analyze.py"
W=${2:-$(nproc)}; O=results/cc1; mkdir -p $O; lscpu | grep 'Model name' > $O/cpu-$1.txt; (git rev-parse HEAD 2>/dev/null || echo no-git) > $O/commit-$1.txt
ALL=B0,B1,OFF,K-A,K-S,K-SA,K-SB,K-SC,K-SABC,P-S,P-noidx,P-concat,P-zipn,P-wit,P-pair,P-typed,B1+K-SABC,B1+P-S
if [ "$1" = smoke ]; then
  $S $O/smoke --io data/dev --arms B0,OFF,K-SABC,P-S --secs 10 --stride 40 --workers $W > $O/smoke.log 2>&1
  $A $O/smoke --identity B0,OFF --json $O/smoke/analysis.json > /dev/null 2>> $O/smoke.log
  python3 -c "import json; r=json.load(open('$O/smoke/analysis.json')); print('identity', r['identity']['differing'], 'differing of', r['identity']['common']); print({k: (v['n'], v['H']) for k, v in r['arms'].items()})"
elif [ "$1" = full ]; then
  $S $O/full --io data/dev --arms $ALL --secs 10 --workers $W > $O/full.log 2>&1
  $A $O/full --identity B0,OFF --json $O/full/analysis.json > /dev/null 2>> $O/full.log
  tail -n 3 $O/full.log
elif [ "$1" = det ]; then
  $S $O/det --io data/dev --arms K-SABC,P-S --secs 10 --stride 4 --workers $W > $O/det.log 2>&1
  $A $O/full --replicate $O/det --json $O/det/analysis.json > /dev/null 2>> $O/det.log
  python3 -c "import json; r=json.load(open('$O/det/analysis.json')); print({k: (v['common'], v['differing']) for k, v in r['replicate'].items()})"
else
  $S $O/mem --io data/dev --arms B0,B1,P-S --secs 10 --stride 4 --workers $W --tracemalloc > $O/mem.log 2>&1
  $A $O/mem --json $O/mem/analysis.json > /dev/null 2>> $O/mem.log
  python3 -c "import json; r=json.load(open('$O/mem/analysis.json')); print({k: (v.get('peak_bytes_med'), v.get('peak_bytes_max')) for k, v in r['arms'].items()})"
fi
