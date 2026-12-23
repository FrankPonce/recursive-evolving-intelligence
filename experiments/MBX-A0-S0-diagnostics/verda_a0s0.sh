#!/bin/bash
# MBX-A0 / MBX-S0 diagnostics on Verda (code: the MBX session's run.py / analyze.py; DIAGNOSTIC, spent F and dev
# material). Archive layout: data/io/F*-io.json (spent CTX-1b F material), data/dev/S*-io.json (dev).
# Usage (archive root): bash experiments/MBX-A0-S0-diagnostics/verda_a0s0.sh smoke|F|DEV
set -e
bash native/harness/build_linux.sh
X=experiments/MBX-A0-S0-diagnostics; R="python3 -I $X/run.py"; mkdir -p results/a0s0; lscpu | grep 'Model name' > results/a0s0/cpu-$1.txt
if [ "$1" = smoke ]; then
  O=results/a0s0/smoke
  $R $O trunk --io data/io --sets F --streams F0-F3:XYZW --smoke --backend native2 > results/a0s0/smoke.log 2>&1
  $R $O select >> results/a0s0/smoke.log 2>&1
  $R $O a0 --workers 8 --limit 4 >> results/a0s0/smoke.log 2>&1
  $R $O s0 --workers 8 --limit 4 >> results/a0s0/smoke.log 2>&1
  python3 -I $X/analyze.py $O > $O/analysis.md 2>> results/a0s0/smoke.log
  tail -n 5 results/a0s0/smoke.log
elif [ "$1" = F ]; then
  O=results/a0s0/F
  $R $O trunk --io data/io --sets F --streams F0-F3:XYZW,F4-F7:XYZW --secs 10 --backend native2 > results/a0s0/F.log 2>&1
  $R $O select >> results/a0s0/F.log 2>&1
  $R $O a0 --workers 8 >> results/a0s0/F.log 2>&1
  $R $O s0 --workers 8 >> results/a0s0/F.log 2>&1
  python3 -I $X/analyze.py $O > $O/analysis.md 2>> results/a0s0/F.log
  tail -n 5 results/a0s0/F.log
else
  O=results/a0s0/DEV
  $R $O trunk --io data/dev --sets DEV --streams S0-S3:XYZW --secs 10 --backend native2 > results/a0s0/DEV.log 2>&1
  $R $O select >> results/a0s0/DEV.log 2>&1
  $R $O a0 --workers 8 >> results/a0s0/DEV.log 2>&1
  $R $O s0 --workers 8 >> results/a0s0/DEV.log 2>&1
  python3 -I $X/analyze.py $O > $O/analysis.md 2>> results/a0s0/DEV.log
  tail -n 5 results/a0s0/DEV.log
fi
