#!/bin/bash
# CTX-1b on Verda with the frozen command (PLAN.md "Frozen"). Usage (archive root):
#   bash experiments/CTX-1b-context/verda_ctx1b.sh smoke       # dev streams, one machine, every integrity check
#   bash experiments/CTX-1b-context/verda_ctx1b.sh full I      # shard I of 4 on the sealed F streams
# Archive layout: data/dev/S*-io.json (dev), data/io/F*-io.json (sealed; verified by hash, never printed).
set -e
bash native/harness/build_linux.sh
X=experiments/CTX-1b-context
FROZEN="--reps 1 --backend native --budget work --workers 8"
if [ "$1" = smoke ]; then
  OUT=results/ctx1b-final-smoke; mkdir -p $OUT; lscpu | grep 'Model name' > $OUT/cpu.txt
  python3 -I $X/verify_sealed.py data/io > $OUT/sealed.log 2>&1
  python3 -I $X/run.py $OUT --make-streams data/io > $OUT/streams.log 2>&1
  python3 -I $X/run.py $OUT --dev-streams data/dev --smoke --secs 1 $FROZEN --det-stream S0-S3:XYZW --shard 0/1 > $OUT/shard0.log 2>&1
  python3 -I $X/test_run.py check $OUT > $OUT/check.log 2>&1 || true
  python3 -I $X/determinism_check.py $OUT --stream S0-S3:XYZW --arms FRESH,LOCAL,LOCAL+MEM,LOCAL+MEM+ACT,LOCAL+MEM+RAND --sessions 8 > $OUT/determinism.log 2>&1 || true
  tail -n 2 $OUT/sealed.log $OUT/check.log $OUT/determinism.log
else
  OUT=results/ctx1b; mkdir -p $OUT; lscpu | grep 'Model name' > $OUT/cpu-shard$2.txt
  python3 -I $X/verify_sealed.py data/io > $OUT/sealed-shard$2.log 2>&1
  python3 -I $X/run.py $OUT --make-streams data/io > $OUT/streams-shard$2.log 2>&1
  python3 -I $X/run.py $OUT --streams $OUT/streams.json --secs 10 $FROZEN --det-stream F0-F3:XYZW --shard $2/4 > $OUT/shard$2.log 2>&1
fi
