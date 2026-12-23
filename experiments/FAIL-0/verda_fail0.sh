#!/bin/bash
# FAIL-0 Q5 (injection): development captures, NONE / FRAG / RAND per later failed task, 1x, private branches.
# Archive layout: data/a0/DEV = the development A0/S0 OUT (captures.jsonl, sample.json, trunk_config.json, caps/, trunk/)
# plus experiments/FAIL-0/results/DEV/fragments.json (from the committed extraction).
# Usage (archive root): bash experiments/FAIL-0/verda_fail0.sh
set -e
bash native/harness/build_linux.sh
R=results/fail0; mkdir -p $R; lscpu | grep 'Model name' > $R/cpu.txt
mkdir -p $R/DEV && cp experiments/FAIL-0/results/DEV/fragments.json $R/DEV/
python3 -I experiments/FAIL-0/fail0.py --check > $R/check.log 2>&1
grep -q "fail0 check PASSED" $R/check.log
python3 -I experiments/FAIL-0/fail0.py inject data/a0/DEV $R/DEV --workers 8 > $R/inject.log 2>&1
tail -n 30 $R/inject.log
