#!/bin/bash
# CTX-1b integrity smoke on Verda (dev streams only): native backend, work budgets, 5 arms, 2 replicates, two shards
# concurrently, merge, integrity check, determinism check. Usage (archive root): bash experiments/CTX-1b-context/verda_smoke.sh
set -e
bash native/harness/build_linux.sh
OUT=results/ctx1b-smoke; mkdir -p $OUT
lscpu | grep 'Model name' > $OUT/cpu.txt
R="python3 -I experiments/CTX-1b-context/run.py $OUT --dev-streams data --smoke --secs 1 --reps 2 --workers 4 --backend native --budget work"
$R --shard 0/2 > $OUT/shard0.log 2>&1 &
$R --shard 1/2 > $OUT/shard1.log 2>&1 &
wait
python3 -I experiments/CTX-1b-context/run.py $OUT --merge > $OUT/merge.log 2>&1 || true
python3 -I experiments/CTX-1b-context/test_run.py check $OUT > $OUT/check.log 2>&1 || true
python3 -I experiments/CTX-1b-context/determinism_check.py $OUT > $OUT/determinism.log 2>&1 || true
tail -n 3 $OUT/merge.log $OUT/check.log $OUT/determinism.log
