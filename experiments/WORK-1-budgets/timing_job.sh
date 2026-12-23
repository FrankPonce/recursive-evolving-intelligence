#!/bin/bash
# Verda: Python vs native timing under identical work budgets, each pinned to its own physical core (siblings 2k,2k+1).
set -e; mkdir -p results/timing; lscpu | grep 'Model name' > results/timing/cpu.txt
for B in $BUDGETS; do
  taskset -c 2 python3 -I experiments/WORK-1-budgets/ab_timing.py results/timing/py-$B.json --backend python --budget $B --data data --sessions $SESS &
  taskset -c 4 python3 -I experiments/WORK-1-budgets/ab_timing.py results/timing/na-$B.json --backend native --budget $B --data data --sessions $SESS &
  wait
done
python3 - <<'PY'
import json, glob, os
for B in os.environ['BUDGETS'].split():
    a, b = (json.load(open(f'results/timing/{k}-{B}.json')) for k in ('py', 'na'))
    print(B, 'identical rows', a['rows'] == b['rows'], 'library', a['library'] == b['library'], 'counters', a['counters'] == b['counters'],
          '| wall python %.1f native %.1f x%.2f | solve-time x%.2f | cpu x%.2f' % (a['wall'], b['wall'], a['wall'] / b['wall'], a['solve_wall'] / b['solve_wall'], a['cpu'] / b['cpu']))
PY
