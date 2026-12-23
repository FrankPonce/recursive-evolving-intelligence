#!/bin/bash
# COMPOSE-1b static screen (docs/research/compose-1b-prereg.md, frozen 2026-12-20 with Astra's corrections).
# PRIMARY: spent CTX-1b F, all eight families (data/io/F0A-io.json .. F7B-io.json, 16 sessions), CUSTODIAN-RUN, aggregate
# results only, development-screening status. SECONDARY (reported only): the development tasks (data/dev/S0A..S3B).
# Python reference backend throughout (the COMPOSE stage has no native counterpart; no native build needed).
# Usage (archive root): bash experiments/CONST-COMPOSE-1/verda_compose1b.sh smoke|F|det|mem|dev|gate [WORKERS]
#   smoke  B0, OFF, P-1b on every 40th F task, 10 s: the job runs, OFF == B0, P-1b uses the stage (minutes)
#   F      7 arms on every F task, 10 s (primary)
#   det    determinism replicate: P-1b on every 4th F task in fresh processes (compared with F)
#   mem    tracemalloc + peak RSS: B0, P-SW, P-1b on every 4th F task (binding memory guard)
#   dev    7 arms on the 592 development tasks (secondary, reported only)
#   gate   the frozen gates (F primary; dev secondary) -> results/c1b/gates-F.json, gates-dev.json
set -e
X=experiments/CONST-COMPOSE-1; S="python3 -I $X/screen.py"; W=${2:-$(nproc)}; O=results/c1b; mkdir -p $O
ARMS=B0,B1,OFF,P-SW,P-1b,P-SWP,B1+P-1b
lscpu | grep 'Model name' > $O/cpu-$1.txt; (git rev-parse HEAD 2>/dev/null || echo no-git) > $O/commit-$1.txt
if [ "$1" != gate ]; then python3 -m unittest tests.test_const_compose > $O/check-$1.log 2>&1; grep -q "^OK" $O/check-$1.log; fi
case "$1" in
  smoke) $S $O/smoke --io data/io --sessions F --arms B0,OFF,P-1b --secs 10 --stride 40 --workers $W > $O/smoke.log 2>&1
         python3 -I $X/analyze.py $O/smoke --identity B0,OFF --json $O/smoke/analysis.json > /dev/null
         python3 -c "import json; r=json.load(open('$O/smoke/analysis.json')); print('identity', r['identity']['differing'], 'differing of', r['identity']['common']); print({k: (v['n'], v['H']) for k, v in r['arms'].items()}); print('P-1b compose routes', r['arms']['P-1b'].get('compose', {}).get('found'))" ;;
  F)     $S $O/F --io data/io --sessions F --arms $ARMS --secs 10 --workers $W > $O/F.log 2>&1; tail -n 2 $O/F.log ;;
  det)   $S $O/det --io data/io --sessions F --arms P-1b --secs 10 --stride 4 --workers $W > $O/det.log 2>&1; tail -n 2 $O/det.log ;;
  mem)   $S $O/mem --io data/io --sessions F --arms B0,P-SW,P-1b --secs 10 --stride 4 --workers $W --tracemalloc > $O/mem.log 2>&1; tail -n 2 $O/mem.log ;;
  dev)   $S $O/dev --io data/dev --sessions DEV --arms $ARMS --secs 10 --workers $W > $O/dev.log 2>&1; tail -n 2 $O/dev.log ;;
  gate)  python3 -I $X/gates_1b.py $O/F --det $O/det --mem $O/mem --material F --out $O/gates-F.json > /dev/null
         [ -d $O/dev ] && python3 -I $X/gates_1b.py $O/dev --material DEV --out $O/gates-dev.json > /dev/null
         python3 -c "import json; g=json.load(open('$O/gates-F.json')); print('verdict', g['verdict']); print('binding', g['binding gates']); print('H/WF', g['H_WF'])" ;;
  *) echo "mode: smoke|F|det|mem|dev|gate"; exit 2 ;;
esac
