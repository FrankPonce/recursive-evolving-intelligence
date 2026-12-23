#!/bin/bash
# Gate 0 on Verda (development material in data/dev). A short smoke first (0.3 s, two arms); the full gate (10 reference
# s, all five arms, 4 sessions) only if the smoke passes. Usage (archive root): bash experiments/GATE-0-determinism/verda_gate0.sh
set -e
B=${1:-native}   # native | native2 (native REI-best + extended kernel) | native3 (+ NATIVE-3 ports, MEM-NATIVE-1)
bash native/harness/build_linux.sh
G=experiments/GATE-0-determinism; mkdir -p results/gate0; lscpu | grep 'Model name' > results/gate0/cpu.txt
python3 -I $G/gate0.py results/gate0/smoke --smoke --workers 8 --sessions 3 --io data/dev --arms LOCAL+MEM,LOCAL+MEM+ACT --backend $B > results/gate0/smoke.log 2>&1
tail -n 1 results/gate0/smoke.log
grep -q "GATE 0: PASSED" results/gate0/smoke.log
python3 -I $G/gate0.py results/gate0/full --workers 8 --sessions 4 --io data/dev --backend $B > results/gate0/full.log 2>&1 || true
tail -n 1 results/gate0/full.log
rm -rf results/gate0/*/*/ckpt
