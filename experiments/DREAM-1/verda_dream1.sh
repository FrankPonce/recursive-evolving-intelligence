#!/bin/bash
# DREAM-1 generation on Verda (offline replay + dreams + cross-type specializations for GUIDE-1; rei/replay.py).
# Python reference kernel only: no native build needed. Reads REI's living lineage (lineage/rei, read-only) or pickled
# REI end states given as extra arguments; never reads data/, benchmarks/ or sealed material.
# Usage (archive root): bash experiments/DREAM-1/verda_dream1.sh smoke|full [W] [pickle ...]
#   smoke  seed 0, 500 dreams per round, depth 3, plus a fresh-process determinism rerun (about a minute)
#   full   seeds 0-31, 20000 dreams per round, depth 3, W workers (about 4-5 CPU-h, roughly 8 min per batch; check halfway: batch dirs growing)
set -e
X=experiments/DREAM-1; R="python3 -I $X/run.py"
W=${2:-$(nproc)}; O=results/dream1; mkdir -p $O
lscpu | grep 'Model name' > $O/cpu-$1.txt; (git rev-parse HEAD 2>/dev/null || echo no-git) > $O/commit-$1.txt
SRC="--source lineage"; for p in "${@:3}"; do SRC="$SRC --source $p"; done
if [ "$1" = smoke ]; then
  $R $O/smoke $SRC --seeds 0 --dreams 500 --depth3 --workers 1 --det > $O/smoke.log 2>&1
  tail -n 1 $O/smoke.log
elif [ "$1" = full ]; then
  $R $O/full $SRC --seeds 0-31 --dreams 20000 --depth3 --workers $W > $O/full.log 2>&1
  tail -n 1 $O/full.log
else
  echo "usage: verda_dream1.sh smoke|full [W] [pickle ...]"; exit 1
fi
