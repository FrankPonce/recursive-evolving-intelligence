#!/bin/bash
# C1 on Verda: build rei_native, then run.  Usage (archive root): bash experiments/C1-native-capacity/verda_c1.sh smoke|full
set -e
bash native/harness/build_linux.sh
mkdir -p results/c1; lscpu | grep 'Model name' > results/c1/cpu.txt
if [ "$1" = smoke ]; then
  python3 -I experiments/C1-native-capacity/run.py results/c1/smoke.json --data data --sessions S0A:S0,S0B:S0 --secs 1 --smoke --reps 1
else
  python3 -I experiments/C1-native-capacity/run.py results/c1/c1.json --data data --sessions S0A:S0,S1A:S1,S2A:S2,S0B:S0,S3A:S3,S1B:S1,S2B:S2 --secs 10 --reps 3
fi
